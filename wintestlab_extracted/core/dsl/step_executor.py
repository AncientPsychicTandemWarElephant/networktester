"""
Step Executor for WinTestLab v6.0.9+
Executes individual workflow steps with Playwright integration
"""

import asyncio
import logging
import time
import json
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

try:
    from playwright.async_api import Page, ElementHandle, Locator
except ImportError:
    Page = ElementHandle = Locator = None


@dataclass
class StepResult:
    """Result of individual step execution"""
    step_name: str
    action: str
    success: bool
    start_time: datetime
    end_time: datetime
    result_data: Optional[Any] = None
    error: Optional[str] = None
    screenshot_path: Optional[str] = None
    screenshot_name: Optional[str] = None
    variables_to_set: Optional[Dict[str, Any]] = None
    execution_time_ms: Optional[float] = None
    
    def __post_init__(self):
        if self.execution_time_ms is None:
            self.execution_time_ms = (self.end_time - self.start_time).total_seconds() * 1000
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary"""
        return {
            'step_name': self.step_name,
            'action': self.action,
            'success': self.success,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat(),
            'execution_time_ms': self.execution_time_ms,
            'result_data': self.result_data,
            'error': self.error,
            'screenshot_path': self.screenshot_path,
            'screenshot_name': self.screenshot_name,
            'variables_to_set': self.variables_to_set
        }


class StepExecutor:
    """Executes individual workflow steps using Playwright"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize step executor"""
        self.config = config or {}
        self.logger = logging.getLogger('WinTestLab.StepExecutor')
        
        # Configuration
        self.screenshot_dir = Path(self.config.get('screenshot_dir', './screenshots'))
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        
        self.enable_screenshots = self.config.get('enable_screenshots', True)
        self.default_timeout = self.config.get('default_timeout', 30000)
        self.screenshot_quality = self.config.get('screenshot_quality', 90)
        
        # Supported actions map
        self.action_handlers = {
            # Navigation
            'navigate': self._execute_navigate,
            'reload': self._execute_reload,
            'go_back': self._execute_go_back,
            'go_forward': self._execute_go_forward,
            
            # Interactions
            'click': self._execute_click,
            'double_click': self._execute_double_click,
            'right_click': self._execute_right_click,
            'type': self._execute_type,
            'fill': self._execute_fill,
            'press': self._execute_press,
            'hover': self._execute_hover,
            'drag_and_drop': self._execute_drag_and_drop,
            'scroll': self._execute_scroll,
            'focus': self._execute_focus,
            'blur': self._execute_blur,
            
            # Waiting
            'wait_for_selector': self._execute_wait_for_selector,
            'wait_for_timeout': self._execute_wait_for_timeout,
            'wait_for_function': self._execute_wait_for_function,
            'wait_for_load_state': self._execute_wait_for_load_state,
            'wait_for_url': self._execute_wait_for_url,
            'wait_for_text': self._execute_wait_for_text,
            
            # Capturing
            'screenshot': self._execute_screenshot,
            'pdf': self._execute_pdf,
            
            # JavaScript
            'evaluate_js': self._execute_evaluate_js,
            'evaluate_js_handle': self._execute_evaluate_js_handle,
            
            # Assertions
            'assert_text': self._execute_assert_text,
            'assert_element': self._execute_assert_element,
            'assert_url': self._execute_assert_url,
            'assert_title': self._execute_assert_title,
            'assert_attribute': self._execute_assert_attribute,
            'assert_css': self._execute_assert_css,
            'assert_js_result': self._execute_assert_js_result,
            
            # Form Interactions
            'select_option': self._execute_select_option,
            'check': self._execute_check,
            'uncheck': self._execute_uncheck,
            'upload_file': self._execute_upload_file,
            
            # Advanced
            'set_viewport': self._execute_set_viewport,
            'set_user_agent': self._execute_set_user_agent,
            'add_cookie': self._execute_add_cookie,
            'clear_cookies': self._execute_clear_cookies,
            'set_extra_headers': self._execute_set_extra_headers
        }
    
    async def execute_step(self, step, context) -> StepResult:
        """Execute a single workflow step"""
        start_time = datetime.now()
        
        try:
            # Substitute variables in step config
            processed_config = self._substitute_variables(step.config.copy(), context)
            
            # Get action handler
            if step.action not in self.action_handlers:
                raise ValueError(f"Unsupported action: {step.action}")
            
            handler = self.action_handlers[step.action]
            
            # Execute step with timeout
            timeout_seconds = step.timeout / 1000.0
            
            try:
                result_data = await asyncio.wait_for(
                    handler(context.page, processed_config),
                    timeout=timeout_seconds
                )
            except asyncio.TimeoutError:
                raise TimeoutError(f"Step '{step.name}' timed out after {step.timeout}ms")
            
            end_time = datetime.now()
            
            # Create successful result
            step_result = StepResult(
                step_name=step.name,
                action=step.action,
                success=True,
                start_time=start_time,
                end_time=end_time,
                result_data=result_data
            )
            
            # Handle screenshot if this was a screenshot step
            if step.action == 'screenshot' and result_data and 'screenshot_path' in result_data:
                step_result.screenshot_path = result_data['screenshot_path']
                step_result.screenshot_name = processed_config.get('screenshot_name', f'step_{context.current_step}')
            
            # Handle variable setting from step results
            if isinstance(result_data, dict) and 'variables_to_set' in result_data:
                step_result.variables_to_set = result_data['variables_to_set']
            
            self.logger.debug(f"Step '{step.name}' executed successfully: {step.action}")
            return step_result
            
        except Exception as e:
            end_time = datetime.now()
            
            error_msg = str(e)
            self.logger.error(f"Step '{step.name}' failed: {error_msg}")
            
            return StepResult(
                step_name=step.name,
                action=step.action,
                success=False,
                start_time=start_time,
                end_time=end_time,
                error=error_msg
            )
    
    def can_execute_action(self, action: str) -> bool:
        """Check if action can be executed"""
        return action in self.action_handlers
    
    def _substitute_variables(self, config: Dict[str, Any], context) -> Dict[str, Any]:
        """Substitute variables in configuration"""
        def substitute_value(value):
            if isinstance(value, str):
                return context.substitute_variables(value)
            elif isinstance(value, dict):
                return {k: substitute_value(v) for k, v in value.items()}
            elif isinstance(value, list):
                return [substitute_value(item) for item in value]
            else:
                return value
        
        return substitute_value(config)
    
    def _get_screenshot_path(self, name: str) -> str:
        """Generate screenshot path"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        filename = f"{name}_{timestamp}.png"
        return str(self.screenshot_dir / filename)
    
    # Navigation Actions
    async def _execute_navigate(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Navigate to URL"""
        url = config['url']
        wait_until = config.get('wait_until', 'load')
        
        await page.goto(url, wait_until=wait_until)
        
        return {
            'url': page.url,
            'title': await page.title()
        }
    
    async def _execute_reload(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Reload page"""
        wait_until = config.get('wait_until', 'load')
        await page.reload(wait_until=wait_until)
        return {'reloaded': True}
    
    async def _execute_go_back(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Navigate back"""
        await page.go_back()
        return {'url': page.url}
    
    async def _execute_go_forward(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Navigate forward"""
        await page.go_forward()
        return {'url': page.url}
    
    # Interaction Actions
    async def _execute_click(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Click element"""
        selector = config['selector']
        button = config.get('button', 'left')
        click_count = config.get('click_count', 1)
        
        await page.click(selector, button=button, click_count=click_count)
        return {'clicked': True, 'selector': selector}
    
    async def _execute_double_click(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Double click element"""
        selector = config['selector']
        await page.dblclick(selector)
        return {'double_clicked': True, 'selector': selector}
    
    async def _execute_right_click(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Right click element"""
        selector = config['selector']
        await page.click(selector, button='right')
        return {'right_clicked': True, 'selector': selector}
    
    async def _execute_type(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Type text into element"""
        selector = config['selector']
        text = config['text']
        delay = config.get('delay', 0)
        
        await page.type(selector, text, delay=delay)
        return {'typed': True, 'text': text, 'selector': selector}
    
    async def _execute_fill(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Fill element with value"""
        selector = config['selector']
        value = str(config['value'])
        
        await page.fill(selector, value)
        return {'filled': True, 'value': value, 'selector': selector}
    
    async def _execute_press(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Press key"""
        key = config['key']
        await page.keyboard.press(key)
        return {'pressed': True, 'key': key}
    
    async def _execute_hover(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Hover over element"""
        selector = config['selector']
        await page.hover(selector)
        return {'hovered': True, 'selector': selector}
    
    async def _execute_drag_and_drop(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Drag and drop between elements"""
        source = config['source_selector']
        target = config['target_selector']
        
        await page.drag_and_drop(source, target)
        return {'dragged': True, 'source': source, 'target': target}
    
    async def _execute_scroll(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Scroll page or element"""
        selector = config.get('selector')
        x = config.get('x', 0)
        y = config.get('y', 0)
        
        if selector:
            element = await page.query_selector(selector)
            await element.scroll_into_view_if_needed()
        else:
            await page.evaluate(f"window.scrollBy({x}, {y})")
        
        return {'scrolled': True, 'x': x, 'y': y}
    
    async def _execute_focus(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Focus element"""
        selector = config['selector']
        await page.focus(selector)
        return {'focused': True, 'selector': selector}
    
    async def _execute_blur(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Blur element"""
        selector = config['selector']
        await page.evaluate(f"document.querySelector('{selector}').blur()")
        return {'blurred': True, 'selector': selector}
    
    # Waiting Actions
    async def _execute_wait_for_selector(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Wait for selector to appear"""
        selector = config['selector']
        state = config.get('state', 'visible')
        timeout = config.get('timeout', self.default_timeout)
        
        await page.wait_for_selector(selector, state=state, timeout=timeout)
        return {'found': True, 'selector': selector, 'state': state}
    
    async def _execute_wait_for_timeout(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Wait for specified duration"""
        duration = config['duration']
        await page.wait_for_timeout(duration)
        return {'waited': True, 'duration_ms': duration}
    
    async def _execute_wait_for_function(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Wait for JavaScript function to return truthy"""
        script = config['script']
        timeout = config.get('timeout', self.default_timeout)
        
        result = await page.wait_for_function(script, timeout=timeout)
        return {'function_result': await result.json_value() if result else None}
    
    async def _execute_wait_for_load_state(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Wait for load state"""
        state = config.get('state', 'load')
        timeout = config.get('timeout', self.default_timeout)
        
        await page.wait_for_load_state(state, timeout=timeout)
        return {'load_state': state}
    
    async def _execute_wait_for_url(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Wait for URL to match pattern"""
        url_pattern = config['url_pattern']
        timeout = config.get('timeout', self.default_timeout)
        
        await page.wait_for_url(url_pattern, timeout=timeout)
        return {'url': page.url, 'pattern': url_pattern}
    
    async def _execute_wait_for_text(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Wait for text to appear in element"""
        selector = config['selector']
        text = config['text']
        
        await page.wait_for_selector(f"{selector}:has-text('{text}')")
        return {'found_text': True, 'selector': selector, 'text': text}
    
    # Capturing Actions
    async def _execute_screenshot(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Take screenshot"""
        screenshot_name = config.get('screenshot_name', f'screenshot_{int(time.time())}')
        full_page = config.get('full_page', True)
        quality = config.get('quality', self.screenshot_quality)
        
        screenshot_path = self._get_screenshot_path(screenshot_name)
        
        await page.screenshot(
            path=screenshot_path,
            full_page=full_page,
            quality=quality
        )
        
        return {
            'screenshot_path': screenshot_path,
            'screenshot_name': screenshot_name,
            'full_page': full_page
        }
    
    async def _execute_pdf(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate PDF"""
        pdf_name = config.get('pdf_name', f'page_{int(time.time())}.pdf')
        pdf_path = str(self.screenshot_dir / pdf_name)
        
        await page.pdf(path=pdf_path)
        return {'pdf_path': pdf_path}
    
    # JavaScript Actions
    async def _execute_evaluate_js(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute JavaScript and return result"""
        script = config['script']
        args = config.get('args', [])
        
        result = await page.evaluate(script, *args)
        return {'js_result': result}
    
    async def _execute_evaluate_js_handle(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute JavaScript and return handle"""
        script = config['script']
        args = config.get('args', [])
        
        handle = await page.evaluate_handle(script, *args)
        result = await handle.json_value() if handle else None
        
        return {'js_handle_result': result}
    
    # Assertion Actions
    async def _execute_assert_text(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Assert element contains text"""
        selector = config['selector']
        expected = config['expected']
        
        element = await page.query_selector(selector)
        if not element:
            raise AssertionError(f"Element not found: {selector}")
        
        actual_text = await element.text_content()
        if expected not in actual_text:
            raise AssertionError(f"Text '{expected}' not found in element. Actual: '{actual_text}'")
        
        return {'assertion_passed': True, 'expected': expected, 'actual': actual_text}
    
    async def _execute_assert_element(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Assert element exists"""
        selector = config['selector']
        visible = config.get('visible', True)
        
        if visible:
            await page.wait_for_selector(selector, state='visible')
        else:
            await page.wait_for_selector(selector)
        
        return {'assertion_passed': True, 'selector': selector, 'visible': visible}
    
    async def _execute_assert_url(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Assert current URL matches expected"""
        expected = config['expected']
        actual = page.url
        
        if expected not in actual:
            raise AssertionError(f"URL assertion failed. Expected: '{expected}', Actual: '{actual}'")
        
        return {'assertion_passed': True, 'expected': expected, 'actual': actual}
    
    async def _execute_assert_title(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Assert page title matches expected"""
        expected = config['expected']
        actual = await page.title()
        
        if expected not in actual:
            raise AssertionError(f"Title assertion failed. Expected: '{expected}', Actual: '{actual}'")
        
        return {'assertion_passed': True, 'expected': expected, 'actual': actual}
    
    async def _execute_assert_attribute(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Assert element attribute matches expected value"""
        selector = config['selector']
        attribute = config['attribute']
        expected = config['expected']
        
        element = await page.query_selector(selector)
        if not element:
            raise AssertionError(f"Element not found: {selector}")
        
        actual = await element.get_attribute(attribute)
        if str(expected) != str(actual):
            raise AssertionError(f"Attribute '{attribute}' assertion failed. Expected: '{expected}', Actual: '{actual}'")
        
        return {'assertion_passed': True, 'attribute': attribute, 'expected': expected, 'actual': actual}
    
    async def _execute_assert_css(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Assert CSS property matches expected value"""
        selector = config['selector']
        property_name = config['property']
        expected = config['expected']
        
        actual = await page.evaluate(f"""
            window.getComputedStyle(document.querySelector('{selector}')).{property_name}
        """)
        
        if str(expected) != str(actual):
            raise AssertionError(f"CSS property '{property_name}' assertion failed. Expected: '{expected}', Actual: '{actual}'")
        
        return {'assertion_passed': True, 'property': property_name, 'expected': expected, 'actual': actual}
    
    async def _execute_assert_js_result(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Assert JavaScript result matches expected value"""
        script = config['script']
        expected = config['expected']
        
        actual = await page.evaluate(script)
        
        if actual != expected:
            raise AssertionError(f"JS result assertion failed. Expected: '{expected}', Actual: '{actual}'")
        
        return {'assertion_passed': True, 'script': script, 'expected': expected, 'actual': actual}
    
    # Form Actions
    async def _execute_select_option(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Select option from dropdown"""
        selector = config['selector']
        value = config['value']
        
        await page.select_option(selector, value)
        return {'selected': True, 'selector': selector, 'value': value}
    
    async def _execute_check(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Check checkbox"""
        selector = config['selector']
        await page.check(selector)
        return {'checked': True, 'selector': selector}
    
    async def _execute_uncheck(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Uncheck checkbox"""
        selector = config['selector']
        await page.uncheck(selector)
        return {'unchecked': True, 'selector': selector}
    
    async def _execute_upload_file(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Upload file"""
        selector = config['selector']
        file_path = config['file_path']
        
        await page.set_input_files(selector, file_path)
        return {'uploaded': True, 'selector': selector, 'file_path': file_path}
    
    # Advanced Actions
    async def _execute_set_viewport(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Set viewport size"""
        width = config['width']
        height = config['height']
        
        await page.set_viewport_size({"width": width, "height": height})
        return {'viewport_set': True, 'width': width, 'height': height}
    
    async def _execute_set_user_agent(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Set user agent"""
        user_agent = config['user_agent']
        await page.set_extra_http_headers({"User-Agent": user_agent})
        return {'user_agent_set': True, 'user_agent': user_agent}
    
    async def _execute_add_cookie(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Add cookie"""
        cookie = config['cookie']
        context = page.context
        await context.add_cookies([cookie])
        return {'cookie_added': True, 'cookie': cookie}
    
    async def _execute_clear_cookies(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Clear all cookies"""
        context = page.context
        await context.clear_cookies()
        return {'cookies_cleared': True}
    
    async def _execute_set_extra_headers(self, page: Page, config: Dict[str, Any]) -> Dict[str, Any]:
        """Set extra HTTP headers"""
        headers = config['headers']
        await page.set_extra_http_headers(headers)
        return {'headers_set': True, 'headers': headers}