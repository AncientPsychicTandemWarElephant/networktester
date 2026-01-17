"""
SOW-107: Category Testing API Endpoints

Provides endpoints for running test categories and full suites.
"""

import logging
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Request, BackgroundTasks
from pydantic import BaseModel

from ..middleware import limiter
from ..services.category_runner import (
    get_category_runner,
    load_categories,
    load_thresholds,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/test/category", tags=["categories"])


# =============================================================================
# Request/Response Models
# =============================================================================

class RunCategoryRequest(BaseModel):
    """Request to run a category."""
    category_id: str


class RunSuiteRequest(BaseModel):
    """Request to run a test suite."""
    categories: list[str] = []  # Empty means all categories


# =============================================================================
# Endpoints
# =============================================================================

@router.get("/list")
@limiter.limit("60/minute")
async def list_categories(request: Request):
    """List all available test categories.

    Returns:
        dict: All category definitions
    """
    categories = load_categories()
    return {
        "categories": categories,
        "count": len(categories),
    }


@router.get("/thresholds")
@limiter.limit("60/minute")
async def list_thresholds(request: Request):
    """List all traffic type thresholds.

    Returns:
        dict: All threshold definitions
    """
    thresholds = load_thresholds()
    return {
        "thresholds": thresholds,
        "count": len(thresholds),
    }


@router.get("/{category_id}")
@limiter.limit("60/minute")
async def get_category(request: Request, category_id: str):
    """Get a specific category definition.

    Args:
        request: HTTP request
        category_id: Category ID

    Returns:
        dict: Category definition
    """
    categories = load_categories()
    category = categories.get(category_id)
    if not category:
        raise HTTPException(status_code=404, detail=f"Category {category_id} not found")
    return category


@router.post("/run")
@limiter.limit("5/minute")
async def run_category(
    request: Request,
    body: RunCategoryRequest,
    background_tasks: BackgroundTasks,
):
    """Run a single test category.

    Args:
        request: HTTP request
        body: Request body with category_id
        background_tasks: Background task manager

    Returns:
        dict: Category run ID and status
    """
    category_runner = get_category_runner()
    categories = load_categories()

    if body.category_id not in categories:
        raise HTTPException(
            status_code=404,
            detail=f"Category {body.category_id} not found"
        )

    # Check if already running
    if category_runner.get_progress().current_category is not None:
        raise HTTPException(
            status_code=409,
            detail="A category test is already in progress"
        )

    # Start category in background
    async def run_category_task():
        try:
            await category_runner.run_category(body.category_id)
        except Exception as e:
            logger.exception(f"Category {body.category_id} failed: {e}")

    background_tasks.add_task(run_category_task)

    return {
        "status": "started",
        "categoryId": body.category_id,
        "message": f"Category {body.category_id} test started",
    }


@router.post("/suite/run")
@limiter.limit("2/minute")
async def run_suite(
    request: Request,
    body: RunSuiteRequest,
    background_tasks: BackgroundTasks,
):
    """Run a full test suite.

    Args:
        request: HTTP request
        body: Request body with optional category list
        background_tasks: Background task manager

    Returns:
        dict: Suite run ID and status
    """
    category_runner = get_category_runner()
    categories = load_categories()

    # Determine which categories to run
    if body.categories:
        # Validate requested categories
        for cat_id in body.categories:
            if cat_id not in categories:
                raise HTTPException(
                    status_code=404,
                    detail=f"Category {cat_id} not found"
                )
        category_ids = body.categories
    else:
        # Run all categories
        category_ids = list(categories.keys())

    # Check if already running
    if category_runner.get_progress().current_category is not None:
        raise HTTPException(
            status_code=409,
            detail="A test suite is already in progress"
        )

    # Estimate duration
    total_estimated = sum(
        categories.get(cat_id, {}).get("estimatedDuration", 15)
        for cat_id in category_ids
    )

    # Start suite in background
    async def run_suite_task():
        try:
            await category_runner.run_suite(category_ids)
        except Exception as e:
            logger.exception(f"Suite run failed: {e}")

    background_tasks.add_task(run_suite_task)

    return {
        "status": "started",
        "categories": category_ids,
        "categoryCount": len(category_ids),
        "estimatedDurationMinutes": total_estimated,
        "message": f"Suite started with {len(category_ids)} categories",
    }


@router.post("/cancel")
@limiter.limit("10/minute")
async def cancel_suite(request: Request):
    """Cancel the running test suite.

    Returns:
        dict: Cancellation status
    """
    category_runner = get_category_runner()

    if category_runner.get_progress().current_category is None:
        raise HTTPException(
            status_code=404,
            detail="No test suite is currently running"
        )

    category_runner.cancel()

    return {
        "status": "cancelling",
        "message": "Suite cancellation requested",
    }


@router.get("/progress")
@limiter.limit("60/minute")
async def get_suite_progress(request: Request):
    """Get current suite progress.

    Returns:
        dict: Current progress information
    """
    category_runner = get_category_runner()
    progress = category_runner.get_progress()

    return progress.to_dict()


@router.get("/results")
@limiter.limit("60/minute")
async def get_suite_results(request: Request):
    """Get results from the last suite run.

    Returns:
        dict: All category results
    """
    category_runner = get_category_runner()
    results = category_runner.get_results()

    return {
        "results": {k: v.to_dict() for k, v in results.items()},
        "count": len(results),
        "passed": sum(1 for r in results.values() if r.passed),
        "failed": sum(1 for r in results.values() if not r.passed),
    }
