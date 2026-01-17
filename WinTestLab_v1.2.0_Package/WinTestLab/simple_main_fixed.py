#!/usr/bin/env python3
"""
WinTestLab Simple - Single CC Terminal Playwright Testing
Fixed version with all review improvements applied
"""

import sys
import os
import asyncio
import json
import logging
import errno
from datetime import datetime
from pathlib import Path

# Set Windows event loop policy before any asyncio operations
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Check dependencies before importing
try:
    from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                                QHBoxLayout, QPushButton, QTextEdit, QLabel, 
                                QLineEdit, QComboBox, QGroupBox, QMessageBox)
    from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
    from PyQt6.QtGui import QPalette, QColor, QTextCursor
except ImportError:
    print("ERROR: PyQt6 not installed. Please run: pip install PyQt6")
    sys.exit(1)

try:
    import websockets
except ImportError:
    print("ERROR: websockets not installed. Please run: pip install websockets")
    sys.exit(1)

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("ERROR: playwright not installed. Please run: pip install playwright")
    print("Then run: python -m playwright install")
    sys.exit(1)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('WinTestLab')

class PlaywrightTestRunner(QThread):
    """Thread for running Playwright tests"""
    log_message = pyqtSignal(str, str)  # message, level
    test_complete = pyqtSignal(dict)
    
    def __init__(self, test_config):
        super().__init__()
        self.test_config = test_config
        self._loop = None
        
    def run(self):
        """Run test in thread with proper event loop"""
        # Create new event loop for this thread
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self.run_test())
        finally:
            self._loop.close()
        
    async def run_test(self):
        """Execute Playwright test with enhanced error handling"""
        browser = None
        try:
            self.log_message.emit("Starting Playwright test...", "info")
            
            async with async_playwright() as p:
                # Launch browser with retry
                browser_type = self.test_config.get('browser', 'chromium')
                self.log_message.emit(f"Launching {browser_type}...", "info")
                
                try:
                    if browser_type == 'chromium':
                        browser = await p.chromium.launch(
                            headless=False,
                            args=[
                                '--disable-blink-features=AutomationControlled',
                                '--start-maximized'
                            ],
                            ignore_default_args=['--enable-automation']
                        )
                    elif browser_type == 'firefox':
                        browser = await p.firefox.launch(headless=False)
                    else:
                        browser = await p.webkit.launch(headless=False)
                except Exception as e:
                    if "executable doesn't exist" in str(e):
                        self.log_message.emit(
                            f"Browser not installed. Run: python -m playwright install {browser_type}", 
                            "error"
                        )
                    elif "Access is denied" in str(e):
                        self.log_message.emit(
                            "Browser launch blocked. Check antivirus or run as administrator.", 
                            "error"
                        )
                    raise
                
                # Set explicit viewport size for consistent testing
                # Using 1920x1080 to ensure all UI elements are visible
                context = await browser.new_context(
                    viewport={"width": 1920, "height": 1080},
                    screen={"width": 1920, "height": 1080}
                )
                page = await context.new_page()
                
                # Also try to maximize the window for better visibility
                try:
                    # This maximizes the actual browser window (not just viewport)
                    await page.evaluate("() => { window.moveTo(0, 0); window.resizeTo(screen.width, screen.height); }")
                except Exception:
                    pass  # Maximization is optional, viewport size is what matters
                
                # Navigate to URL with validation
                url = self.test_config.get('url')
                if not url:
                    raise ValueError("No URL provided")
                    
                # Auto-prefix URL if needed
                if not url.startswith(('http://', 'https://')):
                    url = f'http://{url}'
                    self.log_message.emit(f"Auto-prefixed URL: {url}", "info")
                
                self.log_message.emit(f"Navigating to {url}...", "info")
                
                try:
                    await page.goto(url, wait_until='networkidle', timeout=30000)
                except Exception as e:
                    if "timeout" in str(e).lower():
                        self.log_message.emit("Navigation timeout - page may be slow to load", "warning")
                    else:
                        raise
                
                # Run appropriate test
                if self.test_config.get('test_type') == 'position_fix':
                    result = await self.run_position_fix_test(page)
                else:
                    result = await self.run_basic_test(page)
                
                # Take screenshot with proper path handling
                screenshot_path = await self.take_screenshot(page, self.test_config.get('test_type', 'test'))
                self.log_message.emit(f"Screenshot saved: {screenshot_path}", "info")
                result['screenshot'] = screenshot_path
                
                self.test_complete.emit(result)
                
        except Exception as e:
            self.log_message.emit(f"Test error: {str(e)}", "error")
            self.test_complete.emit({"error": str(e), "passed": False})
        finally:
            if browser:
                try:
                    await browser.close()
                except:
                    # Force kill browser process on Windows if needed
                    if sys.platform == 'win32':
                        browser_name = self.test_config.get('browser', 'chromium')
                        os.system(f'taskkill /F /IM {browser_name}.exe 2>nul')
            
    async def take_screenshot(self, page, test_name):
        """Take screenshot with Windows-safe path handling"""
        # Create screenshots directory
        screenshot_dir = Path("screenshots")
        screenshot_dir.mkdir(exist_ok=True)
        
        # Generate Windows-safe filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{test_name}_{timestamp}.png".replace(" ", "_")
        screenshot_path = screenshot_dir / filename
        
        # Handle long paths on Windows
        if len(str(screenshot_path)) > 260:
            screenshot_path = screenshot_dir / f"test_{timestamp}.png"
        
        await page.screenshot(path=str(screenshot_path))
        return str(screenshot_path)
        
    async def run_position_fix_test(self, page):
        """Enhanced CLAUDETECHMAP position fix validation"""
        self.log_message.emit("Running position fix validation...", "info")
        
        # Wait for D3.js to initialize
        try:
            await page.wait_for_function(
                """() => {
                    return window.allNodes && 
                           Array.isArray(window.allNodes) && 
                           window.allNodes.length > 0;
                }""",
                timeout=10000  # 10 second timeout
            )
            self.log_message.emit("D3.js data detected", "info")
        except Exception as e:
            self.log_message.emit("Timeout waiting for D3.js data", "warning")
            # Try manual data load
            try:
                await page.evaluate("""async () => {
                    const response = await fetch('http://10.0.0.26:8002/api/v1/simple-tech-tree/default/network');
                    const data = await response.json();
                    if (data.nodes) {
                        window.allNodes = data.nodes;
                    }
                }""")
                await page.wait_for_timeout(1000)
            except:
                pass
        
        # Additional wait for D3 force simulation to stabilize
        await page.wait_for_timeout(2000)
        
        # Check positions with better error handling
        nodes_data = await page.evaluate("""() => {
            try {
                if (!window.allNodes || !Array.isArray(window.allNodes)) {
                    return { error: 'allNodes not found or not array', success: false };
                }
                
                const nodes = window.allNodes;
                let validPositions = 0;
                let topLeftCluster = 0;
                let invalidNodes = [];
                
                nodes.forEach((node, index) => {
                    if (typeof node.x === 'number' && typeof node.y === 'number' &&
                        !isNaN(node.x) && !isNaN(node.y)) {
                        validPositions++;
                        
                        // Check for clustering with tolerance
                        if (Math.abs(node.x) <= 20 && Math.abs(node.y) <= 20) {
                            topLeftCluster++;
                        }
                    } else {
                        invalidNodes.push({
                            index: index,
                            id: node.id || 'unknown',
                            x: node.x,
                            y: node.y
                        });
                    }
                });
                
                return {
                    totalNodes: nodes.length,
                    validPositions: validPositions,
                    topLeftCluster: topLeftCluster,
                    invalidNodes: invalidNodes,
                    success: true
                };
            } catch (error) {
                return { error: error.message, success: false };
            }
        }""")
        
        if nodes_data['success']:
            clustered = nodes_data['topLeftCluster']
            total = nodes_data['totalNodes']
            valid = nodes_data['validPositions']
            
            self.log_message.emit(f"Total nodes: {total}", "info")
            self.log_message.emit(f"Valid positions: {valid}/{total}", "info")
            self.log_message.emit(f"Clustered at origin: {clustered}", "info")
            
            if nodes_data['invalidNodes'] and len(nodes_data['invalidNodes']) > 0:
                self.log_message.emit(f"Invalid nodes: {nodes_data['invalidNodes']}", "warning")
            
            # Determine pass/fail
            if valid == 0:
                return {"passed": False, "message": "No valid node positions found"}
            elif clustered == 0:
                self.log_message.emit("✅ Position fix working perfectly - no clustering!", "success")
                return {"passed": True, "message": "No nodes clustered at (0,0)"}
            elif clustered <= total * 0.1:  # Allow up to 10% clustering
                self.log_message.emit(f"✅ Acceptable clustering level ({clustered}/{total})", "success")
                return {"passed": True, "message": f"Only {clustered} nodes near origin (acceptable)"}
            else:
                self.log_message.emit(f"❌ Too many nodes clustered ({clustered}/{total})", "error")
                return {"passed": False, "message": f"{clustered} nodes clustered at origin"}
        else:
            self.log_message.emit(f"Failed to analyze nodes: {nodes_data.get('error', 'Unknown error')}", "error")
            return {"passed": False, "message": nodes_data.get('error', 'Could not analyze positions')}
            
    async def run_basic_test(self, page):
        """Run basic page load test"""
        title = await page.title()
        self.log_message.emit(f"Page title: {title}", "info")
        
        # Check for basic D3.js elements
        try:
            svg = await page.query_selector('svg')
            if svg:
                self.log_message.emit("SVG element found", "info")
        except:
            pass
            
        return {"passed": True, "message": f"Page loaded: {title}"}

