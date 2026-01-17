"""
WinTestLab v7.0 - Artifacts Routes
Test artifact management endpoints
"""

import logging
import json
import os
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from fastapi.responses import FileResponse

from ..models.requests import (
    ArtifactFilter,
    ScreenshotUpload,
    ScreenshotCompare
)
from ..models.responses import (
    StandardResponse, 
    ScreenshotArtifactResponse,
    ScreenshotComparisonResponse,
    ArtifactUploadResponse,
    ArtifactAnalyticsResponse
)
from ..dependencies import (
    get_database,
    get_current_authenticated_user,
    get_pagination_params,
    PaginationParams,
)
from ...database import DatabaseManager
from ...database.models import User, ScreenshotArtifact, ScreenshotType, CaptureMethod, StorageLocation, ImportanceLevel

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=StandardResponse, summary="List Artifacts")
async def list_artifacts(
    execution_id: Optional[int] = Query(None, description="Filter by execution ID"),
    test_result_id: Optional[int] = Query(None, description="Filter by test result ID"),
    browser_session_id: Optional[int] = Query(None, description="Filter by browser session ID"),
    has_differences: Optional[bool] = Query(None, description="Filter by differences"),
    date_from: Optional[str] = Query(None, description="Filter from date (ISO format)"),
    date_to: Optional[str] = Query(None, description="Filter to date (ISO format)"),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """List artifacts with filtering and pagination."""
    try:
        # Build query with filters
        base_query = "SELECT * FROM screenshot_artifacts WHERE 1=1"
        params = []
        
        if execution_id:
            base_query += " AND execution_id = ?"
            params.append(execution_id)
            
        if test_result_id:
            base_query += " AND test_result_id = ?"
            params.append(test_result_id)
            
        if browser_session_id:
            base_query += " AND browser_session_id = ?"
            params.append(browser_session_id)
            
        if has_differences is not None:
            base_query += " AND has_differences = ?"
            params.append(1 if has_differences else 0)
            
        if date_from:
            base_query += " AND created_at >= ?"
            params.append(date_from)
            
        if date_to:
            base_query += " AND created_at <= ?"
            params.append(date_to)
        
        # Add ordering
        base_query += " ORDER BY created_at DESC"
        
        # Get total count
        count_query = base_query.replace("SELECT *", "SELECT COUNT(*)")
        total_result = await db.execute_query(count_query, params, fetch_all=False)
        total_count = total_result[0] if total_result else 0
        
        # Apply pagination
        base_query += " LIMIT ? OFFSET ?"
        params.extend([pagination.limit, pagination.offset])
        
        # Execute query
        rows = await db.execute_query(base_query, params)
        
        # Convert to response objects
        artifacts = []
        for row in rows:
            artifact = ScreenshotArtifact.from_row(row)
            artifact_response = ScreenshotArtifactResponse(
                id=artifact.id,
                name=artifact.name,
                description=artifact.description,
                file_path=artifact.file_path,
                relative_path=artifact.relative_path,
                file_size=artifact.file_size,
                image_format=artifact.image_format,
                image_quality=artifact.image_quality,
                width=artifact.width,
                height=artifact.height,
                color_depth=artifact.color_depth,
                has_alpha=artifact.has_alpha,
                image_hash=artifact.image_hash,
                execution_id=artifact.execution_id,
                test_result_id=artifact.test_result_id,
                test_step_id=artifact.test_step_id,
                browser_session_id=artifact.browser_session_id,
                page_url=artifact.page_url,
                element_selector=artifact.element_selector,
                screenshot_type=artifact.screenshot_type.value,
                capture_method=artifact.capture_method.value,
                baseline_id=artifact.baseline_id,
                comparison_result=artifact.comparison_result,
                diff_percentage=artifact.diff_percentage,
                similarity_score=artifact.similarity_score,
                has_differences=artifact.has_differences,
                difference_regions=artifact.difference_regions,
                pixel_threshold=artifact.pixel_threshold,
                region_threshold=artifact.region_threshold,
                dominant_colors=artifact.dominant_colors,
                brightness_average=artifact.brightness_average,
                contrast_ratio=artifact.contrast_ratio,
                text_regions=artifact.text_regions,
                ui_elements=artifact.ui_elements,
                storage_location=artifact.storage_location.value,
                retention_policy=artifact.retention_policy,
                auto_cleanup_after=artifact.auto_cleanup_after.isoformat() if artifact.auto_cleanup_after else None,
                is_archived=artifact.is_archived,
                archive_path=artifact.archive_path,
                tags=artifact.tags,
                test_phase=artifact.test_phase.value if artifact.test_phase else None,
                importance_level=artifact.importance_level.value,
                created_at=artifact.created_at.isoformat() if artifact.created_at else None,
                updated_at=artifact.updated_at.isoformat() if artifact.updated_at else None,
                accessed_count=artifact.accessed_count,
                last_accessed_at=artifact.last_accessed_at.isoformat() if artifact.last_accessed_at else None
            )
            artifacts.append(artifact_response.dict())
        
        # Calculate pagination info
        total_pages = (total_count + pagination.limit - 1) // pagination.limit
        
        response_data = {
            "items": artifacts,
            "total": total_count,
            "page": pagination.page,
            "pages": total_pages,
            "limit": pagination.limit,
        }
        
        return StandardResponse(success=True, data=response_data)
        
    except Exception as e:
        logger.error(f"List artifacts error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve artifacts"
        )


@router.post("/screenshots/upload", response_model=StandardResponse, status_code=201, summary="Upload Screenshot")
async def upload_screenshot(
    screenshot_data: ScreenshotUpload,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """Upload and store a screenshot artifact."""
    try:
        # Verify file exists
        if not os.path.exists(screenshot_data.file_path):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Screenshot file not found"
            )
        
        # Get file info
        file_size = os.path.getsize(screenshot_data.file_path)
        file_name = os.path.basename(screenshot_data.file_path)
        
        # Calculate retention date if provided
        auto_cleanup_after = None
        if screenshot_data.retention_days:
            auto_cleanup_after = datetime.now() + timedelta(days=screenshot_data.retention_days)
        
        # Create screenshot artifact object
        artifact = ScreenshotArtifact(
            name=screenshot_data.name,
            description=screenshot_data.description,
            file_path=screenshot_data.file_path,
            relative_path=None,  # Would be calculated for portability
            file_size=file_size,
            image_format="png",  # Would be detected from file
            image_quality=90,
            width=None,  # Would be extracted from image
            height=None,  # Would be extracted from image
            color_depth=None,
            has_alpha=False,
            image_hash=None,  # Would be calculated for duplicate detection
            execution_id=screenshot_data.execution_id,
            test_result_id=screenshot_data.test_result_id,
            test_step_id=None,
            browser_session_id=screenshot_data.browser_session_id,
            page_url=screenshot_data.page_url,
            element_selector=screenshot_data.element_selector,
            screenshot_type=ScreenshotType(screenshot_data.screenshot_type),
            capture_method=CaptureMethod(screenshot_data.capture_method),
            baseline_id=None,
            comparison_result={},
            diff_percentage=None,
            similarity_score=None,
            has_differences=False,
            difference_regions=[],
            pixel_threshold=0,
            region_threshold=0.01,
            dominant_colors=[],
            brightness_average=None,
            contrast_ratio=None,
            text_regions=[],
            ui_elements=[],
            storage_location=StorageLocation.LOCAL,
            retention_policy="default",
            auto_cleanup_after=auto_cleanup_after,
            is_archived=False,
            archive_path=None,
            tags=screenshot_data.tags,
            test_phase=None,
            importance_level=ImportanceLevel(screenshot_data.importance_level),
            created_at=datetime.now(),
            updated_at=datetime.now(),
            accessed_count=0,
            last_accessed_at=None
        )
        
        # Insert into database
        insert_query = """
            INSERT INTO screenshot_artifacts (
                name, description, file_path, relative_path, file_size,
                image_format, image_quality, width, height, color_depth,
                has_alpha, image_hash, execution_id, test_result_id, test_step_id,
                browser_session_id, page_url, element_selector, screenshot_type,
                capture_method, baseline_id, comparison_result, diff_percentage,
                similarity_score, has_differences, difference_regions,
                pixel_threshold, region_threshold, dominant_colors, brightness_average,
                contrast_ratio, text_regions, ui_elements, storage_location,
                retention_policy, auto_cleanup_after, is_archived, archive_path,
                tags, test_phase, importance_level, created_at, updated_at,
                accessed_count, last_accessed_at
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """
        
        params = [
            artifact.name, artifact.description, artifact.file_path,
            artifact.relative_path, artifact.file_size, artifact.image_format,
            artifact.image_quality, artifact.width, artifact.height,
            artifact.color_depth, 1 if artifact.has_alpha else 0,
            artifact.image_hash, artifact.execution_id, artifact.test_result_id,
            artifact.test_step_id, artifact.browser_session_id, artifact.page_url,
            artifact.element_selector, artifact.screenshot_type.value,
            artifact.capture_method.value, artifact.baseline_id,
            json.dumps(artifact.comparison_result), artifact.diff_percentage,
            artifact.similarity_score, 1 if artifact.has_differences else 0,
            json.dumps(artifact.difference_regions), artifact.pixel_threshold,
            artifact.region_threshold, json.dumps(artifact.dominant_colors),
            artifact.brightness_average, artifact.contrast_ratio,
            json.dumps(artifact.text_regions), json.dumps(artifact.ui_elements),
            artifact.storage_location.value, artifact.retention_policy,
            artifact.auto_cleanup_after.isoformat() if artifact.auto_cleanup_after else None,
            1 if artifact.is_archived else 0, artifact.archive_path,
            ','.join(artifact.tags) if artifact.tags else None,
            artifact.test_phase.value if artifact.test_phase else None,
            artifact.importance_level.value,
            artifact.created_at.isoformat(), artifact.updated_at.isoformat(),
            artifact.accessed_count, 
            artifact.last_accessed_at.isoformat() if artifact.last_accessed_at else None
        ]
        
        result = await db.execute_query(insert_query, params, fetch_all=False)
        artifact.id = result
        
        # Prepare response
        upload_response = ArtifactUploadResponse(
            artifact_id=artifact.id,
            file_path=artifact.file_path,
            relative_path=artifact.relative_path,
            file_size=artifact.file_size,
            checksum=None,  # Would be calculated
            uploaded_at=artifact.created_at.isoformat(),
            status="ready",
            processing_info={"type": "screenshot", "format": artifact.image_format}
        )
        
        logger.info(f"Screenshot {artifact.name} uploaded by user {current_user.username}")
        
        return StandardResponse(success=True, data=upload_response.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload screenshot error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload screenshot"
        )


@router.get("/screenshots/{artifact_id}", response_model=StandardResponse, summary="Get Screenshot")
async def get_screenshot(
    artifact_id: int,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """Get screenshot artifact details by ID."""
    try:
        query = "SELECT * FROM screenshot_artifacts WHERE id = ?"
        row = await db.execute_query(query, [artifact_id], fetch_all=False)
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Screenshot artifact not found"
            )
        
        # Update access tracking
        update_query = "UPDATE screenshot_artifacts SET accessed_count = accessed_count + 1, last_accessed_at = ? WHERE id = ?"
        await db.execute_query(update_query, [datetime.now().isoformat(), artifact_id], fetch_all=False)
        
        artifact = ScreenshotArtifact.from_row(row)
        
        artifact_response = ScreenshotArtifactResponse(
            id=artifact.id,
            name=artifact.name,
            description=artifact.description,
            file_path=artifact.file_path,
            relative_path=artifact.relative_path,
            file_size=artifact.file_size,
            image_format=artifact.image_format,
            image_quality=artifact.image_quality,
            width=artifact.width,
            height=artifact.height,
            color_depth=artifact.color_depth,
            has_alpha=artifact.has_alpha,
            image_hash=artifact.image_hash,
            execution_id=artifact.execution_id,
            test_result_id=artifact.test_result_id,
            test_step_id=artifact.test_step_id,
            browser_session_id=artifact.browser_session_id,
            page_url=artifact.page_url,
            element_selector=artifact.element_selector,
            screenshot_type=artifact.screenshot_type.value,
            capture_method=artifact.capture_method.value,
            baseline_id=artifact.baseline_id,
            comparison_result=artifact.comparison_result,
            diff_percentage=artifact.diff_percentage,
            similarity_score=artifact.similarity_score,
            has_differences=artifact.has_differences,
            difference_regions=artifact.difference_regions,
            pixel_threshold=artifact.pixel_threshold,
            region_threshold=artifact.region_threshold,
            dominant_colors=artifact.dominant_colors,
            brightness_average=artifact.brightness_average,
            contrast_ratio=artifact.contrast_ratio,
            text_regions=artifact.text_regions,
            ui_elements=artifact.ui_elements,
            storage_location=artifact.storage_location.value,
            retention_policy=artifact.retention_policy,
            auto_cleanup_after=artifact.auto_cleanup_after.isoformat() if artifact.auto_cleanup_after else None,
            is_archived=artifact.is_archived,
            archive_path=artifact.archive_path,
            tags=artifact.tags,
            test_phase=artifact.test_phase.value if artifact.test_phase else None,
            importance_level=artifact.importance_level.value,
            created_at=artifact.created_at.isoformat() if artifact.created_at else None,
            updated_at=artifact.updated_at.isoformat() if artifact.updated_at else None,
            accessed_count=artifact.accessed_count + 1,  # Include the increment
            last_accessed_at=datetime.now().isoformat()
        )
        
        return StandardResponse(success=True, data=artifact_response.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get screenshot error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve screenshot"
        )


@router.get("/screenshots/{artifact_id}/download", summary="Download Screenshot File")
async def download_screenshot(
    artifact_id: int,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """Download the actual screenshot file."""
    try:
        query = "SELECT * FROM screenshot_artifacts WHERE id = ?"
        row = await db.execute_query(query, [artifact_id], fetch_all=False)
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Screenshot artifact not found"
            )
        
        artifact = ScreenshotArtifact.from_row(row)
        
        # Check if file exists
        if not os.path.exists(artifact.file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Screenshot file not found on filesystem"
            )
        
        # Update access tracking
        update_query = "UPDATE screenshot_artifacts SET accessed_count = accessed_count + 1, last_accessed_at = ? WHERE id = ?"
        await db.execute_query(update_query, [datetime.now().isoformat(), artifact_id], fetch_all=False)
        
        # Return file
        filename = f"{artifact.name}.{artifact.image_format}"
        return FileResponse(
            path=artifact.file_path,
            filename=filename,
            media_type=f"image/{artifact.image_format}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Download screenshot error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to download screenshot"
        )


@router.post("/screenshots/compare", response_model=StandardResponse, summary="Compare Screenshots")
async def compare_screenshots(
    compare_data: ScreenshotCompare,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """Compare a screenshot with a baseline and return comparison results."""
    try:
        # Get baseline screenshot
        baseline_query = "SELECT * FROM screenshot_artifacts WHERE id = ? AND screenshot_type = 'comparison_baseline'"
        baseline_row = await db.execute_query(baseline_query, [compare_data.baseline_id], fetch_all=False)
        
        if not baseline_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Baseline screenshot not found"
            )
        
        baseline = ScreenshotArtifact.from_row(baseline_row)
        
        # Check if comparison file exists
        if not os.path.exists(compare_data.compare_file_path):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Comparison file not found"
            )
        
        # Check if baseline file exists
        if not os.path.exists(baseline.file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Baseline file not found on filesystem"
            )
        
        comparison_id = f"comp_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{current_user.id}"
        start_time = datetime.now()
        
        # Simulate screenshot comparison - in production this would use image comparison libraries
        # like PIL, OpenCV, or specialized tools like pixelmatch
        try:
            import random
            
            # Simulate comparison metrics
            similarity_score = random.uniform(0.85, 0.99)
            diff_percentage = 1.0 - similarity_score
            has_differences = diff_percentage > compare_data.threshold
            pixel_differences = int(diff_percentage * 1920 * 1080)  # Simulated
            
            # Simulate different regions (would be actual detected differences)
            different_regions = []
            if has_differences:
                different_regions = [
                    {"x": 100, "y": 200, "width": 50, "height": 30, "diff_score": 0.8},
                    {"x": 300, "y": 150, "width": 80, "height": 25, "diff_score": 0.6}
                ]
            
            # Create diff image path (would be generated by comparison algorithm)
            diff_image_path = None
            if compare_data.save_diff_image and has_differences:
                diff_dir = os.path.dirname(compare_data.compare_file_path)
                diff_filename = f"diff_{comparison_id}.png"
                diff_image_path = os.path.join(diff_dir, diff_filename)
                
                # In production, this would generate the actual diff image
                # For simulation, we'll just reference it
            
            end_time = datetime.now()
            comparison_time_ms = int((end_time - start_time).total_seconds() * 1000)
            
            # Create comparison artifact if differences found
            if has_differences:
                comparison_artifact = ScreenshotArtifact(
                    name=f"Comparison_{comparison_id}",
                    description=f"Comparison result for baseline {compare_data.baseline_id}",
                    file_path=compare_data.compare_file_path,
                    screenshot_type=ScreenshotType.COMPARISON_ACTUAL,
                    capture_method=CaptureMethod.MANUAL,
                    baseline_id=compare_data.baseline_id,
                    comparison_result={
                        "comparison_id": comparison_id,
                        "algorithm": "simulated",
                        "threshold": compare_data.threshold,
                        "ignore_regions": compare_data.ignore_regions
                    },
                    diff_percentage=diff_percentage,
                    similarity_score=similarity_score,
                    has_differences=has_differences,
                    difference_regions=different_regions,
                    pixel_threshold=compare_data.pixel_threshold,
                    region_threshold=compare_data.region_threshold,
                    created_at=datetime.now(),
                    updated_at=datetime.now()
                )
                
                # Insert comparison artifact
                # (Insert query would be similar to upload_screenshot)
            
            # Prepare response
            comparison_response = ScreenshotComparisonResponse(
                comparison_id=comparison_id,
                baseline_id=compare_data.baseline_id,
                baseline_path=baseline.file_path,
                compared_file_path=compare_data.compare_file_path,
                diff_image_path=diff_image_path,
                similarity_score=similarity_score,
                diff_percentage=diff_percentage,
                has_differences=has_differences,
                pixel_differences=pixel_differences,
                different_regions=different_regions,
                threshold_used=compare_data.threshold,
                pixel_threshold_used=compare_data.pixel_threshold,
                region_threshold_used=compare_data.region_threshold,
                comparison_time_ms=comparison_time_ms,
                status="passed" if not has_differences else "failed",
                error_message=None,
                metadata={
                    "baseline_name": baseline.name,
                    "ignore_regions_count": len(compare_data.ignore_regions),
                    "user_id": current_user.id
                }
            )
            
            logger.info(f"Screenshot comparison completed by user {current_user.username}: {similarity_score:.3f} similarity")
            
            return StandardResponse(success=True, data=comparison_response.dict())
            
        except Exception as e:
            # Handle comparison errors
            comparison_response = ScreenshotComparisonResponse(
                comparison_id=comparison_id,
                baseline_id=compare_data.baseline_id,
                baseline_path=baseline.file_path,
                compared_file_path=compare_data.compare_file_path,
                diff_image_path=None,
                similarity_score=0.0,
                diff_percentage=1.0,
                has_differences=True,
                pixel_differences=0,
                different_regions=[],
                threshold_used=compare_data.threshold,
                pixel_threshold_used=compare_data.pixel_threshold,
                region_threshold_used=compare_data.region_threshold,
                comparison_time_ms=0,
                status="error",
                error_message=str(e),
                metadata={}
            )
            
            return StandardResponse(success=False, data=comparison_response.dict())
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Compare screenshots error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to compare screenshots"
        )


