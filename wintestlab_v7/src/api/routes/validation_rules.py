"""
WinTestLab v7.0 - Validation Rules Routes
Validation rules management and execution endpoints
"""

import logging
import json
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query

from ..models.requests import (
    ValidationRuleCreate, 
    ValidationRuleUpdate, 
    ValidationRuleTemplate,
    ValidationRuleExecute
)
from ..models.responses import (
    StandardResponse, 
    ValidationRuleResponse,
    ValidationRuleExecutionResult,
    ValidationRuleExecutionResponse,
    ValidationRuleStatsResponse
)
from ..dependencies import (
    get_database,
    get_current_authenticated_user,
    get_pagination_params,
    PaginationParams,
)
from ...database import DatabaseManager
from ...database.models import (
    User, 
    ValidationRule, 
    ValidationRuleType, 
    ValidationRuleCategory,
    FailureAction,
    FailureSeverity
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=StandardResponse, summary="List Validation Rules")
async def list_validation_rules(
    rule_type: Optional[str] = Query(None, description="Filter by rule type"),
    category: Optional[str] = Query(None, description="Filter by category"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    is_template: Optional[bool] = Query(None, description="Filter by template status"),
    search: Optional[str] = Query(None, description="Search in name and description"),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    List validation rules with optional filtering and pagination.
    Uses the database view for optimized queries.
    """
    try:
        # Build query with filters using the view for better performance
        base_query = "SELECT * FROM active_validation_rules WHERE 1=1"
        params = []
        
        if rule_type:
            base_query += " AND rule_type = ?"
            params.append(rule_type)
            
        if category:
            base_query += " AND category = ?"
            params.append(category)
            
        if is_active is not None:
            base_query += " AND is_active = ?"
            params.append(1 if is_active else 0)
            
        if is_template is not None:
            base_query += " AND is_template = ?"
            params.append(1 if is_template else 0)
            
        if search:
            base_query += " AND (name LIKE ? OR description LIKE ?)"
            search_term = f"%{search}%"
            params.extend([search_term, search_term])
        
        # Add ordering by usage and success rate
        base_query += " ORDER BY usage_count DESC, success_rate DESC, name ASC"
        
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
        rules = []
        for row in rows:
            rule = ValidationRule.from_row(row)
            rule_response = ValidationRuleResponse(
                id=rule.id,
                name=rule.name,
                description=rule.description,
                rule_type=rule.rule_type.value,
                category=rule.category.value,
                selector=rule.selector,
                validation_logic=rule.validation_logic,
                expected_value=rule.expected_value,
                threshold_config=rule.threshold_config,
                is_template=rule.is_template,
                template_variables=rule.template_variables,
                parent_template_id=rule.parent_template_id,
                custom_validator_code=rule.custom_validator_code,
                validation_function=rule.validation_function,
                is_active=rule.is_active,
                retry_count=rule.retry_count,
                timeout_seconds=rule.timeout_seconds,
                execution_order=rule.execution_order,
                failure_action=rule.failure_action.value,
                failure_severity=rule.failure_severity.value,
                usage_count=rule.usage_count,
                last_used_at=rule.last_used_at.isoformat() if rule.last_used_at else None,
                success_rate=rule.success_rate,
                created_by=rule.created_by,
                updated_by=rule.updated_by,
                created_at=rule.created_at.isoformat() if rule.created_at else None,
                updated_at=rule.updated_at.isoformat() if rule.updated_at else None
            )
            rules.append(rule_response.dict())
        
        # Calculate pagination info
        total_pages = (total_count + pagination.limit - 1) // pagination.limit
        
        response_data = {
            "items": rules,
            "total": total_count,
            "page": pagination.page,
            "pages": total_pages,
            "limit": pagination.limit,
        }
        
        return StandardResponse(success=True, data=response_data)
        
    except Exception as e:
        logger.error(f"List validation rules error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve validation rules"
        )


@router.post("", response_model=StandardResponse, status_code=201, summary="Create Validation Rule")
async def create_validation_rule(
    rule_data: ValidationRuleCreate,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Create a new validation rule.
    """
    try:
        # Check if name already exists
        check_query = "SELECT id FROM validation_rules WHERE name = ?"
        existing = await db.execute_query(check_query, [rule_data.name], fetch_all=False)
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Validation rule name already exists"
            )
        
        # Create validation rule object
        rule = ValidationRule(
            name=rule_data.name,
            description=rule_data.description,
            rule_type=ValidationRuleType(rule_data.rule_type),
            category=ValidationRuleCategory(rule_data.category),
            selector=rule_data.selector,
            validation_logic=rule_data.validation_logic,
            expected_value=rule_data.expected_value,
            threshold_config=rule_data.threshold_config,
            is_template=rule_data.is_template,
            template_variables=rule_data.template_variables,
            custom_validator_code=rule_data.custom_validator_code,
            validation_function=rule_data.validation_function,
            is_active=True,
            retry_count=rule_data.retry_count,
            timeout_seconds=rule_data.timeout_seconds,
            execution_order=rule_data.execution_order,
            failure_action=FailureAction(rule_data.failure_action),
            failure_severity=FailureSeverity(rule_data.failure_severity),
            usage_count=0,
            success_rate=0.0,
            created_by=current_user.id,
            updated_by=current_user.id,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Insert into database
        insert_query = """
            INSERT INTO validation_rules (
                name, description, rule_type, category, selector, validation_logic,
                expected_value, threshold_config, is_template, template_variables,
                parent_template_id, custom_validator_code, validation_function,
                is_active, retry_count, timeout_seconds, execution_order,
                failure_action, failure_severity, usage_count, success_rate,
                created_by, updated_by, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        params = [
            rule.name, rule.description, rule.rule_type.value, rule.category.value,
            rule.selector, json.dumps(rule.validation_logic), rule.expected_value,
            json.dumps(rule.threshold_config), 1 if rule.is_template else 0,
            json.dumps(rule.template_variables), rule.parent_template_id,
            rule.custom_validator_code, rule.validation_function,
            1 if rule.is_active else 0, rule.retry_count, rule.timeout_seconds,
            rule.execution_order, rule.failure_action.value, rule.failure_severity.value,
            rule.usage_count, rule.success_rate, rule.created_by, rule.updated_by,
            rule.created_at.isoformat(), rule.updated_at.isoformat()
        ]
        
        result = await db.execute_query(insert_query, params, fetch_all=False)
        rule.id = result
        
        # Prepare response
        rule_response = ValidationRuleResponse(
            id=rule.id,
            name=rule.name,
            description=rule.description,
            rule_type=rule.rule_type.value,
            category=rule.category.value,
            selector=rule.selector,
            validation_logic=rule.validation_logic,
            expected_value=rule.expected_value,
            threshold_config=rule.threshold_config,
            is_template=rule.is_template,
            template_variables=rule.template_variables,
            parent_template_id=rule.parent_template_id,
            custom_validator_code=rule.custom_validator_code,
            validation_function=rule.validation_function,
            is_active=rule.is_active,
            retry_count=rule.retry_count,
            timeout_seconds=rule.timeout_seconds,
            execution_order=rule.execution_order,
            failure_action=rule.failure_action.value,
            failure_severity=rule.failure_severity.value,
            usage_count=rule.usage_count,
            last_used_at=None,
            success_rate=rule.success_rate,
            created_by=rule.created_by,
            updated_by=rule.updated_by,
            created_at=rule.created_at.isoformat(),
            updated_at=rule.updated_at.isoformat()
        )
        
        logger.info(f"Validation rule {rule.name} created by user {current_user.username}")
        
        return StandardResponse(success=True, data=rule_response.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create validation rule error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create validation rule"
        )


@router.get("/{rule_id}", response_model=StandardResponse, summary="Get Validation Rule")
async def get_validation_rule(
    rule_id: int,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Get validation rule details by ID.
    """
    try:
        query = "SELECT * FROM validation_rules WHERE id = ?"
        row = await db.execute_query(query, [rule_id], fetch_all=False)
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Validation rule not found"
            )
        
        rule = ValidationRule.from_row(row)
        
        rule_response = ValidationRuleResponse(
            id=rule.id,
            name=rule.name,
            description=rule.description,
            rule_type=rule.rule_type.value,
            category=rule.category.value,
            selector=rule.selector,
            validation_logic=rule.validation_logic,
            expected_value=rule.expected_value,
            threshold_config=rule.threshold_config,
            is_template=rule.is_template,
            template_variables=rule.template_variables,
            parent_template_id=rule.parent_template_id,
            custom_validator_code=rule.custom_validator_code,
            validation_function=rule.validation_function,
            is_active=rule.is_active,
            retry_count=rule.retry_count,
            timeout_seconds=rule.timeout_seconds,
            execution_order=rule.execution_order,
            failure_action=rule.failure_action.value,
            failure_severity=rule.failure_severity.value,
            usage_count=rule.usage_count,
            last_used_at=rule.last_used_at.isoformat() if rule.last_used_at else None,
            success_rate=rule.success_rate,
            created_by=rule.created_by,
            updated_by=rule.updated_by,
            created_at=rule.created_at.isoformat() if rule.created_at else None,
            updated_at=rule.updated_at.isoformat() if rule.updated_at else None
        )
        
        return StandardResponse(success=True, data=rule_response.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get validation rule error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve validation rule"
        )


@router.put("/{rule_id}", response_model=StandardResponse, summary="Update Validation Rule")
async def update_validation_rule(
    rule_id: int,
    rule_data: ValidationRuleUpdate,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Update validation rule details.
    """
    try:
        # Check if rule exists
        check_query = "SELECT * FROM validation_rules WHERE id = ?"
        row = await db.execute_query(check_query, [rule_id], fetch_all=False)
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Validation rule not found"
            )
        
        # Check name uniqueness if updating name
        if rule_data.name:
            name_check_query = "SELECT id FROM validation_rules WHERE name = ? AND id != ?"
            existing_name = await db.execute_query(
                name_check_query, 
                [rule_data.name, rule_id], 
                fetch_all=False
            )
            
            if existing_name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Validation rule name already exists"
                )
        
        # Build update query
        update_fields = []
        params = []
        
        if rule_data.name is not None:
            update_fields.append("name = ?")
            params.append(rule_data.name)
        
        if rule_data.description is not None:
            update_fields.append("description = ?")
            params.append(rule_data.description)
        
        if rule_data.rule_type is not None:
            update_fields.append("rule_type = ?")
            params.append(rule_data.rule_type)
        
        if rule_data.category is not None:
            update_fields.append("category = ?")
            params.append(rule_data.category)
        
        if rule_data.selector is not None:
            update_fields.append("selector = ?")
            params.append(rule_data.selector)
        
        if rule_data.validation_logic is not None:
            update_fields.append("validation_logic = ?")
            params.append(json.dumps(rule_data.validation_logic))
        
        if rule_data.expected_value is not None:
            update_fields.append("expected_value = ?")
            params.append(rule_data.expected_value)
        
        if rule_data.threshold_config is not None:
            update_fields.append("threshold_config = ?")
            params.append(json.dumps(rule_data.threshold_config))
        
        if rule_data.custom_validator_code is not None:
            update_fields.append("custom_validator_code = ?")
            params.append(rule_data.custom_validator_code)
        
        if rule_data.validation_function is not None:
            update_fields.append("validation_function = ?")
            params.append(rule_data.validation_function)
        
        if rule_data.is_active is not None:
            update_fields.append("is_active = ?")
            params.append(1 if rule_data.is_active else 0)
        
        if rule_data.retry_count is not None:
            update_fields.append("retry_count = ?")
            params.append(rule_data.retry_count)
        
        if rule_data.timeout_seconds is not None:
            update_fields.append("timeout_seconds = ?")
            params.append(rule_data.timeout_seconds)
        
        if rule_data.execution_order is not None:
            update_fields.append("execution_order = ?")
            params.append(rule_data.execution_order)
        
        if rule_data.failure_action is not None:
            update_fields.append("failure_action = ?")
            params.append(rule_data.failure_action)
        
        if rule_data.failure_severity is not None:
            update_fields.append("failure_severity = ?")
            params.append(rule_data.failure_severity)
        
        # Always update timestamp and updated_by
        update_fields.append("updated_by = ?")
        params.append(current_user.id)
        
        update_fields.append("updated_at = ?")
        params.append(datetime.now().isoformat())
        
        # Add ID for WHERE clause
        params.append(rule_id)
        
        if len(update_fields) <= 2:  # Only timestamp and updated_by
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields provided for update"
            )
        
        # Execute update
        update_query = f"UPDATE validation_rules SET {', '.join(update_fields)} WHERE id = ?"
        await db.execute_query(update_query, params, fetch_all=False)
        
        # Get updated rule
        updated_row = await db.execute_query(check_query, [rule_id], fetch_all=False)
        rule = ValidationRule.from_row(updated_row)
        
        rule_response = ValidationRuleResponse(
            id=rule.id,
            name=rule.name,
            description=rule.description,
            rule_type=rule.rule_type.value,
            category=rule.category.value,
            selector=rule.selector,
            validation_logic=rule.validation_logic,
            expected_value=rule.expected_value,
            threshold_config=rule.threshold_config,
            is_template=rule.is_template,
            template_variables=rule.template_variables,
            parent_template_id=rule.parent_template_id,
            custom_validator_code=rule.custom_validator_code,
            validation_function=rule.validation_function,
            is_active=rule.is_active,
            retry_count=rule.retry_count,
            timeout_seconds=rule.timeout_seconds,
            execution_order=rule.execution_order,
            failure_action=rule.failure_action.value,
            failure_severity=rule.failure_severity.value,
            usage_count=rule.usage_count,
            last_used_at=rule.last_used_at.isoformat() if rule.last_used_at else None,
            success_rate=rule.success_rate,
            created_by=rule.created_by,
            updated_by=rule.updated_by,
            created_at=rule.created_at.isoformat() if rule.created_at else None,
            updated_at=rule.updated_at.isoformat() if rule.updated_at else None
        )
        
        logger.info(f"Validation rule {rule_id} updated by user {current_user.username}")
        
        return StandardResponse(success=True, data=rule_response.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update validation rule error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update validation rule"
        )


@router.delete("/{rule_id}", status_code=204, summary="Delete Validation Rule")
async def delete_validation_rule(
    rule_id: int,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Delete a validation rule (soft delete by setting is_active=false).
    """
    try:
        # Check if rule exists
        check_query = "SELECT * FROM validation_rules WHERE id = ?"
        row = await db.execute_query(check_query, [rule_id], fetch_all=False)
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Validation rule not found"
            )
        
        rule = ValidationRule.from_row(row)
        
        # Check if it's a template with children
        if rule.is_template:
            children_query = "SELECT COUNT(*) as count FROM validation_rules WHERE parent_template_id = ?"
            children_result = await db.execute_query(children_query, [rule_id], fetch_all=False)
            
            if children_result and children_result[0] > 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot delete template rule that has dependent instances"
                )
        
        # Soft delete - set as inactive
        update_query = "UPDATE validation_rules SET is_active = 0, updated_by = ?, updated_at = ? WHERE id = ?"
        await db.execute_query(
            update_query, 
            [current_user.id, datetime.now().isoformat(), rule_id], 
            fetch_all=False
        )
        
        logger.info(f"Validation rule {rule_id} soft deleted by user {current_user.username}")
        
        return None  # 204 No Content
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete validation rule error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete validation rule"
        )


