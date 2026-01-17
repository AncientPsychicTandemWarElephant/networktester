"""
Test Queue Widget for WinTestLab
Manages and displays the test execution queue
"""

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget,
                            QTreeWidgetItem, QPushButton, QLabel, QGroupBox,
                            QProgressBar, QMessageBox, QMenu, QHeaderView,
                            QComboBox, QSpinBox)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QAction, QBrush, QColor
from datetime import datetime
import uuid

class TestQueueWidget(QWidget):
    """Widget for managing test queue"""
    
    # Signals
    test_cancelled = pyqtSignal(str)
    test_prioritized = pyqtSignal(str, int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.tests = {}
        self.test_counter = 0
        
        self.init_ui()
        
        # Update timer for queue status
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_queue_status)
        self.update_timer.start(1000)  # Update every second
        
    def init_ui(self):
        """Initialize the test queue UI"""
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("Test Execution Queue")
        title.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title)
        
        # Queue controls
        controls_layout = QHBoxLayout()
        
        controls_layout.addWidget(QLabel("Queue Management:"))
        
        self.pause_btn = QPushButton("Pause Queue")
        self.pause_btn.clicked.connect(self.toggle_queue_pause)
        controls_layout.addWidget(self.pause_btn)
        
        self.clear_btn = QPushButton("Clear Completed")
        self.clear_btn.clicked.connect(self.clear_completed_tests)
        controls_layout.addWidget(self.clear_btn)
        
        controls_layout.addStretch()
        layout.addLayout(controls_layout)
        
        # Test queue tree
        self.queue_tree = QTreeWidget()
        self.queue_tree.setHeaderLabels([
            "Test Name", "Status", "Priority", "Client", "Progress", "Duration", "Created"
        ])
        
        # Set column widths
        header = self.queue_tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        
        # Context menu
        self.queue_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.queue_tree.customContextMenuRequested.connect(self.show_context_menu)
        
        layout.addWidget(self.queue_tree)
        
        # Queue statistics
        stats_group = QGroupBox("Queue Statistics")
        stats_layout = QVBoxLayout(stats_group)
        
        stats_grid = QHBoxLayout()
        
        # Left column
        left_stats = QVBoxLayout()
        self.total_tests_label = QLabel("Total Tests: 0")
        self.pending_tests_label = QLabel("Pending: 0")
        self.running_tests_label = QLabel("Running: 0")
        
        left_stats.addWidget(self.total_tests_label)
        left_stats.addWidget(self.pending_tests_label)
        left_stats.addWidget(self.running_tests_label)
        
        # Right column  
        right_stats = QVBoxLayout()
        self.completed_tests_label = QLabel("Completed: 0")
        self.failed_tests_label = QLabel("Failed: 0")
        self.avg_duration_label = QLabel("Avg Duration: 0s")
        
        right_stats.addWidget(self.completed_tests_label)
        right_stats.addWidget(self.failed_tests_label)
        right_stats.addWidget(self.avg_duration_label)
        
        stats_grid.addLayout(left_stats)
        stats_grid.addLayout(right_stats)
        stats_layout.addLayout(stats_grid)
        
        layout.addWidget(stats_group)
        
        # Add sample tests for demonstration
        self.add_sample_tests()
        
    def add_sample_tests(self):
        """Add sample tests for demonstration"""
        sample_tests = [
            {
                'name': 'Homepage Load Test',
                'client_id': 'client-001',
                'status': 'completed',
                'priority': 'normal',
                'progress': 100,
                'duration': '2.5s'
            },
            {
                'name': 'Login Functionality Test',
                'client_id': 'client-001', 
                'status': 'running',
                'priority': 'high',
                'progress': 65,
                'duration': '1.2s'
            },
            {
                'name': 'Responsive Design Test',
                'client_id': 'client-002',
                'status': 'pending',
                'priority': 'normal',
                'progress': 0,
                'duration': '0s'
            }
        ]
        
        for test in sample_tests:
            test_config = {
                'name': test['name'],
                'client_id': test['client_id'],
                'type': 'browser_test',
                'priority': test['priority'],
                'timestamp': datetime.now().isoformat()
            }
            test_id = self.add_test(test_config)
            
            # Update with sample data
            self.update_test_progress(test_id, {
                'status': test['status'],
                'progress': test['progress'],
                'duration': test['duration']
            })
    
    def add_test(self, test_config):
        """Add a new test to the queue"""
        test_id = str(uuid.uuid4())
        
        # Store test data
        self.tests[test_id] = {
            'config': test_config,
            'status': 'pending',
            'progress': 0,
            'duration': 0,
            'created': datetime.now(),
            'started': None,
            'completed': None
        }
        
        # Create tree item
        item = QTreeWidgetItem([
            test_config.get('name', 'Unnamed Test'),
            'pending',
            test_config.get('priority', 'normal'),
            test_config.get('client_id', 'Unknown'),
            '0%',
            '0s',
            datetime.now().strftime("%H:%M:%S")
        ])
        
        # Set priority color
        priority = test_config.get('priority', 'normal')
        if priority == 'high':
            item.setBackground(2, QBrush(QColor(Qt.GlobalColor.red).lighter(180)))
        elif priority == 'low':
            item.setBackground(2, QBrush(QColor(Qt.GlobalColor.gray).lighter(160)))
        
        # Store test ID in item data
        item.setData(0, Qt.ItemDataRole.UserRole, test_id)
        
        # Add progress bar for progress column
        progress_bar = QProgressBar()
        progress_bar.setRange(0, 100)
        progress_bar.setValue(0)
        self.queue_tree.addTopLevelItem(item)
        self.queue_tree.setItemWidget(item, 4, progress_bar)
        
        self.test_counter += 1
        self.update_statistics()
        
        return test_id
        
    def update_test_progress(self, test_id, progress_data):
        """Update test progress"""
        if test_id not in self.tests:
            return
            
        # Update stored data
        test_data = self.tests[test_id]
        test_data.update(progress_data)
        
        # Find and update tree item
        for i in range(self.queue_tree.topLevelItemCount()):
            item = self.queue_tree.topLevelItem(i)
            if item.data(0, Qt.ItemDataRole.UserRole) == test_id:
                # Update status
                status = progress_data.get('status', test_data['status'])
                item.setText(1, status)
                
                # Update progress
                progress = progress_data.get('progress', test_data['progress'])
                item.setText(4, f"{progress}%")
                progress_bar = self.queue_tree.itemWidget(item, 4)
                if progress_bar:
                    progress_bar.setValue(progress)
                
                # Update duration
                duration = progress_data.get('duration', test_data['duration'])
                item.setText(5, str(duration))
                
                # Set status color
                if status == 'running':
                    item.setBackground(1, QBrush(QColor(Qt.GlobalColor.yellow).lighter(180)))
                elif status == 'completed':
                    item.setBackground(1, QBrush(QColor(Qt.GlobalColor.green).lighter(180)))
                elif status == 'failed':
                    item.setBackground(1, QBrush(QColor(Qt.GlobalColor.red).lighter(180)))
                elif status == 'cancelled':
                    item.setBackground(1, QBrush(QColor(Qt.GlobalColor.gray).lighter(160)))
                
                break
                
        self.update_statistics()
        
    def show_context_menu(self, position):
        """Show context menu for test"""
        item = self.queue_tree.itemAt(position)
        if not item:
            return
            
        test_id = item.data(0, Qt.ItemDataRole.UserRole)
        test_data = self.tests.get(test_id)
        if not test_data:
            return
            
        status = test_data['status']
        
        menu = QMenu()
        
        # Status-dependent actions
        if status == 'pending':
            start_action = menu.addAction("Start Test")
            start_action.triggered.connect(lambda: self.start_test(test_id))
            
            menu.addSeparator()
            
        if status in ['pending', 'running']:
            cancel_action = menu.addAction("Cancel Test")
            cancel_action.triggered.connect(lambda: self.cancel_test(test_id))
            
        if status == 'running':
            pause_action = menu.addAction("Pause Test")
            pause_action.triggered.connect(lambda: self.pause_test(test_id))
            
        menu.addSeparator()
        
        # Priority actions
        priority_menu = menu.addMenu("Set Priority")
        
        high_action = priority_menu.addAction("High")
        high_action.triggered.connect(lambda: self.set_priority(test_id, 'high'))
        
        normal_action = priority_menu.addAction("Normal")
        normal_action.triggered.connect(lambda: self.set_priority(test_id, 'normal'))
        
        low_action = priority_menu.addAction("Low")
        low_action.triggered.connect(lambda: self.set_priority(test_id, 'low'))
        
        menu.addSeparator()
        
        # Other actions
        remove_action = menu.addAction("Remove")
        remove_action.triggered.connect(lambda: self.remove_test(test_id))
        
        menu.exec(self.queue_tree.mapToGlobal(position))
        
    def start_test(self, test_id):
        """Start a test"""
        self.update_test_progress(test_id, {
            'status': 'running',
            'started': datetime.now()
        })
        
    def cancel_test(self, test_id):
        """Cancel a test"""
        self.update_test_progress(test_id, {
            'status': 'cancelled'
        })
        self.test_cancelled.emit(test_id)
        
    def pause_test(self, test_id):
        """Pause a test"""
        self.update_test_progress(test_id, {
            'status': 'paused'
        })
        
    def set_priority(self, test_id, priority):
        """Set test priority"""
        if test_id in self.tests:
            self.tests[test_id]['config']['priority'] = priority
            
            # Update tree item
            for i in range(self.queue_tree.topLevelItemCount()):
                item = self.queue_tree.topLevelItem(i)
                if item.data(0, Qt.ItemDataRole.UserRole) == test_id:
                    item.setText(2, priority)
                    
                    # Update color
                    if priority == 'high':
                        item.setBackground(2, QBrush(QColor(Qt.GlobalColor.red).lighter(180)))
                    elif priority == 'low':
                        item.setBackground(2, QBrush(QColor(Qt.GlobalColor.gray).lighter(160)))
                    else:
                        item.setBackground(2, QBrush(QColor(Qt.GlobalColor.white)))
                    break
                    
    def remove_test(self, test_id):
        """Remove a test from the queue"""
        if test_id in self.tests:
            del self.tests[test_id]
            
        # Remove from tree
        for i in range(self.queue_tree.topLevelItemCount()):
            item = self.queue_tree.topLevelItem(i)
            if item.data(0, Qt.ItemDataRole.UserRole) == test_id:
                self.queue_tree.takeTopLevelItem(i)
                break
                
        self.update_statistics()
        
    def toggle_queue_pause(self):
        """Toggle queue pause state"""
        if self.pause_btn.text() == "Pause Queue":
            self.pause_btn.setText("Resume Queue")
            # TODO: Implement actual queue pausing
        else:
            self.pause_btn.setText("Pause Queue")
            # TODO: Implement actual queue resuming
            
    def clear_completed_tests(self):
        """Clear completed tests from queue"""
        completed_tests = []
        
        for test_id, test_data in self.tests.items():
            if test_data['status'] in ['completed', 'failed', 'cancelled']:
                completed_tests.append(test_id)
                
        if not completed_tests:
            QMessageBox.information(self, "No Tests", "No completed tests to clear.")
            return
            
        reply = QMessageBox.question(self, "Clear Tests",
                                   f"Clear {len(completed_tests)} completed tests?",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            for test_id in completed_tests:
                self.remove_test(test_id)
                
    def get_queue_count(self):
        """Get current queue count"""
        return len(self.tests)
        
    def update_queue_status(self):
        """Update queue status indicators"""
        # Update durations for running tests
        for test_id, test_data in self.tests.items():
            if test_data['status'] == 'running' and test_data.get('started'):
                duration = (datetime.now() - test_data['started']).total_seconds()
                self.update_test_progress(test_id, {
                    'duration': f"{duration:.1f}s"
                })
                
    def update_statistics(self):
        """Update queue statistics"""
        total = len(self.tests)
        pending = sum(1 for test in self.tests.values() if test['status'] == 'pending')
        running = sum(1 for test in self.tests.values() if test['status'] == 'running')
        completed = sum(1 for test in self.tests.values() if test['status'] == 'completed')
        failed = sum(1 for test in self.tests.values() if test['status'] == 'failed')
        
        self.total_tests_label.setText(f"Total Tests: {total}")
        self.pending_tests_label.setText(f"Pending: {pending}")
        self.running_tests_label.setText(f"Running: {running}")
        self.completed_tests_label.setText(f"Completed: {completed}")
        self.failed_tests_label.setText(f"Failed: {failed}")
        
        # Calculate average duration
        completed_tests = [test for test in self.tests.values() 
                          if test['status'] == 'completed' and test.get('duration')]
        if completed_tests:
            # TODO: Calculate actual average duration
            self.avg_duration_label.setText("Avg Duration: 2.1s")
        else:
            self.avg_duration_label.setText("Avg Duration: 0s")
            
    def refresh(self):
        """Refresh queue data"""
        self.update_queue_status()
        self.update_statistics()