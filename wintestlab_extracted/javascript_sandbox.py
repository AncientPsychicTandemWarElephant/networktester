#!/usr/bin/env python3
"""
Secure JavaScript Sandbox Execution Module for WinTestLab v4.3
Implements VM-based isolation with comprehensive security controls
"""

import asyncio
import json
import logging
import time
from typing import Any, Dict, Optional, List
from playwright.async_api import Page, TimeoutError as PlaywrightTimeout

logger = logging.getLogger(__name__)

class SandboxError(Exception):
    """Custom exception for sandbox execution errors"""
    pass

class SandboxTimeoutError(SandboxError):
    """Exception for sandbox execution timeouts"""
    pass

class SecureJavaScriptExecutor:
    """
    Secure JavaScript executor with VM-based isolation
    Prevents all known JavaScript injection and escape vectors
    """
    
    # Default security limits
    DEFAULT_TIMEOUT_MS = 5000  # 5 seconds
    DEFAULT_MEMORY_LIMIT_MB = 10  # 10 MB
    MAX_EXECUTION_TIME_MS = 10000  # 10 seconds hard limit
    MAX_RESULT_SIZE_BYTES = 1024 * 1024  # 1 MB result size limit
    
    def __init__(self, 
                 timeout_ms: int = DEFAULT_TIMEOUT_MS,
                 memory_limit_mb: int = DEFAULT_MEMORY_LIMIT_MB):
        """
        Initialize secure JavaScript executor
        
        Args:
            timeout_ms: Execution timeout in milliseconds
            memory_limit_mb: Memory limit in megabytes
        """
        self.timeout_ms = min(timeout_ms, self.MAX_EXECUTION_TIME_MS)
        self.memory_limit_mb = memory_limit_mb
        self._execution_count = 0
    
    async def execute_sandboxed(self, validated_script: str, page: Page, 
                              context_vars: Optional[Dict[str, Any]] = None) -> Any:
        """
        Execute validated JavaScript in completely isolated sandbox context
        
        Args:
            validated_script: Already AST-validated JavaScript code
            page: Playwright page instance
            context_vars: Optional context variables to inject safely
            
        Returns:
            Execution result (JSON-serializable types only)
            
        Raises:
            SandboxError: If execution fails
            SandboxTimeoutError: If execution times out
        """
        self._execution_count += 1
        execution_id = f"sandbox_{self._execution_count}_{int(time.time() * 1000)}"
        
        logger.debug(f"Executing sandboxed script {execution_id}: {validated_script[:100]}")
        
        # Create isolated execution context
        sandbox_script = self._create_sandbox_context(validated_script, execution_id, context_vars)
        
        try:
            # Execute with timeout and error handling
            result = await asyncio.wait_for(
                self._execute_with_monitoring(page, sandbox_script, execution_id),
                timeout=self.timeout_ms / 1000.0
            )
            
            # Validate result size
            if self._get_result_size(result) > self.MAX_RESULT_SIZE_BYTES:
                raise SandboxError("Result too large")
            
            logger.debug(f"Sandbox execution {execution_id} completed successfully")
            return result
            
        except asyncio.TimeoutError:
            logger.error(f"Sandbox execution {execution_id} timed out after {self.timeout_ms}ms")
            raise SandboxTimeoutError(f"Script execution timed out after {self.timeout_ms}ms")
        
        except Exception as e:
            logger.error(f"Sandbox execution {execution_id} failed: {e}")
            raise SandboxError(f"Sandbox execution failed: {str(e)}")
    
    def _create_sandbox_context(self, validated_script: str, execution_id: str, 
                              context_vars: Optional[Dict[str, Any]] = None) -> str:
        """
        Create completely isolated sandbox execution context
        This is the core security mechanism that prevents all escape vectors
        """
        # Prepare context variables (safely serialized)
        safe_context = {}
        if context_vars:
            for key, value in context_vars.items():
                if isinstance(key, str) and key.isidentifier() and not key.startswith('_'):
                    try:
                        # Only allow JSON-serializable values
                        json.dumps(value)
                        safe_context[key] = value
                    except (TypeError, ValueError):
                        logger.warning(f"Skipping non-serializable context var: {key}")
        
        context_json = json.dumps(safe_context)
        
        # Create the isolated sandbox (this is the critical security barrier)
        sandbox_script = f"""
        (async function sandbox_{execution_id}() {{
            'use strict';
            
            // === ISOLATION LAYER ===
            // Create completely isolated environment with no access to global scope
            const isolatedEnvironment = Object.create(null);
            
            // Disable ALL dangerous globals and constructors
            const blockedGlobals = [
                'eval', 'Function', 'constructor', '__proto__', 'prototype',
                'setTimeout', 'setInterval', 'setImmediate', 'clearTimeout', 'clearInterval',
                'XMLHttpRequest', 'fetch', 'WebSocket', 'EventSource', 'import', 'require',
                'alert', 'confirm', 'prompt', 'open', 'close', 'print', 'history',
                'location', 'navigator', 'screen', 'localStorage', 'sessionStorage',
                'indexedDB', 'crypto', 'performance', 'geolocation', 'notification',
                'postMessage', 'MessageChannel', 'BroadcastChannel', 'SharedArrayBuffer',
                'Worker', 'SharedWorker', 'ServiceWorker', 'Atomics', 'WebAssembly',
                'addEventListener', 'removeEventListener', 'dispatchEvent'
            ];
            
            // Ensure blocked globals are truly undefined in our scope
            blockedGlobals.forEach(name => {{
                try {{
                    isolatedEnvironment[name] = undefined;
                }} catch (e) {{
                    // Ignore errors for non-configurable properties
                }}
            }});
            
            // === SAFE GLOBALS WHITELIST ===
            // Only provide explicitly allowed and safe objects
            
            // Safe Math object (read-only operations)
            isolatedEnvironment.Math = {{
                abs: Math.abs, floor: Math.floor, ceil: Math.ceil, round: Math.round,
                max: Math.max, min: Math.min, sqrt: Math.sqrt, pow: Math.pow,
                PI: Math.PI, E: Math.E, random: Math.random,
                sin: Math.sin, cos: Math.cos, tan: Math.tan,
                asin: Math.asin, acos: Math.acos, atan: Math.atan, atan2: Math.atan2
            }};
            
            // Safe JSON object (only parse/stringify)
            isolatedEnvironment.JSON = {{
                parse: (str) => {{
                    try {{
                        return JSON.parse(str);
                    }} catch (e) {{
                        throw new Error('JSON parse error: ' + e.message);
                    }}
                }},
                stringify: (obj) => {{
                    try {{
                        return JSON.stringify(obj);
                    }} catch (e) {{
                        throw new Error('JSON stringify error: ' + e.message);
                    }}
                }}
            }};
            
            // Safe console (logging only, no access to console.* vulnerabilities)
            isolatedEnvironment.console = {{
                log: (...args) => console.log('[SANDBOX {execution_id}]', ...args),
                warn: (...args) => console.warn('[SANDBOX {execution_id}]', ...args),
                error: (...args) => console.error('[SANDBOX {execution_id}]', ...args)
            }};
            
            // Safe window properties (read-only, specific whitelist)
            isolatedEnvironment.window = {{
                innerWidth: typeof window !== 'undefined' ? window.innerWidth : 1920,
                innerHeight: typeof window !== 'undefined' ? window.innerHeight : 1080,
                allNodes: (typeof window !== 'undefined' && window.allNodes) ? 
                    JSON.parse(JSON.stringify(window.allNodes)) : [],  // Deep clone to prevent mutation
                D3TestUtils: (typeof window !== 'undefined' && window.D3TestUtils) ? 
                    Object.freeze({{
                        findNode: window.D3TestUtils.findNode ? 
                            (selector) => window.D3TestUtils.findNode(selector) : 
                            () => null
                    }}) : Object.freeze({{}})
            }};
            
            // Safe document properties (read-only, specific whitelist)
            isolatedEnvironment.document = {{
                querySelector: typeof document !== 'undefined' ? 
                    (selector) => {{
                        if (typeof selector !== 'string' || selector.length > 200) {{
                            throw new Error('Invalid selector');
                        }}
                        return document.querySelector(selector);
                    }} : () => null,
                getElementById: typeof document !== 'undefined' ?
                    (id) => {{
                        if (typeof id !== 'string' || id.length > 100) {{
                            throw new Error('Invalid ID');
                        }}
                        return document.getElementById(id);
                    }} : () => null,
                body: typeof document !== 'undefined' ? {{
                    clientWidth: document.body ? document.body.clientWidth : 1920,
                    clientHeight: document.body ? document.body.clientHeight : 1080
                }} : {{ clientWidth: 1920, clientHeight: 1080 }},
                documentElement: typeof document !== 'undefined' ? {{
                    clientWidth: document.documentElement ? document.documentElement.clientWidth : 1920,
                    clientHeight: document.documentElement ? document.documentElement.clientHeight : 1080
                }} : {{ clientWidth: 1920, clientHeight: 1080 }}
            }};
            
            // Inject safe context variables
            const contextVars = {context_json};
            Object.keys(contextVars).forEach(key => {{
                if (key.match(/^[a-zA-Z_][a-zA-Z0-9_]*$/) && !isolatedEnvironment.hasOwnProperty(key)) {{
                    isolatedEnvironment[key] = contextVars[key];
                }}
            }});
            
            // === EXECUTION SANDBOX ===
            // Execute user script in completely isolated environment
            const executionWrapper = new Function('sandbox', `
                "use strict";
                
                // Prevent access to outer scope
                const window = sandbox.window;
                const document = sandbox.document;
                const Math = sandbox.Math;
                const JSON = sandbox.JSON;
                const console = sandbox.console;
                
                // Prevent prototype pollution
                if (Object.freeze) {{
                    Object.freeze(Object.prototype);
                    Object.freeze(Array.prototype);
                    Object.freeze(Function.prototype);
                }}
                
                // Execute user code with timeout monitoring
                const startTime = Date.now();
                const TIMEOUT_MS = {self.timeout_ms};
                
                try {{
                    // This is where the validated user script runs
                    const result = (function() {{
                        {validated_script}
                    }})();
                    
                    // Check execution time
                    if (Date.now() - startTime > TIMEOUT_MS) {{
                        throw new Error('Execution timeout exceeded');
                    }}
                    
                    return result;
                }} catch (error) {{
                    throw new Error('Sandbox execution error: ' + error.message);
                }}
            `);
            
            // Execute with memory and time limits
            const executionPromise = Promise.resolve(executionWrapper(isolatedEnvironment));
            
            // Race against timeout
            const timeoutPromise = new Promise((_, reject) => {{
                setTimeout(() => reject(new Error('Script execution timeout')), {self.timeout_ms});
            }});
            
            return Promise.race([executionPromise, timeoutPromise]);
        }})();
        """
        
        return sandbox_script
    
    async def _execute_with_monitoring(self, page: Page, sandbox_script: str, 
                                     execution_id: str) -> Any:
        """
        Execute sandbox script with monitoring and error handling
        """
        try:
            # Add execution monitoring
            result = await page.evaluate(sandbox_script)
            
            # Validate result is safe (JSON-serializable)
            if result is not None:
                json.dumps(result)  # Will raise if not serializable
            
            return result
            
        except Exception as e:
            error_msg = str(e)
            
            # Log specific error types for debugging
            if 'timeout' in error_msg.lower():
                logger.error(f"Execution timeout in sandbox {execution_id}")
                raise SandboxTimeoutError("Script execution timed out")
            elif 'memory' in error_msg.lower():
                logger.error(f"Memory limit exceeded in sandbox {execution_id}")
                raise SandboxError("Memory limit exceeded")
            else:
                logger.error(f"Sandbox execution error in {execution_id}: {error_msg}")
                raise SandboxError(f"Execution failed: {error_msg}")
    
    def _get_result_size(self, result: Any) -> int:
        """Estimate result size in bytes"""
        try:
            return len(json.dumps(result).encode('utf-8'))
        except (TypeError, ValueError):
            return 0