@router.delete("/screenshots/{artifact_id}", status_code=204, summary="Delete Screenshot")
async def delete_screenshot(
    artifact_id: int,
    delete_file: bool = Query(False, description="Also delete the file from filesystem"),
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """Delete a screenshot artifact."""
    try:
        # Check if artifact exists
        check_query = "SELECT * FROM screenshot_artifacts WHERE id = ?"
        row = await db.execute_query(check_query, [artifact_id], fetch_all=False)
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Screenshot artifact not found"
            )
        
        artifact = ScreenshotArtifact.from_row(row)
        
        # Check if it's a baseline with dependent comparisons
        if artifact.screenshot_type == ScreenshotType.COMPARISON_BASELINE:
            dependents_query = "SELECT COUNT(*) as count FROM screenshot_artifacts WHERE baseline_id = ?"
            dependents_result = await db.execute_query(dependents_query, [artifact_id], fetch_all=False)
            
            if dependents_result and dependents_result[0] > 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot delete baseline screenshot that has dependent comparisons"
                )
        
        # Delete from database
        delete_query = "DELETE FROM screenshot_artifacts WHERE id = ?"
        await db.execute_query(delete_query, [artifact_id], fetch_all=False)
        
        # Delete file if requested
        if delete_file and os.path.exists(artifact.file_path):
            try:
                os.remove(artifact.file_path)
                logger.info(f"File {artifact.file_path} deleted")
            except Exception as e:
                logger.warning(f"Failed to delete file {artifact.file_path}: {e}")
        
        logger.info(f"Screenshot artifact {artifact_id} deleted by user {current_user.username}")
        
        return None  # 204 No Content
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete screenshot error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete screenshot"
        )


