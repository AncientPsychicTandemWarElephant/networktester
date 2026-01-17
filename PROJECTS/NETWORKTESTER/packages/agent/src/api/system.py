"""SOW-041: System API endpoints for storage and diagnostics."""

import os
import logging

from fastapi import APIRouter, Request
from ..middleware import limiter

logger = logging.getLogger(__name__)

router = APIRouter()

# Default buffer path for video deferred analysis
VIDEO_BUFFER_PATH = "/tmp/video_buffer"
MIN_RESERVED_BYTES = 100 * 1024 * 1024  # 100 MB reserved for system


@router.get("/system/storage")
@limiter.limit("60/minute")
async def get_storage_info(request: Request) -> dict:
    """Get available storage for video buffering.

    SOW-041: Returns storage information for deferred video analysis.
    The Kiosk queries this before each event to determine if auto-split
    is needed based on available storage.

    Returns:
        dict: Storage information including available bytes and temp path
    """
    # Ensure buffer directory exists
    os.makedirs(VIDEO_BUFFER_PATH, exist_ok=True)

    try:
        stat = os.statvfs(VIDEO_BUFFER_PATH)
        available_bytes = stat.f_frsize * stat.f_bavail
        total_bytes = stat.f_frsize * stat.f_blocks
        used_bytes = total_bytes - available_bytes

        usable_bytes = max(0, available_bytes - MIN_RESERVED_BYTES)

        logger.debug(
            f"Storage query: {available_bytes / 1024 / 1024:.1f} MB available, "
            f"{usable_bytes / 1024 / 1024:.1f} MB usable"
        )

        return {
            "available_bytes": available_bytes,
            "total_bytes": total_bytes,
            "used_bytes": used_bytes,
            "temp_path": VIDEO_BUFFER_PATH,
            "min_reserved_bytes": MIN_RESERVED_BYTES,
            "usable_bytes": usable_bytes,
        }

    except OSError as e:
        logger.error(f"Failed to query storage: {e}")
        return {
            "available_bytes": 0,
            "total_bytes": 0,
            "used_bytes": 0,
            "temp_path": VIDEO_BUFFER_PATH,
            "min_reserved_bytes": MIN_RESERVED_BYTES,
            "usable_bytes": 0,
            "error": str(e),
        }


@router.delete("/system/storage/cleanup")
@limiter.limit("10/minute")
async def cleanup_buffer_storage(request: Request) -> dict:
    """Clean up all video buffer files.

    SOW-041: Emergency cleanup endpoint to free storage.
    Deletes all .ts files in the buffer directory.

    Returns:
        dict: Cleanup results with bytes freed
    """
    bytes_freed = 0
    files_deleted = 0

    if os.path.exists(VIDEO_BUFFER_PATH):
        for filename in os.listdir(VIDEO_BUFFER_PATH):
            if filename.endswith(".ts"):
                filepath = os.path.join(VIDEO_BUFFER_PATH, filename)
                try:
                    bytes_freed += os.path.getsize(filepath)
                    os.remove(filepath)
                    files_deleted += 1
                except OSError as e:
                    logger.warning(f"Failed to delete {filepath}: {e}")

    logger.info(f"Cleanup: freed {bytes_freed / 1024 / 1024:.1f} MB from {files_deleted} files")

    return {
        "bytes_freed": bytes_freed,
        "files_deleted": files_deleted,
    }