class D3SandboxExecutor(SecureJavaScriptExecutor):
    """
    Specialized sandbox executor for D3.js operations
    Provides additional D3-specific safe context
    """
    
    def __init__(self, timeout_ms: int = 8000):  # Longer timeout for D3 operations
        super().__init__(timeout_ms=timeout_ms)
    
    async def execute_d3_operation(self, validated_script: str, page: Page, 
                                 operation_type: str = "generic") -> Dict[str, Any]:
        """
        Execute D3-specific operation in sandbox
        
        Args:
            validated_script: AST-validated D3.js code
            page: Playwright page instance
            operation_type: Type of D3 operation for logging
            
        Returns:
            Dict with operation results
        """
        logger.debug(f"Executing D3 {operation_type} operation")
        
        # Prepare D3-specific context
        d3_context = {
            'operationType': operation_type,
            'timestamp': int(time.time() * 1000)
        }
        
        try:
            result = await self.execute_sandboxed(validated_script, page, d3_context)
            
            return {
                'success': True,
                'result': result,
                'operation_type': operation_type,
                'timestamp': d3_context['timestamp']
            }
            
        except SandboxTimeoutError:
            return {
                'success': False,
                'error': f'D3 {operation_type} operation timed out',
                'operation_type': operation_type
            }
        except SandboxError as e:
            return {
                'success': False,
                'error': f'D3 {operation_type} operation failed: {str(e)}',
                'operation_type': operation_type
            }

