"""
WinTestLab v7.0 - Reports Routes
Report generation and management endpoints
"""

import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, Query, Path, Body
from pydantic import BaseModel, Field

from ..models.responses import StandardResponse
from ..dependencies import get_current_authenticated_user, get_database_manager
from ...database.models import User, Report, ReportCategory, ReportType, ReportFormat, ReportStatus, AccessLevel
from ...database.database_manager import DatabaseManager
from ...services.report_generator import ReportGenerator

logger = logging.getLogger(__name__)
router = APIRouter()

# Request/Response Models
class ReportCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    report_category: ReportCategory = ReportCategory.EXECUTION
    report_type: ReportType = ReportType.ADHOC
    template_config: Dict[str, Any] = Field(default_factory=dict)
    query_definition: Optional[str] = None
    visualization_config: Dict[str, Any] = Field(default_factory=dict)
    parameters: List[Dict[str, Any]] = Field(default_factory=list)
    default_filters: Dict[str, Any] = Field(default_factory=dict)
    supported_formats: List[ReportFormat] = Field(default_factory=lambda: [ReportFormat.HTML])
    default_format: ReportFormat = ReportFormat.HTML
    is_scheduled: bool = False
    schedule_expression: Optional[str] = None
    email_recipients: List[str] = Field(default_factory=list)
    is_public: bool = False
    access_level: AccessLevel = AccessLevel.PRIVATE
    tags: List[str] = Field(default_factory=list)
    is_template: bool = False

class ReportUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    template_config: Optional[Dict[str, Any]] = None
    query_definition: Optional[str] = None
    visualization_config: Optional[Dict[str, Any]] = None
    parameters: Optional[List[Dict[str, Any]]] = None
    default_filters: Optional[Dict[str, Any]] = None
    supported_formats: Optional[List[ReportFormat]] = None
    default_format: Optional[ReportFormat] = None
    is_scheduled: Optional[bool] = None
    schedule_expression: Optional[str] = None
    schedule_enabled: Optional[bool] = None
    email_recipients: Optional[List[str]] = None
    is_public: Optional[bool] = None
    access_level: Optional[AccessLevel] = None
    tags: Optional[List[str]] = None
    status: Optional[ReportStatus] = None

class ReportGenerateRequest(BaseModel):
    parameters: Dict[str, Any] = Field(default_factory=dict)
    output_format: ReportFormat = ReportFormat.HTML

class ReportExportRequest(BaseModel):
    parameters: Dict[str, Any] = Field(default_factory=dict)
    export_format: str = Field(..., pattern="^(csv|json|excel)$")

class ReportScheduleRequest(BaseModel):
    schedule_expression: str = Field(..., min_length=1)
    timezone: str = "UTC"
    enabled: bool = True
    email_recipients: List[str] = Field(default_factory=list)
    auto_distribute: bool = False


