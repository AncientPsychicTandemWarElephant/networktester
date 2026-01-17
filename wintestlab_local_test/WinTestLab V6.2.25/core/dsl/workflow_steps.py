"""
Workflow Step Definitions for WinTestLab v6.0.9+
Pre-built step configurations and utilities for common workflow patterns
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum

class StepType(Enum):
    """Categories of workflow steps"""
    NAVIGATION = "navigation"
    INTERACTION = "interaction"
    ASSERTION = "assertion"
    WAITING = "waiting"
    CAPTURING = "capturing"
    JAVASCRIPT = "javascript"
    FORM = "form"
    ADVANCED = "advanced"


@dataclass
class StepTemplate:
    """Template for creating workflow steps"""
    name: str
    action: str
    description: str
    category: StepType
    required_params: List[str]
    optional_params: Dict[str, Any]
    example_config: Dict[str, Any]
    
    def create_step(self, **params) -> Dict[str, Any]:
        """Create step configuration from template"""
        # Validate required parameters
        missing_params = [p for p in self.required_params if p not in params]
        if missing_params:
            raise ValueError(f"Missing required parameters: {', '.join(missing_params)}")
        
        # Build step configuration
        step_config = {
            "name": params.get("name", self.name),
            "action": self.action,
            "description": params.get("description", self.description)
        }
        
        # Add all provided parameters
        for key, value in params.items():
            if key not in ["name", "description"]:
                step_config[key] = value
        
        # Add optional parameters if not provided
        for key, default_value in self.optional_params.items():
            if key not in step_config:
                step_config[key] = default_value
        
        return step_config


class WorkflowStepLibrary:
    """Library of pre-built workflow step templates"""
    
    def __init__(self):
        """Initialize step library"""
        self.templates = self._build_step_templates()
    
    def _build_step_templates(self) -> Dict[str, StepTemplate]:
        """Build library of step templates"""
        templates = {}
        
        # Navigation Steps
        templates["navigate_to_url"] = StepTemplate(
            name="Navigate to URL",
            action="navigate",
            description="Navigate to specified URL",
            category=StepType.NAVIGATION,
            required_params=["url"],
            optional_params={
                "wait_until": "load",
                "timeout": 30000
            },
            example_config={
                "url": "https://example.com",
                "wait_until": "networkidle"
            }
        )
        
        templates["reload_page"] = StepTemplate(
            name="Reload Page",
            action="reload",
            description="Reload current page",
            category=StepType.NAVIGATION,
            required_params=[],
            optional_params={"wait_until": "load"},
            example_config={"wait_until": "networkidle"}
        )
        
        # Interaction Steps  
        templates["click_element"] = StepTemplate(
            name="Click Element",
            action="click",
            description="Click on specified element",
            category=StepType.INTERACTION,
            required_params=["selector"],
            optional_params={
                "button": "left",
                "click_count": 1,
                "timeout": 30000
            },
            example_config={
                "selector": "button#submit",
                "button": "left"
            }
        )
        
        templates["fill_input"] = StepTemplate(
            name="Fill Input Field",
            action="fill",
            description="Fill input field with value",
            category=StepType.INTERACTION,
            required_params=["selector", "value"],
            optional_params={"timeout": 30000},
            example_config={
                "selector": "input[name='username']",
                "value": "testuser@example.com"
            }
        )
        
        templates["type_text"] = StepTemplate(
            name="Type Text",
            action="type",
            description="Type text into element with optional delay",
            category=StepType.INTERACTION,
            required_params=["selector", "text"],
            optional_params={"delay": 0, "timeout": 30000},
            example_config={
                "selector": "input[type='search']",
                "text": "search query",
                "delay": 100
            }
        )
        
        templates["hover_element"] = StepTemplate(
            name="Hover Over Element",
            action="hover",
            description="Hover mouse over specified element",
            category=StepType.INTERACTION,
            required_params=["selector"],
            optional_params={"timeout": 30000},
            example_config={"selector": ".dropdown-trigger"}
        )
        
        templates["drag_and_drop"] = StepTemplate(
            name="Drag and Drop",
            action="drag_and_drop",
            description="Drag element from source to target",
            category=StepType.INTERACTION,
            required_params=["source_selector", "target_selector"],
            optional_params={"timeout": 30000},
            example_config={
                "source_selector": ".draggable-item",
                "target_selector": ".drop-zone"
            }
        )
        
        # Waiting Steps
        templates["wait_for_element"] = StepTemplate(
            name="Wait for Element",
            action="wait_for_selector",
            description="Wait for element to appear or become visible",
            category=StepType.WAITING,
            required_params=["selector"],
            optional_params={
                "state": "visible",
                "timeout": 30000
            },
            example_config={
                "selector": ".loading-complete",
                "state": "visible"
            }
        )
        
        templates["wait_for_text"] = StepTemplate(
            name="Wait for Text",
            action="wait_for_text",
            description="Wait for specific text to appear in element",
            category=StepType.WAITING,
            required_params=["selector", "text"],
            optional_params={"timeout": 30000},
            example_config={
                "selector": ".status-message",
                "text": "Operation completed"
            }
        )
        
        templates["wait_timeout"] = StepTemplate(
            name="Wait Fixed Duration",
            action="wait_for_timeout",
            description="Wait for specified amount of time",
            category=StepType.WAITING,
            required_params=["duration"],
            optional_params={},
            example_config={"duration": 2000}
        )
        
        templates["wait_for_page_load"] = StepTemplate(
            name="Wait for Page Load",
            action="wait_for_load_state",
            description="Wait for page to reach specific load state",
            category=StepType.WAITING,
            required_params=[],
            optional_params={
                "state": "load",
                "timeout": 30000
            },
            example_config={"state": "networkidle"}
        )
        
        # Capturing Steps
        templates["take_screenshot"] = StepTemplate(
            name="Take Screenshot",
            action="screenshot",
            description="Capture screenshot of current page",
            category=StepType.CAPTURING,
            required_params=[],
            optional_params={
                "screenshot_name": "screenshot",
                "full_page": True,
                "quality": 90
            },
            example_config={
                "screenshot_name": "homepage_loaded",
                "full_page": True
            }
        )
        
        templates["generate_pdf"] = StepTemplate(
            name="Generate PDF",
            action="pdf",
            description="Generate PDF of current page",
            category=StepType.CAPTURING,
            required_params=[],
            optional_params={"pdf_name": "page.pdf"},
            example_config={"pdf_name": "report.pdf"}
        )
        
        # JavaScript Steps
        templates["execute_javascript"] = StepTemplate(
            name="Execute JavaScript",
            action="evaluate_js",
            description="Execute JavaScript code and return result",
            category=StepType.JAVASCRIPT,
            required_params=["script"],
            optional_params={"args": []},
            example_config={
                "script": "return document.title;",
                "args": []
            }
        )
        
        templates["wait_for_js_condition"] = StepTemplate(
            name="Wait for JavaScript Condition",
            action="wait_for_function",
            description="Wait until JavaScript function returns truthy value",
            category=StepType.JAVASCRIPT,
            required_params=["script"],
            optional_params={"timeout": 30000},
            example_config={
                "script": "() => window.dataLoaded === true"
            }
        )
        
        # Assertion Steps
        templates["assert_text_present"] = StepTemplate(
            name="Assert Text Present",
            action="assert_text",
            description="Assert that element contains expected text",
            category=StepType.ASSERTION,
            required_params=["selector", "expected"],
            optional_params={"timeout": 30000},
            example_config={
                "selector": ".success-message",
                "expected": "Success!"
            }
        )
        
        templates["assert_element_exists"] = StepTemplate(
            name="Assert Element Exists",
            action="assert_element",
            description="Assert that element exists on page",
            category=StepType.ASSERTION,
            required_params=["selector"],
            optional_params={"visible": True, "timeout": 30000},
            example_config={
                "selector": "#confirmation-dialog",
                "visible": True
            }
        )
        
        templates["assert_page_title"] = StepTemplate(
            name="Assert Page Title",
            action="assert_title",
            description="Assert that page title contains expected text",
            category=StepType.ASSERTION,
            required_params=["expected"],
            optional_params={},
            example_config={"expected": "Welcome to Our Site"}
        )
        
        templates["assert_current_url"] = StepTemplate(
            name="Assert Current URL",
            action="assert_url",
            description="Assert that current URL contains expected text",
            category=StepType.ASSERTION,
            required_params=["expected"],
            optional_params={},
            example_config={"expected": "/dashboard"}
        )
        
        # Form Steps
        templates["select_dropdown_option"] = StepTemplate(
            name="Select Dropdown Option",
            action="select_option",
            description="Select option from dropdown",
            category=StepType.FORM,
            required_params=["selector", "value"],
            optional_params={"timeout": 30000},
            example_config={
                "selector": "select[name='country']",
                "value": "US"
            }
        )
        
        templates["check_checkbox"] = StepTemplate(
            name="Check Checkbox",
            action="check",
            description="Check a checkbox",
            category=StepType.FORM,
            required_params=["selector"],
            optional_params={"timeout": 30000},
            example_config={"selector": "input[name='agree_terms']"}
        )
        
        templates["uncheck_checkbox"] = StepTemplate(
            name="Uncheck Checkbox",
            action="uncheck",
            description="Uncheck a checkbox",
            category=StepType.FORM,
            required_params=["selector"],
            optional_params={"timeout": 30000},
            example_config={"selector": "input[name='newsletter']"}
        )
        
        templates["upload_file"] = StepTemplate(
            name="Upload File",
            action="upload_file",
            description="Upload file through file input",
            category=StepType.FORM,
            required_params=["selector", "file_path"],
            optional_params={"timeout": 30000},
            example_config={
                "selector": "input[type='file']",
                "file_path": "./test-files/document.pdf"
            }
        )
        
        # Advanced Interaction Steps
        templates["keyboard_shortcut"] = StepTemplate(
            name="Keyboard Shortcut",
            action="keyboard_shortcut",
            description="Execute keyboard shortcut combination",
            category=StepType.INTERACTION,
            required_params=["keys"],
            optional_params={"delay": None},
            example_config={
                "keys": "Control+A",
                "delay": 100
            }
        )
        
        templates["type_with_keyboard"] = StepTemplate(
            name="Type with Keyboard",
            action="type_text",
            description="Type text using keyboard handler",
            category=StepType.INTERACTION,
            required_params=["text"],
            optional_params={"delay": None, "clear_first": False},
            example_config={
                "text": "Hello, World!",
                "delay": 50,
                "clear_first": True
            }
        )
        
        templates["drag_to_coordinates"] = StepTemplate(
            name="Drag to Coordinates",
            action="drag_to_coordinates", 
            description="Drag element to specific coordinates",
            category=StepType.INTERACTION,
            required_params=["source_selector", "target_x", "target_y"],
            optional_params={},
            example_config={
                "source_selector": ".draggable",
                "target_x": 500,
                "target_y": 300
            }
        )
        
        templates["swipe_gesture"] = StepTemplate(
            name="Swipe Gesture",
            action="swipe",
            description="Perform swipe gesture (mobile testing)",
            category=StepType.INTERACTION,
            required_params=["start_x", "start_y", "end_x", "end_y"],
            optional_params={"steps": 10},
            example_config={
                "start_x": 100,
                "start_y": 200,
                "end_x": 300,
                "end_y": 200,
                "steps": 15
            }
        )
        
        # Visual Assertion Steps
        templates["assert_element_visible"] = StepTemplate(
            name="Assert Element Visible",
            action="assert_element_visible",
            description="Assert that element is visible on page",
            category=StepType.ASSERTION,
            required_params=["selector"],
            optional_params={"timeout": 10000},
            example_config={
                "selector": ".success-message",
                "timeout": 5000
            }
        )
        
        templates["assert_element_hidden"] = StepTemplate(
            name="Assert Element Hidden",
            action="assert_element_hidden",
            description="Assert that element is hidden on page",
            category=StepType.ASSERTION,
            required_params=["selector"],
            optional_params={"timeout": 10000},
            example_config={
                "selector": ".loading-spinner"
            }
        )
        
        templates["assert_visual_match"] = StepTemplate(
            name="Assert Visual Match",
            action="assert_visual_match",
            description="Compare element screenshot with baseline",
            category=StepType.ASSERTION,
            required_params=["selector", "baseline_path"],
            optional_params={"threshold": 0.95, "save_diff": True},
            example_config={
                "selector": ".chart-container",
                "baseline_path": "./baselines/expected_chart.png",
                "threshold": 0.9
            }
        )
        
        templates["create_baseline"] = StepTemplate(
            name="Create Visual Baseline",
            action="create_baseline",
            description="Create baseline image for future comparisons",
            category=StepType.CAPTURING,
            required_params=["selector", "baseline_path"],
            optional_params={},
            example_config={
                "selector": ".dashboard",
                "baseline_path": "./baselines/dashboard.png"
            }
        )
        
        # API Validation Steps
        templates["validate_api_response"] = StepTemplate(
            name="Validate API Response",
            action="validate_api_response",
            description="Validate API endpoint response",
            category=StepType.ASSERTION,
            required_params=["url"],
            optional_params={"expected_status": 200, "headers": None, "timeout": 30000},
            example_config={
                "url": "/api/users",
                "expected_status": 200,
                "headers": {"Authorization": "Bearer token"}
            }
        )
        
        templates["monitor_network_calls"] = StepTemplate(
            name="Monitor Network Calls",
            action="monitor_network_calls",
            description="Monitor and capture network requests",
            category=StepType.ADVANCED,
            required_params=["url_pattern"],
            optional_params={},
            example_config={
                "url_pattern": "api.example.com"
            }
        )
        
        templates["validate_response_time"] = StepTemplate(
            name="Validate Response Time",
            action="validate_response_time",
            description="Validate API response time",
            category=StepType.ASSERTION,
            required_params=["url", "max_time_ms"],
            optional_params={"headers": None},
            example_config={
                "url": "/api/fast-endpoint",
                "max_time_ms": 500
            }
        )
        
        # Data-Driven Testing Steps  
        templates["load_test_data_csv"] = StepTemplate(
            name="Load CSV Test Data",
            action="load_test_data_csv",
            description="Load test data from CSV file",
            category=StepType.ADVANCED,
            required_params=["file_path"],
            optional_params={"encoding": "utf-8", "delimiter": ","},
            example_config={
                "file_path": "./test-data/users.csv"
            }
        )
        
        templates["load_test_data_json"] = StepTemplate(
            name="Load JSON Test Data",
            action="load_test_data_json",
            description="Load test data from JSON file",
            category=StepType.ADVANCED,
            required_params=["file_path"],
            optional_params={"encoding": "utf-8", "path": None},
            example_config={
                "file_path": "./test-data/config.json",
                "path": "test_cases"
            }
        )
        
        templates["run_data_driven_test"] = StepTemplate(
            name="Run Data-Driven Test",
            action="run_data_driven_test", 
            description="Execute test using data-driven approach",
            category=StepType.ADVANCED,
            required_params=["test_function", "data_source"],
            optional_params={},
            example_config={
                "test_function": "login_test",
                "data_source": "users_data"
            }
        )
        
        # Advanced Steps
        templates["set_viewport_size"] = StepTemplate(
            name="Set Viewport Size",
            action="set_viewport",
            description="Set browser viewport dimensions",
            category=StepType.ADVANCED,
            required_params=["width", "height"],
            optional_params={},
            example_config={"width": 1920, "height": 1080}
        )
        
        templates["add_http_cookie"] = StepTemplate(
            name="Add HTTP Cookie",
            action="add_cookie",
            description="Add HTTP cookie to browser",
            category=StepType.ADVANCED,
            required_params=["cookie"],
            optional_params={},
            example_config={
                "cookie": {
                    "name": "session_id",
                    "value": "abc123",
                    "domain": "example.com",
                    "path": "/"
                }
            }
        )
        
        templates["clear_all_cookies"] = StepTemplate(
            name="Clear All Cookies",
            action="clear_cookies",
            description="Clear all browser cookies",
            category=StepType.ADVANCED,
            required_params=[],
            optional_params={},
            example_config={}
        )
        
        return templates
    
    def get_template(self, template_name: str) -> Optional[StepTemplate]:
        """Get step template by name"""
        return self.templates.get(template_name)
    
    def list_templates(self, category: Optional[StepType] = None) -> List[str]:
        """List available templates, optionally filtered by category"""
        if category:
            return [
                name for name, template in self.templates.items()
                if template.category == category
            ]
        return list(self.templates.keys())
    
    def get_templates_by_category(self, category: StepType) -> Dict[str, StepTemplate]:
        """Get all templates in a specific category"""
        return {
            name: template for name, template in self.templates.items()
            if template.category == category
        }
    
    def create_step_from_template(self, template_name: str, **params) -> Dict[str, Any]:
        """Create step configuration from template"""
        template = self.get_template(template_name)
        if not template:
            raise ValueError(f"Template '{template_name}' not found")
        
        return template.create_step(**params)


class CommonWorkflowPatterns:
    """Common workflow patterns using step templates"""
    
    def __init__(self):
        self.step_library = WorkflowStepLibrary()
    
    def create_login_workflow(
        self,
        login_url: str,
        username_selector: str,
        password_selector: str,
        submit_selector: str,
        username: str,
        password: str,
        success_indicator: str
    ) -> List[Dict[str, Any]]:
        """Create a complete login workflow"""
        
        steps = [
            # Navigate to login page
            self.step_library.create_step_from_template(
                "navigate_to_url",
                name="Navigate to Login Page",
                url=login_url,
                wait_until="networkidle"
            ),
            
            # Take initial screenshot
            self.step_library.create_step_from_template(
                "take_screenshot",
                name="Screenshot - Login Page",
                screenshot_name="login_page_initial"
            ),
            
            # Fill username
            self.step_library.create_step_from_template(
                "fill_input",
                name="Enter Username",
                selector=username_selector,
                value=username
            ),
            
            # Fill password
            self.step_library.create_step_from_template(
                "fill_input",
                name="Enter Password",
                selector=password_selector,
                value=password
            ),
            
            # Screenshot before submit
            self.step_library.create_step_from_template(
                "take_screenshot",
                name="Screenshot - Credentials Filled",
                screenshot_name="login_credentials_filled"
            ),
            
            # Submit form
            self.step_library.create_step_from_template(
                "click_element",
                name="Click Login Button",
                selector=submit_selector
            ),
            
            # Wait for success indicator
            self.step_library.create_step_from_template(
                "wait_for_element",
                name="Wait for Login Success",
                selector=success_indicator,
                state="visible",
                timeout=10000
            ),
            
            # Final screenshot
            self.step_library.create_step_from_template(
                "take_screenshot",
                name="Screenshot - Login Complete",
                screenshot_name="login_completed"
            ),
            
            # Assert successful login
            self.step_library.create_step_from_template(
                "assert_element_exists",
                name="Assert Login Successful",
                selector=success_indicator,
                visible=True
            )
        ]
        
        return steps
    
    def create_form_test_workflow(
        self,
        form_url: str,
        form_fields: Dict[str, Any],
        submit_selector: str,
        success_selector: str
    ) -> List[Dict[str, Any]]:
        """Create workflow for testing form submission"""
        
        steps = [
            # Navigate to form
            self.step_library.create_step_from_template(
                "navigate_to_url",
                name="Navigate to Form",
                url=form_url
            ),
            
            # Initial screenshot
            self.step_library.create_step_from_template(
                "take_screenshot",
                name="Screenshot - Form Initial",
                screenshot_name="form_initial"
            )
        ]
        
        # Add form field filling steps
        for field_name, field_config in form_fields.items():
            field_type = field_config.get('type', 'fill')
            selector = field_config['selector']
            value = field_config['value']
            
            if field_type == 'fill':
                steps.append(self.step_library.create_step_from_template(
                    "fill_input",
                    name=f"Fill {field_name}",
                    selector=selector,
                    value=value
                ))
            elif field_type == 'select':
                steps.append(self.step_library.create_step_from_template(
                    "select_dropdown_option", 
                    name=f"Select {field_name}",
                    selector=selector,
                    value=value
                ))
            elif field_type == 'check':
                if value:
                    steps.append(self.step_library.create_step_from_template(
                        "check_checkbox",
                        name=f"Check {field_name}",
                        selector=selector
                    ))
                else:
                    steps.append(self.step_library.create_step_from_template(
                        "uncheck_checkbox",
                        name=f"Uncheck {field_name}",
                        selector=selector
                    ))
        
        # Add completion steps
        steps.extend([
            # Screenshot after filling
            self.step_library.create_step_from_template(
                "take_screenshot",
                name="Screenshot - Form Filled",
                screenshot_name="form_filled"
            ),
            
            # Submit form
            self.step_library.create_step_from_template(
                "click_element",
                name="Submit Form",
                selector=submit_selector
            ),
            
            # Wait for success
            self.step_library.create_step_from_template(
                "wait_for_element",
                name="Wait for Success Message",
                selector=success_selector,
                timeout=15000
            ),
            
            # Final screenshot
            self.step_library.create_step_from_template(
                "take_screenshot",
                name="Screenshot - Form Submitted",
                screenshot_name="form_submitted"
            ),
            
            # Assert success
            self.step_library.create_step_from_template(
                "assert_element_exists",
                name="Assert Form Submission Success",
                selector=success_selector
            )
        ])
        
        return steps
    
    def create_navigation_test_workflow(
        self,
        pages: List[Dict[str, str]]
    ) -> List[Dict[str, Any]]:
        """Create workflow for testing navigation between pages"""
        
        steps = []
        
        for i, page in enumerate(pages):
            page_name = page.get('name', f'Page {i+1}')
            url = page['url']
            title_check = page.get('title')
            element_check = page.get('element')
            
            # Navigate to page
            steps.append(self.step_library.create_step_from_template(
                "navigate_to_url",
                name=f"Navigate to {page_name}",
                url=url,
                wait_until="networkidle"
            ))
            
            # Wait for page load
            steps.append(self.step_library.create_step_from_template(
                "wait_for_page_load",
                name=f"Wait for {page_name} Load",
                state="networkidle"
            ))
            
            # Take screenshot
            screenshot_name = page_name.lower().replace(' ', '_')
            steps.append(self.step_library.create_step_from_template(
                "take_screenshot",
                name=f"Screenshot - {page_name}",
                screenshot_name=screenshot_name
            ))
            
            # Assert title if specified
            if title_check:
                steps.append(self.step_library.create_step_from_template(
                    "assert_page_title",
                    name=f"Assert {page_name} Title",
                    expected=title_check
                ))
            
            # Assert element if specified
            if element_check:
                steps.append(self.step_library.create_step_from_template(
                    "assert_element_exists",
                    name=f"Assert {page_name} Element",
                    selector=element_check
                ))
        
        return steps