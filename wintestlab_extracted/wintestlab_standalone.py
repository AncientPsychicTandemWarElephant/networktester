#!/usr/bin/env python3
"""
WinTestLab v4.3.1 - Standalone Version
Simplified version without Flask dependency
"""

import sys
import json
import asyncio
import logging
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, Set
import uuid

# Import security layer
try:
    from websocket_security import WebSocketSecurityLayer
    HAS_SECURITY = True
except ImportError:
    HAS_SECURITY = False
    print("Warning: Security layer not available. WebSocket security disabled.")
    print("Ensure websocket_security.py is in the same directory.")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# PyQt6 imports
try:
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QPushButton, QTextEdit, QLabel, QLineEdit, QComboBox, QGroupBox,
        QTabWidget, QListWidget, QSplitter, QMessageBox
    )
    from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
    from PyQt6.QtGui import QFont, QTextCursor, QIcon
except ImportError as e:
    print(f"Error: PyQt6 not installed. Please run: pip install PyQt6==6.4.2")
    sys.exit(1)

# Async imports
try:
    import qasync
    from qasync import QEventLoop, asyncSlot
except ImportError:
    print(f"Error: qasync not installed. Please run: pip install qasync")
    sys.exit(1)

# WebSocket imports
try:
    import websockets
    from websockets.server import WebSocketServerProtocol
except ImportError:
    print(f"Error: websockets not installed. Please run: pip install websockets")
    sys.exit(1)

# Playwright imports
try:
    from playwright.async_api import async_playwright, Browser, Page
except ImportError:
    print(f"Error: playwright not installed. Please run: pip install playwright")
    print(f"Then run: python -m playwright install chromium")
    sys.exit(1)


