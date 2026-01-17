"""
Dashboard Widget for WinTestLab
Provides system overview and statistics
"""

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
                            QLabel, QFrame, QProgressBar, QGroupBox,
                            QScrollArea, QPushButton)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QPalette
import psutil
from datetime import datetime

class DashboardWidget(QWidget):
    """Main dashboard widget showing system overview"""
    
    # Signals
    refresh_requested = pyqtSignal()
    
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.connection_count = 0
        self.test_metrics = {}
        
        self.init_ui()
        
        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_system_stats)
        self.update_timer.start(2000)  # Update every 2 seconds
        
    def init_ui(self):
        """Initialize the dashboard UI"""
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # Title
        title = QLabel("WinTestLab Dashboard")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Statistics Grid
        stats_group = QGroupBox("System Statistics")
        stats_layout = QGridLayout(stats_group)
        
        # Connection count
        self.connection_label = QLabel("Active Connections: 0")
        stats_layout.addWidget(QLabel("Connections:"), 0, 0)
        stats_layout.addWidget(self.connection_label, 0, 1)
        
        # CPU Usage
        self.cpu_label = QLabel("CPU: 0%")
        self.cpu_progress = QProgressBar()
        self.cpu_progress.setRange(0, 100)
        stats_layout.addWidget(QLabel("CPU Usage:"), 1, 0)
        stats_layout.addWidget(self.cpu_progress, 1, 1)
        stats_layout.addWidget(self.cpu_label, 1, 2)
        
        # Memory Usage
        self.memory_label = QLabel("Memory: 0%")
        self.memory_progress = QProgressBar()
        self.memory_progress.setRange(0, 100)
        stats_layout.addWidget(QLabel("Memory Usage:"), 2, 0)
        stats_layout.addWidget(self.memory_progress, 2, 1)
        stats_layout.addWidget(self.memory_label, 2, 2)
        
        # Disk Usage
        self.disk_label = QLabel("Disk: 0%")
        self.disk_progress = QProgressBar()
        self.disk_progress.setRange(0, 100)
        stats_layout.addWidget(QLabel("Disk Usage:"), 3, 0)
        stats_layout.addWidget(self.disk_progress, 3, 1)
        stats_layout.addWidget(self.disk_label, 3, 2)
        
        layout.addWidget(stats_group)
        
        # Test Metrics
        test_group = QGroupBox("Test Metrics")
        test_layout = QGridLayout(test_group)
        
        self.tests_run_label = QLabel("Tests Run Today: 0")
        self.tests_passed_label = QLabel("Tests Passed: 0")
        self.tests_failed_label = QLabel("Tests Failed: 0")
        self.avg_duration_label = QLabel("Avg Duration: 0s")
        
        test_layout.addWidget(self.tests_run_label, 0, 0)
        test_layout.addWidget(self.tests_passed_label, 0, 1)
        test_layout.addWidget(self.tests_failed_label, 1, 0)
        test_layout.addWidget(self.avg_duration_label, 1, 1)
        
        layout.addWidget(test_group)
        
        # Recent Activity
        activity_group = QGroupBox("Recent Activity")
        activity_layout = QVBoxLayout(activity_group)
        
        self.activity_scroll = QScrollArea()
        self.activity_widget = QWidget()
        self.activity_layout = QVBoxLayout(self.activity_widget)
        self.activity_scroll.setWidget(self.activity_widget)
        self.activity_scroll.setWidgetResizable(True)
        
        # Add some sample activities
        self.add_activity("System started", "info")
        
        activity_layout.addWidget(self.activity_scroll)
        layout.addWidget(activity_group)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh Dashboard")
        refresh_btn.clicked.connect(self.refresh)
        layout.addWidget(refresh_btn)
        
    def add_activity(self, message, activity_type="info"):
        """Add an activity message to the recent activity log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        activity_label = QLabel(f"[{timestamp}] {message}")
        
        # Style based on type
        if activity_type == "error":
            activity_label.setStyleSheet("color: red;")
        elif activity_type == "warning":
            activity_label.setStyleSheet("color: orange;")
        elif activity_type == "success":
            activity_label.setStyleSheet("color: green;")
        
        self.activity_layout.addWidget(activity_label)
        
        # Scroll to bottom
        self.activity_scroll.verticalScrollBar().setValue(
            self.activity_scroll.verticalScrollBar().maximum()
        )
        
    def update_connection_count(self, count):
        """Update the connection count display"""
        self.connection_count = count
        self.connection_label.setText(f"Active Connections: {count}")
        
    def update_test_metrics(self, metrics):
        """Update test metrics display"""
        self.test_metrics = metrics
        
        # Update labels
        self.tests_run_label.setText(f"Tests Run Today: {metrics.get('tests_run', 0)}")
        self.tests_passed_label.setText(f"Tests Passed: {metrics.get('tests_passed', 0)}")
        self.tests_failed_label.setText(f"Tests Failed: {metrics.get('tests_failed', 0)}")
        self.avg_duration_label.setText(f"Avg Duration: {metrics.get('avg_duration', 0)}s")
        
    def update_system_stats(self):
        """Update system statistics"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent()
            self.cpu_progress.setValue(int(cpu_percent))
            self.cpu_label.setText(f"CPU: {cpu_percent:.1f}%")
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            self.memory_progress.setValue(int(memory_percent))
            self.memory_label.setText(f"Memory: {memory_percent:.1f}%")
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            self.disk_progress.setValue(int(disk_percent))
            self.disk_label.setText(f"Disk: {disk_percent:.1f}%")
            
        except Exception as e:
            # Fallback values if psutil fails
            self.cpu_progress.setValue(0)
            self.cpu_label.setText("CPU: N/A")
            self.memory_progress.setValue(0)
            self.memory_label.setText("Memory: N/A")
            self.disk_progress.setValue(0)
            self.disk_label.setText("Disk: N/A")
    
    def get_system_stats(self):
        """Get current system statistics as a dictionary"""
        try:
            return {
                'cpu': psutil.cpu_percent(),
                'memory': psutil.virtual_memory().percent,
                'disk': (psutil.disk_usage('/').used / psutil.disk_usage('/').total) * 100
            }
        except:
            return {'cpu': 0, 'memory': 0, 'disk': 0}
    
    def refresh(self):
        """Refresh dashboard data"""
        self.update_system_stats()
        self.add_activity("Dashboard refreshed", "info")
        self.refresh_requested.emit()
        
    def update_statistics(self):
        """Update all statistics"""
        self.update_system_stats()