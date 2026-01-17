"""
Plan DSL Parser for WinTestLab v6.0.9+
Parses and validates Plan DSL JSON into executable workflow structures
"""

import json
import jsonschema
import logging
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class FailureAction(Enum):
    """Actions to take when step fails"""
    STOP = "stop"
    CONTINUE = "continue"
    RETRY = "retry"
    INHERIT = "inherit"


@dataclass
class WorkflowStep:
    """Individual step in a workflow plan"""
    name: str
    action: str
    config: Dict[str, Any]
    timeout: int = 30000  # milliseconds
    on_failure: FailureAction = FailureAction.INHERIT
    retry_count: int = 0
    wait_before: int = 0  # milliseconds
    wait_after: int = 0   # milliseconds
    description: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert step to dictionary"""
        return {
            'name': self.name,
            'action': self.action,
            'config': self.config,
            'timeout': self.timeout,
            'on_failure': self.on_failure.value,
            'retry_count': self.retry_count,
            'wait_before': self.wait_before,
            'wait_after': self.wait_after,
            'description': self.description
        }


@dataclass
class WorkflowPlan:
    """Complete workflow plan with steps and configuration"""
    name: str
    description: str = ""
    variables: Dict[str, Any] = field(default_factory=dict)
    steps: List[WorkflowStep] = field(default_factory=list)
    on_failure: FailureAction = FailureAction.STOP
    timeout_minutes: int = 10
    max_retries: int = 0
    version: str = "1.0"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert plan to dictionary"""
        return {
            'name': self.name,
            'description': self.description,
            'variables': self.variables,
            'steps': [step.to_dict() for step in self.steps],
            'on_failure': self.on_failure.value,
            'timeout_minutes': self.timeout_minutes,
            'max_retries': self.max_retries,
            'version': self.version
        }


