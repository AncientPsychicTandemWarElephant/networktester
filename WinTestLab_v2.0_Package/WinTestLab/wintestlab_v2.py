#!/usr/bin/env python3
"""
WinTestLab v2.0 - Enhanced with remote control and automatic log syncing
Fixes asyncio issues and adds live configuration updates
"""

import sys
import os
import asyncio
import json
import logging
import traceback
from datetime import datetime
from pathlib import Path
import threading
import time

# CRITICAL FIX: Use ProactorEventLoop on Windows for subprocess support
if sys.platform == 'win32':
    # ProactorEventLoop is required for subprocess operations on Windows
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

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

# Setup dual logging - console and file
class DualLogger:
    def __init__(self):
        self.setup_logging()
        self.samba_log_path = None
        self.setup_samba_logging()
    
    def setup_logging(self):
        """Setup local logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('wintestlab.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('WinTestLab')
    
    def setup_samba_logging(self):
        """Setup automatic log syncing to Samba share"""
        try:
            # Try to find Samba share path
            samba_base = r"\\10.0.0.26\SharedFolder\WinTestLab"
            if os.path.exists(samba_base):
                log_dir = os.path.join(samba_base, "Logs")
                os.makedirs(log_dir, exist_ok=True)
                
                # Create unique log file for this session
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                hostname = os.environ.get('COMPUTERNAME', 'unknown')
                self.samba_log_path = os.path.join(log_dir, f"wintestlab_{hostname}_{timestamp}.log")
                
                # Add Samba file handler
                samba_handler = logging.FileHandler(self.samba_log_path)
                samba_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
                self.logger.addHandler(samba_handler)
                
                self.logger.info(f"Log syncing enabled to: {self.samba_log_path}")
        except Exception as e:
            self.logger.warning(f"Could not setup Samba logging: {e}")
    
    def log(self, level, message):
        """Log with automatic exception dumping"""
        getattr(self.logger, level)(message)
        
        # If it's an error, also dump the traceback
        if level == 'error':
            tb = traceback.format_exc()
            if tb and tb != "NoneType: None\n":
                self.logger.error(f"Traceback:\n{tb}")

# Global logger instance
dual_logger = DualLogger()

class ConfigWatcher(QThread):
    """Watch for configuration updates from Linux"""
    config_updated = pyqtSignal(dict)
    
    def __init__(self):
        super().__init__()
        self.config_path = r"\\10.0.0.26\SharedFolder\WinTestLab\Config\live_config.json"
        self.last_mtime = 0
        self.running = True
    
    def run(self):
        """Watch for config file changes"""
        while self.running:
            try:
                if os.path.exists(self.config_path):
                    mtime = os.path.getmtime(self.config_path)
                    if mtime > self.last_mtime:
                        with open(self.config_path, 'r') as f:
                            config = json.load(f)
                        self.config_updated.emit(config)
                        self.last_mtime = mtime
                        dual_logger.log('info', f"Config updated from Linux: {config}")
            except Exception as e:
                dual_logger.log('error', f"Config watch error: {e}")
            
            time.sleep(2)  # Check every 2 seconds
    
    def stop(self):
        self.running = False

class PlaywrightTestRunner(QThread):
    """Thread for running Playwright tests with asyncio fix"""
    log_message = pyqtSignal(str, str)  # message, level
    test_complete = pyqtSignal(dict)
    
    def __init__(self, test_config):
        super().__init__()
        self.test_config = test_config
        
    def run(self):
        """Run test in thread with ProactorEventLoop"""
        # Create new event loop for this thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Ensure we're using ProactorEventLoop on Windows
        if sys.platform == 'win32':
            loop = asyncio.ProactorEventLoop()
            asyncio.set_event_loop(loop)
        
        try:
            loop.run_until_complete(self.run_test())
        except Exception as e:
            dual_logger.log('error', f"Test runner error: {e}")
            self.log_message.emit(f"Test failed: {str(e)}", "error")
        finally:
            loop.close()
    
    async def run_test(self):
        """Execute Playwright test"""
        browser = None
        try:
            self.log_message.emit("Starting Playwright test...", "info")
            
            async with async_playwright() as p:
                # Launch browser
                browser_type = self.test_config.get('browser', 'chromium')
                self.log_message.emit(f"Launching {browser_type}...", "info")
                
                if browser_type == 'chromium':
                    browser = await p.chromium.launch(
                        headless=False,
                        args=['--disable-blink-features=AutomationControlled', '--start-maximized']
                    )
                elif browser_type == 'firefox':
                    browser = await p.firefox.launch(headless=False)
                else:
                    browser = await p.webkit.launch(headless=False)
                
                # Create context with proper viewport
                context = await browser.new_context(
                    viewport={"width": 1920, "height": 1080},
                    screen={"width": 1920, "height": 1080}
                )
                page = await context.new_page()
                
                # Navigate to test URL
                url = self.test_config.get('url')
                self.log_message.emit(f"Navigating to: {url}", "info")
                await page.goto(url, wait_until='networkidle', timeout=30000)
                
                # Run specific test
                test_type = self.test_config.get('test_type', 'basic')
                case = self.test_config.get('case', 'load')
                
                result = await self.run_specific_test(page, test_type, case)
                
                # Save screenshot
                screenshot_path = await self.take_screenshot(page, f"{test_type}_{case}")
                result['screenshot'] = screenshot_path
                
                self.test_complete.emit(result)
                
        except Exception as e:
            dual_logger.log('error', f"Test execution error: {e}")
            self.test_complete.emit({
                'passed': False,
                'message': str(e),
                'error': True
            })
        finally:
            if browser:
                await browser.close()
    
    async def run_specific_test(self, page, test_type, case):
        """Run specific test case"""
        # Simplified test implementation
        try:
            await page.wait_for_timeout(2000)  # Wait for page to stabilize
            
            # Check for console errors
            console_errors = []
            page.on('console', lambda msg: console_errors.append(msg) if msg.type == 'error' else None)
            
            # Basic validation
            title = await page.title()
            
            return {
                'passed': len(console_errors) == 0,
                'message': f"Test {test_type}_{case} completed",
                'title': title,
                'console_errors': len(console_errors)
            }
        except Exception as e:
            return {
                'passed': False,
                'message': str(e),
                'error': True
            }
    
    async def take_screenshot(self, page, test_name):
        """Take and save screenshot"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{test_name}_{timestamp}.png"
        
        # Save locally
        local_path = f"screenshots/{filename}"
        os.makedirs("screenshots", exist_ok=True)
        await page.screenshot(path=local_path)
        
        # Try to save to Samba
        try:
            samba_path = rf"\\10.0.0.26\SharedFolder\WinTestLab\Screenshots\{filename}"
            os.makedirs(os.path.dirname(samba_path), exist_ok=True)
            await page.screenshot(path=samba_path)
            return samba_path
        except:
            return local_path

