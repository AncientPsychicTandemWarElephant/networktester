"""
Windows asyncio fix for Playwright in PyQt6 environment
"""

import sys
import asyncio
import threading
from functools import wraps

def fix_windows_event_loop():
    """Fix Windows event loop for Playwright subprocess creation"""
    if sys.platform != 'win32':
        return
    
    # Force ProactorEventLoop for subprocess support
    try:
        loop = asyncio.get_running_loop()
        if not isinstance(loop, asyncio.ProactorEventLoop):
            # Can't change running loop, but we can patch it
            import subprocess
            original_popen = subprocess.Popen
            
            def patched_popen(*args, **kwargs):
                # Force shell=True for Windows to avoid the issue
                if sys.platform == 'win32' and 'shell' not in kwargs:
                    kwargs['shell'] = True
                return original_popen(*args, **kwargs)
            
            subprocess.Popen = patched_popen
    except RuntimeError:
        # No running loop, set policy
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

def run_playwright_in_thread(func):
    """Decorator to run Playwright in a separate thread with proper event loop"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        result = {'data': None, 'error': None}
        
        def run():
            try:
                # Create new event loop for this thread
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                # Ensure ProactorEventLoop on Windows
                if sys.platform == 'win32':
                    loop = asyncio.ProactorEventLoop()
                    asyncio.set_event_loop(loop)
                
                # Run the async function
                result['data'] = loop.run_until_complete(func(*args, **kwargs))
            except Exception as e:
                result['error'] = e
            finally:
                loop.close()
        
        thread = threading.Thread(target=run)
        thread.start()
        thread.join()
        
        if result['error']:
            raise result['error']
        return result['data']
    
    return wrapper

# Monkey patch for the subprocess issue
def patch_playwright_subprocess():
    """Patch Playwright's subprocess creation for Windows"""
    try:
        from playwright._impl._transport import Transport
        original_connect = Transport.connect
        
        async def patched_connect(self):
            # Use a different approach on Windows
            if sys.platform == 'win32':
                import subprocess
                import os
                
                # Set specific environment variables
                env = os.environ.copy()
                env['PLAYWRIGHT_BROWSERS_PATH'] = os.path.expanduser('~/AppData/Local/ms-playwright')
                
                # Create process with shell=True to avoid the issue
                self._proc = subprocess.Popen(
                    self._args,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    stdin=subprocess.PIPE,
                    shell=True,
                    env=env
                )
                
                # Set up the pipes
                self._stdout = self._proc.stdout
                self._stderr = self._proc.stderr
                self._stdin = self._proc.stdin
                
                # Start reading tasks
                import asyncio
                loop = asyncio.get_event_loop()
                self._reading_stdout_task = loop.create_task(self._read_stdout())
                self._reading_stderr_task = loop.create_task(self._read_stderr())
            else:
                # Use original for non-Windows
                await original_connect(self)
        
        Transport.connect = patched_connect
    except:
        pass

# Apply fixes when module is imported
fix_windows_event_loop()
patch_playwright_subprocess()