class WebSocketServer(QThread):
    """Simple WebSocket server for CC terminal with security improvements"""
    client_connected = pyqtSignal(str)
    client_disconnected = pyqtSignal()
    message_received = pyqtSignal(dict)
    log_message = pyqtSignal(str, str)
    
    def __init__(self, port=8765):
        super().__init__()
        self.port = port
        self.server = None
        self.client = None
        self.running = True
        self._loop = None
        self._server_task = None
        
    def run(self):
        """Run WebSocket server with proper event loop"""
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self.start_server())
        finally:
            self._loop.close()
        
    async def start_server(self):
        """Start WebSocket server with better error handling"""
        try:
            self.log_message.emit(f"Starting WebSocket server on port {self.port}...", "info")
            
            # Try to bind to the port
            try:
                self._server_task = await websockets.serve(
                    self.handle_client, 
                    "0.0.0.0", 
                    self.port,
                    max_size=10 * 1024 * 1024,  # 10MB max message size
                    ping_interval=20,
                    ping_timeout=10
                )
                self.log_message.emit(f"WebSocket server running on ws://0.0.0.0:{self.port}", "success")
                self.log_message.emit("Listening for CC terminal connections...", "info")
                
                while self.running:
                    await asyncio.sleep(0.1)
                    
            except OSError as e:
                if e.errno in (errno.EADDRINUSE, 10048, 48):  # Port in use
                    self.log_message.emit(f"Port {self.port} already in use. Try a different port or close other instances.", "error")
                else:
                    raise
                    
        except Exception as e:
            self.log_message.emit(f"Server error: {str(e)}", "error")
            
    async def handle_client(self, websocket, path):
        """Handle client connection with better error handling"""
        try:
            self.client = websocket
            client_address = websocket.remote_address
            self.client_connected.emit(f"{client_address[0]}:{client_address[1]}")
            self.log_message.emit(f"Client connected from {client_address}", "info")
            
            # Send welcome message
            await websocket.send(json.dumps({
                "type": "welcome",
                "message": "WinTestLab Simple - Ready for testing",
                "version": "1.0.0"
            }))
            
            # Handle messages with size validation
            async for message in websocket:
                try:
                    # Check message size
                    if len(message) > 1024 * 1024:  # 1MB limit for individual messages
                        await websocket.send(json.dumps({
                            "type": "error",
                            "message": "Message too large (max 1MB)"
                        }))
                        continue
                        
                    data = json.loads(message)
                    self.message_received.emit(data)
                    
                    # Simple message handling
                    if data.get('type') == 'test_request':
                        # Basic URL validation
                        test_config = data.get('test_config', {})
                        url = test_config.get('url', '')
                        
                        if url.startswith('file://'):
                            await websocket.send(json.dumps({
                                "type": "error",
                                "message": "Local file URLs not allowed"
                            }))
                            continue
                            
                        await websocket.send(json.dumps({
                            "type": "test_accepted",
                            "message": "Test request received"
                        }))
                        
                except json.JSONDecodeError:
                    self.log_message.emit("Invalid JSON received", "error")
                    await websocket.send(json.dumps({
                        "type": "error",
                        "message": "Invalid JSON format"
                    }))
                except Exception as e:
                    self.log_message.emit(f"Message handling error: {str(e)}", "error")
                    
        except websockets.exceptions.ConnectionClosed:
            self.log_message.emit("Client disconnected", "info")
        finally:
            self.client = None
            self.client_disconnected.emit()
            
    async def send_message(self, message):
        """Send message to connected client"""
        if self.client:
            try:
                await self.client.send(json.dumps(message))
            except:
                self.log_message.emit("Failed to send message to client", "error")
                
    def stop(self):
        """Stop server gracefully"""
        self.running = False
        if self._server_task:
            self._server_task.close()

