#!/usr/bin/env python3
"""
WinTestLab - Windows Testing Remote Application
Main entry point for the PyQt6 application
"""

import sys
import asyncio
import signal
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon, QPalette, QColor
import qasync

from ui.main_window import MainWindow
from core.websocket_server import WebSocketServer
from core.config_manager import ConfigManager
from utils.logging_config import setup_logging
import logging

class WinTestLabApplication:
    """Main application class managing all components"""
    
    def __init__(self):
        self.app = None
        self.main_window = None
        self.websocket_server = None
        self.config_manager = None
        self.logger = None
        self.stats_timer = None
        self.cleanup_timer = None
        
    async def initialize(self):
        """Initialize all application components"""
        # Setup logging
        setup_logging()
        self.logger = logging.getLogger('WinTestLab')
        self.logger.info("Starting WinTestLab Application")
        
        # Load configuration
        self.config_manager = ConfigManager()
        await self.config_manager.load()
        
        # Create Qt application
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("WinTestLab")
        self.app.setOrganizationName("CLAUDETECHMAP")
        
        # Setup dark theme
        self.setup_dark_theme()
        
        # Create main window
        self.main_window = MainWindow(self.config_manager)
        self.main_window.show()
        
        # Start WebSocket server
        self.websocket_server = WebSocketServer(self.config_manager)
        self.websocket_server.client_connected.connect(self.main_window.on_client_connected)
        self.websocket_server.client_disconnected.connect(self.main_window.on_client_disconnected)
        self.websocket_server.test_progress.connect(self.main_window.on_test_progress)
        
        await self.websocket_server.start()
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self.handle_shutdown)
        signal.signal(signal.SIGTERM, self.handle_shutdown)
        
        # Setup periodic tasks
        self.setup_periodic_tasks()
        
    def setup_dark_theme(self):
        """Apply modern dark theme to application"""
        self.app.setStyle("Fusion")
        
        # Create dark palette
        dark_palette = QPalette()
        dark_palette.setColor(QPalette.ColorRole.Window, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
        dark_palette.setColor(QPalette.ColorRole.Base, QColor(25, 25, 25))
        dark_palette.setColor(QPalette.ColorRole.AlternateBase, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.ColorRole.ToolTipBase, Qt.GlobalColor.white)
        dark_palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.white)
        dark_palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
        dark_palette.setColor(QPalette.ColorRole.Button, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
        dark_palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
        dark_palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
        dark_palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
        dark_palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.black)
        
        self.app.setPalette(dark_palette)
        
        # Apply additional styling
        self.app.setStyleSheet("""
            QToolTip {
                color: #ffffff;
                background-color: #2a2a2a;
                border: 1px solid #3a3a3a;
            }
            QMainWindow {
                background-color: #353535;
            }
            QMenuBar {
                background-color: #2a2a2a;
                border-bottom: 1px solid #3a3a3a;
            }
            QMenuBar::item:selected {
                background-color: #3a3a3a;
            }
            QStatusBar {
                background-color: #2a2a2a;
                border-top: 1px solid #3a3a3a;
            }
            QTabWidget::pane {
                border: 1px solid #3a3a3a;
                background-color: #2a2a2a;
            }
            QTabBar::tab {
                background-color: #353535;
                padding: 8px 16px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #2a2a2a;
                border-bottom: 2px solid #2a82da;
            }
            QPushButton {
                background-color: #3a3a3a;
                border: 1px solid #4a4a4a;
                padding: 6px 12px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
            QPushButton:pressed {
                background-color: #2a82da;
            }
            QLineEdit, QTextEdit, QPlainTextEdit {
                background-color: #2a2a2a;
                border: 1px solid #3a3a3a;
                padding: 4px;
                border-radius: 4px;
            }
            QComboBox {
                background-color: #3a3a3a;
                border: 1px solid #4a4a4a;
                padding: 4px;
                border-radius: 4px;
            }
            QTreeWidget, QListWidget, QTableWidget {
                background-color: #2a2a2a;
                border: 1px solid #3a3a3a;
                alternate-background-color: #353535;
            }
            QHeaderView::section {
                background-color: #3a3a3a;
                padding: 4px;
                border: none;
                border-right: 1px solid #2a2a2a;
                border-bottom: 1px solid #2a2a2a;
            }
            QProgressBar {
                border: 1px solid #3a3a3a;
                border-radius: 4px;
                text-align: center;
                background-color: #2a2a2a;
            }
            QProgressBar::chunk {
                background-color: #2a82da;
                border-radius: 4px;
            }
        """)
        
    def setup_periodic_tasks(self):
        """Setup periodic maintenance tasks"""
        # Update statistics every 5 seconds
        self.stats_timer = QTimer()
        self.stats_timer.timeout.connect(self.main_window.update_statistics)
        self.stats_timer.start(5000)
        
        # Clean old test results every hour
        self.cleanup_timer = QTimer()
        self.cleanup_timer.timeout.connect(self.cleanup_old_results)
        self.cleanup_timer.start(3600000)
        
    def cleanup_old_results(self):
        """Clean up old test results from database"""
        asyncio.create_task(self.websocket_server.test_manager.cleanup_old_results())
        
    def handle_shutdown(self, signum, frame):
        """Handle graceful shutdown"""
        self.logger.info("Shutting down WinTestLab...")
        if self.websocket_server:
            asyncio.create_task(self.websocket_server.stop())
        if self.app:
            self.app.quit()
        
    async def run(self):
        """Main application run loop"""
        await self.initialize()
        
        # Create Qt event loop
        loop = asyncio.get_event_loop()
        
        # Run application
        with qasync.QEventLoop(self.app) as qt_loop:
            await qt_loop.run_forever()
            
    def cleanup(self):
        """Cleanup resources on exit"""
        self.logger.info("Cleaning up resources...")
        if self.stats_timer:
            self.stats_timer.stop()
        if self.cleanup_timer:
            self.cleanup_timer.stop()
        if self.websocket_server:
            asyncio.create_task(self.websocket_server.stop())
        if self.config_manager:
            self.config_manager.save()

def main():
    """Main entry point"""
    # Create application instance
    app = WinTestLabApplication()
    
    # Run async main loop
    try:
        asyncio.run(app.run())
    except KeyboardInterrupt:
        print("\nShutdown requested...")
    except Exception as e:
        logging.error(f"Application error: {e}", exc_info=True)
    finally:
        app.cleanup()

if __name__ == "__main__":
    main()