class PyQt6WebSocketServer(QThread):
    """WebSocket server for PyQt6 GUI with security"""
    
    log_message = pyqtSignal(str)
    test_request = pyqtSignal(dict)
    client_connected = pyqtSignal(str)
    client_disconnected = pyqtSignal(str)
    security_status_changed = pyqtSignal(dict)
    
    def __init__(self, port: int = 8765, security_config: str = "security_config.json", environment: str = "production"):
        super().__init__()
        self.port = port
        self.clients: Dict[str, Dict] = {}  # Changed to track client details
        self.test_queue = []
        self.loop = None
        self.server = None
        self.running = False
        
        # Initialize security layer
        if HAS_SECURITY:
            self.security = WebSocketSecurityLayer(security_config, environment)
            self.log_message.emit(f"Security layer initialized (environment: {environment})")
            security_info = self.security.get_security_info()
            self.security_status_changed.emit(security_info)
        else:
            self.security = None
            self.log_message.emit("Warning: Security layer disabled")
        
    def run(self):
        """Run server"""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        if sys.platform == 'win32':
            self.loop = asyncio.ProactorEventLoop()
            asyncio.set_event_loop(self.loop)
            
        try:
            self.running = True
            self.loop.run_until_complete(self.start_server())
        except Exception as e:
            self.log_message.emit(f"Server error: {e}")
        finally:
            self.loop.close()
            
    async def start_server(self):
        """Start WebSocket server"""
        async def handler_wrapper(websocket, *args):
            await self.handle_client(websocket)
        
        self.server = await websockets.serve(
            handler_wrapper,
            '0.0.0.0',
            self.port
        )
        
        self.log_message.emit(f"WebSocket server listening on port {self.port}")
        await asyncio.Future()  # Run forever
            
    def _get_client_ip(self, websocket) -> str:
        """Extract client IP address"""
        try:
            if hasattr(websocket, 'remote_address'):
                return websocket.remote_address[0]
            return 'unknown'
        except:
            return 'unknown'
    
    def _extract_headers(self, websocket) -> Dict[str, str]:
        """Extract headers from WebSocket connection"""
        try:
            headers = {}
            if hasattr(websocket, 'request_headers'):
                for name, value in websocket.request_headers:
                    headers[name.decode()] = value.decode()
            return headers
        except:
            return {}
    
    async def handle_client(self, websocket):
        """Handle client connection with security validation"""
        connection_id = str(uuid.uuid4())
        client_ip = self._get_client_ip(websocket)
        
        # Security validation
        if self.security:
            headers = self._extract_headers(websocket)
            valid, reason, user_payload = self.security.validate_connection(headers, client_ip, connection_id)
            
            if not valid:
                self.log_message.emit(f"Connection rejected from {client_ip}: {reason}")
                await websocket.send(json.dumps({
                    'type': 'error',
                    'message': f'Connection rejected: {reason}'
                }))
                await websocket.close()
                return
        else:
            user_payload = {'user_id': 'anonymous', 'permissions': ['test_execution']}
        
        # Store client info
        client_info = {
            'websocket': websocket,
            'ip': client_ip,
            'connection_id': connection_id,
            'user_payload': user_payload,
            'connected_at': datetime.now()
        }
        self.clients[connection_id] = client_info
        
        self.client_connected.emit(f"{client_ip} (User: {user_payload.get('user_id', 'anonymous')})")
        
        try:
            # Send welcome message with security info
            security_info = self.security.get_security_info() if self.security else {'authentication_required': False}
            await websocket.send(json.dumps({
                'type': 'welcome',
                'version': '4.3.1-pyqt6-secure',
                'message': 'Connected to WinTestLab PyQt6 (Secured)',
                'features': ['browser-testing', 'remote-control', 'security'],
                'security': security_info,
                'user_id': user_payload.get('user_id', 'anonymous'),
                'permissions': user_payload.get('permissions', [])
            }))
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    
                    # Security validation for message
                    if self.security:
                        valid, reason = self.security.validate_message(data, client_ip, user_payload)
                        if not valid:
                            await websocket.send(json.dumps({
                                'type': 'error',
                                'message': f'Message rejected: {reason}'
                            }))
                            continue
                    
                    await self.process_message(websocket, data, client_info)
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({
                        'type': 'error',
                        'message': 'Invalid JSON'
                    }))
                    
        except websockets.exceptions.ConnectionClosed:
            pass
        except Exception as e:
            self.log_message.emit(f"Handler error: {e}")
        finally:
            # Clean up client connection
            if connection_id in self.clients:
                del self.clients[connection_id]
            
            # Remove from security layer
            if self.security:
                self.security.remove_connection(client_ip, connection_id)
            
            self.client_disconnected.emit(f"{client_ip} (Connection: {connection_id[:8]}...)")
            
    async def process_message(self, websocket, data, client_info: Dict):
        """Process incoming message with security context"""
        msg_type = data.get('type', '')
        user_id = client_info['user_payload'].get('user_id', 'anonymous')
        client_ip = client_info['ip']
        
        if msg_type == 'test_request':
            test_config = data.get('test_config', {})
            test_config['requested_by'] = user_id
            test_config['client_ip'] = client_ip
            test_config['request_time'] = datetime.now().isoformat()
            
            self.test_queue.append(test_config)
            self.test_request.emit(test_config)
            self.log_message.emit(f"Test request from {user_id}@{client_ip}: {test_config.get('test_type', 'unknown')}")
            
            await websocket.send(json.dumps({
                'type': 'ack',
                'message': 'Test queued',
                'queue_position': len(self.test_queue)
            }))
            
        elif msg_type == 'queue_status':
            await websocket.send(json.dumps({
                'type': 'queue_status',
                'queue_length': len(self.test_queue),
                'queue': [t.get('test_id', 'unknown') for t in self.test_queue]
            }))
            
        elif msg_type == 'clear_queue':
            # Check permission for queue management
            permissions = client_info['user_payload'].get('permissions', [])
            if 'queue_management' not in permissions and 'admin' not in permissions:
                await websocket.send(json.dumps({
                    'type': 'error',
                    'message': 'Insufficient permissions for queue management'
                }))
                return
            
            self.test_queue.clear()
            self.kill_all_browsers()
            self.log_message.emit(f"Queue cleared by {user_id}@{client_ip}")
            
            await websocket.send(json.dumps({
                'type': 'cleared',
                'message': 'Queue cleared and browsers killed'
            }))
            
        elif msg_type == 'ping':
            await websocket.send(json.dumps({
                'type': 'pong',
                'timestamp': datetime.now().isoformat()
            }))
            
    async def broadcast_result(self, result):
        """Send result to all clients"""
        if self.clients:
            message = json.dumps({'type': 'test_result', **result})
            for client in list(self.clients):
                try:
                    await client.send(message)
                except:
                    self.clients.discard(client)
                    
    def send_result_sync(self, result):
        """Thread-safe result sending"""
        if self.loop and self.clients and self.running:
            asyncio.run_coroutine_threadsafe(
                self.broadcast_result(result),
                self.loop
            )
    
    def generate_auth_token(self, user_id: str, permissions: list = None) -> str:
        """Generate authentication token for client"""
        if self.security:
            return self.security.generate_auth_token(user_id, permissions or ['test_execution'])
        return "auth-disabled"
    
    def get_security_status(self) -> Dict[str, Any]:
        """Get current security status"""
        if self.security:
            info = self.security.get_security_info()
            info['connected_clients'] = len(self.clients)
            info['active_connections'] = [
                {
                    'user_id': client['user_payload'].get('user_id'),
                    'ip': client['ip'],
                    'connected_at': client['connected_at'].isoformat(),
                    'connection_id': client['connection_id'][:8] + '...'
                }
                for client in self.clients.values()
            ]
            return info
        return {'security_enabled': False, 'connected_clients': len(self.clients)}
            
    def kill_all_browsers(self):
        """Kill all browser processes"""
        if sys.platform == 'win32':
            for browser in ['chrome.exe', 'msedge.exe', 'firefox.exe', 'chromium.exe']:
                try:
                    subprocess.run(['taskkill', '/F', '/IM', browser], 
                                 capture_output=True, timeout=2)
                except:
                    pass
                    
    def stop(self):
        """Stop the server"""
        self.running = False
        if self.loop:
            try:
                if self.server:
                    self.server.close()
                self.loop.call_soon_threadsafe(self.loop.stop)
            except:
                pass