@router.get("/templates/list", response_model=StandardResponse, summary="List Rule Templates")
async def list_rule_templates(
    rule_type: Optional[str] = Query(None, description="Filter by rule type"),
    category: Optional[str] = Query(None, description="Filter by category"),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    List validation rule templates.
    """
    try:
        # Build query with filters
        base_query = "SELECT * FROM validation_rules WHERE is_template = 1 AND is_active = 1"
        params = []
        
        if rule_type:
            base_query += " AND rule_type = ?"
            params.append(rule_type)
            
        if category:
            base_query += " AND category = ?"
            params.append(category)
        
        # Add ordering
        base_query += " ORDER BY usage_count DESC, name ASC"
        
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
        templates = []
        for row in rows:
            rule = ValidationRule.from_row(row)
            rule_response = ValidationRuleResponse(
                id=rule.id,
                name=rule.name,
                description=rule.description,
                rule_type=rule.rule_type.value,
                category=rule.category.value,
                selector=rule.selector,
                validation_logic=rule.validation_logic,
                expected_value=rule.expected_value,
                threshold_config=rule.threshold_config,
                is_template=rule.is_template,
                template_variables=rule.template_variables,
                parent_template_id=rule.parent_template_id,
                custom_validator_code=rule.custom_validator_code,
                validation_function=rule.validation_function,
                is_active=rule.is_active,
                retry_count=rule.retry_count,
                timeout_seconds=rule.timeout_seconds,
                execution_order=rule.execution_order,
                failure_action=rule.failure_action.value,
                failure_severity=rule.failure_severity.value,
                usage_count=rule.usage_count,
                last_used_at=rule.last_used_at.isoformat() if rule.last_used_at else None,
                success_rate=rule.success_rate,
                created_by=rule.created_by,
                updated_by=rule.updated_by,
                created_at=rule.created_at.isoformat() if rule.created_at else None,
                updated_at=rule.updated_at.isoformat() if rule.updated_at else None
            )
            templates.append(rule_response.dict())
        
        # Calculate pagination info
        total_pages = (total_count + pagination.limit - 1) // pagination.limit
        
        response_data = {
            "items": templates,
            "total": total_count,
            "page": pagination.page,
            "pages": total_pages,
            "limit": pagination.limit,
        }
        
        return StandardResponse(success=True, data=response_data)
        
    except Exception as e:
        logger.error(f"List rule templates error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve rule templates"
        )


@router.post("/templates/{template_id}/instantiate", response_model=StandardResponse, summary="Create Rule from Template")
async def create_rule_from_template(
    template_id: int,
    template_data: ValidationRuleTemplate,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Create a validation rule instance from a template.
    """
    try:
        # Get template rule
        template_query = "SELECT * FROM validation_rules WHERE id = ? AND is_template = 1 AND is_active = 1"
        template_row = await db.execute_query(template_query, [template_id], fetch_all=False)
        
        if not template_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template rule not found"
            )
        
        template_rule = ValidationRule.from_row(template_row)
        
        # Check if name already exists
        check_query = "SELECT id FROM validation_rules WHERE name = ?"
        existing = await db.execute_query(check_query, [template_data.name], fetch_all=False)
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Validation rule name already exists"
            )
        
        # Replace template variables in validation logic
        validation_logic = template_rule.validation_logic.copy()
        for variable, value in template_data.variable_values.items():
            # Replace in JSON structure (simplified - real implementation would be more robust)
            validation_logic_str = json.dumps(validation_logic)
            validation_logic_str = validation_logic_str.replace(f"{{{{{variable}}}}}", value)
            validation_logic = json.loads(validation_logic_str)
        
        # Create new rule instance
        new_rule = ValidationRule(
            name=template_data.name,
            description=template_data.description or template_rule.description,
            rule_type=template_rule.rule_type,
            category=template_rule.category,
            selector=template_rule.selector,
            validation_logic=validation_logic,
            expected_value=template_rule.expected_value,
            threshold_config=template_rule.threshold_config,
            is_template=False,
            template_variables=[],
            parent_template_id=template_rule.id,
            custom_validator_code=template_rule.custom_validator_code,
            validation_function=template_rule.validation_function,
            is_active=True,
            retry_count=template_rule.retry_count,
            timeout_seconds=template_rule.timeout_seconds,
            execution_order=template_rule.execution_order,
            failure_action=template_rule.failure_action,
            failure_severity=template_rule.failure_severity,
            usage_count=0,
            success_rate=0.0,
            created_by=current_user.id,
            updated_by=current_user.id,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Insert into database
        insert_query = """
            INSERT INTO validation_rules (
                name, description, rule_type, category, selector, validation_logic,
                expected_value, threshold_config, is_template, template_variables,
                parent_template_id, custom_validator_code, validation_function,
                is_active, retry_count, timeout_seconds, execution_order,
                failure_action, failure_severity, usage_count, success_rate,
                created_by, updated_by, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        params = [
            new_rule.name, new_rule.description, new_rule.rule_type.value, new_rule.category.value,
            new_rule.selector, json.dumps(new_rule.validation_logic), new_rule.expected_value,
            json.dumps(new_rule.threshold_config), 0, json.dumps([]),
            new_rule.parent_template_id, new_rule.custom_validator_code, new_rule.validation_function,
            1, new_rule.retry_count, new_rule.timeout_seconds,
            new_rule.execution_order, new_rule.failure_action.value, new_rule.failure_severity.value,
            new_rule.usage_count, new_rule.success_rate, new_rule.created_by, new_rule.updated_by,
            new_rule.created_at.isoformat(), new_rule.updated_at.isoformat()
        ]
        
        result = await db.execute_query(insert_query, params, fetch_all=False)
        new_rule.id = result
        
        # Increment template usage
        usage_query = "UPDATE validation_rules SET usage_count = usage_count + 1, last_used_at = ? WHERE id = ?"
        await db.execute_query(usage_query, [datetime.now().isoformat(), template_id], fetch_all=False)
        
        # Prepare response
        rule_response = ValidationRuleResponse(
            id=new_rule.id,
            name=new_rule.name,
            description=new_rule.description,
            rule_type=new_rule.rule_type.value,
            category=new_rule.category.value,
            selector=new_rule.selector,
            validation_logic=new_rule.validation_logic,
            expected_value=new_rule.expected_value,
            threshold_config=new_rule.threshold_config,
            is_template=new_rule.is_template,
            template_variables=new_rule.template_variables,
            parent_template_id=new_rule.parent_template_id,
            custom_validator_code=new_rule.custom_validator_code,
            validation_function=new_rule.validation_function,
            is_active=new_rule.is_active,
            retry_count=new_rule.retry_count,
            timeout_seconds=new_rule.timeout_seconds,
            execution_order=new_rule.execution_order,
            failure_action=new_rule.failure_action.value,
            failure_severity=new_rule.failure_severity.value,
            usage_count=new_rule.usage_count,
            last_used_at=None,
            success_rate=new_rule.success_rate,
            created_by=new_rule.created_by,
            updated_by=new_rule.updated_by,
            created_at=new_rule.created_at.isoformat(),
            updated_at=new_rule.updated_at.isoformat()
        )
        
        logger.info(f"Validation rule {new_rule.name} created from template {template_id} by user {current_user.username}")
        
        return StandardResponse(success=True, data=rule_response.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create rule from template error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create rule from template"
        )


@router.post("/execute", response_model=StandardResponse, summary="Execute Validation Rules")
async def execute_validation_rules(
    execution_data: ValidationRuleExecute,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Execute a set of validation rules and return results.
    """
    try:
        execution_id = f"exec_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{current_user.id}"
        start_time = datetime.now()
        
        # Get rules to execute
        rule_ids_str = ','.join(['?' for _ in execution_data.rule_ids])
        rules_query = f"SELECT * FROM validation_rules WHERE id IN ({rule_ids_str}) AND is_active = 1"
        rules_rows = await db.execute_query(rules_query, execution_data.rule_ids)
        
        if not rules_rows:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No active validation rules found for execution"
            )
        
        # Sort rules by execution order
        rules = [ValidationRule.from_row(row) for row in rules_rows]
        rules.sort(key=lambda r: r.execution_order)
        
        # Execute rules (simplified - real implementation would execute actual validations)
        results = []
        passed_count = 0
        failed_count = 0
        error_count = 0
        skipped_count = 0
        
        for rule in rules:
            rule_start = datetime.now()
            
            # Simulate rule execution - in production this would run actual validation logic
            try:
                # This is a simplified simulation - real implementation would:
                # 1. Parse validation_logic
                # 2. Execute the validation based on rule_type
                # 3. Compare actual vs expected results
                # 4. Handle retries based on retry_count
                # 5. Apply failure_action (continue, stop, etc.)
                
                import random
                execution_time = random.randint(50, 500)  # Simulate execution time
                success = random.random() > 0.2  # 80% success rate simulation
                
                if success:
                    status = "passed"
                    passed_count += 1
                else:
                    status = "failed"
                    failed_count += 1
                
                result = ValidationRuleExecutionResult(
                    rule_id=rule.id,
                    rule_name=rule.name,
                    status=status,
                    execution_time_ms=execution_time,
                    actual_value="simulated_actual" if not success else rule.expected_value,
                    expected_value=rule.expected_value,
                    error_message="Simulated validation failure" if not success else None,
                    retry_count=0,
                    context=execution_data.context
                )
                
                results.append(result)
                
                # Update rule usage statistics
                success_rate = (rule.usage_count * rule.success_rate + (1.0 if success else 0.0)) / (rule.usage_count + 1)
                usage_update_query = """
                    UPDATE validation_rules 
                    SET usage_count = usage_count + 1, 
                        last_used_at = ?, 
                        success_rate = ?
                    WHERE id = ?
                """
                await db.execute_query(
                    usage_update_query, 
                    [datetime.now().isoformat(), success_rate, rule.id], 
                    fetch_all=False
                )
                
            except Exception as e:
                error_count += 1
                result = ValidationRuleExecutionResult(
                    rule_id=rule.id,
                    rule_name=rule.name,
                    status="error",
                    execution_time_ms=0,
                    actual_value=None,
                    expected_value=rule.expected_value,
                    error_message=str(e),
                    retry_count=0,
                    context=execution_data.context
                )
                results.append(result)
        
        end_time = datetime.now()
        total_execution_time = int((end_time - start_time).total_seconds() * 1000)
        
        # Prepare response
        execution_response = ValidationRuleExecutionResponse(
            execution_id=execution_id,
            total_rules=len(rules),
            passed_rules=passed_count,
            failed_rules=failed_count,
            error_rules=error_count,
            skipped_rules=skipped_count,
            execution_time_ms=total_execution_time,
            results=[r.dict() for r in results],
            summary={
                "success_rate": passed_count / len(rules) if rules else 0,
                "average_execution_time_ms": total_execution_time / len(rules) if rules else 0,
                "context": execution_data.context
            }
        )
        
        logger.info(f"Validation rules executed by user {current_user.username}: {passed_count} passed, {failed_count} failed, {error_count} errors")
        
        return StandardResponse(success=True, data=execution_response.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Execute validation rules error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to execute validation rules"
        )


