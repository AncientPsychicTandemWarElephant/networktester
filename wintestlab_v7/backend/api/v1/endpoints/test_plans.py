"""
WinTestLab v7 - Test Plans CRUD Endpoints
Comprehensive test plan management with pagination
"""

import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends, Query, status
from pydantic import BaseModel, Field, validator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_

from core.security import get_current_user, check_rate_limit, validate_input_size
from core.database import get_db_session

router = APIRouter(prefix="/test-plans", tags=["Test Plans"])


# Pydantic Models
class TestCaseStep(BaseModel):
    """Test case step definition"""
    action: str = Field(..., min_length=1, max_length=500)
    expected: str = Field(..., min_length=1, max_length=500)
    data: Optional[Dict[str, Any]] = None


class TestCaseCreate(BaseModel):
    """Test case creation model"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    priority: int = Field(5, ge=1, le=10)
    estimated_duration: Optional[int] = Field(None, ge=1)  # seconds
    preconditions: Optional[Dict[str, Any]] = None
    steps: List[TestCaseStep] = Field(..., min_items=1, max_items=100)
    expected_results: Dict[str, Any] = Field(...)
    tags: List[str] = Field(default_factory=list, max_items=20)
    is_automated: bool = Field(default=False)

    @validator('tags')
    def validate_tags(cls, v):
        return [tag.strip().lower() for tag in v if tag.strip()]


class TestPlanCreate(BaseModel):
    """Test plan creation model"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    test_type: str = Field(..., pattern="^(UNIT|INTEGRATION|E2E|PERFORMANCE|SECURITY|API)$")
    config: Dict[str, Any] = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list, max_items=20)
    test_cases: List[TestCaseCreate] = Field(default_factory=list, max_items=500)

    @validator('tags')
    def validate_tags(cls, v):
        return [tag.strip().lower() for tag in v if tag.strip()]

    @validator('config')
    def validate_config(cls, v):
        # Validate common config fields
        if 'parallel_execution' in v:
            if not isinstance(v['parallel_execution'], bool):
                raise ValueError('parallel_execution must be boolean')
        if 'max_workers' in v:
            if not isinstance(v['max_workers'], int) or v['max_workers'] < 1 or v['max_workers'] > 50:
                raise ValueError('max_workers must be between 1 and 50')
        return v


class TestPlanUpdate(BaseModel):
    """Test plan update model"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    status: Optional[str] = Field(None, pattern="^(draft|active|archived)$")
    config: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = Field(None, max_items=20)

    @validator('tags')
    def validate_tags(cls, v):
        if v is not None:
            return [tag.strip().lower() for tag in v if tag.strip()]
        return v


class TestCaseResponse(BaseModel):
    """Test case response model"""
    id: str
    name: str
    description: Optional[str]
    priority: int
    estimated_duration: Optional[int]
    preconditions: Optional[Dict[str, Any]]
    steps: List[TestCaseStep]
    expected_results: Dict[str, Any]
    tags: List[str]
    is_automated: bool
    created_at: datetime
    updated_at: datetime


class TestPlanResponse(BaseModel):
    """Test plan response model"""
    id: str
    name: str
    description: Optional[str]
    test_type: str
    status: str
    config: Dict[str, Any]
    tags: List[str]
    test_cases_count: int
    created_by: str
    updated_by: Optional[str]
    created_at: datetime
    updated_at: datetime
    test_cases: Optional[List[TestCaseResponse]] = None
    statistics: Optional[Dict[str, Any]] = None


class PaginatedTestPlansResponse(BaseModel):
    """Paginated test plans response"""
    items: List[TestPlanResponse]
    total: int
    page: int
    pages: int
    limit: int
    has_next: bool
    has_prev: bool


# Helper Functions
def apply_test_plan_filters(query, filters: Dict[str, Any]):
    """Apply filters to test plan query"""
    if filters.get('status'):
        query = query.where(and_(TestPlan.status == filters['status'], TestPlan.deleted_at.is_(None)))
    
    if filters.get('test_type'):
        query = query.where(TestPlan.test_type == filters['test_type'])
    
    if filters.get('tags'):
        tag_filters = filters['tags'].split(',')
        for tag in tag_filters:
            query = query.where(TestPlan.tags.contains([tag.strip()]))
    
    if filters.get('search'):
        search_term = f"%{filters['search']}%"
        query = query.where(
            or_(
                TestPlan.name.ilike(search_term),
                TestPlan.description.ilike(search_term)
            )
        )
    
    return query


def apply_test_plan_sorting(query, sort: str, order: str):
    """Apply sorting to test plan query"""
    order_func = getattr(TestPlan, sort, None)
    if order_func is None:
        order_func = TestPlan.created_at
    
    if order.lower() == 'desc':
        query = query.order_by(order_func.desc())
    else:
        query = query.order_by(order_func.asc())
    
    return query


async def calculate_test_plan_statistics(test_plan_id: str, db: AsyncSession) -> Dict[str, Any]:
    """Calculate test plan statistics"""
    # Mock statistics calculation
    # In real implementation, query executions and results
    return {
        "total_executions": 15,
        "last_execution": "2025-09-14T10:00:00Z",
        "average_pass_rate": 0.92,
        "average_duration_minutes": 45,
        "total_cases": 25,
        "automated_cases": 20,
        "automation_coverage": 0.80
    }


# API Endpoints
@router.post("/", response_model=TestPlanResponse, status_code=status.HTTP_201_CREATED)
async def create_test_plan(
    test_plan_data: TestPlanCreate,
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Create a new test plan with optional test cases.
    
    Creates a comprehensive test plan that can include:
    - Test plan metadata and configuration
    - Multiple test cases with detailed steps
    - Tags for organization and filtering
    - Automation flags and priorities
    """
    # Rate limiting
    check_rate_limit(current_user, limit=20)  # 20 test plans per minute
    
    # Input validation
    validate_input_size(test_plan_data.dict(), max_size=1000000)  # 1MB limit
    
    try:
        test_plan_id = str(uuid.uuid4())
        
        # Mock test plan creation
        # In real implementation, create database records
        
        response = TestPlanResponse(
            id=test_plan_id,
            name=test_plan_data.name,
            description=test_plan_data.description,
            test_type=test_plan_data.test_type,
            status="draft",
            config=test_plan_data.config,
            tags=test_plan_data.tags,
            test_cases_count=len(test_plan_data.test_cases),
            created_by=current_user,
            updated_by=None,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create test plan: {str(e)}"
        )