class TestRunner(QThread):
    """Background thread for running browser tests"""
    
    log_signal = pyqtSignal(str)
    result_signal = pyqtSignal(dict)
    
    def __init__(self, test_config: Dict[str, Any]):
        super().__init__()
        self.test_config = test_config
        
    def run(self):
        """Run the test in background thread"""
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            result = loop.run_until_complete(self._run_test())
            self.result_signal.emit(result)
        except Exception as e:
            self.log_signal.emit(f"Test error: {e}")
            self.result_signal.emit({
                "success": False,
                "error": str(e)
            })
        finally:
            loop.close()
    
    async def _run_test(self):
        """Execute the actual browser test"""
        self.log_signal.emit(f"Starting test: {self.test_config.get('test_type', 'unknown')}")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            page = await browser.new_page()
            
            try:
                url = self.test_config.get('url', 'https://www.google.com')
                self.log_signal.emit(f"Navigating to: {url}")
                await page.goto(url, wait_until='networkidle')
                
                # Take screenshot
                screenshot_path = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                await page.screenshot(path=screenshot_path)
                self.log_signal.emit(f"Screenshot saved: {screenshot_path}")
                
                # Basic validation
                title = await page.title()
                self.log_signal.emit(f"Page title: {title}")
                
                result = {
                    "success": True,
                    "title": title,
                    "screenshot": screenshot_path,
                    "timestamp": datetime.now().isoformat()
                }
                
                return result
                
            finally:
                await browser.close()