@router.get("/analytics/usage", response_model=StandardResponse, summary="Get Validation Rules Analytics")
async def get_validation_rules_analytics(
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Get validation rules usage analytics using the database view.
    """
    try:
        # Use the analytics view for optimized queries
        analytics_query = "SELECT * FROM validation_rules_analytics ORDER BY total_usage DESC"
        analytics_rows = await db.execute_query(analytics_query, [])
        
        # Get overall statistics
        overall_query = """
            SELECT 
                COUNT(*) as total_rules,
                COUNT(CASE WHEN is_active = 1 THEN 1 END) as active_rules,
                COUNT(CASE WHEN is_template = 1 THEN 1 END) as template_rules,
                AVG(success_rate) as avg_success_rate,
                SUM(usage_count) as total_usage
            FROM validation_rules
        """
        overall_row = await db.execute_query(overall_query, [], fetch_all=False)
        
        # Get most used rules
        most_used_query = """
            SELECT id, name, rule_type, usage_count, success_rate, last_used_at
            FROM validation_rules 
            WHERE usage_count > 0 
            ORDER BY usage_count DESC, success_rate DESC 
            LIMIT 10
        """
        most_used_rows = await db.execute_query(most_used_query, [])
        
        # Get recent activity
        recent_activity_query = """
            SELECT id, name, rule_type, last_used_at
            FROM validation_rules 
            WHERE last_used_at IS NOT NULL 
            ORDER BY last_used_at DESC 
            LIMIT 20
        """
        recent_activity_rows = await db.execute_query(recent_activity_query, [])
        
        # Prepare analytics response
        categories = {}
        rule_types = {}
        
        for row in analytics_rows:
            key = f"{row[1]} - {row[0]}"  # category - rule_type
            categories[row[1]] = categories.get(row[1], 0) + row[2]  # total_rules
            rule_types[row[0]] = rule_types.get(row[0], 0) + row[2]  # total_rules
        
        most_used_rules = [
            {
                "id": row[0],
                "name": row[1],
                "rule_type": row[2],
                "usage_count": row[3],
                "success_rate": row[4],
                "last_used_at": row[5]
            } for row in most_used_rows
        ]
        
        recent_activity = [
            {
                "id": row[0],
                "name": row[1],
                "rule_type": row[2],
                "last_used_at": row[3]
            } for row in recent_activity_rows
        ]
        
        analytics_response = {
            "total_rules": overall_row[0] if overall_row else 0,
            "active_rules": overall_row[1] if overall_row else 0,
            "template_rules": overall_row[2] if overall_row else 0,
            "average_success_rate": float(overall_row[3]) if overall_row and overall_row[3] else 0.0,
            "categories": categories,
            "rule_types": rule_types,
            "most_used_rules": most_used_rules,
            "recent_activity": recent_activity,
            "failure_analysis": {
                "common_failure_patterns": [],  # Would be populated with actual failure analysis
                "most_failing_rules": [],
                "improvement_suggestions": []
            }
        }
        
        return StandardResponse(success=True, data=analytics_response)
        
    except Exception as e:
        logger.error(f"Get validation rules analytics error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve validation rules analytics"
        )