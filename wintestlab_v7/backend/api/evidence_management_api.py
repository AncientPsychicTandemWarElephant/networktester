"""
WinTestLab v7 - Evidence Management API
Comprehensive REST API for evidence CRUD operations, search, batch operations, 
thumbnails, analysis triggers, and network storage monitoring.
"""

import os
import json
import asyncio
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
import structlog

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, BackgroundTasks, WebSocket
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, func, and_, or_

from ..core.database import get_db_session
from ..services.enhanced_evidence_service import EnhancedEvidenceService, get_enhanced_evidence_service
from ..services.network_storage_service import NetworkStorageService, get_network_storage_service
from ..services.evidence_websocket_service import EvidenceWebSocketManager, get_evidence_websocket_manager
from ..models.browser_models import EvidenceType

logger = structlog.get_logger(__name__)

router = APIRouter()


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class EvidenceUploadRequest(BaseModel):
    """Evidence upload request model"""
    execution_id: int
    step_id: Optional[int] = None
    evidence_type: EvidenceType
    evidence_subtype: Optional[str] = None
    description: Optional[str] = None
    capture_trigger: Optional[str] = None
    quality_level: str = Field(default="high", regex="^(standard|high|ultra)$")
    auto_analyze: bool = True
    generate_thumbnail: bool = True
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class EvidenceResponse(BaseModel):
    """Evidence response model"""
    id: int
    execution_id: int
    step_id: Optional[int]
    evidence_type: str
    evidence_subtype: Optional[str]
    file_path: str
    network_path: Optional[str]
    file_name: str
    file_size: int
    file_extension: Optional[str]
    mime_type: Optional[str]
    checksum: Optional[str]
    status: str
    captured_at: datetime
    upload_duration_ms: Optional[int]
    quality_score: Optional[float]
    thumbnail_path: Optional[str]
    analysis_status: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    created_at: datetime
    updated_at: Optional[datetime]


class EvidenceSearchRequest(BaseModel):
    """Evidence search request model"""
    execution_id: Optional[int] = None
    evidence_type: Optional[EvidenceType] = None
    evidence_subtype: Optional[str] = None
    status: Optional[str] = None
    captured_after: Optional[datetime] = None
    captured_before: Optional[datetime] = None
    quality_score_min: Optional[float] = Field(None, ge=0.0, le=1.0)
    quality_score_max: Optional[float] = Field(None, ge=0.0, le=1.0)
    file_size_min: Optional[int] = None
    file_size_max: Optional[int] = None
    has_thumbnail: Optional[bool] = None
    has_analysis: Optional[bool] = None
    search_text: Optional[str] = None
    tags: Optional[str] = None
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)
    sort_by: str = Field(default="captured_at", regex="^(captured_at|file_size|quality_score|created_at)$")
    sort_order: str = Field(default="desc", regex="^(asc|desc)$")


class EvidenceBatchOperation(BaseModel):
    """Batch operation request model"""
    operation: str = Field(..., regex="^(delete|move|analyze|archive|tag)$")
    evidence_ids: List[int]
    parameters: Optional[Dict[str, Any]] = Field(default_factory=dict)


class EvidenceAnalysisRequest(BaseModel):
    """Evidence analysis request model"""
    evidence_id: int
    analysis_type: str = Field(..., regex="^(visual_regression|performance_analysis|log_analysis|security_scan|accessibility_check|ai_interpretation)$")
    baseline_id: Optional[int] = None
    analysis_options: Optional[Dict[str, Any]] = Field(default_factory=dict)
    priority: int = Field(default=5, ge=1, le=10)


class ThumbnailRequest(BaseModel):
    """Thumbnail generation request model"""
    evidence_id: int
    thumbnail_type: str = Field(default="medium", regex="^(small|medium|large|preview)$")
    force_regenerate: bool = False


class NetworkStorageStatus(BaseModel):
    """Network storage status response"""
    is_online: bool
    response_time_ms: float
    last_check: datetime
    connectivity_score: float
    error_message: Optional[str] = None
    available_space_gb: Optional[float] = None
    total_space_gb: Optional[float] = None
    network_path: str
    fallback_enabled: bool
    fallback_path: str


