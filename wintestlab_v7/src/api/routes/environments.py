"""
WinTestLab v7.0 - Environment Management Routes
Test environment management endpoints
"""

import logging
import json
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query

from ..models.requests import EnvironmentCreate, EnvironmentUpdate
from ..models.responses import StandardResponse, EnvironmentResponse
from ..dependencies import (
    get_database,
    get_current_authenticated_user,
    get_pagination_params,
    PaginationParams,
)
from ...database import DatabaseManager
from ...database.models import User, Environment

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=StandardResponse, summary="List Environments")
async def list_environments(
    environment_type: Optional[str] = Query(None, description="Filter by environment type"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    List test environments with optional filtering and pagination.
    """
    try:
        # Build query with filters
        base_query = "SELECT * FROM environments WHERE 1=1"
        params = []
        
        if environment_type:
            base_query += " AND type = ?"
            params.append(environment_type)
            
        if is_active is not None:
            base_query += " AND is_active = ?"
            params.append(1 if is_active else 0)
        
        # Add ordering
        base_query += " ORDER BY is_default DESC, name ASC"
        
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
        environments = []
        for row in rows:
            env = Environment.from_row(row)
            env_response = EnvironmentResponse(
                id=env.id,
                name=env.name,
                description=env.description,
                environment_type=env.environment_type,
                base_url=env.base_url,
                config=env.config,
                variables=env.variables,
                browser_config=env.browser_config,
                api_endpoints=env.api_endpoints,
                is_active=env.is_active,
                is_default=env.is_default,
                created_by=env.created_by,
                created_at=env.created_at.isoformat() if env.created_at else None,
                updated_at=env.updated_at.isoformat() if env.updated_at else None
            )
            environments.append(env_response.dict())
        
        # Calculate pagination info
        total_pages = (total_count + pagination.limit - 1) // pagination.limit
        
        response_data = {
            "items": environments,
            "total": total_count,
            "page": pagination.page,
            "pages": total_pages,
            "limit": pagination.limit,
        }
        
        return StandardResponse(success=True, data=response_data)
        
    except Exception as e:
        logger.error(f"List environments error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve environments"
        )


@router.post("", response_model=StandardResponse, status_code=201, summary="Create Environment")
async def create_environment(
    environment_data: EnvironmentCreate,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Create a new test environment.
    """
    try:
        # Check if name already exists
        check_query = "SELECT id FROM environments WHERE name = ?"
        existing = await db.execute_query(check_query, [environment_data.name], fetch_all=False)
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Environment name already exists"
            )
        
        # If setting as default, unset current default
        if environment_data.is_default:
            update_default_query = "UPDATE environments SET is_default = 0 WHERE is_default = 1"
            await db.execute_query(update_default_query, [], fetch_all=False)
        
        # Create environment object
        environment = Environment(
            name=environment_data.name,
            description=environment_data.description,
            environment_type=environment_data.environment_type,
            base_url=environment_data.base_url,
            config=environment_data.config,
            variables=environment_data.variables,
            browser_config=environment_data.browser_config,
            api_endpoints=environment_data.api_endpoints,
            is_active=True,
            is_default=environment_data.is_default,
            created_by=current_user.id,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Insert into database
        insert_query = """
            INSERT INTO environments (
                name, description, type, base_url, config, variables, 
                browser_config, api_endpoints, is_active, is_default, 
                created_by, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        params = [
            environment.name,
            environment.description,
            environment.environment_type,
            environment.base_url,
            json.dumps(environment.config),
            json.dumps(environment.variables),
            json.dumps(environment.browser_config),
            json.dumps(environment.api_endpoints),
            1 if environment.is_active else 0,
            1 if environment.is_default else 0,
            environment.created_by,
            environment.created_at.isoformat(),
            environment.updated_at.isoformat()
        ]
        
        result = await db.execute_query(insert_query, params, fetch_all=False)
        environment.id = result
        
        # Prepare response
        env_response = EnvironmentResponse(
            id=environment.id,
            name=environment.name,
            description=environment.description,
            environment_type=environment.environment_type,
            base_url=environment.base_url,
            config=environment.config,
            variables=environment.variables,
            browser_config=environment.browser_config,
            api_endpoints=environment.api_endpoints,
            is_active=environment.is_active,
            is_default=environment.is_default,
            created_by=environment.created_by,
            created_at=environment.created_at.isoformat(),
            updated_at=environment.updated_at.isoformat()
        )
        
        logger.info(f"Environment {environment.name} created by user {current_user.username}")
        
        return StandardResponse(success=True, data=env_response.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create environment error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create environment"
        )


@router.get("/{environment_id}", response_model=StandardResponse, summary="Get Environment")
async def get_environment(
    environment_id: int,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Get environment details by ID.
    """
    try:
        query = "SELECT * FROM environments WHERE id = ?"
        row = await db.execute_query(query, [environment_id], fetch_all=False)
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Environment not found"
            )
        
        environment = Environment.from_row(row)
        
        env_response = EnvironmentResponse(
            id=environment.id,
            name=environment.name,
            description=environment.description,
            environment_type=environment.environment_type,
            base_url=environment.base_url,
            config=environment.config,
            variables=environment.variables,
            browser_config=environment.browser_config,
            api_endpoints=environment.api_endpoints,
            is_active=environment.is_active,
            is_default=environment.is_default,
            created_by=environment.created_by,
            created_at=environment.created_at.isoformat() if environment.created_at else None,
            updated_at=environment.updated_at.isoformat() if environment.updated_at else None
        )
        
        return StandardResponse(success=True, data=env_response.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get environment error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve environment"
        )


@router.put("/{environment_id}", response_model=StandardResponse, summary="Update Environment")
async def update_environment(
    environment_id: int,
    environment_data: EnvironmentUpdate,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Update environment details.
    """
    try:
        # Check if environment exists
        check_query = "SELECT * FROM environments WHERE id = ?"
        row = await db.execute_query(check_query, [environment_id], fetch_all=False)
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Environment not found"
            )
        
        # Check name uniqueness if updating name
        if environment_data.name:
            name_check_query = "SELECT id FROM environments WHERE name = ? AND id != ?"
            existing_name = await db.execute_query(
                name_check_query, 
                [environment_data.name, environment_id], 
                fetch_all=False
            )
            
            if existing_name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Environment name already exists"
                )
        
        # If setting as default, unset current default
        if environment_data.is_default:
            update_default_query = "UPDATE environments SET is_default = 0 WHERE is_default = 1 AND id != ?"
            await db.execute_query(update_default_query, [environment_id], fetch_all=False)
        
        # Build update query
        update_fields = []
        params = []
        
        if environment_data.name is not None:
            update_fields.append("name = ?")
            params.append(environment_data.name)
        
        if environment_data.description is not None:
            update_fields.append("description = ?")
            params.append(environment_data.description)
        
        if environment_data.environment_type is not None:
            update_fields.append("type = ?")
            params.append(environment_data.environment_type)
        
        if environment_data.base_url is not None:
            update_fields.append("base_url = ?")
            params.append(environment_data.base_url)
        
        if environment_data.config is not None:
            update_fields.append("config = ?")
            params.append(json.dumps(environment_data.config))
        
        if environment_data.variables is not None:
            update_fields.append("variables = ?")
            params.append(json.dumps(environment_data.variables))
        
        if environment_data.browser_config is not None:
            update_fields.append("browser_config = ?")
            params.append(json.dumps(environment_data.browser_config))
        
        if environment_data.api_endpoints is not None:
            update_fields.append("api_endpoints = ?")
            params.append(json.dumps(environment_data.api_endpoints))
        
        if environment_data.is_active is not None:
            update_fields.append("is_active = ?")
            params.append(1 if environment_data.is_active else 0)
        
        if environment_data.is_default is not None:
            update_fields.append("is_default = ?")
            params.append(1 if environment_data.is_default else 0)
        
        # Always update timestamp
        update_fields.append("updated_at = ?")
        params.append(datetime.now().isoformat())
        
        # Add ID for WHERE clause
        params.append(environment_id)
        
        if not update_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields provided for update"
            )
        
        # Execute update
        update_query = f"UPDATE environments SET {', '.join(update_fields)} WHERE id = ?"
        await db.execute_query(update_query, params, fetch_all=False)
        
        # Get updated environment
        updated_row = await db.execute_query(check_query, [environment_id], fetch_all=False)
        environment = Environment.from_row(updated_row)
        
        env_response = EnvironmentResponse(
            id=environment.id,
            name=environment.name,
            description=environment.description,
            environment_type=environment.environment_type,
            base_url=environment.base_url,
            config=environment.config,
            variables=environment.variables,
            browser_config=environment.browser_config,
            api_endpoints=environment.api_endpoints,
            is_active=environment.is_active,
            is_default=environment.is_default,
            created_by=environment.created_by,
            created_at=environment.created_at.isoformat() if environment.created_at else None,
            updated_at=environment.updated_at.isoformat() if environment.updated_at else None
        )
        
        logger.info(f"Environment {environment_id} updated by user {current_user.username}")
        
        return StandardResponse(success=True, data=env_response.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update environment error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update environment"
        )


@router.delete("/{environment_id}", status_code=204, summary="Delete Environment")
async def delete_environment(
    environment_id: int,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Delete an environment (soft delete by setting is_active=false).
    """
    try:
        # Check if environment exists
        check_query = "SELECT * FROM environments WHERE id = ?"
        row = await db.execute_query(check_query, [environment_id], fetch_all=False)
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Environment not found"
            )
        
        environment = Environment.from_row(row)
        
        # Check if it's the default environment
        if environment.is_default:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete the default environment"
            )
        
        # Check if environment is in use (has test executions)
        usage_query = "SELECT COUNT(*) as count FROM test_executions WHERE environment_id = ?"
        usage_result = await db.execute_query(usage_query, [environment_id], fetch_all=False)
        
        if usage_result and usage_result[0] > 0:
            # Soft delete - set as inactive
            update_query = "UPDATE environments SET is_active = 0, updated_at = ? WHERE id = ?"
            await db.execute_query(
                update_query, 
                [datetime.now().isoformat(), environment_id], 
                fetch_all=False
            )
            
            logger.info(f"Environment {environment_id} soft deleted (deactivated) by user {current_user.username}")
        else:
            # Hard delete - no executions reference it
            delete_query = "DELETE FROM environments WHERE id = ?"
            await db.execute_query(delete_query, [environment_id], fetch_all=False)
            
            logger.info(f"Environment {environment_id} hard deleted by user {current_user.username}")
        
        return None  # 204 No Content
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete environment error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete environment"
        )