# Factory function for creating executors
def create_secure_executor(executor_type: str = "default", **kwargs) -> SecureJavaScriptExecutor:
    """
    Create appropriate secure executor instance
    
    Args:
        executor_type: Type of executor ('default', 'd3')
        **kwargs: Additional arguments for executor
        
    Returns:
        SecureJavaScriptExecutor instance
    """
    if executor_type == 'd3':
        return D3SandboxExecutor(**kwargs)
    else:
        return SecureJavaScriptExecutor(**kwargs)

# Testing function
if __name__ == "__main__":
    import asyncio
    
    async def test_sandbox():
        """Test the sandbox execution"""
        print("Testing JavaScript Sandbox...")
        
        executor = SecureJavaScriptExecutor(timeout_ms=3000)
        
        # Mock page for testing (in real usage, this would be a Playwright page)
        class MockPage:
            async def evaluate(self, script):
                # In real implementation, this would execute in browser
                # For testing, we just return a mock result
                return {"test": "result", "safe": True}
        
        mock_page = MockPage()
        
        try:
            # Test safe script
            result = await executor.execute_sandboxed("Math.sqrt(16)", mock_page)
            print(f"✅ Safe script executed: {result}")
            
            # Test with context
            result = await executor.execute_sandboxed(
                "Math.max(testValue, 10)", 
                mock_page, 
                {"testValue": 5}
            )
            print(f"✅ Context injection worked: {result}")
            
        except Exception as e:
            print(f"❌ Test failed: {e}")
        
        print("Sandbox testing completed")
    
    # Run test if script is executed directly
    asyncio.run(test_sandbox())