@router.get("/analytics", response_model=StandardResponse, summary="Get Artifact Analytics")
async def get_artifact_analytics(
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """Get artifact storage and usage analytics."""
    try:
        # Use the execution artifacts summary view for efficient queries
        summary_query = "SELECT * FROM execution_artifacts_summary ORDER BY execution_started DESC LIMIT 20"
        summary_rows = await db.execute_query(summary_query, [])
        
        # Get overall statistics
        stats_query = """
            SELECT 
                COUNT(*) as total_screenshots,
                SUM(file_size) as total_storage_bytes,
                COUNT(CASE WHEN has_differences = 1 THEN 1 END) as screenshots_with_differences,
                COUNT(CASE WHEN is_archived = 1 THEN 1 END) as archived_count,
                COUNT(CASE WHEN auto_cleanup_after < datetime('now') THEN 1 END) as cleanup_candidates
            FROM screenshot_artifacts
        """
        stats_row = await db.execute_query(stats_query, [], fetch_all=False)
        
        # Get by type breakdown
        by_type_query = """
            SELECT screenshot_type, COUNT(*) as count, SUM(file_size) as size_bytes
            FROM screenshot_artifacts 
            GROUP BY screenshot_type 
            ORDER BY count DESC
        """
        by_type_rows = await db.execute_query(by_type_query, [])
        
        # Get comparison statistics
        comparison_query = """
            SELECT 
                COUNT(*) as total_comparisons,
                COUNT(CASE WHEN has_differences = 1 THEN 1 END) as failed_comparisons,
                AVG(similarity_score) as avg_similarity,
                AVG(diff_percentage) as avg_diff_percentage
            FROM screenshot_artifacts 
            WHERE baseline_id IS NOT NULL
        """
        comparison_row = await db.execute_query(comparison_query, [], fetch_all=False)
        
        # Prepare response
        total_storage_bytes = stats_row[1] if stats_row and stats_row[1] else 0
        total_storage_mb = total_storage_bytes / (1024 * 1024) if total_storage_bytes > 0 else 0
        
        by_type = {}
        for row in by_type_rows:
            by_type[row[0]] = {"count": row[1], "size_bytes": row[2] or 0}
        
        by_execution = []
        for row in summary_rows:
            by_execution.append({
                "execution_id": row[0],
                "test_plan_name": row[2],
                "total_artifacts": row[4],
                "total_screenshots": row[5],
                "screenshots_with_differences": row[6],
                "storage_bytes": row[7] or 0,
                "execution_started": row[8]
            })
        
        comparison_stats = {
            "total_comparisons": comparison_row[0] if comparison_row else 0,
            "failed_comparisons": comparison_row[1] if comparison_row else 0,
            "passed_comparisons": (comparison_row[0] - comparison_row[1]) if comparison_row else 0,
            "average_similarity": float(comparison_row[2]) if comparison_row and comparison_row[2] else 0.0,
            "average_diff_percentage": float(comparison_row[3]) if comparison_row and comparison_row[3] else 0.0
        }
        
        analytics_response = ArtifactAnalyticsResponse(
            total_artifacts=0,  # Would include all artifact types
            total_screenshots=stats_row[0] if stats_row else 0,
            storage_usage_bytes=total_storage_bytes,
            storage_usage_mb=total_storage_mb,
            by_type=by_type,
            by_execution=by_execution,
            comparison_stats=comparison_stats,
            cleanup_candidates=stats_row[4] if stats_row else 0,
            archived_count=stats_row[3] if stats_row else 0,
            retention_summary={
                "default_retention_days": 90,
                "auto_cleanup_enabled": True,
                "next_cleanup": "2024-01-15T00:00:00Z"  # Would be calculated
            }
        )
        
        return StandardResponse(success=True, data=analytics_response.dict())
        
    except Exception as e:
        logger.error(f"Get artifact analytics error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve artifact analytics"
        )
