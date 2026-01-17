"""
Browser automation service using Playwright for WinTestLab v7.
Handles browser management, page interactions, and test execution.
"""

import asyncio
import os
from typing import Optional, Dict, Any, List
from datetime import datetime
from pathlib import Path

try:
    from playwright.async_api import async_playwright, Browser, BrowserContext, Page
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    print("⚠️ Playwright not installed. Install with: pip install playwright && playwright install")


class BrowserAutomationService:
    """Service for browser automation using Playwright."""
    
    def __init__(self):
        self.playwright = None
        self.browsers: Dict[str, Browser] = {}
        self.contexts: Dict[str, BrowserContext] = {}
        self.pages: Dict[str, Page] = {}
        self.evidence_path = Path(r"\\10.0.0.24\SharedFolder\WinTestLab\results")
        self.screenshot_path = self.evidence_path / "screenshots"
        self.video_path = self.evidence_path / "videos"
        
        # Ensure directories exist
        self.screenshot_path.mkdir(parents=True, exist_ok=True)
        self.video_path.mkdir(parents=True, exist_ok=True)
    
    async def initialize(self):
        """Initialize Playwright."""
        if not PLAYWRIGHT_AVAILABLE:
            print("❌ Playwright not available")
            return False
        
        self.playwright = await async_playwright().start()
        print("✅ Playwright initialized")
        return True
    
    async def launch_browser(
        self,
        browser_type: str = "chromium",
        headless: bool = False,
        **kwargs
    ) -> Optional[str]:
        """Launch a browser instance."""
        browser_id = f"{browser_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        try:
            if browser_type == "chromium":
                browser = await self.playwright.chromium.launch(
                    headless=headless,
                    **kwargs
                )
            elif browser_type == "firefox":
                browser = await self.playwright.firefox.launch(
                    headless=headless,
                    **kwargs
                )
            elif browser_type == "webkit":
                browser = await self.playwright.webkit.launch(
                    headless=headless,
                    **kwargs
                )
            else:
                print(f"❌ Unknown browser type: {browser_type}")
                return None
            
            self.browsers[browser_id] = browser
            print(f"✅ Launched {browser_type} browser: {browser_id}")
            return browser_id
            
        except Exception as e:
            print(f"❌ Failed to launch browser: {e}")
            return None
    
    async def create_context(
        self,
        browser_id: str,
        viewport: Optional[Dict[str, int]] = None,
        record_video: bool = False,
        **kwargs
    ) -> Optional[str]:
        """Create a browser context for isolation."""
        if browser_id not in self.browsers:
            print(f"❌ Browser {browser_id} not found")
            return None
        
        context_id = f"context_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        context_options = {}
        
        if viewport:
            context_options["viewport"] = viewport
        else:
            context_options["viewport"] = {"width": 1920, "height": 1080}
        
        if record_video:
            context_options["record_video_dir"] = str(self.video_path)
            context_options["record_video_size"] = context_options["viewport"]
        
        context_options.update(kwargs)
        
        try:
            context = await self.browsers[browser_id].new_context(**context_options)
            self.contexts[context_id] = context
            print(f"✅ Created context: {context_id}")
            return context_id
            
        except Exception as e:
            print(f"❌ Failed to create context: {e}")
            return None
    
    async def new_page(self, context_id: str) -> Optional[str]:
        """Create a new page in a context."""
        if context_id not in self.contexts:
            print(f"❌ Context {context_id} not found")
            return None
        
        page_id = f"page_{datetime.now().strftime('%Y%m%d_%H%M%S%f')}"
        
        try:
            page = await self.contexts[context_id].new_page()
            self.pages[page_id] = page
            
            # Set default timeout
            page.set_default_timeout(30000)
            
            print(f"✅ Created page: {page_id}")
            return page_id
            
        except Exception as e:
            print(f"❌ Failed to create page: {e}")
            return None
    
    async def navigate(self, page_id: str, url: str) -> bool:
        """Navigate to a URL."""
        if page_id not in self.pages:
            print(f"❌ Page {page_id} not found")
            return False
        
        try:
            await self.pages[page_id].goto(url, wait_until="networkidle")
            print(f"✅ Navigated to: {url}")
            return True
            
        except Exception as e:
            print(f"❌ Navigation failed: {e}")
            return False
    
    async def click(
        self,
        page_id: str,
        selector: str,
        **kwargs
    ) -> bool:
        """Click an element."""
        if page_id not in self.pages:
            return False
        
        try:
            await self.pages[page_id].click(selector, **kwargs)
            print(f"✅ Clicked: {selector}")
            return True
            
        except Exception as e:
            print(f"❌ Click failed on {selector}: {e}")
            return False
    
    async def type_text(
        self,
        page_id: str,
        selector: str,
        text: str,
        **kwargs
    ) -> bool:
        """Type text into an element."""
        if page_id not in self.pages:
            return False
        
        try:
            await self.pages[page_id].type(selector, text, **kwargs)
            print(f"✅ Typed text in: {selector}")
            return True
            
        except Exception as e:
            print(f"❌ Type failed on {selector}: {e}")
            return False
    
    async def wait_for_element(
        self,
        page_id: str,
        selector: str,
        state: str = "visible",
        timeout: int = 30000
    ) -> bool:
        """Wait for an element to be in a specific state."""
        if page_id not in self.pages:
            return False
        
        try:
            await self.pages[page_id].wait_for_selector(
                selector,
                state=state,
                timeout=timeout
            )
            print(f"✅ Element {selector} is {state}")
            return True
            
        except Exception as e:
            print(f"❌ Wait timeout for {selector}: {e}")
            return False
    
    async def take_screenshot(
        self,
        page_id: str,
        name: str = None,
        full_page: bool = False
    ) -> Optional[str]:
        """Take a screenshot."""
        if page_id not in self.pages:
            return None
        
        if not name:
            name = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        screenshot_file = self.screenshot_path / name
        
        try:
            await self.pages[page_id].screenshot(
                path=str(screenshot_file),
                full_page=full_page
            )
            print(f"✅ Screenshot saved: {screenshot_file}")
            return str(screenshot_file)
            
        except Exception as e:
            print(f"❌ Screenshot failed: {e}")
            return None
    
    async def get_text(self, page_id: str, selector: str) -> Optional[str]:
        """Get text content of an element."""
        if page_id not in self.pages:
            return None
        
        try:
            text = await self.pages[page_id].text_content(selector)
            return text
            
        except Exception as e:
            print(f"❌ Failed to get text from {selector}: {e}")
            return None
    
    async def evaluate_javascript(
        self,
        page_id: str,
        expression: str
    ) -> Any:
        """Evaluate JavaScript in the page context."""
        if page_id not in self.pages:
            return None
        
        try:
            result = await self.pages[page_id].evaluate(expression)
            return result
            
        except Exception as e:
            print(f"❌ JavaScript evaluation failed: {e}")
            return None
    
    async def handle_dialog(
        self,
        page_id: str,
        accept: bool = True,
        prompt_text: str = None
    ):
        """Handle JavaScript dialogs."""
        if page_id not in self.pages:
            return
        
        async def dialog_handler(dialog):
            print(f"📢 Dialog: {dialog.message}")
            if accept:
                if prompt_text and dialog.type == "prompt":
                    await dialog.accept(prompt_text)
                else:
                    await dialog.accept()
            else:
                await dialog.dismiss()
        
        self.pages[page_id].on("dialog", dialog_handler)
    
    async def capture_network_activity(
        self,
        page_id: str,
        capture: bool = True
    ) -> List[Dict]:
        """Capture network activity."""
        if page_id not in self.pages:
            return []
        
        network_log = []
        
        if capture:
            async def log_request(request):
                network_log.append({
                    "type": "request",
                    "url": request.url,
                    "method": request.method,
                    "timestamp": datetime.now().isoformat()
                })
            
            async def log_response(response):
                network_log.append({
                    "type": "response",
                    "url": response.url,
                    "status": response.status,
                    "timestamp": datetime.now().isoformat()
                })
            
            self.pages[page_id].on("request", log_request)
            self.pages[page_id].on("response", log_response)
        
        return network_log
    
    async def get_console_logs(self, page_id: str) -> List[Dict]:
        """Capture console logs."""
        if page_id not in self.pages:
            return []
        
        console_logs = []
        
        async def log_console(msg):
            console_logs.append({
                "type": msg.type,
                "text": msg.text,
                "timestamp": datetime.now().isoformat()
            })
        
        self.pages[page_id].on("console", log_console)
        return console_logs
    
    async def close_page(self, page_id: str):
        """Close a page."""
        if page_id in self.pages:
            await self.pages[page_id].close()
            del self.pages[page_id]
            print(f"✅ Closed page: {page_id}")
    
    async def close_context(self, context_id: str):
        """Close a browser context."""
        if context_id in self.contexts:
            await self.contexts[context_id].close()
            del self.contexts[context_id]
            print(f"✅ Closed context: {context_id}")
    
    async def close_browser(self, browser_id: str):
        """Close a browser."""
        if browser_id in self.browsers:
            await self.browsers[browser_id].close()
            del self.browsers[browser_id]
            print(f"✅ Closed browser: {browser_id}")
    
    async def cleanup(self):
        """Clean up all resources."""
        # Close all pages
        for page_id in list(self.pages.keys()):
            await self.close_page(page_id)
        
        # Close all contexts
        for context_id in list(self.contexts.keys()):
            await self.close_context(context_id)
        
        # Close all browsers
        for browser_id in list(self.browsers.keys()):
            await self.close_browser(browser_id)
        
        # Stop Playwright
        if self.playwright:
            await self.playwright.stop()
            self.playwright = None
        
        print("✅ Cleanup completed")
    
    # ==================== Test Execution Helpers ====================
    
    async def execute_test_step(
        self,
        page_id: str,
        action: str,
        target: str,
        value: Optional[str] = None,
        options: Optional[Dict] = None
    ) -> bool:
        """Execute a single test step."""
        options = options or {}
        
        try:
            if action == "navigate":
                return await self.navigate(page_id, target)
            
            elif action == "click":
                return await self.click(page_id, target, **options)
            
            elif action == "type":
                if value:
                    return await self.type_text(page_id, target, value, **options)
                return False
            
            elif action == "wait":
                return await self.wait_for_element(page_id, target, **options)
            
            elif action == "screenshot":
                result = await self.take_screenshot(page_id, value or None)
                return result is not None
            
            elif action == "assert_text":
                actual = await self.get_text(page_id, target)
                return actual == value if value else actual is not None
            
            elif action == "execute_script":
                result = await self.evaluate_javascript(page_id, target)
                return result is not None
            
            else:
                print(f"❌ Unknown action: {action}")
                return False
                
        except Exception as e:
            print(f"❌ Step execution failed: {e}")
            return False
    
    async def run_test_scenario(
        self,
        steps: List[Dict[str, Any]],
        browser_type: str = "chromium",
        headless: bool = False
    ) -> Dict[str, Any]:
        """Run a complete test scenario."""
        results = {
            "total_steps": len(steps),
            "passed": 0,
            "failed": 0,
            "errors": [],
            "screenshots": [],
            "start_time": datetime.now()
        }
        
        # Setup browser
        browser_id = await self.launch_browser(browser_type, headless)
        if not browser_id:
            results["errors"].append("Failed to launch browser")
            return results
        
        context_id = await self.create_context(browser_id, record_video=True)
        if not context_id:
            results["errors"].append("Failed to create context")
            return results
        
        page_id = await self.new_page(context_id)
        if not page_id:
            results["errors"].append("Failed to create page")
            return results
        
        # Execute steps
        for i, step in enumerate(steps, 1):
            print(f"\n📍 Step {i}/{len(steps)}: {step.get('action')} -> {step.get('target')}")
            
            success = await self.execute_test_step(
                page_id,
                step.get("action"),
                step.get("target"),
                step.get("value"),
                step.get("options")
            )
            
            if success:
                results["passed"] += 1
            else:
                results["failed"] += 1
                results["errors"].append(f"Step {i} failed: {step}")
                
                # Take error screenshot
                screenshot = await self.take_screenshot(
                    page_id,
                    f"error_step_{i}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                )
                if screenshot:
                    results["screenshots"].append(screenshot)
        
        # Cleanup
        await self.close_page(page_id)
        await self.close_context(context_id)
        await self.close_browser(browser_id)
        
        results["end_time"] = datetime.now()
        results["duration"] = (results["end_time"] - results["start_time"]).total_seconds()
        
        return results