class SimpleMainWindow(QMainWindow):
    """Simple main window for WinTestLab with all fixes applied"""
    
    def __init__(self):
        super().__init__()
        self.websocket_server = None
        self.test_runner = None
        self.init_ui()
        self.apply_dark_theme()
        self.check_permissions()
        self.start_websocket_server()
        
    def check_permissions(self):
        """Check write permissions for screenshots"""
        test_file = Path("test_permission.tmp")
        try:
            test_file.touch()
            test_file.unlink()
        except PermissionError:
            QMessageBox.warning(
                self, 
                "Permission Warning",
                "No write permissions in current directory.\n"
                "Screenshots may fail. Consider running as administrator."
            )
        
    def init_ui(self):
        """Initialize UI"""
        self.setWindowTitle("WinTestLab Simple - Playwright Testing")
        self.setGeometry(100, 100, 1000, 700)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # Connection status
        status_group = QGroupBox("Connection Status")
        status_layout = QHBoxLayout()
        self.status_label = QLabel("WebSocket: Starting...")
        self.status_label.setStyleSheet("QLabel { padding: 10px; background-color: #6c757d; }")
        status_layout.addWidget(self.status_label)
        
        # Add firewall help button
        firewall_btn = QPushButton("Firewall Help")
        firewall_btn.clicked.connect(self.show_firewall_help)
        status_layout.addWidget(firewall_btn)
        
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        # Quick test controls
        test_group = QGroupBox("Quick Test")
        test_layout = QVBoxLayout()
        
        # URL input
        url_layout = QHBoxLayout()
        url_layout.addWidget(QLabel("URL:"))
        self.url_input = QLineEdit("http://10.0.0.26:4004/tech-tree-from-working-latest.html")
        url_layout.addWidget(self.url_input)
        test_layout.addLayout(url_layout)
        
        # Test type and browser
        controls_layout = QHBoxLayout()
        
        self.test_type = QComboBox()
        self.test_type.addItems(["position_fix", "basic_load"])
        controls_layout.addWidget(QLabel("Test:"))
        controls_layout.addWidget(self.test_type)
        
        self.browser_select = QComboBox()
        self.browser_select.addItems(["chromium", "firefox", "webkit"])
        controls_layout.addWidget(QLabel("Browser:"))
        controls_layout.addWidget(self.browser_select)
        
        self.run_test_btn = QPushButton("Run Test")
        self.run_test_btn.clicked.connect(self.run_test)
        self.run_test_btn.setStyleSheet("""
            QPushButton:disabled {
                background-color: #6c757d;
                color: #cccccc;
            }
        """)
        controls_layout.addWidget(self.run_test_btn)
        
        test_layout.addLayout(controls_layout)
        test_group.setLayout(test_layout)
        layout.addWidget(test_group)
        
        # Log output
        log_group = QGroupBox("Test Log")
        log_layout = QVBoxLayout()
        
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        log_layout.addWidget(self.log_output)
        
        # Clear button
        clear_btn = QPushButton("Clear Log")
        clear_btn.clicked.connect(self.log_output.clear)
        log_layout.addWidget(clear_btn)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        # Add initial log
        self.add_log("WinTestLab Simple started", "info")
        self.add_log(f"Working directory: {os.getcwd()}", "info")
        
    def apply_dark_theme(self):
        """Apply dark theme"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
            }
            QGroupBox {
                background-color: #3c3c3c;
                border: 1px solid #555;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                color: #ffffff;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QLabel {
                color: #ffffff;
            }
            QLineEdit, QComboBox {
                background-color: #3c3c3c;
                border: 1px solid #555;
                padding: 5px;
                color: #ffffff;
                border-radius: 3px;
            }
            QPushButton {
                background-color: #0d7377;
                color: white;
                border: none;
                padding: 8px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #14ffec;
                color: #212121;
            }
            QTextEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #555;
                font-family: Consolas, Monaco, 'Courier New', monospace;
            }
        """)
        
    def show_firewall_help(self):
        """Show firewall configuration help"""
        help_text = """To allow connections through Windows Firewall:

1. Run Command Prompt as Administrator
2. Execute this command:

netsh advfirewall firewall add rule name="WinTestLab" dir=in action=allow protocol=TCP localport=8765

3. To remove the rule later:
netsh advfirewall firewall delete rule name="WinTestLab"
"""
        QMessageBox.information(self, "Firewall Configuration", help_text)
        
    def start_websocket_server(self):
        """Start WebSocket server"""
        self.websocket_server = WebSocketServer()
        self.websocket_server.client_connected.connect(self.on_client_connected)
        self.websocket_server.client_disconnected.connect(self.on_client_disconnected)
        self.websocket_server.message_received.connect(self.on_message_received)
        self.websocket_server.log_message.connect(self.add_log)
        self.websocket_server.start()
        
    def on_client_connected(self, address):
        """Handle client connection"""
        self.status_label.setText(f"WebSocket: Connected to {address}")
        self.status_label.setStyleSheet("QLabel { padding: 10px; background-color: #28a745; color: white; }")
        
    def on_client_disconnected(self):
        """Handle client disconnection"""
        self.status_label.setText("WebSocket: Listening on port 8765")
        self.status_label.setStyleSheet("QLabel { padding: 10px; background-color: #ffc107; }")
        
    def on_message_received(self, message):
        """Handle received message"""
        self.add_log(f"Received: {message.get('type', 'unknown')}", "info")
        
        # Handle test request
        if message.get('type') == 'test_request':
            test_config = message.get('test_config', {})
            self.run_test_from_config(test_config)
            
    def run_test(self):
        """Run test from UI"""
        if not self.url_input.text():
            QMessageBox.warning(self, "Error", "Please enter a URL")
            return
            
        test_config = {
            'url': self.url_input.text(),
            'test_type': self.test_type.currentText(),
            'browser': self.browser_select.currentText()
        }
        self.run_test_from_config(test_config)
        
    def run_test_from_config(self, test_config):
        """Run test with config"""
        # Prevent multiple simultaneous tests
        if self.test_runner and self.test_runner.isRunning():
            self.add_log("Test already running, please wait...", "warning")
            return
            
        self.run_test_btn.setEnabled(False)
        
        self.test_runner = PlaywrightTestRunner(test_config)
        self.test_runner.log_message.connect(self.add_log)
        self.test_runner.test_complete.connect(self.on_test_complete)
        self.test_runner.finished.connect(lambda: self.run_test_btn.setEnabled(True))
        self.test_runner.start()
        
    def on_test_complete(self, result):
        """Handle test completion"""
        self.run_test_btn.setEnabled(True)
        
        if result.get('passed'):
            self.add_log(f"✅ Test passed: {result.get('message')}", "success")
        else:
            self.add_log(f"❌ Test failed: {result.get('message', result.get('error'))}", "error")
            
        # Send result to CC terminal if connected
        if self.websocket_server and self.websocket_server.client:
            # Use thread-safe approach
            loop = self.websocket_server._loop
            if loop and loop.is_running():
                asyncio.run_coroutine_threadsafe(
                    self.websocket_server.send_message({
                        "type": "test_result",
                        "result": result
                    }),
                    loop
                )
            
    def add_log(self, message, level="info"):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # Color based on level
        colors = {
            "info": "#ffffff",
            "success": "#28a745",
            "error": "#dc3545",
            "warning": "#ffc107"
        }
        
        color = colors.get(level, "#ffffff")
        
        self.log_output.moveCursor(QTextCursor.MoveOperation.End)
        self.log_output.insertHtml(
            f'<span style="color: #666666">[{timestamp}]</span> '
            f'<span style="color: {color}">{message}</span><br>'
        )
        self.log_output.moveCursor(QTextCursor.MoveOperation.End)
        
    def closeEvent(self, event):
        """Handle close event with timeout"""
        if self.websocket_server:
            self.websocket_server.stop()
            if not self.websocket_server.wait(5000):  # 5 second timeout
                self.websocket_server.terminate()
        event.accept()

def main():
    """Main entry point"""
    app = QApplication(sys.argv)
    
    # Set application metadata
    app.setApplicationName("WinTestLab Simple")
    app.setOrganizationName("CLAUDETECHMAP")
    
    # Set application style
    app.setStyle("Fusion")
    
    window = SimpleMainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