@router.get("", response_model=StandardResponse, summary="List Reports")
async def list_reports(
    category: Optional[ReportCategory] = Query(None, description="Filter by category"),
    status: Optional[ReportStatus] = Query(None, description="Filter by status"),
    is_template: Optional[bool] = Query(None, description="Filter templates"),
    skip: int = Query(0, ge=0, description="Skip records"),
    limit: int = Query(50, ge=1, le=200, description="Limit records"),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """List reports with optional filtering"""
    try:
        async with db_manager.get_connection() as conn:
            # Build query with filters
            where_conditions = ["1=1"]  # Base condition
            params = []
            
            if category:
                where_conditions.append("report_category = ?")
                params.append(category.value)
                
            if status:
                where_conditions.append("status = ?")
                params.append(status.value)
                
            if is_template is not None:
                where_conditions.append("is_template = ?")
                params.append(1 if is_template else 0)
            
            # Check access permissions
            where_conditions.append("(is_public = 1 OR created_by = ? OR access_level = 'organization')")
            params.append(current_user.id)
            
            where_clause = " AND ".join(where_conditions)
            
            # Get total count
            count_cursor = await conn.execute(
                f"SELECT COUNT(*) as count FROM reports WHERE {where_clause}",
                params
            )
            total_count = (await count_cursor.fetchone())['count']
            
            # Get reports
            cursor = await conn.execute(f"""
                SELECT * FROM reports 
                WHERE {where_clause}
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            """, params + [limit, skip])
            
            rows = await cursor.fetchall()
            reports = [Report.from_row(row) for row in rows]
            
            return StandardResponse(
                success=True,
                data={
                    'reports': [{
                        'id': r.id,
                        'name': r.name,
                        'description': r.description,
                        'category': r.report_category.value,
                        'type': r.report_type.value,
                        'status': r.status.value,
                        'is_template': r.is_template,
                        'is_scheduled': r.is_scheduled,
                        'execution_count': r.execution_count,
                        'success_rate': r.success_rate,
                        'last_execution': r.last_execution.isoformat() if r.last_execution else None,
                        'created_at': r.created_at.isoformat() if r.created_at else None,
                        'created_by': r.created_by
                    } for r in reports],
                    'total_count': total_count,
                    'skip': skip,
                    'limit': limit
                }
            )
            
    except Exception as e:
        logger.error(f"Failed to list reports: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list reports: {str(e)}")


@router.post("", response_model=StandardResponse, summary="Create Report")
async def create_report(
    report_data: ReportCreateRequest,
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Create a new report"""
    try:
        # Validate template if provided
        if report_data.template_config:
            generator = ReportGenerator(db_manager)
            validation = await generator.validate_report_template(report_data.template_config)
            if not validation['valid']:
                raise HTTPException(
                    status_code=400, 
                    detail=f"Invalid template: {', '.join(validation['errors'])}"
                )
        
        # Create report object
        report = Report(
            name=report_data.name,
            description=report_data.description,
            report_category=report_data.report_category,
            report_type=report_data.report_type,
            template_config=report_data.template_config,
            query_definition=report_data.query_definition,
            visualization_config=report_data.visualization_config,
            parameters=report_data.parameters,
            default_filters=report_data.default_filters,
            supported_formats=report_data.supported_formats,
            default_format=report_data.default_format,
            is_scheduled=report_data.is_scheduled,
            schedule_expression=report_data.schedule_expression,
            email_recipients=report_data.email_recipients,
            is_public=report_data.is_public,
            access_level=report_data.access_level,
            tags=report_data.tags,
            is_template=report_data.is_template,
            created_by=current_user.id,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        async with db_manager.get_connection() as conn:
            cursor = await conn.execute("""
                INSERT INTO reports (
                    name, description, report_category, report_type, template_config,
                    query_definition, visualization_config, parameters, default_filters,
                    supported_formats, default_format, is_scheduled, schedule_expression,
                    email_recipients, is_public, access_level, tags, is_template,
                    created_by, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                report.name, report.description, report.report_category.value,
                report.report_type.value, json.dumps(report.template_config),
                report.query_definition, json.dumps(report.visualization_config),
                json.dumps(report.parameters), json.dumps(report.default_filters),
                json.dumps([f.value for f in report.supported_formats]), report.default_format.value,
                1 if report.is_scheduled else 0, report.schedule_expression,
                json.dumps(report.email_recipients), 1 if report.is_public else 0,
                report.access_level.value, ','.join(report.tags),
                1 if report.is_template else 0, report.created_by,
                report.created_at, report.updated_at
            ))
            
            report_id = cursor.lastrowid
            await conn.commit()
            
            return StandardResponse(
                success=True,
                data={
                    'report_id': report_id,
                    'message': 'Report created successfully'
                }
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create report: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create report: {str(e)}")


@router.get("/{report_id}", response_model=StandardResponse, summary="Get Report")
async def get_report(
    report_id: int = Path(..., gt=0),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get report by ID"""
    try:
        async with db_manager.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT * FROM reports WHERE id = ?", (report_id,)
            )
            row = await cursor.fetchone()
            
            if not row:
                raise HTTPException(status_code=404, detail="Report not found")
                
            report = Report.from_row(row)
            
            # Check access permissions
            if not (report.is_public or report.created_by == current_user.id or 
                   report.access_level in ['organization', 'team']):
                raise HTTPException(status_code=403, detail="Access denied")
            
            return StandardResponse(
                success=True,
                data={
                    'report': {
                        'id': report.id,
                        'name': report.name,
                        'description': report.description,
                        'category': report.report_category.value,
                        'type': report.report_type.value,
                        'template_config': report.template_config,
                        'query_definition': report.query_definition,
                        'visualization_config': report.visualization_config,
                        'parameters': report.parameters,
                        'default_filters': report.default_filters,
                        'supported_formats': [f.value for f in report.supported_formats],
                        'default_format': report.default_format.value,
                        'is_scheduled': report.is_scheduled,
                        'schedule_expression': report.schedule_expression,
                        'schedule_enabled': report.schedule_enabled,
                        'email_recipients': report.email_recipients,
                        'is_public': report.is_public,
                        'access_level': report.access_level.value,
                        'tags': report.tags,
                        'execution_count': report.execution_count,
                        'success_rate': report.success_rate,
                        'average_execution_time': report.average_execution_time,
                        'last_execution': report.last_execution.isoformat() if report.last_execution else None,
                        'created_at': report.created_at.isoformat() if report.created_at else None,
                        'status': report.status.value
                    }
                }
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get report {report_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get report: {str(e)}")


@router.put("/{report_id}", response_model=StandardResponse, summary="Update Report")
async def update_report(
    report_id: int = Path(..., gt=0),
    update_data: ReportUpdateRequest = Body(...),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Update an existing report"""
    try:
        async with db_manager.get_connection() as conn:
            # Check if report exists and user has permission
            cursor = await conn.execute(
                "SELECT * FROM reports WHERE id = ?", (report_id,)
            )
            row = await cursor.fetchone()
            
            if not row:
                raise HTTPException(status_code=404, detail="Report not found")
                
            report = Report.from_row(row)
            
            if report.created_by != current_user.id:
                raise HTTPException(status_code=403, detail="Access denied")
            
            # Validate template if being updated
            if update_data.template_config:
                generator = ReportGenerator(db_manager)
                validation = await generator.validate_report_template(update_data.template_config)
                if not validation['valid']:
                    raise HTTPException(
                        status_code=400, 
                        detail=f"Invalid template: {', '.join(validation['errors'])}"
                    )
            
            # Build update query
            update_fields = []
            update_values = []
            
            for field, value in update_data.dict(exclude_unset=True).items():
                if field == 'supported_formats' and value:
                    update_fields.append("supported_formats = ?")
                    update_values.append(json.dumps([f.value for f in value]))
                elif field == 'default_format' and value:
                    update_fields.append("default_format = ?")
                    update_values.append(value.value)
                elif field == 'access_level' and value:
                    update_fields.append("access_level = ?")
                    update_values.append(value.value)
                elif field == 'status' and value:
                    update_fields.append("status = ?")
                    update_values.append(value.value)
                elif field in ['tags'] and value:
                    update_fields.append(f"{field} = ?")
                    update_values.append(','.join(value))
                elif field in ['template_config', 'visualization_config', 'parameters', 'default_filters', 'email_recipients'] and value:
                    update_fields.append(f"{field} = ?")
                    update_values.append(json.dumps(value))
                elif field in ['is_scheduled', 'schedule_enabled', 'is_public'] and value is not None:
                    update_fields.append(f"{field} = ?")
                    update_values.append(1 if value else 0)
                else:
                    update_fields.append(f"{field} = ?")
                    update_values.append(value)
            
            if update_fields:
                update_fields.append("updated_at = ?")
                update_values.append(datetime.now())
                update_values.append(report_id)
                
                query = f"UPDATE reports SET {', '.join(update_fields)} WHERE id = ?"
                await conn.execute(query, update_values)
                await conn.commit()
            
            return StandardResponse(
                success=True,
                data={'message': 'Report updated successfully'}
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update report {report_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update report: {str(e)}")


@router.delete("/{report_id}", response_model=StandardResponse, summary="Delete Report")
async def delete_report(
    report_id: int = Path(..., gt=0),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Delete a report (soft delete by setting status to archived)"""
    try:
        async with db_manager.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT created_by FROM reports WHERE id = ?", (report_id,)
            )
            row = await cursor.fetchone()
            
            if not row:
                raise HTTPException(status_code=404, detail="Report not found")
                
            if row['created_by'] != current_user.id:
                raise HTTPException(status_code=403, detail="Access denied")
            
            # Soft delete by setting status to archived
            await conn.execute(
                "UPDATE reports SET status = 'archived', updated_at = ? WHERE id = ?",
                (datetime.now(), report_id)
            )
            await conn.commit()
            
            return StandardResponse(
                success=True,
                data={'message': 'Report deleted successfully'}
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete report {report_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete report: {str(e)}")


@router.post("/{report_id}/generate", response_model=StandardResponse, summary="Generate Report")
async def generate_report(
    report_id: int = Path(..., gt=0),
    generate_request: ReportGenerateRequest = Body(...),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Generate a report with specified parameters"""
    try:
        generator = ReportGenerator(db_manager)
        result = await generator.generate_report(
            report_id=report_id,
            parameters=generate_request.parameters,
            output_format=generate_request.output_format
        )
        
        return StandardResponse(
            success=True,
            data=result
        )
        
    except Exception as e:
        logger.error(f"Failed to generate report {report_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate report: {str(e)}")


@router.post("/{report_id}/export", response_model=StandardResponse, summary="Export Report Data")
async def export_report_data(
    report_id: int = Path(..., gt=0),
    export_request: ReportExportRequest = Body(...),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Export report data in specified format"""
    try:
        generator = ReportGenerator(db_manager)
        result = await generator.export_report_data(
            report_id=report_id,
            parameters=export_request.parameters,
            export_format=export_request.export_format
        )
        
        return StandardResponse(
            success=True,
            data=result
        )
        
    except Exception as e:
        logger.error(f"Failed to export report data {report_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to export report data: {str(e)}")


@router.post("/{report_id}/schedule", response_model=StandardResponse, summary="Schedule Report")
async def schedule_report(
    report_id: int = Path(..., gt=0),
    schedule_request: ReportScheduleRequest = Body(...),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Schedule a report for automatic generation"""
    try:
        async with db_manager.get_connection() as conn:
            # Check if report exists and user has permission
            cursor = await conn.execute(
                "SELECT created_by FROM reports WHERE id = ?", (report_id,)
            )
            row = await cursor.fetchone()
            
            if not row:
                raise HTTPException(status_code=404, detail="Report not found")
                
            if row['created_by'] != current_user.id:
                raise HTTPException(status_code=403, detail="Access denied")
            
            # Update scheduling configuration
            await conn.execute("""
                UPDATE reports SET
                    is_scheduled = 1,
                    schedule_expression = ?,
                    schedule_enabled = ?,
                    schedule_timezone = ?,
                    email_recipients = ?,
                    auto_distribute = ?,
                    updated_at = ?
                WHERE id = ?
            """, (
                schedule_request.schedule_expression,
                1 if schedule_request.enabled else 0,
                schedule_request.timezone,
                json.dumps(schedule_request.email_recipients),
                1 if schedule_request.auto_distribute else 0,
                datetime.now(),
                report_id
            ))
            await conn.commit()
            
            return StandardResponse(
                success=True,
                data={'message': 'Report scheduled successfully'}
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to schedule report {report_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to schedule report: {str(e)}")


@router.get("/templates/list", response_model=StandardResponse, summary="List Report Templates")
async def list_report_templates(
    category: Optional[ReportCategory] = Query(None, description="Filter by category"),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """List available report templates"""
    try:
        async with db_manager.get_connection() as conn:
            where_conditions = ["is_template = 1", "status = 'active'"]
            params = []
            
            if category:
                where_conditions.append("report_category = ?")
                params.append(category.value)
            
            where_clause = " AND ".join(where_conditions)
            
            cursor = await conn.execute(f"""
                SELECT id, name, description, report_category, template_config,
                       parameters, supported_formats, created_at
                FROM reports 
                WHERE {where_clause}
                ORDER BY name ASC
            """, params)
            
            rows = await cursor.fetchall()
            templates = [{
                'id': row['id'],
                'name': row['name'],
                'description': row['description'],
                'category': row['report_category'],
                'template_config': json.loads(row['template_config']) if row['template_config'] else {},
                'parameters': json.loads(row['parameters']) if row['parameters'] else [],
                'supported_formats': json.loads(row['supported_formats']) if row['supported_formats'] else [],
                'created_at': row['created_at']
            } for row in rows]
            
            return StandardResponse(
                success=True,
                data={'templates': templates}
            )
            
    except Exception as e:
        logger.error(f"Failed to list templates: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list templates: {str(e)}")


@router.post("/validate-template", response_model=StandardResponse, summary="Validate Report Template")
async def validate_report_template(
    template_config: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Validate report template configuration"""
    try:
        generator = ReportGenerator(db_manager)
        validation_result = await generator.validate_report_template(template_config)
        
        return StandardResponse(
            success=True,
            data=validation_result
        )
        
    except Exception as e:
        logger.error(f"Failed to validate template: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to validate template: {str(e)}")