class PaginatedEvidenceResponse(BaseModel):
    """Paginated evidence response"""
    items: List[EvidenceResponse]
    total: int
    page: int
    size: int
    pages: int
    has_next: bool
    has_prev: bool


# ============================================================================
# EVIDENCE UPLOAD ENDPOINTS
# ============================================================================

@router.post("/upload", response_model=EvidenceResponse)
async def upload_evidence_file(
    file: UploadFile = File(...),
    request_data: str = Query(..., description="JSON string of EvidenceUploadRequest"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    evidence_service: EnhancedEvidenceService = Depends(get_enhanced_evidence_service),
    network_storage: NetworkStorageService = Depends(get_network_storage_service),
    db: AsyncSession = Depends(get_db_session)
) -> EvidenceResponse:
    """Upload evidence file to network storage"""
    
    try:
        # Parse request data
        try:
            upload_request = EvidenceUploadRequest.parse_raw(request_data)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid request data: {str(e)}")
        
        # Validate file
        if file.size > 100 * 1024 * 1024:  # 100MB limit
            raise HTTPException(status_code=413, detail="File size exceeds 100MB limit")
        
        # Create temporary file
        temp_path = Path(f"./temp_uploads/{file.filename}")
        temp_path.parent.mkdir(exist_ok=True)
        
        # Save uploaded file
        content = await file.read()
        with open(temp_path, 'wb') as f:
            f.write(content)
        
        # Upload to network storage
        upload_result = await network_storage.upload_file(
            str(temp_path),
            upload_request.execution_id,
            upload_request.evidence_type.value,
            file.filename,
            metadata=upload_request.metadata
        )
        
        # Calculate file metrics
        file_size = len(content)
        checksum = hashlib.sha256(content).hexdigest()
        
        # Store evidence record in database
        evidence_id = await _create_evidence_record(
            db, upload_request, upload_result, file, file_size, checksum
        )
        
        # Schedule background tasks
        if upload_request.generate_thumbnail and upload_request.evidence_type in [EvidenceType.SCREENSHOT]:
            background_tasks.add_task(_generate_thumbnail_task, evidence_id)
        
        if upload_request.auto_analyze:
            background_tasks.add_task(_schedule_analysis_task, evidence_id, upload_request.evidence_type)
        
        # Cleanup temp file
        try:
            temp_path.unlink()
        except:
            pass
        
        # Return evidence response
        evidence_record = await _get_evidence_by_id(db, evidence_id)
        
        logger.info("Evidence file uploaded successfully",
                   evidence_id=evidence_id,
                   execution_id=upload_request.execution_id,
                   file_size=file_size,
                   network_uploaded=upload_result.success)
        
        return evidence_record
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to upload evidence file", error=str(e))
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.post("/upload/batch", response_model=List[EvidenceResponse])
async def upload_evidence_batch(
    files: List[UploadFile] = File(...),
    request_data: str = Query(..., description="JSON string of EvidenceUploadRequest"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    evidence_service: EnhancedEvidenceService = Depends(get_enhanced_evidence_service),
    network_storage: NetworkStorageService = Depends(get_network_storage_service),
    db: AsyncSession = Depends(get_db_session)
) -> List[EvidenceResponse]:
    """Upload multiple evidence files in batch"""
    
    try:
        upload_request = EvidenceUploadRequest.parse_raw(request_data)
        results = []
        
        for file in files:
            try:
                # Process each file individually (simplified for demo)
                result = await upload_evidence_file(
                    file, request_data, background_tasks, evidence_service, network_storage, db
                )
                results.append(result)
            except Exception as e:
                logger.error("Failed to upload file in batch", filename=file.filename, error=str(e))
                # Continue with other files
        
        logger.info("Batch upload completed", 
                   total_files=len(files), 
                   successful_uploads=len(results))
        
        return results
        
    except Exception as e:
        logger.error("Batch upload failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Batch upload failed: {str(e)}")


# ============================================================================
# EVIDENCE SEARCH AND RETRIEVAL
# ============================================================================

@router.post("/search", response_model=PaginatedEvidenceResponse)
async def search_evidence(
    search_request: EvidenceSearchRequest,
    db: AsyncSession = Depends(get_db_session)
) -> PaginatedEvidenceResponse:
    """Search and filter evidence with pagination"""
    
    try:
        # Build query conditions
        conditions = []
        
        if search_request.execution_id:
            conditions.append(f"test_execution_id = {search_request.execution_id}")
        
        if search_request.evidence_type:
            conditions.append(f"evidence_type = '{search_request.evidence_type.value}'")
        
        if search_request.evidence_subtype:
            conditions.append(f"evidence_subtype = '{search_request.evidence_subtype}'")
        
        if search_request.status:
            conditions.append(f"status = '{search_request.status}'")
        
        if search_request.captured_after:
            conditions.append(f"captured_at >= '{search_request.captured_after.isoformat()}'")
        
        if search_request.captured_before:
            conditions.append(f"captured_at <= '{search_request.captured_before.isoformat()}'")
        
        if search_request.file_size_min:
            conditions.append(f"file_size >= {search_request.file_size_min}")
        
        if search_request.file_size_max:
            conditions.append(f"file_size <= {search_request.file_size_max}")
        
        if search_request.search_text:
            conditions.append(f"(original_filename LIKE '%{search_request.search_text}%' OR metadata_json LIKE '%{search_request.search_text}%')")
        
        # Build WHERE clause
        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)
        
        # Build ORDER BY clause
        order_direction = "DESC" if search_request.sort_order == "desc" else "ASC"
        order_by = f"ORDER BY {search_request.sort_by} {order_direction}"
        
        # Calculate pagination
        offset = (search_request.page - 1) * search_request.size
        limit = search_request.size
        
        # Execute count query
        count_query = f"SELECT COUNT(*) as total FROM evidence_storage {where_clause}"
        count_result = await db.execute(count_query)
        total_count = count_result.fetchone()[0]
        
        # Execute main query
        main_query = f"""
            SELECT id, test_execution_id, evidence_type, evidence_subtype, local_path,
                   network_path, original_filename, file_size, file_extension, mime_type,
                   hash_checksum, status, captured_at, upload_duration_ms, metadata_json,
                   created_at, updated_at
            FROM evidence_storage 
            {where_clause} 
            {order_by} 
            LIMIT {limit} OFFSET {offset}
        """
        
        result = await db.execute(main_query)
        records = result.fetchall()
        
        # Convert to response models
        evidence_items = []
        for record in records:
            evidence_items.append(EvidenceResponse(
                id=record.id,
                execution_id=record.test_execution_id,
                step_id=None,  # Would need to join with steps table
                evidence_type=record.evidence_type,
                evidence_subtype=record.evidence_subtype,
                file_path=record.local_path,
                network_path=record.network_path,
                file_name=record.original_filename,
                file_size=record.file_size,
                file_extension=record.file_extension,
                mime_type=record.mime_type,
                checksum=record.hash_checksum,
                status=record.status,
                captured_at=record.captured_at,
                upload_duration_ms=record.upload_duration_ms,
                metadata=json.loads(record.metadata_json) if record.metadata_json else {},
                created_at=record.created_at,
                updated_at=record.updated_at
            ))
        
        # Calculate pagination info
        total_pages = (total_count + search_request.size - 1) // search_request.size
        has_next = search_request.page < total_pages
        has_prev = search_request.page > 1
        
        response = PaginatedEvidenceResponse(
            items=evidence_items,
            total=total_count,
            page=search_request.page,
            size=search_request.size,
            pages=total_pages,
            has_next=has_next,
            has_prev=has_prev
        )
        
        logger.info("Evidence search completed",
                   query_conditions=len(conditions),
                   total_results=total_count,
                   page_results=len(evidence_items))
        
        return response
        
    except Exception as e:
        logger.error("Evidence search failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/{evidence_id}", response_model=EvidenceResponse)
async def get_evidence_by_id(
    evidence_id: int,
    db: AsyncSession = Depends(get_db_session)
) -> EvidenceResponse:
    """Get specific evidence by ID"""
    
    try:
        evidence_record = await _get_evidence_by_id(db, evidence_id)
        
        if not evidence_record:
            raise HTTPException(status_code=404, detail="Evidence not found")
        
        return evidence_record
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get evidence by ID", evidence_id=evidence_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to retrieve evidence: {str(e)}")


