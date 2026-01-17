"""
Custom JavaScript Executor for WinTestLab v6.0.8+
Executes custom JavaScript in browser context with security validation
"""

import asyncio
import logging
import time
import uuid
import json
from typing import Dict, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass

try:
    from playwright.async_api import Page, Browser, BrowserContext
except ImportError:
    Page = Browser = BrowserContext = None

from .js_sandbox import JavaScriptSandbox, SECURITY_PRESETS
from .js_serializer import JavaScriptResultSerializer

@dataclass 
class JSExecutionResult:
    """Result of JavaScript execution"""
    success: bool
    result_data: Optional[Any] = None
    error: Optional[str] = None
    warnings: Optional[List[str]] = None
    execution_time_ms: Optional[float] = None
    security_score: Optional[float] = None
    script_length: Optional[int] = None
    timestamp: Optional[str] = None

class JavaScriptExecutionError(Exception):
    """Custom exception for JavaScript execution errors"""
    pass

class JavaScriptTimeoutError(JavaScriptExecutionError):
    """Exception for script execution timeouts"""
    pass

class JavaScriptSecurityError(JavaScriptExecutionError):
    """Exception for security validation failures"""
    pass

class CustomJavaScriptExecutor:
    """Executes custom JavaScript in browser context with security and error handling"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize JavaScript executor with configuration"""
        self.config = config or {}
        self.logger = logging.getLogger('WinTestLab.JSExecutor')
        
        # Initialize components
        security_preset = self.config.get('security_preset', 'TESTING')
        security_config = SECURITY_PRESETS.get(security_preset, SECURITY_PRESETS['TESTING'])
        security_config.update(self.config.get('security_overrides', {}))
        
        self.sandbox = JavaScriptSandbox(security_config)
        self.serializer = JavaScriptResultSerializer(self.config.get('serializer', {}))
        
        # Execution settings
        self.default_timeout = self.config.get('default_timeout', 30000)  # 30 seconds
        self.max_retries = self.config.get('max_retries', 1)
        self.enable_console_capture = self.config.get('enable_console_capture', True)
        self.enable_error_capture = self.config.get('enable_error_capture', True)
        
    async def execute_script(self, 
                           page: Page,
                           script: str,
                           context: Optional[Dict[str, Any]] = None,
                           timeout: Optional[int] = None) -> JSExecutionResult:
        """
        Execute custom JavaScript in browser context
        
        Args:
            page: Playwright Page object
            script: JavaScript code to execute
            context: Variables to inject into script context
            timeout: Execution timeout in milliseconds
            
        Returns:
            JSExecutionResult with execution details
        """
        start_time = time.time()
        execution_timeout = timeout or self.default_timeout
        execution_id = str(uuid.uuid4())[:8]
        
        self.logger.info(f"Executing script {execution_id}: {len(script)} chars, "
                        f"timeout={execution_timeout}ms")
        
        try:
            # Step 1: Security validation
            validation_result = self.sandbox.validate_script(script)
            
            if not validation_result['valid']:
                violations_str = '; '.join([
                    f"{v.severity}: {v.description}" 
                    for v in validation_result['violations']
                ])
                raise JavaScriptSecurityError(f"Script failed security validation: {violations_str}")
            
            # Step 2: Prepare script for execution
            prepared_script = await self._prepare_script_for_execution(script, context)
            
            # Step 3: Setup error and console capture
            console_logs = []
            error_logs = []
            
            if self.enable_console_capture:
                def console_handler(msg):
                    console_logs.append({
                        'type': msg.type,
                        'text': msg.text,
                        'timestamp': datetime.now().isoformat()
                    })
                page.on('console', console_handler)
            
            if self.enable_error_capture:
                def error_handler(error):
                    error_logs.append({
                        'error': str(error),
                        'timestamp': datetime.now().isoformat()
                    })
                page.on('pageerror', error_handler)
            
            # Step 4: Execute JavaScript with timeout
            try:
                raw_result = await asyncio.wait_for(
                    page.evaluate(prepared_script),
                    timeout=execution_timeout / 1000.0  # Convert to seconds
                )
            except asyncio.TimeoutError:
                raise JavaScriptTimeoutError(f"Script execution timed out after {execution_timeout}ms")
            
            # Step 5: Process and serialize results
            execution_time = (time.time() - start_time) * 1000  # Convert to milliseconds
            
            # Serialize the result
            serialization_result = self.serializer.serialize_result(raw_result)
            
            if not serialization_result.success:
                self.logger.warning(f"Result serialization failed: {serialization_result.error}")
                processed_result = {
                    'serialization_error': serialization_result.error,
                    'raw_result_type': type(raw_result).__name__,
                    'raw_result_str': str(raw_result)[:1000]
                }
            else:
                # Deserialize to get processed Python object
                deserialized = self.serializer.deserialize_result(serialization_result.serialized_data)
                processed_result = deserialized.get('data', raw_result)
            
            # Compile execution metadata
            execution_result = JSExecutionResult(
                success=True,
                result_data={
                    'script_result': processed_result,
                    'execution_metadata': {
                        'execution_id': execution_id,
                        'execution_time_ms': execution_time,
                        'script_length': len(script),
                        'security_score': validation_result.get('security_score'),
                        'serialization_warnings': serialization_result.warnings or [],
                        'console_logs': console_logs if self.enable_console_capture else [],
                        'error_logs': error_logs if self.enable_error_capture else [],
                        'context_provided': context is not None,
                        'timestamp': datetime.now().isoformat()
                    }
                },
                execution_time_ms=execution_time,
                security_score=validation_result.get('security_score'),
                script_length=len(script),
                warnings=validation_result.get('warnings', []) + (serialization_result.warnings or []),
                timestamp=datetime.now().isoformat()
            )
            
            self.logger.info(f"Script {execution_id} executed successfully in {execution_time:.1f}ms")
            return execution_result
            
        except (JavaScriptSecurityError, JavaScriptTimeoutError) as e:
            # Re-raise known exceptions
            self.logger.error(f"Script {execution_id} failed: {str(e)}")
            raise
            
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            error_msg = f"JavaScript execution failed: {str(e)}"
            self.logger.error(f"Script {execution_id} error: {error_msg}")
            
            return JSExecutionResult(
                success=False,
                error=error_msg,
                execution_time_ms=execution_time,
                script_length=len(script),
                timestamp=datetime.now().isoformat()
            )
    
    async def _prepare_script_for_execution(self, 
                                          script: str, 
                                          context: Optional[Dict[str, Any]] = None) -> str:
        """Prepare script for safe execution with context injection"""
        
        # Wrap script in error handling if not already wrapped
        if 'try' not in script.lower() or 'catch' not in script.lower():
            script = f'''
try {{
    {script}
}} catch (error) {{
    return {{
        _execution_error: error.message,
        _error_stack: error.stack,
        _timestamp: new Date().toISOString()
    }};
}}
'''
        
        # Inject context variables if provided
        if context:
            context_injection = self._generate_context_injection(context)
            script = f'{context_injection}\n{script}'
        
        # Add timestamp and execution metadata
        script = f'''
// WinTestLab Custom Script Execution
const _WINTESTLAB_EXECUTION_START = Date.now();
const _WINTESTLAB_CONTEXT = {{"timestamp": new Date().toISOString()}};

{script}
'''
        
        return script
    
    def _generate_context_injection(self, context: Dict[str, Any]) -> str:
        """Generate JavaScript code to inject context variables"""
        context_lines = []
        
        for key, value in context.items():
            # Sanitize variable name
            if not key.isidentifier() or key.startswith('_'):
                continue  # Skip invalid variable names
            
            # Convert value to JavaScript
            if isinstance(value, str):
                js_value = json.dumps(value)  # Proper string escaping
            elif isinstance(value, (int, float, bool)):
                js_value = json.dumps(value)
            elif isinstance(value, (list, dict)):
                js_value = json.dumps(value)
            elif value is None:
                js_value = 'null'
            else:
                js_value = json.dumps(str(value))  # Convert to string as fallback
            
            context_lines.append(f'const {key} = {js_value};')
        
        return '\n'.join(context_lines)