@router.get("/", response_model=PaginatedTestPlansResponse)
async def list_test_plans(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    status: Optional[str] = Query(None, pattern="^(draft|active|archived)$"),
    test_type: Optional[str] = Query(None, pattern="^(UNIT|INTEGRATION|E2E|PERFORMANCE|SECURITY|API)$"),
    tags: Optional[str] = Query(None, description="Comma-separated tags"),
    search: Optional[str] = Query(None, min_length=1, max_length=100),
    sort: str = Query("created_at", pattern="^(created_at|updated_at|name)$"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    List test plans with filtering, searching, sorting, and pagination.
    
    Supports advanced filtering by:
    - Status (draft, active, archived)
    - Test type (UNIT, INTEGRATION, E2E, etc.)
    - Tags (comma-separated)
    - Full-text search in name and description
    """
    try:
        # Mock data - in real implementation, query database
        mock_plans = [
            TestPlanResponse(
                id=str(uuid.uuid4()),
                name=f"Test Plan {i}",
                description=f"Description for test plan {i}",
                test_type="E2E",
                status="active" if i % 2 == 0 else "draft",
                config={"parallel_execution": True, "max_workers": 5},
                tags=["regression", "critical"],
                test_cases_count=25,
                created_by=current_user,
                updated_by=None,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            ) for i in range(1, 51)  # Mock 50 plans
        ]
        
        # Apply filters
        filtered_plans = mock_plans
        if status:
            filtered_plans = [p for p in filtered_plans if p.status == status]
        if test_type:
            filtered_plans = [p for p in filtered_plans if p.test_type == test_type]
        if search:
            filtered_plans = [
                p for p in filtered_plans 
                if search.lower() in p.name.lower() or (p.description and search.lower() in p.description.lower())
            ]
        
        total = len(filtered_plans)
        total_pages = (total + limit - 1) // limit
        
        # Pagination
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit
        items = filtered_plans[start_idx:end_idx]
        
        return PaginatedTestPlansResponse(
            items=items,
            total=total,
            page=page,
            pages=total_pages,
            limit=limit,
            has_next=page < total_pages,
            has_prev=page > 1
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve test plans: {str(e)}"
        )


@router.get("/{test_plan_id}", response_model=TestPlanResponse)
async def get_test_plan(
    test_plan_id: str,
    include_cases: bool = Query(False, description="Include test cases in response"),
    include_stats: bool = Query(False, description="Include statistics in response"),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Get detailed test plan information.
    
    Can optionally include:
    - Full test case details
    - Execution statistics
    - Historical performance data
    """
    try:
        # Mock test plan retrieval
        test_plan = TestPlanResponse(
            id=test_plan_id,
            name="Sample E2E Test Plan",
            description="Comprehensive end-to-end testing for the application",
            test_type="E2E",
            status="active",
            config={"parallel_execution": True, "max_workers": 5},
            tags=["regression", "critical", "nightly"],
            test_cases_count=25,
            created_by=current_user,
            updated_by=None,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        if include_cases:
            # Add mock test cases
            test_plan.test_cases = [
                TestCaseResponse(
                    id=str(uuid.uuid4()),
                    name=f"Test Case {i}",
                    description=f"Description for test case {i}",
                    priority=5,
                    estimated_duration=120,
                    preconditions={"logged_in": True},
                    steps=[
                        TestCaseStep(action="Navigate to page", expected="Page loads successfully"),
                        TestCaseStep(action="Click button", expected="Action completes")
                    ],
                    expected_results={"success": True},
                    tags=["smoke"],
                    is_automated=True,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                ) for i in range(1, 6)  # Mock 5 cases
            ]
        
        if include_stats:
            test_plan.statistics = await calculate_test_plan_statistics(test_plan_id, db)
        
        return test_plan
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve test plan: {str(e)}"
        )


@router.put("/{test_plan_id}", response_model=TestPlanResponse)
async def update_test_plan(
    test_plan_id: str,
    update_data: TestPlanUpdate,
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Update test plan information.
    
    Supports partial updates of:
    - Basic metadata (name, description)
    - Status changes
    - Configuration updates
    - Tag management
    """
    # Rate limiting
    check_rate_limit(current_user, limit=50)  # 50 updates per minute
    
    try:
        # Mock update - in real implementation, update database
        updated_plan = TestPlanResponse(
            id=test_plan_id,
            name=update_data.name or "Updated Test Plan",
            description=update_data.description,
            test_type="E2E",
            status=update_data.status or "active",
            config=update_data.config or {},
            tags=update_data.tags or [],
            test_cases_count=25,
            created_by=current_user,
            updated_by=current_user,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        return updated_plan
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update test plan: {str(e)}"
        )


@router.delete("/{test_plan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_test_plan(
    test_plan_id: str,
    soft_delete: bool = Query(True, description="Perform soft delete instead of permanent deletion"),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Delete test plan (soft delete by default).
    
    Soft delete preserves the plan for audit purposes while
    removing it from active use. Hard delete permanently
    removes all associated data.
    """
    try:
        # Mock deletion - in real implementation, update or delete database record
        # If soft_delete: set deleted_at timestamp
        # If hard delete: remove record and cascade delete test cases
        pass
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete test plan: {str(e)}"
        )


@router.post("/{test_plan_id}/test-cases", response_model=TestCaseResponse, status_code=status.HTTP_201_CREATED)
async def add_test_case_to_plan(
    test_plan_id: str,
    test_case_data: TestCaseCreate,
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Add a new test case to existing test plan.
    
    Creates a comprehensive test case with:
    - Detailed step-by-step instructions
    - Expected results validation
    - Priority and duration estimates
    - Automation capability flags
    """
    # Rate limiting
    check_rate_limit(current_user, limit=100)  # 100 test cases per minute
    
    # Input validation
    validate_input_size(test_case_data.dict(), max_size=100000)  # 100KB limit
    
    try:
        test_case_id = str(uuid.uuid4())
        
        # Mock test case creation
        test_case = TestCaseResponse(
            id=test_case_id,
            name=test_case_data.name,
            description=test_case_data.description,
            priority=test_case_data.priority,
            estimated_duration=test_case_data.estimated_duration,
            preconditions=test_case_data.preconditions,
            steps=test_case_data.steps,
            expected_results=test_case_data.expected_results,
            tags=test_case_data.tags,
            is_automated=test_case_data.is_automated,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        return test_case
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add test case: {str(e)}"
        )


@router.post("/{test_plan_id}/clone", response_model=TestPlanResponse, status_code=status.HTTP_201_CREATED)
async def clone_test_plan(
    test_plan_id: str,
    new_name: str = Query(..., min_length=1, max_length=255),
    include_test_cases: bool = Query(True, description="Include test cases in cloned plan"),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Clone existing test plan with optional test cases.
    
    Creates a complete copy of the test plan including:
    - All metadata and configuration
    - Optionally all test cases
    - Updated creation timestamps
    - New ownership assignment
    """
    try:
        cloned_plan_id = str(uuid.uuid4())
        
        # Mock cloning - in real implementation, duplicate database records
        cloned_plan = TestPlanResponse(
            id=cloned_plan_id,
            name=new_name,
            description="Cloned from original test plan",
            test_type="E2E",
            status="draft",
            config={"parallel_execution": True, "max_workers": 5},
            tags=["cloned"],
            test_cases_count=25 if include_test_cases else 0,
            created_by=current_user,
            updated_by=None,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        return cloned_plan
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clone test plan: {str(e)}"
        )