# ============================================================================
# EVIDENCE FILE OPERATIONS
# ============================================================================

@router.get("/{evidence_id}/download")
async def download_evidence_file(
    evidence_id: int,
    network_storage: NetworkStorageService = Depends(get_network_storage_service),
    db: AsyncSession = Depends(get_db_session)
) -> FileResponse:
    """Download evidence file"""
    
    try:
        # Get evidence record
        evidence_record = await _get_evidence_by_id(db, evidence_id)
        
        if not evidence_record:
            raise HTTPException(status_code=404, detail="Evidence not found")
        
        # Determine file path (prefer network path, fallback to local)
        file_path = evidence_record.network_path or evidence_record.file_path
        
        # Check if file exists
        if not os.path.exists(file_path):
            # Try to download from network storage if local file missing
            if evidence_record.network_path and not evidence_record.file_path:
                temp_path = f"./temp_downloads/{evidence_record.file_name}"
                os.makedirs(os.path.dirname(temp_path), exist_ok=True)
                
                success = await network_storage.download_file(evidence_record.network_path, temp_path)
                
                if success:
                    file_path = temp_path
                else:
                    raise HTTPException(status_code=404, detail="Evidence file not accessible")
            else:
                raise HTTPException(status_code=404, detail="Evidence file not found")
        
        # Return file response
        return FileResponse(
            path=file_path,
            filename=evidence_record.file_name,
            media_type=evidence_record.mime_type or "application/octet-stream"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to download evidence file", evidence_id=evidence_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Download failed: {str(e)}")