class PlanDSLParser:
    """Parse and validate Plan DSL JSON into executable workflow"""
    
    # Supported Plan DSL Actions
    SUPPORTED_ACTIONS = [
        # Navigation
        'navigate', 'reload', 'go_back', 'go_forward',
        
        # Interactions
        'click', 'double_click', 'right_click', 'type', 'press', 'hover',
        'drag_and_drop', 'scroll', 'focus', 'blur',
        
        # Waiting
        'wait_for_selector', 'wait_for_timeout', 'wait_for_function',
        'wait_for_load_state', 'wait_for_url', 'wait_for_text',
        
        # Capturing
        'screenshot', 'pdf', 'video_start', 'video_stop',
        
        # JavaScript
        'evaluate_js', 'evaluate_js_handle',
        
        # Assertions
        'assert_text', 'assert_element', 'assert_url', 'assert_title',
        'assert_attribute', 'assert_css', 'assert_js_result',
        
        # Form Interactions
        'fill', 'select_option', 'check', 'uncheck', 'upload_file',
        
        # Advanced
        'set_viewport', 'set_user_agent', 'add_cookie', 'clear_cookies',
        'set_extra_headers', 'intercept_request'
    ]
    
    # Plan DSL JSON Schema
    PLAN_SCHEMA = {
        "type": "object",
        "required": ["name", "steps"],
        "properties": {
            "name": {"type": "string", "minLength": 1},
            "description": {"type": "string"},
            "version": {"type": "string", "pattern": r"^\d+\.\d+(\.\d+)?$"},
            "variables": {"type": "object"},
            "timeout_minutes": {"type": "integer", "minimum": 1, "maximum": 60},
            "max_retries": {"type": "integer", "minimum": 0, "maximum": 5},
            "on_failure": {"type": "string", "enum": ["stop", "continue", "retry"]},
            "steps": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "required": ["action"],
                    "properties": {
                        "name": {"type": "string"},
                        "action": {"type": "string"},
                        "description": {"type": "string"},
                        "timeout": {"type": "integer", "minimum": 100, "maximum": 300000},
                        "retry_count": {"type": "integer", "minimum": 0, "maximum": 3},
                        "wait_before": {"type": "integer", "minimum": 0, "maximum": 10000},
                        "wait_after": {"type": "integer", "minimum": 0, "maximum": 10000},
                        "on_failure": {"type": "string", "enum": ["stop", "continue", "retry", "inherit"]},
                        "selector": {"type": "string"},
                        "text": {"type": "string"},
                        "url": {"type": "string"},
                        "value": {"type": ["string", "number", "boolean"]},
                        "options": {"type": "object"},
                        "script": {"type": "string"},
                        "expected": {"type": ["string", "number", "boolean", "object"]},
                        "screenshot_name": {"type": "string"}
                    }
                }
            }
        }
    }
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize parser with configuration"""
        self.config = config or {}
        self.logger = logging.getLogger('WinTestLab.PlanDSL')
        self.strict_validation = self.config.get('strict_validation', True)
        self.allow_custom_actions = self.config.get('allow_custom_actions', False)
        
    def parse_plan(self, plan_json: Union[str, Dict[str, Any]]) -> WorkflowPlan:
        """Parse plan JSON into structured workflow"""
        
        # Handle string JSON
        if isinstance(plan_json, str):
            try:
                plan_data = json.loads(plan_json)
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON in plan: {e}")
        else:
            plan_data = plan_json
        
        # Validate plan structure
        self.validate_plan_structure(plan_data)
        
        # Parse workflow plan
        workflow = WorkflowPlan(
            name=plan_data['name'],
            description=plan_data.get('description', ''),
            variables=plan_data.get('variables', {}),
            steps=[self.parse_step(step, i) for i, step in enumerate(plan_data['steps'])],
            on_failure=FailureAction(plan_data.get('on_failure', 'stop')),
            timeout_minutes=plan_data.get('timeout_minutes', 10),
            max_retries=plan_data.get('max_retries', 0),
            version=plan_data.get('version', '1.0')
        )
        
        # Validate step dependencies and references
        self.validate_step_dependencies(workflow)
        
        # Validate variable references
        self.validate_variable_references(workflow)
        
        self.logger.info(f"Successfully parsed workflow '{workflow.name}' with {len(workflow.steps)} steps")
        
        return workflow
    
    def parse_step(self, step_json: Dict[str, Any], step_index: int) -> WorkflowStep:
        """Parse individual step configuration"""
        action = step_json['action']
        
        # Validate action is supported
        if self.strict_validation and not self.allow_custom_actions:
            if action not in self.SUPPORTED_ACTIONS:
                raise ValueError(f"Unsupported action '{action}' in step {step_index + 1}. "
                               f"Supported actions: {', '.join(self.SUPPORTED_ACTIONS)}")
        
        # Generate step name if not provided
        step_name = step_json.get('name', f"{action}_step_{step_index + 1}")
        
        # Parse failure action
        on_failure = FailureAction(step_json.get('on_failure', 'inherit'))
        
        # Build step configuration
        config = {}
        
        # Copy all step properties except metadata to config
        metadata_keys = {'name', 'action', 'description', 'timeout', 'retry_count', 
                        'wait_before', 'wait_after', 'on_failure'}
        
        for key, value in step_json.items():
            if key not in metadata_keys:
                config[key] = value
        
        # Add action-specific validation
        self.validate_step_config(action, config, step_index)
        
        return WorkflowStep(
            name=step_name,
            action=action,
            config=config,
            timeout=step_json.get('timeout', 30000),
            on_failure=on_failure,
            retry_count=step_json.get('retry_count', 0),
            wait_before=step_json.get('wait_before', 0),
            wait_after=step_json.get('wait_after', 0),
            description=step_json.get('description', '')
        )
    
    def validate_plan_structure(self, plan_data: Dict[str, Any]) -> None:
        """Validate plan structure against JSON schema"""
        try:
            jsonschema.validate(plan_data, self.PLAN_SCHEMA)
        except jsonschema.ValidationError as e:
            raise ValueError(f"Plan validation error: {e.message} at {'.'.join(str(p) for p in e.absolute_path)}")
    
    def validate_step_config(self, action: str, config: Dict[str, Any], step_index: int) -> None:
        """Validate step configuration based on action type"""
        
        # Action-specific required parameters
        action_requirements = {
            'navigate': ['url'],
            'click': ['selector'],
            'double_click': ['selector'],
            'right_click': ['selector'],
            'type': ['selector', 'text'],
            'fill': ['selector', 'value'],
            'press': ['key'],
            'hover': ['selector'],
            'drag_and_drop': ['source_selector', 'target_selector'],
            'wait_for_selector': ['selector'],
            'wait_for_timeout': ['duration'],
            'wait_for_function': ['script'],
            'wait_for_text': ['selector', 'text'],
            'screenshot': [],  # screenshot_name is optional
            'evaluate_js': ['script'],
            'assert_text': ['selector', 'expected'],
            'assert_element': ['selector'],
            'assert_url': ['expected'],
            'assert_title': ['expected'],
            'assert_attribute': ['selector', 'attribute', 'expected'],
            'select_option': ['selector', 'value'],
            'upload_file': ['selector', 'file_path'],
            'scroll': [],  # x, y optional
            'set_viewport': ['width', 'height']
        }
        
        required_params = action_requirements.get(action, [])
        
        for param in required_params:
            if param not in config:
                raise ValueError(f"Step {step_index + 1} (action '{action}') missing required parameter: {param}")
        
        # Validate selector format for selector-based actions
        if 'selector' in config:
            selector = config['selector']
            if not isinstance(selector, str) or len(selector.strip()) == 0:
                raise ValueError(f"Step {step_index + 1}: selector must be a non-empty string")
        
        # Validate timeout values
        if 'timeout' in config:
            timeout = config['timeout']
            if not isinstance(timeout, int) or timeout < 100 or timeout > 300000:
                raise ValueError(f"Step {step_index + 1}: timeout must be between 100 and 300000ms")
    
    def validate_step_dependencies(self, workflow: WorkflowPlan) -> None:
        """Validate step dependencies and references"""
        step_names = {step.name for step in workflow.steps}
        
        # Check for duplicate step names
        if len(step_names) != len(workflow.steps):
            name_counts = {}
            for step in workflow.steps:
                name_counts[step.name] = name_counts.get(step.name, 0) + 1
            
            duplicates = [name for name, count in name_counts.items() if count > 1]
            raise ValueError(f"Duplicate step names found: {', '.join(duplicates)}")
        
        # Validate screenshot step references
        for i, step in enumerate(workflow.steps):
            if step.action == 'assert_element' and 'reference_step' in step.config:
                ref_step = step.config['reference_step']
                if ref_step not in step_names:
                    raise ValueError(f"Step {i + 1}: reference_step '{ref_step}' not found")
    
    def validate_variable_references(self, workflow: WorkflowPlan) -> None:
        """Validate variable references in step configurations"""
        defined_variables = set(workflow.variables.keys())
        
        for step_index, step in enumerate(workflow.steps):
            # Find variable references in step config
            referenced_vars = self._find_variable_references(step.config)
            
            # Check if all referenced variables are defined
            undefined_vars = referenced_vars - defined_variables
            if undefined_vars:
                raise ValueError(f"Step {step_index + 1} references undefined variables: {', '.join(undefined_vars)}")
    
    def _find_variable_references(self, config: Dict[str, Any]) -> set:
        """Find variable references in configuration (${variable_name} format)"""
        import re
        
        variable_pattern = re.compile(r'\$\{(\w+)\}')
        referenced_vars = set()
        
        def extract_from_value(value):
            if isinstance(value, str):
                matches = variable_pattern.findall(value)
                referenced_vars.update(matches)
            elif isinstance(value, dict):
                for v in value.values():
                    extract_from_value(v)
            elif isinstance(value, list):
                for item in value:
                    extract_from_value(item)
        
        extract_from_value(config)
        return referenced_vars
    
    def get_supported_actions(self) -> List[str]:
        """Get list of supported actions"""
        return list(self.SUPPORTED_ACTIONS)
    
    def validate_plan_json(self, plan_json: Union[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Validate plan JSON and return validation results"""
        try:
            workflow = self.parse_plan(plan_json)
            return {
                'valid': True,
                'workflow': workflow,
                'step_count': len(workflow.steps),
                'estimated_duration_minutes': workflow.timeout_minutes,
                'warnings': []
            }
        except Exception as e:
            return {
                'valid': False,
                'error': str(e),
                'warnings': []
            }


