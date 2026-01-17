"""
WinTestLab v7.0 - Export Routes
Data export and bulk operations endpoints
"""

import json
import logging
import asyncio
import io
import csv
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Union
from fastapi import APIRouter, Depends, HTTPException, Query, Body, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from ..models.responses import StandardResponse
from ..dependencies import get_current_authenticated_user, get_database_manager
from ...database.models import User, TestStatus, TestType
from ...database.database_manager import DatabaseManager
from ...services.report_generator import ReportGenerator

logger = logging.getLogger(__name__)
router = APIRouter()

# Request/Response Models
class BulkExportRequest(BaseModel):
    entity_type: str = Field(..., pattern="^(test_results|test_cases|test_suites|defects|reports)$")
    export_format: str = Field(..., pattern="^(csv|json|excel)$")
    filters: Dict[str, Any] = Field(default_factory=dict)
    columns: Optional[List[str]] = Field(None, description="Specific columns to export")
    date_range: Optional[Dict[str, datetime]] = Field(None, description="Date range filter")
    limit: Optional[int] = Field(None, ge=1, le=10000, description="Limit number of records")

class CustomExportRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    query: str = Field(..., description="Custom SQL query for export")
    export_format: str = Field(..., pattern="^(csv|json|excel)$")
    parameters: Dict[str, Any] = Field(default_factory=dict)
    schedule_export: bool = Field(False, description="Save as scheduled export")

class ScheduledExportRequest(BaseModel):
    export_config: Dict[str, Any] = Field(..., description="Export configuration")
    schedule_expression: str = Field(..., description="Cron expression")
    recipients: List[str] = Field(default_factory=list, description="Email recipients")
    enabled: bool = True

class ExportJobStatus(BaseModel):
    job_id: str
    status: str = Field(..., pattern="^(pending|processing|completed|failed)$")
    progress_percent: float = Field(0.0, ge=0.0, le=100.0)
    created_at: datetime
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    download_url: Optional[str] = None