@router.delete("/{evidence_id}")
async def delete_evidence(
    evidence_id: int,
    delete_files: bool = Query(default=True, description="Also delete physical files"),
    network_storage: NetworkStorageService = Depends(get_network_storage_service),
    db: AsyncSession = Depends(get_db_session)
) -> Dict[str, Any]:
    """Delete evidence record and optionally physical files"""
    
    try:
        # Get evidence record
        evidence_record = await _get_evidence_by_id(db, evidence_id)
        
        if not evidence_record:
            raise HTTPException(status_code=404, detail="Evidence not found")
        
        deleted_files = []
        file_deletion_errors = []
        
        if delete_files:
            # Delete network file
            if evidence_record.network_path:
                success = await network_storage.delete_file(evidence_record.network_path)
                if success:
                    deleted_files.append(evidence_record.network_path)
                else:
                    file_deletion_errors.append(f"Failed to delete network file: {evidence_record.network_path}")
            
            # Delete local file
            if evidence_record.file_path and os.path.exists(evidence_record.file_path):
                try:
                    os.remove(evidence_record.file_path)
                    deleted_files.append(evidence_record.file_path)
                except Exception as e:
                    file_deletion_errors.append(f"Failed to delete local file: {str(e)}")
            
            # Delete thumbnail
            if evidence_record.thumbnail_path and os.path.exists(evidence_record.thumbnail_path):
                try:
                    os.remove(evidence_record.thumbnail_path)
                    deleted_files.append(evidence_record.thumbnail_path)
                except Exception as e:
                    file_deletion_errors.append(f"Failed to delete thumbnail: {str(e)}")
        
        # Delete database record
        delete_query = "DELETE FROM evidence_storage WHERE id = ?"
        await db.execute(delete_query, (evidence_id,))
        await db.commit()
        
        result = {
            "success": True,
            "evidence_id": evidence_id,
            "deleted_files": deleted_files,
            "file_deletion_errors": file_deletion_errors
        }
        
        logger.info("Evidence deleted successfully",
                   evidence_id=evidence_id,
                   deleted_files_count=len(deleted_files),
                   errors_count=len(file_deletion_errors))
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete evidence", evidence_id=evidence_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")


# ============================================================================
# BATCH OPERATIONS
# ============================================================================