# Pre-built workflow templates
class WorkflowTemplates:
    """Pre-built workflow templates for common testing scenarios"""
    
    @staticmethod
    def basic_navigation_test(url: str) -> Dict[str, Any]:
        """Basic navigation and screenshot workflow"""
        return {
            "name": "Basic Navigation Test",
            "description": f"Navigate to {url} and capture screenshot",
            "steps": [
                {
                    "action": "navigate",
                    "url": url,
                    "description": "Navigate to target URL"
                },
                {
                    "action": "wait_for_load_state",
                    "state": "networkidle",
                    "description": "Wait for page to fully load"
                },
                {
                    "action": "screenshot",
                    "screenshot_name": "page_loaded",
                    "description": "Capture page screenshot"
                }
            ]
        }
    
    @staticmethod
    def form_submission_test(form_data: Dict[str, str], submit_selector: str = "button[type='submit']") -> Dict[str, Any]:
        """Form filling and submission workflow"""
        steps = [
            {
                "action": "screenshot",
                "screenshot_name": "form_initial",
                "description": "Capture form before filling"
            }
        ]
        
        # Add form filling steps
        for field_name, field_value in form_data.items():
            steps.extend([
                {
                    "action": "fill",
                    "selector": f"[name='{field_name}']",
                    "value": field_value,
                    "description": f"Fill {field_name} field"
                },
                {
                    "action": "wait_for_timeout",
                    "duration": 500,
                    "description": f"Wait after filling {field_name}"
                }
            ])
        
        # Add submission steps
        steps.extend([
            {
                "action": "screenshot", 
                "screenshot_name": "form_filled",
                "description": "Capture form after filling"
            },
            {
                "action": "click",
                "selector": submit_selector,
                "description": "Submit form"
            },
            {
                "action": "wait_for_load_state",
                "state": "networkidle",
                "description": "Wait for submission response"
            },
            {
                "action": "screenshot",
                "screenshot_name": "form_submitted", 
                "description": "Capture page after submission"
            }
        ])
        
        return {
            "name": "Form Submission Test",
            "description": "Fill and submit form with validation",
            "steps": steps
        }
    
    @staticmethod
    def interactive_element_test(interactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Test interactive elements like buttons, links, etc."""
        steps = []
        
        for i, interaction in enumerate(interactions):
            action = interaction.get('action', 'click')
            selector = interaction['selector']
            description = interaction.get('description', f'Interaction {i+1}')
            
            steps.extend([
                {
                    "action": "screenshot",
                    "screenshot_name": f"before_interaction_{i+1}",
                    "description": f"Before {description}"
                },
                {
                    "action": action,
                    "selector": selector,
                    "description": description,
                    **{k: v for k, v in interaction.items() if k not in ['action', 'selector', 'description']}
                },
                {
                    "action": "wait_for_timeout",
                    "duration": 1000,
                    "description": f"Wait after {description}"
                },
                {
                    "action": "screenshot", 
                    "screenshot_name": f"after_interaction_{i+1}",
                    "description": f"After {description}"
                }
            ])
        
        return {
            "name": "Interactive Element Test",
            "description": "Test multiple interactive elements",
            "steps": steps
        }