@router.post("/{environment_id}/set-default", response_model=StandardResponse, summary="Set Default Environment")
async def set_default_environment(
    environment_id: int,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Set an environment as the default environment.
    """
    try:
        # Check if environment exists and is active
        check_query = "SELECT * FROM environments WHERE id = ? AND is_active = 1"
        row = await db.execute_query(check_query, [environment_id], fetch_all=False)
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Environment not found or inactive"
            )
        
        # Unset current default
        unset_query = "UPDATE environments SET is_default = 0 WHERE is_default = 1"
        await db.execute_query(unset_query, [], fetch_all=False)
        
        # Set new default
        set_query = "UPDATE environments SET is_default = 1, updated_at = ? WHERE id = ?"
        await db.execute_query(
            set_query, 
            [datetime.now().isoformat(), environment_id], 
            fetch_all=False
        )
        
        # Get updated environment
        updated_row = await db.execute_query(check_query, [environment_id], fetch_all=False)
        environment = Environment.from_row(updated_row)
        
        env_response = EnvironmentResponse(
            id=environment.id,
            name=environment.name,
            description=environment.description,
            environment_type=environment.environment_type,
            base_url=environment.base_url,
            config=environment.config,
            variables=environment.variables,
            browser_config=environment.browser_config,
            api_endpoints=environment.api_endpoints,
            is_active=environment.is_active,
            is_default=environment.is_default,
            created_by=environment.created_by,
            created_at=environment.created_at.isoformat() if environment.created_at else None,
            updated_at=environment.updated_at.isoformat() if environment.updated_at else None
        )
        
        logger.info(f"Environment {environment_id} set as default by user {current_user.username}")
        
        return StandardResponse(success=True, data=env_response.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Set default environment error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to set default environment"
        )


@router.get("/default/current", response_model=StandardResponse, summary="Get Default Environment")
async def get_default_environment(
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Get the current default environment.
    """
    try:
        query = "SELECT * FROM environments WHERE is_default = 1 AND is_active = 1"
        row = await db.execute_query(query, [], fetch_all=False)
        
        if not row:
            # No default environment found, get the first active one
            fallback_query = "SELECT * FROM environments WHERE is_active = 1 ORDER BY created_at ASC LIMIT 1"
            row = await db.execute_query(fallback_query, [], fetch_all=False)
            
            if not row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No active environments found"
                )
        
        environment = Environment.from_row(row)
        
        env_response = EnvironmentResponse(
            id=environment.id,
            name=environment.name,
            description=environment.description,
            environment_type=environment.environment_type,
            base_url=environment.base_url,
            config=environment.config,
            variables=environment.variables,
            browser_config=environment.browser_config,
            api_endpoints=environment.api_endpoints,
            is_active=environment.is_active,
            is_default=environment.is_default,
            created_by=environment.created_by,
            created_at=environment.created_at.isoformat() if environment.created_at else None,
            updated_at=environment.updated_at.isoformat() if environment.updated_at else None
        )
        
        return StandardResponse(success=True, data=env_response.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get default environment error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve default environment"
        )