@router.post("/batch", response_model=Dict[str, Any])
async def execute_batch_operation(
    batch_request: EvidenceBatchOperation,
    background_tasks: BackgroundTasks,
    network_storage: NetworkStorageService = Depends(get_network_storage_service),
    db: AsyncSession = Depends(get_db_session)
) -> Dict[str, Any]:
    """Execute batch operations on multiple evidence records"""
    
    try:
        operation = batch_request.operation
        evidence_ids = batch_request.evidence_ids
        parameters = batch_request.parameters
        
        if not evidence_ids:
            raise HTTPException(status_code=400, detail="No evidence IDs provided")
        
        results = {
            "operation": operation,
            "total_items": len(evidence_ids),
            "successful": [],
            "failed": [],
            "errors": []
        }
        
        if operation == "delete":
            # Batch delete operation
            for evidence_id in evidence_ids:
                try:
                    await delete_evidence(evidence_id, parameters.get("delete_files", True), network_storage, db)
                    results["successful"].append(evidence_id)
                except Exception as e:
                    results["failed"].append(evidence_id)
                    results["errors"].append(f"ID {evidence_id}: {str(e)}")
        
        elif operation == "analyze":
            # Batch analysis operation
            analysis_type = parameters.get("analysis_type", "visual_regression")
            
            for evidence_id in evidence_ids:
                try:
                    background_tasks.add_task(_schedule_analysis_task, evidence_id, analysis_type)
                    results["successful"].append(evidence_id)
                except Exception as e:
                    results["failed"].append(evidence_id)
                    results["errors"].append(f"ID {evidence_id}: {str(e)}")
        
        elif operation == "tag":
            # Batch tagging operation
            tags = parameters.get("tags", "")
            
            update_query = """
                UPDATE evidence_storage 
                SET tags = ?, updated_at = CURRENT_TIMESTAMP 
                WHERE id = ?
            """
            
            for evidence_id in evidence_ids:
                try:
                    await db.execute(update_query, (tags, evidence_id))
                    results["successful"].append(evidence_id)
                except Exception as e:
                    results["failed"].append(evidence_id)
                    results["errors"].append(f"ID {evidence_id}: {str(e)}")
            
            await db.commit()
        
        elif operation == "archive":
            # Batch archive operation
            archive_status = parameters.get("archive_status", "archived")
            
            update_query = """
                UPDATE evidence_storage 
                SET status = ?, updated_at = CURRENT_TIMESTAMP 
                WHERE id = ?
            """
            
            for evidence_id in evidence_ids:
                try:
                    await db.execute(update_query, (archive_status, evidence_id))
                    results["successful"].append(evidence_id)
                except Exception as e:
                    results["failed"].append(evidence_id)
                    results["errors"].append(f"ID {evidence_id}: {str(e)}")
            
            await db.commit()
        
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported batch operation: {operation}")
        
        logger.info("Batch operation completed",
                   operation=operation,
                   total_items=results["total_items"],
                   successful_count=len(results["successful"]),
                   failed_count=len(results["failed"]))
        
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Batch operation failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Batch operation failed: {str(e)}")


# ============================================================================
# THUMBNAIL OPERATIONS
# ============================================================================

@router.post("/{evidence_id}/thumbnail", response_model=Dict[str, Any])
async def generate_thumbnail(
    evidence_id: int,
    thumbnail_request: ThumbnailRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session)
) -> Dict[str, Any]:
    """Generate or regenerate thumbnail for evidence"""
    
    try:
        # Get evidence record
        evidence_record = await _get_evidence_by_id(db, evidence_id)
        
        if not evidence_record:
            raise HTTPException(status_code=404, detail="Evidence not found")
        
        # Check if evidence type supports thumbnails
        if evidence_record.evidence_type not in ["screenshot", "video", "pdf"]:
            raise HTTPException(status_code=400, detail="Evidence type does not support thumbnails")
        
        # Schedule thumbnail generation task
        background_tasks.add_task(
            _generate_thumbnail_task, 
            evidence_id, 
            thumbnail_request.thumbnail_type,
            thumbnail_request.force_regenerate
        )
        
        return {
            "success": True,
            "evidence_id": evidence_id,
            "thumbnail_type": thumbnail_request.thumbnail_type,
            "status": "scheduled"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to generate thumbnail", evidence_id=evidence_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Thumbnail generation failed: {str(e)}")


