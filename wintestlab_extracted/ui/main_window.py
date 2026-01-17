"""
WinTestLab Main Window
Primary UI interface for the testing application
"""

from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QTabWidget, QMenuBar, QMenu, QStatusBar, QToolBar,
                            QMessageBox, QSplitter)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, pyqtSlot
from PyQt6.QtGui import QIcon, QAction
import asyncio
from datetime import datetime

from .dashboard_widget import DashboardWidget
from .connections_widget import ConnectionsWidget
from .test_queue_widget import TestQueueWidget
from .results_widget import ResultsWidget
from .settings_dialog import SettingsDialog
from .quick_test_dialog import QuickTestDialog
from core.test_types import TestType, TestPriority

import logging

class MainWindow(QMainWindow):
    """Main application window"""
    
    # Signals
    test_requested = pyqtSignal(dict)
    settings_changed = pyqtSignal()
    
    def __init__(self, config_manager):
        super().__init__()
        self.config_manager = config_manager
        self.logger = logging.getLogger('WinTestLab.UI')
        self.active_connections = {}
        
        self.init_ui()
        self.setup_menus()
        self.setup_toolbar()
        self.setup_statusbar()
        
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("WinTestLab - Windows Testing Remote Application")
        self.setGeometry(100, 100, 1400, 900)
        
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Create main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        
        # Dashboard tab
        self.dashboard = DashboardWidget(self.config_manager)
        self.tab_widget.addTab(self.dashboard, "Dashboard")
        
        # Connections tab
        self.connections_widget = ConnectionsWidget()
        self.tab_widget.addTab(self.connections_widget, "Connections")
        
        # Test Queue tab
        self.test_queue = TestQueueWidget()
        self.tab_widget.addTab(self.test_queue, "Test Queue")
        
        # Results tab
        self.results_widget = ResultsWidget()
        self.tab_widget.addTab(self.results_widget, "Test Results")
        
        # Add tab widget to main layout
        main_layout.addWidget(self.tab_widget)
        
        # Connect signals
        self.connections_widget.test_requested.connect(self.on_test_requested)
        self.test_queue.test_cancelled.connect(self.on_test_cancelled)
        
    def setup_menus(self):
        """Setup application menus"""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        new_test_action = file_menu.addAction("&New Test...")
        new_test_action.setShortcut("Ctrl+N")
        new_test_action.triggered.connect(self.show_quick_test_dialog)
        
        file_menu.addSeparator()
        
        export_results_action = file_menu.addAction("&Export Results...")
        export_results_action.setShortcut("Ctrl+E")
        export_results_action.triggered.connect(self.export_results)
        
        file_menu.addSeparator()
        
        exit_action = file_menu.addAction("E&xit")
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        
        # Edit menu
        edit_menu = menubar.addMenu("&Edit")
        
        settings_action = edit_menu.addAction("&Settings...")
        settings_action.setShortcut("Ctrl+,")
        settings_action.triggered.connect(self.show_settings)
        
        # View menu
        view_menu = menubar.addMenu("&View")
        
        refresh_action = view_menu.addAction("&Refresh")
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.refresh_all)
        
        view_menu.addSeparator()
        
        # Toggle view actions for each tab
        for i in range(self.tab_widget.count()):
            tab_name = self.tab_widget.tabText(i)
            action = view_menu.addAction(f"Show {tab_name}")
            action.setCheckable(True)
            action.setChecked(True)
            action.triggered.connect(lambda checked, idx=i: self.toggle_tab(idx, checked))
        
        # Tools menu
        tools_menu = menubar.addMenu("&Tools")
        
        clear_results_action = tools_menu.addAction("&Clear Old Results...")
        clear_results_action.triggered.connect(self.clear_old_results)
        
        tools_menu.addSeparator()
        
        browser_install_action = tools_menu.addAction("&Install Browsers...")
        browser_install_action.triggered.connect(self.install_browsers)
        
        # Help menu
        help_menu = menubar.addMenu("&Help")
        
        documentation_action = help_menu.addAction("&Documentation")
        documentation_action.setShortcut("F1")
        documentation_action.triggered.connect(self.show_documentation)
        
        help_menu.addSeparator()
        
        about_action = help_menu.addAction("&About WinTestLab")
        about_action.triggered.connect(self.show_about)
        
    def setup_toolbar(self):
        """Setup application toolbar"""
        toolbar = self.addToolBar("Main")
        toolbar.setMovable(False)
        
        # Quick test button
        quick_test_action = QAction("Quick Test", self)
        quick_test_action.setToolTip("Run a quick test")
        toolbar.addAction(quick_test_action)
        quick_test_action.triggered.connect(self.show_quick_test_dialog)
        
        toolbar.addSeparator()
        
        # Connection status
        self.connection_status_action = QAction("Connections: 0", self)
        self.connection_status_action.setEnabled(False)
        toolbar.addAction(self.connection_status_action)
        
        toolbar.addSeparator()
        
        # Test queue status
        self.queue_status_action = QAction("Queue: 0", self)
        self.queue_status_action.setEnabled(False)
        toolbar.addAction(self.queue_status_action)
        
        toolbar.addSeparator()
        
        # Refresh button
        refresh_action = QAction("Refresh", self)
        refresh_action.setToolTip("Refresh all data")
        toolbar.addAction(refresh_action)
        refresh_action.triggered.connect(self.refresh_all)
        
    def setup_statusbar(self):
        """Setup status bar"""
        self.statusbar = self.statusBar()
        
        # Add permanent widgets
        self.status_label = QWidget()
        self.statusbar.addPermanentWidget(self.status_label)
        
        # Update timer for status
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_status)
        self.status_timer.start(1000)  # Update every second
        
    @pyqtSlot(str, dict)
    def on_client_connected(self, client_id: str, client_info: dict):
        """Handle client connection"""
        self.logger.info(f"Client connected: {client_id}")
        self.active_connections[client_id] = client_info
        self.connections_widget.add_connection(client_id, client_info)
        self.update_connection_count()
        self.statusbar.showMessage(f"Client connected: {client_info.get('name', client_id)}", 5000)
        
    @pyqtSlot(str)
    def on_client_disconnected(self, client_id: str):
        """Handle client disconnection"""
        self.logger.info(f"Client disconnected: {client_id}")
        if client_id in self.active_connections:
            client_info = self.active_connections.pop(client_id)
            self.connections_widget.remove_connection(client_id)
            self.update_connection_count()
            self.statusbar.showMessage(f"Client disconnected: {client_info.get('name', client_id)}", 5000)
            
    @pyqtSlot(str, dict)
    def on_test_progress(self, test_id: str, progress_data: dict):
        """Handle test progress update"""
        self.test_queue.update_test_progress(test_id, progress_data)
        self.dashboard.update_test_metrics(progress_data)
        
        # Update results if test completed
        if progress_data.get('status') == 'completed':
            self.results_widget.add_result(test_id, progress_data.get('result'))
            
    def on_test_requested(self, test_config: dict):
        """Handle new test request"""
        self.logger.info(f"Test requested: {test_config.get('name', 'Unknown')}")
        self.test_requested.emit(test_config)
        self.test_queue.add_test(test_config)
        self.statusbar.showMessage(f"Test queued: {test_config.get('name', 'Unknown')}", 3000)
        
    def on_test_cancelled(self, test_id: str):
        """Handle test cancellation"""
        self.logger.info(f"Test cancelled: {test_id}")
        # Emit signal to cancel test in backend
        # TODO: Implement test cancellation logic
        self.statusbar.showMessage(f"Test cancelled: {test_id}", 3000)
        
    def update_connection_count(self):
        """Update connection count in toolbar"""
        count = len(self.active_connections)
        self.connection_status_action.setText(f"Connections: {count}")
        self.dashboard.update_connection_count(count)
        
    def update_queue_count(self):
        """Update queue count in toolbar"""
        count = self.test_queue.get_queue_count()
        self.queue_status_action.setText(f"Queue: {count}")
        
    def update_status(self):
        """Update status bar information"""
        # Update current time
        current_time = datetime.now().strftime("%H:%M:%S")
        
        # Get system stats
        stats = self.dashboard.get_system_stats()
        
        status_text = f"Time: {current_time} | CPU: {stats.get('cpu', 0):.1f}% | Memory: {stats.get('memory', 0):.1f}%"
        self.statusbar.showMessage(status_text)
        
    def show_quick_test_dialog(self):
        """Show quick test dialog"""
        dialog = QuickTestDialog(self.config_manager, self)
        if dialog.exec():
            test_config = dialog.get_test_config()
            self.on_test_requested(test_config)
            
    def show_settings(self):
        """Show settings dialog"""
        dialog = SettingsDialog(self.config_manager, self)
        if dialog.exec():
            self.settings_changed.emit()
            self.statusbar.showMessage("Settings saved", 3000)
            
    def refresh_all(self):
        """Refresh all data"""
        self.dashboard.refresh()
        self.connections_widget.refresh()
        self.test_queue.refresh()
        self.results_widget.refresh()
        self.statusbar.showMessage("Refreshed all data", 2000)
        
    def toggle_tab(self, index: int, visible: bool):
        """Toggle tab visibility"""
        if visible and index < self.tab_widget.count():
            self.tab_widget.setTabVisible(index, True)
        else:
            self.tab_widget.setTabVisible(index, False)
            
    def export_results(self):
        """Export test results"""
        # TODO: Implement export functionality
        self.results_widget.export_results()
        
    def clear_old_results(self):
        """Clear old test results"""
        reply = QMessageBox.question(self, "Clear Old Results", 
                                    "Are you sure you want to clear results older than 7 days?",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            # TODO: Implement clearing old results
            self.results_widget.clear_old_results()
            self.statusbar.showMessage("Old results cleared", 3000)
            
    def install_browsers(self):
        """Launch browser installation"""
        reply = QMessageBox.question(self, "Install Browsers",
                                    "This will download and install Playwright browsers.\n"
                                    "This may take several minutes. Continue?",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            # TODO: Implement browser installation
            self.statusbar.showMessage("Installing browsers...", 0)
            asyncio.create_task(self._install_browsers())
            
    async def _install_browsers(self):
        """Install browsers asynchronously"""
        try:
            # Run playwright install
            process = await asyncio.create_subprocess_exec(
                'python', '-m', 'playwright', 'install',
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                self.statusbar.showMessage("Browsers installed successfully", 5000)
                QMessageBox.information(self, "Success", "Browsers installed successfully!")
            else:
                self.statusbar.showMessage("Browser installation failed", 5000)
                QMessageBox.critical(self, "Error", f"Browser installation failed:\n{stderr.decode()}")
                
        except Exception as e:
            self.logger.error(f"Browser installation error: {e}")
            QMessageBox.critical(self, "Error", f"Failed to install browsers: {str(e)}")
            
    def show_documentation(self):
        """Show documentation"""
        # TODO: Open documentation in browser
        import webbrowser
        webbrowser.open("https://github.com/CLAUDETECHMAP/WinTestLab/wiki")
        
    def show_about(self):
        """Show about dialog"""
        QMessageBox.about(self, "About WinTestLab",
                         "<h2>WinTestLab</h2>"
                         "<p>Windows Testing Remote Application v1.0.0</p>"
                         "<p>A professional testing framework for distributed browser testing "
                         "with support for Playwright and Puppeteer.</p>"
                         "<p>Part of the CLAUDETECHMAP ecosystem.</p>"
                         "<br>"
                         "<p>© 2025 CLAUDETECHMAP Team</p>")
        
    def update_statistics(self):
        """Update application statistics"""
        self.update_queue_count()
        self.dashboard.update_statistics()
        
    def closeEvent(self, event):
        """Handle window close event"""
        reply = QMessageBox.question(self, "Quit", 
                                    "Are you sure you want to quit?",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            event.accept()
        else:
            event.ignore()