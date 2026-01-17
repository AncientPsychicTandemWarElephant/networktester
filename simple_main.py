#!/usr/bin/env python3
"""
WinTestLab Simple - Single CC Terminal Playwright Testing
Simplified version for quick deployment
"""

import sys
import asyncio
import json
import logging
from datetime import datetime
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QPushButton, QTextEdit, QLabel, 
                            QLineEdit, QComboBox, QGroupBox, QMessageBox)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QPalette, QColor, QTextCursor
import websockets
from playwright.async_api import async_playwright

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('WinTestLab')

class PlaywrightTestRunner(QThread):
    """Thread for running Playwright tests"""
    log_message = pyqtSignal(str, str)  # message, level
    test_complete = pyqtSignal(dict)
    
    def __init__(self, test_config):
        super().__init__()
        self.test_config = test_config
        
    def run(self):
        """Run test in thread"""
        asyncio.run(self.run_test())
        
    async def run_test(self):
        """Execute Playwright test"""
        try:
            self.log_message.emit("Starting Playwright test...", "info")
            
            async with async_playwright() as p:
                # Launch browser
                browser_type = self.test_config.get('browser', 'chromium')
                self.log_message.emit(f"Launching {browser_type}...", "info")
                
                if browser_type == 'chromium':
                    browser = await p.chromium.launch(headless=False)
                elif browser_type == 'firefox':
                    browser = await p.firefox.launch(headless=False)
                else:
                    browser = await p.webkit.launch(headless=False)
                
                page = await browser.new_page()
                
                # Navigate to URL
                url = self.test_config.get('url')
                self.log_message.emit(f"Navigating to {url}...", "info")
                await page.goto(url, wait_until='networkidle')
                
                # Wait for page to load
                await page.wait_for_timeout(3000)
                
                # Run position fix validation
                if self.test_config.get('test_type') == 'position_fix':
                    result = await self.run_position_fix_test(page)
                else:
                    result = await self.run_basic_test(page)
                
                # Take screenshot
                screenshot_path = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                await page.screenshot(path=screenshot_path)
                self.log_message.emit(f"Screenshot saved: {screenshot_path}", "info")
                
                await browser.close()
                
                self.test_complete.emit(result)
                
        except Exception as e:
            self.log_message.emit(f"Test error: {str(e)}", "error")
            self.test_complete.emit({"error": str(e)})
            
    async def run_position_fix_test(self, page):
        """Run CLAUDETECHMAP position fix validation"""
        self.log_message.emit("Running position fix validation...", "info")
        
        # Check if allNodes exists
        nodes_data = await page.evaluate("""() => {
            if (window.allNodes && Array.isArray(window.allNodes)) {
                const nodes = window.allNodes;
                let validPositions = 0;
                let topLeftCluster = 0;
                
                nodes.forEach(node => {
                    if (typeof node.x === 'number' && typeof node.y === 'number' &&
                        !isNaN(node.x) && !isNaN(node.y)) {
                        validPositions++;
                        
                        if (Math.abs(node.x) <= 10 && Math.abs(node.y) <= 10) {
                            topLeftCluster++;
                        }
                    }
                });
                
                return {
                    totalNodes: nodes.length,
                    validPositions: validPositions,
                    topLeftCluster: topLeftCluster,
                    success: true
                };
            }
            return { error: 'allNodes not found', success: false };
        }""")
        
        if nodes_data['success']:
            clustered = nodes_data['topLeftCluster']
            total = nodes_data['totalNodes']
            
            self.log_message.emit(f"Total nodes: {total}", "info")
            self.log_message.emit(f"Valid positions: {nodes_data['validPositions']}", "info")
            self.log_message.emit(f"Clustered at (0,0): {clustered}", "info")
            
            if clustered == 0:
                self.log_message.emit("✅ Position fix working - no clustering!", "success")
                return {"passed": True, "message": "No nodes clustered at (0,0)"}
            else:
                self.log_message.emit(f"❌ {clustered} nodes still clustered", "error")
                return {"passed": False, "message": f"{clustered} nodes at (0,0)"}
        else:
            self.log_message.emit("Failed to get node data", "error")
            return {"passed": False, "message": "Could not analyze positions"}
            
    async def run_basic_test(self, page):
        """Run basic page load test"""
        title = await page.title()
        self.log_message.emit(f"Page title: {title}", "info")
        return {"passed": True, "message": f"Page loaded: {title}"}

