"""
Results Widget for WinTestLab
Displays and manages test results
"""

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget,
                            QTreeWidgetItem, QPushButton, QLabel, QGroupBox,
                            QTextEdit, QSplitter, QTabWidget, QTableWidget,
                            QTableWidgetItem, QHeaderView, QComboBox, QDateEdit,
                            QMessageBox, QMenu, QFileDialog)
from PyQt6.QtCore import Qt, pyqtSignal, QDate
from PyQt6.QtGui import QFont, QPixmap, QBrush, QColor
from datetime import datetime, timedelta
import json
import csv

class ResultsWidget(QWidget):
    """Widget for displaying test results"""
    
    # Signals
    result_selected = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.results = {}
        
        self.init_ui()
        
        # Add sample results for demonstration
        self.add_sample_results()
        
    def init_ui(self):
        """Initialize the results UI"""
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("Test Results")
        title.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title)
        
        # Filter controls
        filter_layout = QHBoxLayout()
        
        filter_layout.addWidget(QLabel("Filter by:"))
        
        self.status_filter = QComboBox()
        self.status_filter.addItems(["All", "Passed", "Failed", "Error", "Skipped"])
        self.status_filter.currentTextChanged.connect(self.apply_filters)
        filter_layout.addWidget(self.status_filter)
        
        filter_layout.addWidget(QLabel("Date from:"))
        self.date_from = QDateEdit()
        self.date_from.setDate(QDate.currentDate().addDays(-7))
        self.date_from.dateChanged.connect(self.apply_filters)
        filter_layout.addWidget(self.date_from)
        
        filter_layout.addWidget(QLabel("to:"))
        self.date_to = QDateEdit()
        self.date_to.setDate(QDate.currentDate())
        self.date_to.dateChanged.connect(self.apply_filters)
        filter_layout.addWidget(self.date_to)
        
        filter_layout.addStretch()
        
        # Export button
        self.export_btn = QPushButton("Export Results")
        self.export_btn.clicked.connect(self.export_results)
        filter_layout.addWidget(self.export_btn)
        
        layout.addLayout(filter_layout)
        
        # Main splitter for results list and details
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left side - Results list
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        # Results tree
        self.results_tree = QTreeWidget()
        self.results_tree.setHeaderLabels([
            "Test Name", "Status", "Duration", "Client", "Date", "Score"
        ])
        
        # Set column widths
        header = self.results_tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        
        # Selection handling
        self.results_tree.itemSelectionChanged.connect(self.on_result_selected)
        
        # Context menu
        self.results_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.results_tree.customContextMenuRequested.connect(self.show_context_menu)
        
        left_layout.addWidget(self.results_tree)
        
        # Statistics
        stats_group = QGroupBox("Results Statistics")
        stats_layout = QVBoxLayout(stats_group)
        
        stats_grid = QHBoxLayout()
        
        # Left column
        left_stats = QVBoxLayout()
        self.total_results_label = QLabel("Total Results: 0")
        self.passed_results_label = QLabel("Passed: 0")
        self.failed_results_label = QLabel("Failed: 0")
        
        left_stats.addWidget(self.total_results_label)
        left_stats.addWidget(self.passed_results_label)
        left_stats.addWidget(self.failed_results_label)
        
        # Right column
        right_stats = QVBoxLayout()
        self.success_rate_label = QLabel("Success Rate: 0%")
        self.avg_duration_label = QLabel("Avg Duration: 0s")
        self.avg_score_label = QLabel("Avg Score: 0")
        
        right_stats.addWidget(self.success_rate_label)
        right_stats.addWidget(self.avg_duration_label)
        right_stats.addWidget(self.avg_score_label)
        
        stats_grid.addLayout(left_stats)
        stats_grid.addLayout(right_stats)
        stats_layout.addLayout(stats_grid)
        
        left_layout.addWidget(stats_group)
        
        splitter.addWidget(left_widget)
        
        # Right side - Result details
        self.details_tabs = QTabWidget()
        
        # Summary tab
        self.summary_text = QTextEdit()
        self.summary_text.setReadOnly(True)
        self.summary_text.setPlainText("Select a test result to view details...")
        self.details_tabs.addTab(self.summary_text, "Summary")
        
        # Logs tab
        self.logs_text = QTextEdit()
        self.logs_text.setReadOnly(True)
        self.logs_text.setFont(QFont("Consolas", 9))
        self.details_tabs.addTab(self.logs_text, "Logs")
        
        # Screenshots tab
        self.screenshots_widget = QLabel()
        self.screenshots_widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.screenshots_widget.setText("No screenshots available")
        self.details_tabs.addTab(self.screenshots_widget, "Screenshots")
        
        # Performance tab
        self.performance_table = QTableWidget()
        self.performance_table.setColumnCount(2)
        self.performance_table.setHorizontalHeaderLabels(["Metric", "Value"])
        self.performance_table.horizontalHeader().setStretchLastSection(True)
        self.details_tabs.addTab(self.performance_table, "Performance")
        
        splitter.addWidget(self.details_tabs)
        
        # Set splitter proportions
        splitter.setSizes([400, 600])
        
        layout.addWidget(splitter)
        
    def add_sample_results(self):
        """Add sample results for demonstration"""
        sample_results = [
            {
                'test_name': 'Homepage Load Test',
                'status': 'passed',
                'duration': 2.5,
                'client': 'client-001',
                'date': datetime.now() - timedelta(hours=1),
                'score': 95,
                'logs': 'Test started...\nNavigating to homepage...\nPage loaded successfully\nAll assertions passed',
                'performance': {
                    'Load Time': '1.2s',
                    'First Paint': '0.8s',
                    'Largest Contentful Paint': '1.5s',
                    'Total Size': '2.1MB'
                }
            },
            {
                'test_name': 'Login Functionality Test',
                'status': 'passed',
                'duration': 3.1,
                'client': 'client-001',
                'date': datetime.now() - timedelta(hours=2),
                'score': 88,
                'logs': 'Test started...\nNavigating to login page...\nEntering credentials...\nLogin successful',
                'performance': {
                    'Response Time': '0.9s',
                    'Form Submit': '0.5s',
                    'Redirect Time': '0.3s'
                }
            },
            {
                'test_name': 'Responsive Design Test',
                'status': 'failed',
                'duration': 4.2,
                'client': 'client-002',
                'date': datetime.now() - timedelta(hours=3),
                'score': 45,
                'logs': 'Test started...\nTesting mobile viewport...\nError: Element not visible at mobile size\nTest failed',
                'performance': {
                    'Mobile Load': '2.1s',
                    'Tablet Load': '1.8s',
                    'Desktop Load': '1.5s'
                }
            }
        ]
        
        for i, result in enumerate(sample_results):
            result_id = f"result-{i+1}"
            self.add_result(result_id, result)
            
    def add_result(self, result_id, result_data):
        """Add a new result to the widget"""
        self.results[result_id] = result_data
        
        # Create tree item
        item = QTreeWidgetItem([
            result_data.get('test_name', 'Unknown Test'),
            result_data.get('status', 'unknown'),
            f"{result_data.get('duration', 0):.1f}s",
            result_data.get('client', 'Unknown'),
            result_data.get('date', datetime.now()).strftime("%Y-%m-%d %H:%M"),
            str(result_data.get('score', 0))
        ])
        
        # Set status color
        status = result_data.get('status', 'unknown')
        if status == 'passed':
            item.setBackground(1, QBrush(QColor(Qt.GlobalColor.green).lighter(180)))
        elif status == 'failed':
            item.setBackground(1, QBrush(QColor(Qt.GlobalColor.red).lighter(180)))
        elif status == 'error':
            item.setBackground(1, QBrush(QColor(Qt.GlobalColor.red).darker(120)))
        elif status == 'skipped':
            item.setBackground(1, QBrush(QColor(Qt.GlobalColor.yellow).lighter(180)))
        
        # Store result ID in item data
        item.setData(0, Qt.ItemDataRole.UserRole, result_id)
        
        self.results_tree.addTopLevelItem(item)
        self.update_statistics()
        
    def on_result_selected(self):
        """Handle result selection"""
        selected_items = self.results_tree.selectedItems()
        if not selected_items:
            return
            
        result_id = selected_items[0].data(0, Qt.ItemDataRole.UserRole)
        result_data = self.results.get(result_id)
        
        if not result_data:
            return
            
        # Update summary tab
        summary = f"""
Test: {result_data.get('test_name', 'Unknown')}
Status: {result_data.get('status', 'Unknown')}
Duration: {result_data.get('duration', 0):.1f} seconds
Client: {result_data.get('client', 'Unknown')}
Date: {result_data.get('date', datetime.now()).strftime('%Y-%m-%d %H:%M:%S')}
Score: {result_data.get('score', 0)}/100

Description:
{result_data.get('description', 'No description available')}

Result Summary:
{result_data.get('summary', 'No summary available')}
        """.strip()
        
        self.summary_text.setPlainText(summary)
        
        # Update logs tab
        logs = result_data.get('logs', 'No logs available')
        self.logs_text.setPlainText(logs)
        
        # Update performance tab
        performance = result_data.get('performance', {})
        self.performance_table.setRowCount(len(performance))
        
        for i, (metric, value) in enumerate(performance.items()):
            self.performance_table.setItem(i, 0, QTableWidgetItem(metric))
            self.performance_table.setItem(i, 1, QTableWidgetItem(str(value)))
            
        # Update screenshots tab
        screenshots = result_data.get('screenshots', [])
        if screenshots:
            # TODO: Display actual screenshots
            self.screenshots_widget.setText(f"{len(screenshots)} screenshot(s) available")
        else:
            self.screenshots_widget.setText("No screenshots available")
            
        self.result_selected.emit(result_id)
        
    def show_context_menu(self, position):
        """Show context menu for result"""
        item = self.results_tree.itemAt(position)
        if not item:
            return
            
        result_id = item.data(0, Qt.ItemDataRole.UserRole)
        
        menu = QMenu()
        
        # View actions
        view_action = menu.addAction("View Full Report")
        view_action.triggered.connect(lambda: self.view_full_report(result_id))
        
        export_action = menu.addAction("Export Result")
        export_action.triggered.connect(lambda: self.export_single_result(result_id))
        
        menu.addSeparator()
        
        # Rerun test
        rerun_action = menu.addAction("Rerun Test")
        rerun_action.triggered.connect(lambda: self.rerun_test(result_id))
        
        menu.addSeparator()
        
        # Delete result
        delete_action = menu.addAction("Delete Result")
        delete_action.triggered.connect(lambda: self.delete_result(result_id))
        
        menu.exec(self.results_tree.mapToGlobal(position))
        
    def view_full_report(self, result_id):
        """View full report for a result"""
        # TODO: Open full report in new window
        QMessageBox.information(self, "Full Report", f"Full report for {result_id} would open here.")
        
    def export_single_result(self, result_id):
        """Export a single result"""
        result_data = self.results.get(result_id)
        if not result_data:
            return
            
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export Result", f"result_{result_id}.json", "JSON Files (*.json)"
        )
        
        if filename:
            try:
                with open(filename, 'w') as f:
                    # Convert datetime to string for JSON serialization
                    export_data = result_data.copy()
                    if 'date' in export_data:
                        export_data['date'] = export_data['date'].isoformat()
                    json.dump(export_data, f, indent=2)
                    
                QMessageBox.information(self, "Export Success", f"Result exported to {filename}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", f"Failed to export result: {str(e)}")
                
    def rerun_test(self, result_id):
        """Rerun a test"""
        # TODO: Implement test rerun functionality
        QMessageBox.information(self, "Rerun Test", f"Would rerun test for {result_id}")
        
    def delete_result(self, result_id):
        """Delete a result"""
        result_data = self.results.get(result_id)
        if not result_data:
            return
            
        reply = QMessageBox.question(
            self, "Delete Result", 
            f"Delete result for '{result_data.get('test_name', 'Unknown')}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Remove from data
            del self.results[result_id]
            
            # Remove from tree
            for i in range(self.results_tree.topLevelItemCount()):
                item = self.results_tree.topLevelItem(i)
                if item.data(0, Qt.ItemDataRole.UserRole) == result_id:
                    self.results_tree.takeTopLevelItem(i)
                    break
                    
            self.update_statistics()
            
    def apply_filters(self):
        """Apply filters to results display"""
        status_filter = self.status_filter.currentText()
        date_from = self.date_from.date().toPython()
        date_to = self.date_to.date().toPython()
        
        for i in range(self.results_tree.topLevelItemCount()):
            item = self.results_tree.topLevelItem(i)
            result_id = item.data(0, Qt.ItemDataRole.UserRole)
            result_data = self.results.get(result_id)
            
            if not result_data:
                continue
                
            # Status filter
            if status_filter != "All":
                if result_data.get('status', '').lower() != status_filter.lower():
                    item.setHidden(True)
                    continue
                    
            # Date filter
            result_date = result_data.get('date', datetime.now()).date()
            if result_date < date_from or result_date > date_to:
                item.setHidden(True)
                continue
                
            # Show item if it passes all filters
            item.setHidden(False)
            
    def update_statistics(self):
        """Update results statistics"""
        total = len(self.results)
        passed = sum(1 for r in self.results.values() if r.get('status') == 'passed')
        failed = sum(1 for r in self.results.values() if r.get('status') == 'failed')
        
        success_rate = (passed / total * 100) if total > 0 else 0
        
        # Calculate averages
        durations = [r.get('duration', 0) for r in self.results.values()]
        avg_duration = sum(durations) / len(durations) if durations else 0
        
        scores = [r.get('score', 0) for r in self.results.values()]
        avg_score = sum(scores) / len(scores) if scores else 0
        
        # Update labels
        self.total_results_label.setText(f"Total Results: {total}")
        self.passed_results_label.setText(f"Passed: {passed}")
        self.failed_results_label.setText(f"Failed: {failed}")
        self.success_rate_label.setText(f"Success Rate: {success_rate:.1f}%")
        self.avg_duration_label.setText(f"Avg Duration: {avg_duration:.1f}s")
        self.avg_score_label.setText(f"Avg Score: {avg_score:.1f}")
        
    def export_results(self):
        """Export all results"""
        if not self.results:
            QMessageBox.information(self, "No Results", "No results to export.")
            return
            
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export Results", "test_results.csv", "CSV Files (*.csv);;JSON Files (*.json)"
        )
        
        if not filename:
            return
            
        try:
            if filename.endswith('.json'):
                # Export as JSON
                export_data = {}
                for result_id, result_data in self.results.items():
                    export_data[result_id] = result_data.copy()
                    if 'date' in export_data[result_id]:
                        export_data[result_id]['date'] = export_data[result_id]['date'].isoformat()
                        
                with open(filename, 'w') as f:
                    json.dump(export_data, f, indent=2)
                    
            else:
                # Export as CSV
                with open(filename, 'w', newline='') as f:
                    writer = csv.writer(f)
                    
                    # Write header
                    writer.writerow([
                        'Result ID', 'Test Name', 'Status', 'Duration', 'Client', 'Date', 'Score'
                    ])
                    
                    # Write data
                    for result_id, result_data in self.results.items():
                        writer.writerow([
                            result_id,
                            result_data.get('test_name', ''),
                            result_data.get('status', ''),
                            result_data.get('duration', 0),
                            result_data.get('client', ''),
                            result_data.get('date', datetime.now()).strftime('%Y-%m-%d %H:%M:%S'),
                            result_data.get('score', 0)
                        ])
                        
            QMessageBox.information(self, "Export Success", f"Results exported to {filename}")
            
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export results: {str(e)}")
            
    def clear_old_results(self):
        """Clear old results (older than 7 days)"""
        cutoff_date = datetime.now() - timedelta(days=7)
        old_results = []
        
        for result_id, result_data in self.results.items():
            result_date = result_data.get('date', datetime.now())
            if result_date < cutoff_date:
                old_results.append(result_id)
                
        for result_id in old_results:
            self.delete_result(result_id)
            
    def refresh(self):
        """Refresh results data"""
        self.apply_filters()
        self.update_statistics()