@router.post("/bulk-export", response_model=StandardResponse, summary="Bulk Data Export")
async def bulk_export(
    export_request: BulkExportRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Export bulk data in specified format"""
    try:
        # Generate job ID
        job_id = f"export_{export_request.entity_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{current_user.id}"
        
        # Start background export task
        background_tasks.add_task(
            _process_bulk_export,
            job_id, export_request, current_user.id, db_manager
        )
        
        return StandardResponse(
            success=True,
            data={
                'job_id': job_id,
                'status': 'pending',
                'message': 'Export job started. Use job_id to check progress.',
                'estimated_completion': (datetime.now() + timedelta(minutes=5)).isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to start bulk export: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start bulk export: {str(e)}")


@router.get("/job-status/{job_id}", response_model=StandardResponse, summary="Get Export Job Status")
async def get_export_job_status(
    job_id: str,
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get status of an export job"""
    try:
        async with db_manager.get_connection() as conn:
            cursor = await conn.execute("""
                SELECT * FROM export_jobs 
                WHERE job_id = ? AND created_by = ?
            """, (job_id, current_user.id))
            
            row = await cursor.fetchone()
            
            if not row:
                raise HTTPException(status_code=404, detail="Export job not found")
            
            job_status = {
                'job_id': row['job_id'],
                'status': row['status'],
                'progress_percent': row['progress_percent'] or 0.0,
                'created_at': row['created_at'],
                'completed_at': row['completed_at'],
                'error_message': row['error_message'],
                'download_url': f"/api/v1/export/download/{job_id}" if row['status'] == 'completed' else None,
                'file_size_bytes': row.get('file_size_bytes'),
                'records_exported': row.get('records_exported')
            }
            
            return StandardResponse(
                success=True,
                data={'job_status': job_status}
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get export job status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get job status: {str(e)}")


@router.get("/download/{job_id}", summary="Download Export File")
async def download_export_file(
    job_id: str,
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Download completed export file"""
    try:
        async with db_manager.get_connection() as conn:
            cursor = await conn.execute("""
                SELECT * FROM export_jobs 
                WHERE job_id = ? AND created_by = ? AND status = 'completed'
            """, (job_id, current_user.id))
            
            row = await cursor.fetchone()
            
            if not row:
                raise HTTPException(status_code=404, detail="Export file not found or not ready")
            
            file_path = row['file_path']
            export_format = row['export_format']
            entity_type = row['entity_type']
            
            # Determine content type
            content_types = {
                'csv': 'text/csv',
                'json': 'application/json',
                'excel': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            }
            
            content_type = content_types.get(export_format, 'application/octet-stream')
            filename = f"{entity_type}_export_{job_id}.{export_format}"
            
            # Read file content
            try:
                with open(file_path, 'rb') as f:
                    file_content = f.read()
                
                return StreamingResponse(
                    io.BytesIO(file_content),
                    media_type=content_type,
                    headers={'Content-Disposition': f'attachment; filename="{filename}"'}
                )
                
            except FileNotFoundError:
                raise HTTPException(status_code=404, detail="Export file not found on disk")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to download export file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to download file: {str(e)}")


@router.post("/custom-export", response_model=StandardResponse, summary="Custom Query Export")
async def custom_export(
    export_request: CustomExportRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Export data using custom SQL query"""
    try:
        # Validate query (basic security check)
        query_upper = export_request.query.upper().strip()
        
        # Only allow SELECT statements
        if not query_upper.startswith('SELECT'):
            raise HTTPException(status_code=400, detail="Only SELECT queries are allowed")
        
        # Prevent dangerous operations
        dangerous_keywords = ['DROP', 'DELETE', 'INSERT', 'UPDATE', 'ALTER', 'CREATE', 'EXEC', 'EXECUTE']
        if any(keyword in query_upper for keyword in dangerous_keywords):
            raise HTTPException(status_code=400, detail="Query contains forbidden operations")
        
        # Generate job ID
        job_id = f"custom_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{current_user.id}"
        
        # Start background export task
        background_tasks.add_task(
            _process_custom_export,
            job_id, export_request, current_user.id, db_manager
        )
        
        return StandardResponse(
            success=True,
            data={
                'job_id': job_id,
                'status': 'pending',
                'message': 'Custom export job started',
                'export_name': export_request.name
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start custom export: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start custom export: {str(e)}")


@router.get("/test-results", response_model=StandardResponse, summary="Export Test Results")
async def export_test_results(
    format: str = Query("csv", pattern="^(csv|json|excel)$"),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    test_suite_id: Optional[int] = Query(None),
    status: Optional[TestStatus] = Query(None),
    limit: int = Query(1000, ge=1, le=10000),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Quick export of test results"""
    try:
        async with db_manager.get_connection() as conn:
            # Build query with filters
            where_conditions = []
            params = []
            
            if start_date:
                where_conditions.append("tr.created_at >= ?")
                params.append(start_date)
                
            if end_date:
                where_conditions.append("tr.created_at <= ?")
                params.append(end_date)
                
            if test_suite_id:
                where_conditions.append("tc.test_suite_id = ?")
                params.append(test_suite_id)
                
            if status:
                where_conditions.append("tr.status = ?")
                params.append(status.value)
            
            where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
            
            # Execute query
            cursor = await conn.execute(f"""
                SELECT 
                    tr.id,
                    tc.name as test_case_name,
                    ts.name as test_suite_name,
                    tr.status,
                    tr.execution_time_ms,
                    tr.error_message,
                    tr.created_at,
                    tr.updated_at
                FROM test_results tr
                JOIN test_cases tc ON tr.test_case_id = tc.id
                JOIN test_suites ts ON tc.test_suite_id = ts.id
                {where_clause}
                ORDER BY tr.created_at DESC
                LIMIT ?
            """, params + [limit])
            
            rows = await cursor.fetchall()
            data = [dict(row) for row in rows]
            
            if format == 'csv':
                output = _convert_to_csv(data)
                media_type = 'text/csv'
                filename = f"test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                
            elif format == 'json':
                output = json.dumps(data, indent=2, default=str)
                media_type = 'application/json'
                filename = f"test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                
            else:  # excel
                output = _convert_to_excel(data)
                media_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                filename = f"test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            
            return StreamingResponse(
                io.BytesIO(output.encode() if isinstance(output, str) else output),
                media_type=media_type,
                headers={'Content-Disposition': f'attachment; filename="{filename}"'}
            )
            
    except Exception as e:
        logger.error(f"Failed to export test results: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to export test results: {str(e)}")


@router.get("/templates", response_model=StandardResponse, summary="List Export Templates")
async def list_export_templates(
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """List available export templates"""
    try:
        # Predefined export templates
        templates = [
            {
                'id': 'test_execution_summary',
                'name': 'Test Execution Summary',
                'description': 'Summary of test executions with pass/fail rates',
                'entity_type': 'test_results',
                'default_columns': ['test_case_name', 'test_suite_name', 'status', 'execution_time_ms', 'created_at'],
                'supports_date_filter': True,
                'estimated_size': 'medium'
            },
            {
                'id': 'defect_report',
                'name': 'Defect Report',
                'description': 'Comprehensive defect tracking report',
                'entity_type': 'defects',
                'default_columns': ['title', 'severity', 'status', 'test_case_id', 'created_at', 'resolved_at'],
                'supports_date_filter': True,
                'estimated_size': 'small'
            },
            {
                'id': 'performance_analysis',
                'name': 'Performance Analysis',
                'description': 'Test execution performance metrics',
                'entity_type': 'test_results',
                'default_columns': ['test_case_name', 'execution_time_ms', 'status', 'created_at'],
                'supports_date_filter': True,
                'estimated_size': 'large'
            },
            {
                'id': 'coverage_report',
                'name': 'Test Coverage Report',
                'description': 'Test suite coverage analysis',
                'entity_type': 'test_cases',
                'default_columns': ['name', 'test_suite_name', 'status', 'last_executed'],
                'supports_date_filter': False,
                'estimated_size': 'medium'
            }
        ]
        
        return StandardResponse(
            success=True,
            data={
                'templates': templates,
                'total_templates': len(templates)
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to list export templates: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list export templates: {str(e)}")


@router.post("/template/{template_id}", response_model=StandardResponse, summary="Export Using Template")
async def export_using_template(
    template_id: str,
    export_format: str = Query("csv", pattern="^(csv|json|excel)$"),
    filters: Dict[str, Any] = Body(default_factory=dict),
    background_tasks: BackgroundTasks = None,
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Export data using predefined template"""
    try:
        # Template configurations
        template_configs = {
            'test_execution_summary': {
                'entity_type': 'test_results',
                'query': """
                    SELECT 
                        tc.name as test_case_name,
                        ts.name as test_suite_name,
                        tr.status,
                        tr.execution_time_ms,
                        tr.created_at
                    FROM test_results tr
                    JOIN test_cases tc ON tr.test_case_id = tc.id
                    JOIN test_suites ts ON tc.test_suite_id = ts.id
                    {where_clause}
                    ORDER BY tr.created_at DESC
                """
            },
            'defect_report': {
                'entity_type': 'defects',
                'query': """
                    SELECT 
                        d.title,
                        d.severity,
                        d.status,
                        tc.name as test_case_name,
                        d.created_at,
                        d.resolved_at
                    FROM defects d
                    LEFT JOIN test_cases tc ON d.test_case_id = tc.id
                    {where_clause}
                    ORDER BY d.created_at DESC
                """
            },
            'performance_analysis': {
                'entity_type': 'test_results',
                'query': """
                    SELECT 
                        tc.name as test_case_name,
                        tr.execution_time_ms,
                        tr.status,
                        tr.created_at,
                        CASE 
                            WHEN tr.execution_time_ms < 1000 THEN 'Fast'
                            WHEN tr.execution_time_ms < 5000 THEN 'Medium'
                            ELSE 'Slow'
                        END as performance_category
                    FROM test_results tr
                    JOIN test_cases tc ON tr.test_case_id = tc.id
                    WHERE tr.execution_time_ms IS NOT NULL
                    {where_clause}
                    ORDER BY tr.execution_time_ms DESC
                """
            }
        }
        
        template_config = template_configs.get(template_id)
        if not template_config:
            raise HTTPException(status_code=404, detail="Template not found")
        
        # Build where clause from filters
        where_conditions = []
        params = []
        
        if 'start_date' in filters:
            where_conditions.append("created_at >= ?")
            params.append(filters['start_date'])
            
        if 'end_date' in filters:
            where_conditions.append("created_at <= ?")
            params.append(filters['end_date'])
            
        if 'test_suite_id' in filters:
            where_conditions.append("test_suite_id = ?")
            params.append(filters['test_suite_id'])
        
        where_clause = "AND " + " AND ".join(where_conditions) if where_conditions else ""
        query = template_config['query'].format(where_clause=where_clause)
        
        # Execute query
        async with db_manager.get_connection() as conn:
            cursor = await conn.execute(query, params)
            rows = await cursor.fetchall()
            data = [dict(row) for row in rows]
        
        # Generate output
        if export_format == 'csv':
            output = _convert_to_csv(data)
            media_type = 'text/csv'
            extension = 'csv'
        elif export_format == 'json':
            output = json.dumps(data, indent=2, default=str)
            media_type = 'application/json'
            extension = 'json'
        else:  # excel
            output = _convert_to_excel(data)
            media_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            extension = 'xlsx'
        
        filename = f"{template_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{extension}"
        
        return StreamingResponse(
            io.BytesIO(output.encode() if isinstance(output, str) else output),
            media_type=media_type,
            headers={'Content-Disposition': f'attachment; filename="{filename}"'}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to export using template {template_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to export using template: {str(e)}")


# Background task functions
async def _process_bulk_export(job_id: str, export_request: BulkExportRequest, 
                             user_id: int, db_manager: DatabaseManager):
    """Process bulk export in background"""
    try:
        # Update job status to processing
        await _update_job_status(job_id, 'processing', 0.0, db_manager)
        
        # Build query based on entity type
        query, params = _build_export_query(export_request)
        
        # Execute query
        async with db_manager.get_connection() as conn:
            cursor = await conn.execute(query, params)
            rows = await cursor.fetchall()
            data = [dict(row) for row in rows]
        
        await _update_job_status(job_id, 'processing', 50.0, db_manager)
        
        # Generate output file
        file_path = f"/tmp/export_{job_id}.{export_request.export_format}"
        
        if export_request.export_format == 'csv':
            output = _convert_to_csv(data)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(output)
        elif export_request.export_format == 'json':
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
        else:  # excel
            # Would use openpyxl or similar library
            output = _convert_to_excel(data)
            with open(file_path, 'wb') as f:
                f.write(output if isinstance(output, bytes) else output.encode())
        
        await _update_job_status(job_id, 'processing', 90.0, db_manager)
        
        # Update job with completion info
        await _complete_job(job_id, file_path, len(data), export_request.export_format, 
                          export_request.entity_type, db_manager)
        
    except Exception as e:
        logger.error(f"Bulk export job {job_id} failed: {str(e)}")
        await _update_job_status(job_id, 'failed', 0.0, db_manager, str(e))


async def _process_custom_export(job_id: str, export_request: CustomExportRequest,
                               user_id: int, db_manager: DatabaseManager):
    """Process custom export in background"""
    try:
        await _update_job_status(job_id, 'processing', 0.0, db_manager)
        
        # Execute custom query
        async with db_manager.get_connection() as conn:
            cursor = await conn.execute(export_request.query, list(export_request.parameters.values()))
            rows = await cursor.fetchall()
            data = [dict(row) for row in rows]
        
        await _update_job_status(job_id, 'processing', 70.0, db_manager)
        
        # Generate output file
        file_path = f"/tmp/custom_export_{job_id}.{export_request.export_format}"
        
        if export_request.export_format == 'csv':
            output = _convert_to_csv(data)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(output)
        elif export_request.export_format == 'json':
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
        
        await _complete_job(job_id, file_path, len(data), export_request.export_format, 
                          'custom', db_manager)
        
    except Exception as e:
        logger.error(f"Custom export job {job_id} failed: {str(e)}")
        await _update_job_status(job_id, 'failed', 0.0, db_manager, str(e))


async def _update_job_status(job_id: str, status: str, progress: float, 
                           db_manager: DatabaseManager, error_message: str = None):
    """Update export job status"""
    try:
        async with db_manager.get_connection() as conn:
            await conn.execute("""
                INSERT OR REPLACE INTO export_jobs (
                    job_id, status, progress_percent, error_message, updated_at
                ) VALUES (?, ?, ?, ?, ?)
            """, (job_id, status, progress, error_message, datetime.now()))
            await conn.commit()
    except Exception as e:
        logger.error(f"Failed to update job status: {str(e)}")


async def _complete_job(job_id: str, file_path: str, records_count: int, 
                      export_format: str, entity_type: str, db_manager: DatabaseManager):
    """Mark job as completed with file info"""
    try:
        import os
        file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
        
        async with db_manager.get_connection() as conn:
            await conn.execute("""
                UPDATE export_jobs SET 
                    status = 'completed',
                    progress_percent = 100.0,
                    completed_at = ?,
                    file_path = ?,
                    file_size_bytes = ?,
                    records_exported = ?,
                    export_format = ?,
                    entity_type = ?
                WHERE job_id = ?
            """, (datetime.now(), file_path, file_size, records_count, 
                 export_format, entity_type, job_id))
            await conn.commit()
    except Exception as e:
        logger.error(f"Failed to complete job: {str(e)}")


def _build_export_query(export_request: BulkExportRequest) -> tuple:
    """Build SQL query for bulk export"""
    entity_type = export_request.entity_type
    filters = export_request.filters
    
    # Base queries for different entity types
    base_queries = {
        'test_results': """
            SELECT tr.*, tc.name as test_case_name, ts.name as test_suite_name
            FROM test_results tr
            JOIN test_cases tc ON tr.test_case_id = tc.id
            JOIN test_suites ts ON tc.test_suite_id = ts.id
        """,
        'test_cases': """
            SELECT tc.*, ts.name as test_suite_name
            FROM test_cases tc
            JOIN test_suites ts ON tc.test_suite_id = ts.id
        """,
        'test_suites': "SELECT * FROM test_suites",
        'defects': """
            SELECT d.*, tc.name as test_case_name
            FROM defects d
            LEFT JOIN test_cases tc ON d.test_case_id = tc.id
        """,
        'reports': "SELECT * FROM reports"
    }
    
    query = base_queries.get(entity_type, "SELECT * FROM " + entity_type)
    params = []
    where_conditions = []
    
    # Add filters
    if filters.get('start_date'):
        where_conditions.append("created_at >= ?")
        params.append(filters['start_date'])
        
    if filters.get('end_date'):
        where_conditions.append("created_at <= ?")
        params.append(filters['end_date'])
        
    if filters.get('status'):
        where_conditions.append("status = ?")
        params.append(filters['status'])
    
    if where_conditions:
        query += " WHERE " + " AND ".join(where_conditions)
    
    query += " ORDER BY created_at DESC"
    
    if export_request.limit:
        query += " LIMIT ?"
        params.append(export_request.limit)
    
    return query, params


def _convert_to_csv(data: List[Dict[str, Any]]) -> str:
    """Convert data to CSV format"""
    if not data:
        return ""
    
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=data[0].keys())
    writer.writeheader()
    writer.writerows(data)
    
    return output.getvalue()


def _convert_to_excel(data: List[Dict[str, Any]]) -> bytes:
    """Convert data to Excel format (placeholder)"""
    # For now, return CSV as bytes - would need openpyxl for real Excel support
    csv_data = _convert_to_csv(data)
    return csv_data.encode('utf-8')