class WebSocketServer(QThread):
    """Simple WebSocket server for CC terminal"""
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
        
    def run(self):
        """Run WebSocket server"""
        asyncio.run(self.start_server())
        
    async def start_server(self):
        """Start WebSocket server"""
        try:
            self.log_message.emit(f"Starting WebSocket server on port {self.port}...", "info")
            
            async with websockets.serve(self.handle_client, "0.0.0.0", self.port) as server:
                self.server = server
                self.log_message.emit(f"WebSocket server running on ws://0.0.0.0:{self.port}", "success")
                
                while self.running:
                    await asyncio.sleep(0.1)
                    
        except Exception as e:
            self.log_message.emit(f"Server error: {str(e)}", "error")
            
    async def handle_client(self, websocket, path):
        """Handle client connection"""
        try:
            self.client = websocket
            client_address = websocket.remote_address
            self.client_connected.emit(f"{client_address[0]}:{client_address[1]}")
            self.log_message.emit(f"Client connected from {client_address}", "info")
            
            # Send welcome message
            await websocket.send(json.dumps({
                "type": "welcome",
                "message": "WinTestLab Simple - Ready for testing"
            }))
            
            # Handle messages
            async for message in websocket:
                try:
                    data = json.loads(message)
                    self.message_received.emit(data)
                    
                    # Simple message handling
                    if data.get('type') == 'test_request':
                        await websocket.send(json.dumps({
                            "type": "test_accepted",
                            "message": "Test request received"
                        }))
                        
                except json.JSONDecodeError:
                    self.log_message.emit("Invalid JSON received", "error")
                    
        except websockets.exceptions.ConnectionClosed:
            self.log_message.emit("Client disconnected", "info")
        finally:
            self.client = None
            self.client_disconnected.emit()
            
    async def send_message(self, message):
        """Send message to connected client"""
        if self.client:
            await self.client.send(json.dumps(message))
            
    def stop(self):
        """Stop server"""
        self.running = False

class SimpleMainWindow(QMainWindow):
    """Simple main window for WinTestLab"""
    
    def __init__(self):
        super().__init__()
        self.websocket_server = None
        self.test_runner = None
        self.init_ui()
        self.apply_dark_theme()
        self.start_websocket_server()
        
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
        self.status_label = QLabel("WebSocket: Not started")
        self.status_label.setStyleSheet("QLabel { padding: 10px; }")
        status_layout.addWidget(self.status_label)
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
            }
            QPushButton:hover {
                background-color: #14ffec;
                color: #212121;
            }
            QTextEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #555;
                font-family: Consolas, monospace;
            }
        """)
        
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
        self.status_label.setStyleSheet("QLabel { padding: 10px; background-color: #28a745; }")
        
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
        test_config = {
            'url': self.url_input.text(),
            'test_type': self.test_type.currentText(),
            'browser': self.browser_select.currentText()
        }
        self.run_test_from_config(test_config)
        
    def run_test_from_config(self, test_config):
        """Run test with config"""
        self.run_test_btn.setEnabled(False)
        
        self.test_runner = PlaywrightTestRunner(test_config)
        self.test_runner.log_message.connect(self.add_log)
        self.test_runner.test_complete.connect(self.on_test_complete)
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
            asyncio.run(self.websocket_server.send_message({
                "type": "test_result",
                "result": result
            }))
            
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
        """Handle close event"""
        if self.websocket_server:
            self.websocket_server.stop()
            self.websocket_server.wait()
        event.accept()

def main():
    """Main entry point"""
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle("Fusion")
    
    window = SimpleMainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