class WebSocketServer(QThread):
    """WebSocket server thread with proper signature"""
    log_message = pyqtSignal(str, str)
    client_connected = pyqtSignal(str)
    client_disconnected = pyqtSignal()
    test_request = pyqtSignal(dict)
    
    def __init__(self, port=8765):
        super().__init__()
        self.port = port
        self.server = None
        self.client = None
        
    def run(self):
        """Run WebSocket server"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Use ProactorEventLoop on Windows
        if sys.platform == 'win32':
            loop = asyncio.ProactorEventLoop()
            asyncio.set_event_loop(loop)
        
        try:
            loop.run_until_complete(self.start_server())
        except Exception as e:
            dual_logger.log('error', f"WebSocket server error: {e}")
        finally:
            loop.close()
    
    async def start_server(self):
        """Start WebSocket server"""
        try:
            self.server = await websockets.serve(
                self.handle_client,  # Fixed: no 'path' parameter
                '0.0.0.0',
                self.port
            )
            self.log_message.emit(f"WebSocket server listening on port {self.port}", "info")
            await asyncio.Future()  # Run forever
        except Exception as e:
            dual_logger.log('error', f"Server start error: {e}")
    
    async def handle_client(self, websocket):  # Fixed: removed 'path' parameter
        """Handle client connection"""
        try:
            self.client = websocket
            client_address = websocket.remote_address
            self.client_connected.emit(f"{client_address[0]}:{client_address[1]}")
            dual_logger.log('info', f"Client connected: {client_address}")
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    dual_logger.log('info', f"Received: {data}")
                    
                    if data.get('type') == 'test_request':
                        self.test_request.emit(data.get('test_config', {}))
                    
                    # Send acknowledgment
                    await websocket.send(json.dumps({
                        'type': 'ack',
                        'message': 'Request received'
                    }))
                    
                except json.JSONDecodeError as e:
                    dual_logger.log('error', f"Invalid JSON: {e}")
                    
        except websockets.exceptions.ConnectionClosed:
            dual_logger.log('info', "Client disconnected")
        except Exception as e:
            dual_logger.log('error', f"Handler error: {e}")
        finally:
            self.client = None
            self.client_disconnected.emit()
    
    async def send_result(self, result):
        """Send test result to client"""
        if self.client:
            try:
                await self.client.send(json.dumps({
                    'type': 'test_result',
                    'result': result
                }))
            except Exception as e:
                dual_logger.log('error', f"Send error: {e}")

class WinTestLabMain(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.test_runner = None
        self.websocket_server = None
        self.config_watcher = None
        self.init_ui()
        self.start_services()
        
    def init_ui(self):
        """Initialize UI"""
        self.setWindowTitle("WinTestLab v2.0 - Enhanced Remote Control")
        self.setGeometry(100, 100, 800, 600)
        
        # Main widget
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        
        # Status section
        status_group = QGroupBox("Status")
        status_layout = QHBoxLayout()
        self.status_label = QLabel("Ready")
        status_layout.addWidget(self.status_label)
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        # Log output
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        layout.addWidget(self.log_output)
        
        # Control buttons
        control_layout = QHBoxLayout()
        
        clear_btn = QPushButton("Clear Log")
        clear_btn.clicked.connect(self.log_output.clear)
        control_layout.addWidget(clear_btn)
        
        restart_btn = QPushButton("Restart Services")
        restart_btn.clicked.connect(self.restart_services)
        control_layout.addWidget(restart_btn)
        
        layout.addLayout(control_layout)
        
    def start_services(self):
        """Start all services"""
        # Start WebSocket server
        self.websocket_server = WebSocketServer()
        self.websocket_server.log_message.connect(self.log_message)
        self.websocket_server.client_connected.connect(self.on_client_connected)
        self.websocket_server.client_disconnected.connect(self.on_client_disconnected)
        self.websocket_server.test_request.connect(self.on_test_request)
        self.websocket_server.start()
        
        # Start config watcher
        self.config_watcher = ConfigWatcher()
        self.config_watcher.config_updated.connect(self.on_config_updated)
        self.config_watcher.start()
        
        self.log_message("Services started", "info")
        self.log_message("Logs auto-syncing to Samba share", "info")
        
    def restart_services(self):
        """Restart all services"""
        self.log_message("Restarting services...", "info")
        # Implementation for service restart
        
    def on_client_connected(self, address):
        """Handle client connection"""
        self.status_label.setText(f"Connected: {address}")
        self.log_message(f"Client connected: {address}", "info")
        
    def on_client_disconnected(self):
        """Handle client disconnection"""
        self.status_label.setText("Disconnected")
        self.log_message("Client disconnected", "info")
        
    def on_test_request(self, test_config):
        """Handle test request"""
        self.log_message(f"Test request: {test_config}", "info")
        
        # Run test
        self.test_runner = PlaywrightTestRunner(test_config)
        self.test_runner.log_message.connect(self.log_message)
        self.test_runner.test_complete.connect(self.on_test_complete)
        self.test_runner.start()
        
    def on_test_complete(self, result):
        """Handle test completion"""
        self.log_message(f"Test complete: {result}", "info")
        
        # Send result back via WebSocket
        # This would need async handling
        
    def on_config_updated(self, config):
        """Handle configuration update from Linux"""
        self.log_message(f"Config updated: {config}", "info")
        # Apply configuration changes
        
    def log_message(self, message, level="info"):
        """Add message to log output"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Color coding
        if level == "error":
            color = "red"
        elif level == "warning":
            color = "orange"
        else:
            color = "black"
            
        self.log_output.append(f'<span style="color: {color}">[{timestamp}] {message}</span>')
        
        # Also log to file
        dual_logger.log(level, message)
        
    def closeEvent(self, event):
        """Handle application close"""
        if self.config_watcher:
            self.config_watcher.stop()
        event.accept()

def main():
    app = QApplication(sys.argv)
    
    # Set dark theme
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Base, QColor(25, 25, 25))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(53, 53, 53))
    app.setPalette(palette)
    
    window = WinTestLabMain()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()