@router.get("/{evidence_id}/thumbnail")
async def get_thumbnail(
    evidence_id: int,
    thumbnail_type: str = Query(default="medium", regex="^(small|medium|large|preview)$"),
    db: AsyncSession = Depends(get_db_session)
) -> FileResponse:
    """Get thumbnail for evidence"""
    
    try:
        # Get thumbnail record
        thumbnail_query = """
            SELECT thumbnail_path, width, height, format 
            FROM evidence_thumbnails 
            WHERE evidence_id = ? AND thumbnail_type = ?
        """
        
        result = await db.execute(thumbnail_query, (evidence_id, thumbnail_type))
        thumbnail_record = result.fetchone()
        
        if not thumbnail_record:
            raise HTTPException(status_code=404, detail="Thumbnail not found")
        
        thumbnail_path = thumbnail_record.thumbnail_path
        
        if not os.path.exists(thumbnail_path):
            raise HTTPException(status_code=404, detail="Thumbnail file not found")
        
        return FileResponse(
            path=thumbnail_path,
            filename=f"thumbnail_{evidence_id}_{thumbnail_type}.{thumbnail_record.format}",
            media_type=f"image/{thumbnail_record.format}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get thumbnail", evidence_id=evidence_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Thumbnail retrieval failed: {str(e)}")


# ============================================================================
# ANALYSIS OPERATIONS
# ============================================================================

@router.post("/{evidence_id}/analyze", response_model=Dict[str, Any])
async def trigger_evidence_analysis(
    evidence_id: int,
    analysis_request: EvidenceAnalysisRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session)
) -> Dict[str, Any]:
    """Trigger analysis for specific evidence"""
    
    try:
        # Get evidence record
        evidence_record = await _get_evidence_by_id(db, evidence_id)
        
        if not evidence_record:
            raise HTTPException(status_code=404, detail="Evidence not found")
        
        # Schedule analysis task
        background_tasks.add_task(
            _schedule_analysis_task,
            evidence_id,
            analysis_request.analysis_type,
            analysis_request.baseline_id,
            analysis_request.analysis_options,
            analysis_request.priority
        )
        
        return {
            "success": True,
            "evidence_id": evidence_id,
            "analysis_type": analysis_request.analysis_type,
            "status": "scheduled",
            "priority": analysis_request.priority
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to trigger analysis", evidence_id=evidence_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Analysis trigger failed: {str(e)}")