class WinTestLabGUI(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.websocket_server = None
        self.test_runner = None
        self.websocket_server_thread = None
        self.init_ui()
        
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("🧪 WinTestLab v4.3.1 - Standalone")
        self.setGeometry(100, 100, 1200, 800)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        
        # Header
        header = QLabel("WinTestLab v4.3.1 - Distributed Browser Testing")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        header.setFont(font)
        main_layout.addWidget(header)
        
        # Control panel
        control_panel = self.create_control_panel()
        main_layout.addWidget(control_panel)
        
        # Main content area with tabs
        tabs = QTabWidget()
        
        # WebSocket tab
        ws_widget = self.create_websocket_tab()
        tabs.addTab(ws_widget, "WebSocket Server")
        
        # Test tab
        test_widget = self.create_test_tab()
        tabs.addTab(test_widget, "Browser Tests")
        
        # Logs tab
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        tabs.addTab(self.log_area, "Logs")
        
        main_layout.addWidget(tabs)
        
        # Status bar
        self.status_label = QLabel("Ready")
        main_layout.addWidget(self.status_label)
        
        self.log("WinTestLab v4.3.1 Standalone initialized")
        
    def create_control_panel(self) -> QGroupBox:
        """Create the control panel"""
        group = QGroupBox("Control Panel")
        layout = QHBoxLayout()
        
        # Port input
        layout.addWidget(QLabel("WebSocket Port:"))
        self.port_input = QLineEdit("8765")
        self.port_input.setMaximumWidth(100)
        layout.addWidget(self.port_input)
        
        # Start/Stop button
        self.ws_button = QPushButton("Start WebSocket Server")
        self.ws_button.clicked.connect(self.toggle_websocket_server)
        layout.addWidget(self.ws_button)
        
        # Test button
        self.test_button = QPushButton("Run Test")
        self.test_button.clicked.connect(self.run_test)
        layout.addWidget(self.test_button)
        
        layout.addStretch()
        group.setLayout(layout)
        return group
        
    def create_websocket_tab(self) -> QWidget:
        """Create WebSocket server tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        info_label = QLabel("WebSocket server for receiving test requests from Linux VM")
        layout.addWidget(info_label)
        
        self.ws_log = QTextEdit()
        self.ws_log.setReadOnly(True)
        layout.addWidget(self.ws_log)
        
        widget.setLayout(layout)
        return widget
        
    def create_test_tab(self) -> QWidget:
        """Create browser test tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Test configuration
        config_group = QGroupBox("Test Configuration")
        config_layout = QVBoxLayout()
        
        # URL input
        url_layout = QHBoxLayout()
        url_layout.addWidget(QLabel("URL:"))
        self.url_input = QLineEdit("http://10.0.0.26:4004/tech-tree-from-working-latest.html")
        url_layout.addWidget(self.url_input)
        config_layout.addLayout(url_layout)
        
        # Test type
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("Test Type:"))
        self.test_type = QComboBox()
        self.test_type.addItems(["basic_load", "position_fix", "d3_interaction"])
        type_layout.addWidget(self.test_type)
        type_layout.addStretch()
        config_layout.addLayout(type_layout)
        
        config_group.setLayout(config_layout)
        layout.addWidget(config_group)
        
        # Test results
        self.test_results = QTextEdit()
        self.test_results.setReadOnly(True)
        layout.addWidget(self.test_results)
        
        widget.setLayout(layout)
        return widget
        
    def toggle_websocket_server(self):
        """Start or stop WebSocket server"""
        if self.websocket_server is None:
            self.start_websocket_server()
        else:
            self.stop_websocket_server()
            
    def start_websocket_server(self):
        """Start the WebSocket server with security"""
        try:
            port = int(self.port_input.text())
            environment = getattr(self, 'environment', 'production')  # Default to production
            
            self.log(f"Starting secure WebSocket server on port {port} (env: {environment})")
            
            self.websocket_server_thread = PyQt6WebSocketServer(port, "security_config.json", environment)
            self.websocket_server_thread.log_message.connect(self.log)
            self.websocket_server_thread.test_request.connect(self.handle_remote_test_request)
            self.websocket_server_thread.client_connected.connect(lambda addr: self.ws_log.append(f"Client connected: {addr}"))
            self.websocket_server_thread.client_disconnected.connect(lambda addr: self.ws_log.append(f"Client disconnected: {addr}"))
            self.websocket_server_thread.security_status_changed.connect(self.update_security_display)
            
            self.websocket_server_thread.start()
            
            self.ws_button.setText("Stop WebSocket Server")
            self.port_input.setEnabled(False)
            self.status_label.setText(f"Secure WebSocket server running on port {port} ({environment})")
            self.ws_log.append(f"Secure server started on port {port}")
            self.websocket_server = True
            
        except ValueError:
            QMessageBox.critical(self, "Invalid Port", "Please enter a valid port number")
        except Exception as e:
            self.log(f"Failed to start WebSocket server: {e}")
            QMessageBox.critical(self, "Error", f"Failed to start server: {e}")
            
    def stop_websocket_server(self):
        """Stop the WebSocket server"""
        if self.websocket_server_thread:
            self.log("Stopping WebSocket server")
            
            try:
                self.websocket_server_thread.stop()
                self.websocket_server_thread.wait(5000)  # Wait up to 5 seconds
            except Exception as e:
                self.log(f"Error stopping server: {e}")
            
            self.websocket_server_thread = None
            
        self.websocket_server = None
        self.ws_button.setText("Start WebSocket Server")
        self.port_input.setEnabled(True)
        self.status_label.setText("WebSocket server stopped")
        self.ws_log.append("Server stopped")
        
    def run_test(self):
        """Run a browser test"""
        if self.test_runner and self.test_runner.isRunning():
            QMessageBox.warning(self, "Warning", "Test already running")
            return
            
        test_config = {
            "url": self.url_input.text(),
            "test_type": self.test_type.currentText(),
            "timestamp": datetime.now().isoformat()
        }
        
        self.log(f"Starting test: {test_config['test_type']}")
        self.test_results.clear()
        self.test_results.append(f"Test Configuration:\n{json.dumps(test_config, indent=2)}\n")
        
        self.test_runner = TestRunner(test_config)
        self.test_runner.log_signal.connect(self.log)
        self.test_runner.result_signal.connect(self.handle_test_result)
        self.test_runner.start()
        
        self.test_button.setEnabled(False)
        self.status_label.setText("Test running...")
        
    def handle_test_result(self, result: Dict[str, Any]):
        """Handle test completion"""
        self.test_results.append(f"\nTest Result:\n{json.dumps(result, indent=2)}")
        
        if result.get("success"):
            self.log("Test completed successfully")
            self.status_label.setText("Test passed")
        else:
            self.log(f"Test failed: {result.get('error', 'Unknown error')}")
            self.status_label.setText("Test failed")
            
        # Send result to WebSocket clients
        if self.websocket_server_thread:
            self.websocket_server_thread.send_result_sync(result)
            
        self.test_button.setEnabled(True)
        
    def update_security_display(self, security_info: Dict[str, Any]):
        """Update security status display"""
        # This would update a security status widget if we had one
        pass
    
    def handle_remote_test_request(self, test_config: Dict[str, Any]):
        """Handle test request from remote client"""
        user = test_config.get('requested_by', 'unknown')
        client_ip = test_config.get('client_ip', 'unknown')
        self.log(f"Remote test request from {user}@{client_ip}: {test_config.get('test_type', 'unknown')}")
        
        if self.test_runner and self.test_runner.isRunning():
            self.log("Test already running, queuing request")
            return
            
        # Update UI with remote test config
        if 'url' in test_config:
            self.url_input.setText(test_config['url'])
        if 'test_type' in test_config:
            index = self.test_type.findText(test_config['test_type'])
            if index >= 0:
                self.test_type.setCurrentIndex(index)
                
        # Run the test
        self.run_test()
        
    def log(self, message: str):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}"
        self.log_area.append(formatted_message)
        print(formatted_message)  # Also print to console


def main():
    """Main entry point"""
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Create and show main window
    window = WinTestLabGUI()
    window.show()
    
    # Run event loop
    sys.exit(app.exec())


if __name__ == "__main__":
    # Ensure Windows event loop policy for asyncio
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    main()