@router.get("/{evidence_id}/analysis", response_model=List[Dict[str, Any]])
async def get_evidence_analysis_results(
    evidence_id: int,
    analysis_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db_session)
) -> List[Dict[str, Any]]:
    """Get analysis results for evidence"""
    
    try:
        # Build query
        base_query = """
            SELECT id, analysis_type, results_json, summary, confidence_score,
                   severity_score, quality_score, status, created_at, completed_at
            FROM evidence_analysis 
            WHERE evidence_id = ?
        """
        
        params = [evidence_id]
        
        if analysis_type:
            base_query += " AND analysis_type = ?"
            params.append(analysis_type)
        
        base_query += " ORDER BY created_at DESC"
        
        result = await db.execute(base_query, params)
        records = result.fetchall()
        
        analysis_results = []
        for record in records:
            analysis_results.append({
                "id": record.id,
                "analysis_type": record.analysis_type,
                "results": json.loads(record.results_json) if record.results_json else {},
                "summary": record.summary,
                "confidence_score": record.confidence_score,
                "severity_score": record.severity_score,
                "quality_score": record.quality_score,
                "status": record.status,
                "created_at": record.created_at,
                "completed_at": record.completed_at
            })
        
        return analysis_results
        
    except Exception as e:
        logger.error("Failed to get analysis results", evidence_id=evidence_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Analysis retrieval failed: {str(e)}")


# ============================================================================
# NETWORK STORAGE MONITORING
# ============================================================================

@router.get("/network-status", response_model=NetworkStorageStatus)
async def get_network_storage_status(
    network_storage: NetworkStorageService = Depends(get_network_storage_service)
) -> NetworkStorageStatus:
    """Get current network storage status"""
    
    try:
        # Trigger health check
        status = await network_storage.check_network_health()
        storage_info = await network_storage.get_storage_info()
        
        return NetworkStorageStatus(
            is_online=status.is_online,
            response_time_ms=status.response_time_ms,
            last_check=status.last_check,
            connectivity_score=status.connectivity_score,
            error_message=status.error_message,
            available_space_gb=status.available_space_gb,
            total_space_gb=status.total_space_gb,
            network_path=storage_info["network_path"],
            fallback_enabled=storage_info["fallback"]["enabled"],
            fallback_path=storage_info["fallback"]["path"]
        )
        
    except Exception as e:
        logger.error("Failed to get network storage status", error=str(e))
        raise HTTPException(status_code=500, detail=f"Status check failed: {str(e)}")


@router.post("/network-status/check", response_model=NetworkStorageStatus)
async def force_network_health_check(
    network_storage: NetworkStorageService = Depends(get_network_storage_service)
) -> NetworkStorageStatus:
    """Force immediate network storage health check"""
    
    try:
        status = await network_storage.check_network_health()
        storage_info = await network_storage.get_storage_info()
        
        return NetworkStorageStatus(
            is_online=status.is_online,
            response_time_ms=status.response_time_ms,
            last_check=status.last_check,
            connectivity_score=status.connectivity_score,
            error_message=status.error_message,
            available_space_gb=status.available_space_gb,
            total_space_gb=status.total_space_gb,
            network_path=storage_info["network_path"],
            fallback_enabled=storage_info["fallback"]["enabled"],
            fallback_path=storage_info["fallback"]["path"]
        )
        
    except Exception as e:
        logger.error("Network health check failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")


# ============================================================================
# RETENTION POLICY OPERATIONS
# ============================================================================

@router.get("/retention", response_model=List[Dict[str, Any]])
async def get_retention_policies(
    execution_id: Optional[int] = None,
    retention_category: Optional[str] = None,
    db: AsyncSession = Depends(get_db_session)
) -> List[Dict[str, Any]]:
    """Get evidence retention policies"""
    
    try:
        base_query = """
            SELECT er.*, es.original_filename, es.evidence_type
            FROM evidence_retention er
            JOIN evidence_storage es ON er.evidence_id = es.id
            WHERE 1=1
        """
        
        params = []
        
        if execution_id:
            base_query += " AND es.test_execution_id = ?"
            params.append(execution_id)
        
        if retention_category:
            base_query += " AND er.retention_category = ?"
            params.append(retention_category)
        
        base_query += " ORDER BY er.expires_at ASC"
        
        result = await db.execute(base_query, params)
        records = result.fetchall()
        
        retention_policies = []
        for record in records:
            retention_policies.append({
                "id": record.id,
                "evidence_id": record.evidence_id,
                "filename": record.original_filename,
                "evidence_type": record.evidence_type,
                "retention_policy_name": record.retention_policy_name,
                "retention_days": record.retention_days,
                "retention_category": record.retention_category,
                "expires_at": record.expires_at,
                "scheduled_cleanup_date": record.scheduled_cleanup_date,
                "status": record.status,
                "legal_hold": record.legal_hold,
                "compliance_hold": record.compliance_hold
            })
        
        return retention_policies
        
    except Exception as e:
        logger.error("Failed to get retention policies", error=str(e))
        raise HTTPException(status_code=500, detail=f"Retention policy retrieval failed: {str(e)}")


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

async def _create_evidence_record(
    db: AsyncSession,
    upload_request: EvidenceUploadRequest,
    upload_result,
    file: UploadFile,
    file_size: int,
    checksum: str
) -> int:
    """Create evidence record in database"""
    
    insert_query = """
        INSERT INTO evidence_storage (
            test_execution_id, evidence_type, evidence_subtype,
            local_path, network_path, original_filename, file_size,
            file_extension, mime_type, hash_checksum, status,
            captured_at, upload_duration_ms, metadata_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    
    file_extension = Path(file.filename).suffix
    captured_at = datetime.utcnow()
    
    result = await db.execute(insert_query, (
        upload_request.execution_id,
        upload_request.evidence_type.value,
        upload_request.evidence_subtype,
        upload_result.local_path,
        upload_result.network_path if upload_result.success else None,
        file.filename,
        file_size,
        file_extension,
        file.content_type,
        checksum,
        "stored" if upload_result.success else "upload_failed",
        captured_at,
        upload_result.upload_duration_ms,
        json.dumps(upload_request.metadata),
        datetime.utcnow()
    ))
    
    await db.commit()
    return result.lastrowid


async def _get_evidence_by_id(db: AsyncSession, evidence_id: int) -> Optional[EvidenceResponse]:
    """Get evidence record by ID"""
    
    query = """
        SELECT id, test_execution_id, evidence_type, evidence_subtype,
               local_path, network_path, original_filename, file_size,
               file_extension, mime_type, hash_checksum, status,
               captured_at, upload_duration_ms, metadata_json,
               created_at, updated_at
        FROM evidence_storage 
        WHERE id = ?
    """
    
    result = await db.execute(query, (evidence_id,))
    record = result.fetchone()
    
    if not record:
        return None
    
    # Get thumbnail path if exists
    thumbnail_query = """
        SELECT thumbnail_path 
        FROM evidence_thumbnails 
        WHERE evidence_id = ? AND thumbnail_type = 'medium' 
        LIMIT 1
    """
    thumbnail_result = await db.execute(thumbnail_query, (evidence_id,))
    thumbnail_record = thumbnail_result.fetchone()
    thumbnail_path = thumbnail_record.thumbnail_path if thumbnail_record else None
    
    return EvidenceResponse(
        id=record.id,
        execution_id=record.test_execution_id,
        step_id=None,  # Would need additional query
        evidence_type=record.evidence_type,
        evidence_subtype=record.evidence_subtype,
        file_path=record.local_path,
        network_path=record.network_path,
        file_name=record.original_filename,
        file_size=record.file_size,
        file_extension=record.file_extension,
        mime_type=record.mime_type,
        checksum=record.hash_checksum,
        status=record.status,
        captured_at=record.captured_at,
        upload_duration_ms=record.upload_duration_ms,
        thumbnail_path=thumbnail_path,
        metadata=json.loads(record.metadata_json) if record.metadata_json else {},
        created_at=record.created_at,
        updated_at=record.updated_at
    )


async def _generate_thumbnail_task(evidence_id: int, thumbnail_type: str = "medium", force_regenerate: bool = False):
    """Background task to generate thumbnail"""
    try:
        logger.info("Generating thumbnail", evidence_id=evidence_id, thumbnail_type=thumbnail_type)
        # Implement thumbnail generation logic here
        # This would integrate with image processing libraries
        pass
    except Exception as e:
        logger.error("Thumbnail generation failed", evidence_id=evidence_id, error=str(e))


async def _schedule_analysis_task(evidence_id: int, analysis_type: str, baseline_id: int = None, options: Dict = None, priority: int = 5):
    """Background task to schedule analysis"""
    try:
        logger.info("Scheduling analysis", evidence_id=evidence_id, analysis_type=analysis_type, priority=priority)
        # Implement analysis scheduling logic here
        # This would integrate with analysis engines
        pass
    except Exception as e:
        logger.error("Analysis scheduling failed", evidence_id=evidence_id, error=str(e))


# ============================================================================
# WEBSOCKET ENDPOINTS
# ============================================================================

@router.websocket("/ws/execution/{execution_id}")
async def websocket_execution_evidence(
    websocket: WebSocket,
    execution_id: int,
    websocket_manager: EvidenceWebSocketManager = Depends(get_evidence_websocket_manager)
):
    """WebSocket endpoint for execution-specific evidence notifications"""
    await websocket_manager.connect_to_execution(websocket, execution_id)


@router.websocket("/ws/evidence/{evidence_id}")
async def websocket_evidence_specific(
    websocket: WebSocket,
    evidence_id: int,
    websocket_manager: EvidenceWebSocketManager = Depends(get_evidence_websocket_manager)
):
    """WebSocket endpoint for evidence-specific notifications"""
    await websocket_manager.connect_to_evidence(websocket, evidence_id)


@router.websocket("/ws/global")
async def websocket_global_evidence(
    websocket: WebSocket,
    websocket_manager: EvidenceWebSocketManager = Depends(get_evidence_websocket_manager)
):
    """WebSocket endpoint for global evidence notifications"""
    await websocket_manager.connect_global(websocket)


@router.get("/ws/stats", response_model=Dict[str, Any])
async def get_websocket_stats(
    websocket_manager: EvidenceWebSocketManager = Depends(get_evidence_websocket_manager)
) -> Dict[str, Any]:
    """Get WebSocket connection statistics"""
    return websocket_manager.get_connection_stats()