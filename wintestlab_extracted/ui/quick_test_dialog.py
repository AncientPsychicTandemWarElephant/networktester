"""
Quick Test Dialog for WinTestLab
Allows users to quickly create and run tests
"""

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
                            QLabel, QLineEdit, QComboBox, QTextEdit, QCheckBox,
                            QSpinBox, QGroupBox, QPushButton, QDialogButtonBox,
                            QTabWidget, QWidget, QListWidget, QListWidgetItem,
                            QMessageBox, QProgressBar)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont
from datetime import datetime
import uuid

class QuickTestDialog(QDialog):
    """Dialog for creating quick tests"""
    
    # Signals
    test_created = pyqtSignal(dict)
    
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.test_config = {}
        
        self.init_ui()
        self.load_defaults()
        
    def init_ui(self):
        """Initialize the quick test dialog UI"""
        self.setWindowTitle("Quick Test Creator")
        self.setModal(True)
        self.resize(500, 600)
        
        layout = QVBoxLayout(self)
        
        # Tab widget for different test types
        self.tab_widget = QTabWidget()
        
        # Basic test tab
        self.create_basic_test_tab()
        
        # Performance test tab
        self.create_performance_test_tab()
        
        # Accessibility test tab
        self.create_accessibility_test_tab()
        
        # Custom test tab
        self.create_custom_test_tab()
        
        layout.addWidget(self.tab_widget)
        
        # Preview section
        preview_group = QGroupBox("Test Preview")
        preview_layout = QVBoxLayout(preview_group)
        
        self.preview_text = QTextEdit()
        self.preview_text.setMaximumHeight(100)
        self.preview_text.setReadOnly(True)
        self.preview_text.setFont(QFont("Consolas", 9))
        preview_layout.addWidget(self.preview_text)
        
        layout.addWidget(preview_group)
        
        # Dialog buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | 
            QDialogButtonBox.StandardButton.Cancel
        )
        
        # Add preview button
        self.preview_btn = QPushButton("Preview Test")
        self.preview_btn.clicked.connect(self.update_preview)
        buttons.addButton(self.preview_btn, QDialogButtonBox.ButtonRole.ActionRole)
        
        buttons.accepted.connect(self.accept_test)
        buttons.rejected.connect(self.reject)
        
        layout.addWidget(buttons)
        
        # Update preview when tab changes
        self.tab_widget.currentChanged.connect(self.update_preview)
        
    def create_basic_test_tab(self):
        """Create basic test configuration tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Test information
        info_group = QGroupBox("Test Information")
        info_layout = QFormLayout(info_group)
        
        self.test_name_edit = QLineEdit()
        self.test_name_edit.setPlaceholderText("Enter a descriptive test name...")
        info_layout.addRow("Test Name:", self.test_name_edit)
        
        self.test_description_edit = QTextEdit()
        self.test_description_edit.setMaximumHeight(60)
        self.test_description_edit.setPlaceholderText("Describe what this test will verify...")
        info_layout.addRow("Description:", self.test_description_edit)
        
        layout.addWidget(info_group)
        
        # Target settings
        target_group = QGroupBox("Target Settings")
        target_layout = QFormLayout(target_group)
        
        self.target_url_edit = QLineEdit()
        self.target_url_edit.setPlaceholderText("https://example.com")
        target_layout.addRow("Target URL:", self.target_url_edit)
        
        self.browser_combo = QComboBox()
        self.browser_combo.addItems(["chromium", "firefox", "webkit", "chrome", "edge"])
        target_layout.addRow("Browser:", self.browser_combo)
        
        self.viewport_combo = QComboBox()
        self.viewport_combo.addItems([
            "Desktop (1920x1080)", "Laptop (1366x768)", "Tablet (1024x768)", 
            "Mobile (375x667)", "Custom"
        ])
        target_layout.addRow("Viewport:", self.viewport_combo)
        
        layout.addWidget(target_group)
        
        # Test actions
        actions_group = QGroupBox("Test Actions")
        actions_layout = QVBoxLayout(actions_group)
        
        self.actions_list = QListWidget()
        
        # Add predefined actions
        predefined_actions = [
            "Load page and verify title",
            "Check for broken links",
            "Verify responsive design", 
            "Test form functionality",
            "Check page load performance",
            "Validate HTML structure",
            "Test JavaScript functionality"
        ]
        
        for action in predefined_actions:
            item = QListWidgetItem(action)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.actions_list.addItem(item)
            
        # Select first action by default
        if self.actions_list.count() > 0:
            self.actions_list.item(0).setCheckState(Qt.CheckState.Checked)
            
        actions_layout.addWidget(QLabel("Select actions to perform:"))
        actions_layout.addWidget(self.actions_list)
        
        layout.addWidget(actions_group)
        
        # Test options
        options_group = QGroupBox("Test Options")
        options_layout = QFormLayout(options_group)
        
        self.headless_checkbox = QCheckBox("Run in headless mode")
        options_layout.addRow(self.headless_checkbox)
        
        self.screenshot_checkbox = QCheckBox("Take screenshots")
        self.screenshot_checkbox.setChecked(True)
        options_layout.addRow(self.screenshot_checkbox)
        
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(5, 300)
        self.timeout_spin.setValue(30)
        self.timeout_spin.setSuffix(" seconds")
        options_layout.addRow("Timeout:", self.timeout_spin)
        
        layout.addWidget(options_group)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "Basic Test")
        
    def create_performance_test_tab(self):
        """Create performance test configuration tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Performance settings
        perf_group = QGroupBox("Performance Test Settings")
        perf_layout = QFormLayout(perf_group)
        
        self.perf_url_edit = QLineEdit()
        self.perf_url_edit.setPlaceholderText("https://example.com")
        perf_layout.addRow("Target URL:", self.perf_url_edit)
        
        self.perf_runs_spin = QSpinBox()
        self.perf_runs_spin.setRange(1, 10)
        self.perf_runs_spin.setValue(3)
        perf_layout.addRow("Number of Runs:", self.perf_runs_spin)
        
        layout.addWidget(perf_group)
        
        # Metrics to collect
        metrics_group = QGroupBox("Performance Metrics")
        metrics_layout = QVBoxLayout(metrics_group)
        
        self.perf_metrics_list = QListWidget()
        
        performance_metrics = [
            "Page Load Time",
            "First Contentful Paint (FCP)",
            "Largest Contentful Paint (LCP)",
            "First Input Delay (FID)",
            "Cumulative Layout Shift (CLS)",
            "Time to Interactive (TTI)",
            "Total Blocking Time (TBT)",
            "Network Usage",
            "Memory Usage",
            "JavaScript Execution Time"
        ]
        
        for metric in performance_metrics:
            item = QListWidgetItem(metric)
            item.setCheckState(Qt.CheckState.Checked)
            self.perf_metrics_list.addItem(item)
            
        metrics_layout.addWidget(QLabel("Select metrics to measure:"))
        metrics_layout.addWidget(self.perf_metrics_list)
        
        layout.addWidget(metrics_group)
        
        # Performance thresholds
        thresholds_group = QGroupBox("Performance Thresholds")
        thresholds_layout = QFormLayout(thresholds_group)
        
        self.load_time_threshold_spin = QSpinBox()
        self.load_time_threshold_spin.setRange(500, 10000)
        self.load_time_threshold_spin.setValue(3000)
        self.load_time_threshold_spin.setSuffix(" ms")
        thresholds_layout.addRow("Max Load Time:", self.load_time_threshold_spin)
        
        self.fcp_threshold_spin = QSpinBox()
        self.fcp_threshold_spin.setRange(100, 5000)
        self.fcp_threshold_spin.setValue(1800)
        self.fcp_threshold_spin.setSuffix(" ms")
        thresholds_layout.addRow("Max FCP:", self.fcp_threshold_spin)
        
        self.lcp_threshold_spin = QSpinBox()
        self.lcp_threshold_spin.setRange(500, 10000)
        self.lcp_threshold_spin.setValue(2500)
        self.lcp_threshold_spin.setSuffix(" ms")
        thresholds_layout.addRow("Max LCP:", self.lcp_threshold_spin)
        
        layout.addWidget(thresholds_group)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "Performance")
        
    def create_accessibility_test_tab(self):
        """Create accessibility test configuration tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Accessibility settings
        a11y_group = QGroupBox("Accessibility Test Settings")
        a11y_layout = QFormLayout(a11y_group)
        
        self.a11y_url_edit = QLineEdit()
        self.a11y_url_edit.setPlaceholderText("https://example.com")
        a11y_layout.addRow("Target URL:", self.a11y_url_edit)
        
        self.a11y_standard_combo = QComboBox()
        self.a11y_standard_combo.addItems(["WCAG 2.1 AA", "WCAG 2.1 AAA", "Section 508", "EN 301 549"])
        a11y_layout.addRow("Standard:", self.a11y_standard_combo)
        
        layout.addWidget(a11y_group)
        
        # Accessibility checks
        checks_group = QGroupBox("Accessibility Checks")
        checks_layout = QVBoxLayout(checks_group)
        
        self.a11y_checks_list = QListWidget()
        
        accessibility_checks = [
            "Color contrast ratios",
            "Keyboard navigation",
            "Screen reader compatibility",
            "Alt text for images",
            "Form label associations",
            "Heading structure",
            "Focus indicators",
            "ARIA attributes",
            "Text alternatives",
            "Language specification"
        ]
        
        for check in accessibility_checks:
            item = QListWidgetItem(check)
            item.setCheckState(Qt.CheckState.Checked)
            self.a11y_checks_list.addItem(item)
            
        checks_layout.addWidget(QLabel("Select accessibility checks:"))
        checks_layout.addWidget(self.a11y_checks_list)
        
        layout.addWidget(checks_group)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "Accessibility")
        
    def create_custom_test_tab(self):
        """Create custom test configuration tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Custom script
        script_group = QGroupBox("Custom Test Script")
        script_layout = QVBoxLayout(script_group)
        
        script_layout.addWidget(QLabel("Enter custom JavaScript test code:"))
        
        self.custom_script_edit = QTextEdit()
        self.custom_script_edit.setFont(QFont("Consolas", 10))
        self.custom_script_edit.setPlaceholderText(
            "// Example custom test script\n"
            "await page.goto('https://example.com');\n"
            "await page.click('#login-button');\n"
            "await expect(page.locator('#user-menu')).toBeVisible();\n"
            "console.log('Login test passed!');"
        )
        script_layout.addWidget(self.custom_script_edit)
        
        layout.addWidget(script_group)
        
        # Custom options
        custom_options_group = QGroupBox("Custom Options")
        custom_options_layout = QFormLayout(custom_options_group)
        
        self.custom_timeout_spin = QSpinBox()
        self.custom_timeout_spin.setRange(5, 600)
        self.custom_timeout_spin.setValue(60)
        self.custom_timeout_spin.setSuffix(" seconds")
        custom_options_layout.addRow("Script Timeout:", self.custom_timeout_spin)
        
        self.custom_retries_spin = QSpinBox()
        self.custom_retries_spin.setRange(0, 5)
        self.custom_retries_spin.setValue(1)
        custom_options_layout.addRow("Retry Count:", self.custom_retries_spin)
        
        layout.addWidget(custom_options_group)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "Custom")
        
    def load_defaults(self):
        """Load default values"""
        # Set default test name with timestamp
        default_name = f"Quick Test {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        self.test_name_edit.setText(default_name)
        
        # Load browser preference from config if available
        config = getattr(self.config_manager, 'config', {}) if self.config_manager else {}
        default_browser = config.get('default_browser', 'chromium')
        
        browser_index = self.browser_combo.findText(default_browser)
        if browser_index >= 0:
            self.browser_combo.setCurrentIndex(browser_index)
            
        # Update preview
        self.update_preview()
        
    def get_selected_actions(self, actions_list):
        """Get selected actions from a list widget"""
        selected = []
        for i in range(actions_list.count()):
            item = actions_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                selected.append(item.text())
        return selected
        
    def update_preview(self):
        """Update the test preview"""
        current_tab = self.tab_widget.currentIndex()
        
        if current_tab == 0:  # Basic test
            preview = self.generate_basic_test_preview()
        elif current_tab == 1:  # Performance test
            preview = self.generate_performance_test_preview()
        elif current_tab == 2:  # Accessibility test
            preview = self.generate_accessibility_test_preview()
        elif current_tab == 3:  # Custom test
            preview = self.generate_custom_test_preview()
        else:
            preview = "No preview available"
            
        self.preview_text.setPlainText(preview)
        
    def generate_basic_test_preview(self):
        """Generate preview for basic test"""
        name = self.test_name_edit.text() or "Unnamed Test"
        url = self.target_url_edit.text() or "No URL specified"
        browser = self.browser_combo.currentText()
        actions = self.get_selected_actions(self.actions_list)
        
        preview = f"""Test Name: {name}
Test Type: Basic Web Test
Target URL: {url}
Browser: {browser}
Timeout: {self.timeout_spin.value()} seconds

Selected Actions:
"""
        for action in actions:
            preview += f"  - {action}\n"
            
        if self.headless_checkbox.isChecked():
            preview += "\nOptions: Headless mode enabled"
        if self.screenshot_checkbox.isChecked():
            preview += "\nScreenshots: Enabled"
            
        return preview
        
    def generate_performance_test_preview(self):
        """Generate preview for performance test"""
        url = self.perf_url_edit.text() or "No URL specified"
        runs = self.perf_runs_spin.value()
        metrics = self.get_selected_actions(self.perf_metrics_list)
        
        preview = f"""Test Type: Performance Test
Target URL: {url}
Number of Runs: {runs}
Load Time Threshold: {self.load_time_threshold_spin.value()}ms

Metrics to Measure:
"""
        for metric in metrics:
            preview += f"  - {metric}\n"
            
        return preview
        
    def generate_accessibility_test_preview(self):
        """Generate preview for accessibility test"""
        url = self.a11y_url_edit.text() or "No URL specified"
        standard = self.a11y_standard_combo.currentText()
        checks = self.get_selected_actions(self.a11y_checks_list)
        
        preview = f"""Test Type: Accessibility Test
Target URL: {url}
Standard: {standard}

Accessibility Checks:
"""
        for check in checks:
            preview += f"  - {check}\n"
            
        return preview
        
    def generate_custom_test_preview(self):
        """Generate preview for custom test"""
        script = self.custom_script_edit.toPlainText()
        timeout = self.custom_timeout_spin.value()
        retries = self.custom_retries_spin.value()
        
        preview = f"""Test Type: Custom Test
Script Timeout: {timeout} seconds
Retry Count: {retries}

Custom Script:
{script[:200]}{'...' if len(script) > 200 else ''}"""
        
        return preview
        
    def get_test_config(self):
        """Get the test configuration"""
        current_tab = self.tab_widget.currentIndex()
        
        base_config = {
            'id': str(uuid.uuid4()),
            'name': self.test_name_edit.text() or "Unnamed Test",
            'created': datetime.now().isoformat(),
            'priority': 'normal'
        }
        
        if current_tab == 0:  # Basic test
            base_config.update({
                'type': 'basic_test',
                'url': self.target_url_edit.text(),
                'browser': self.browser_combo.currentText(),
                'viewport': self.viewport_combo.currentText(),
                'actions': self.get_selected_actions(self.actions_list),
                'headless': self.headless_checkbox.isChecked(),
                'screenshots': self.screenshot_checkbox.isChecked(),
                'timeout': self.timeout_spin.value(),
                'description': self.test_description_edit.toPlainText()
            })
            
        elif current_tab == 1:  # Performance test
            base_config.update({
                'type': 'performance_test',
                'url': self.perf_url_edit.text(),
                'runs': self.perf_runs_spin.value(),
                'metrics': self.get_selected_actions(self.perf_metrics_list),
                'thresholds': {
                    'load_time': self.load_time_threshold_spin.value(),
                    'fcp': self.fcp_threshold_spin.value(),
                    'lcp': self.lcp_threshold_spin.value()
                }
            })
            
        elif current_tab == 2:  # Accessibility test
            base_config.update({
                'type': 'accessibility_test',
                'url': self.a11y_url_edit.text(),
                'standard': self.a11y_standard_combo.currentText(),
                'checks': self.get_selected_actions(self.a11y_checks_list)
            })
            
        elif current_tab == 3:  # Custom test
            base_config.update({
                'type': 'custom_test',
                'script': self.custom_script_edit.toPlainText(),
                'timeout': self.custom_timeout_spin.value(),
                'retries': self.custom_retries_spin.value()
            })
            
        return base_config
        
    def validate_test_config(self):
        """Validate the test configuration"""
        current_tab = self.tab_widget.currentIndex()
        
        # Common validation
        if not self.test_name_edit.text().strip():
            QMessageBox.warning(self, "Validation Error", "Please enter a test name.")
            return False
            
        if current_tab in [0, 1, 2]:  # Tests that require URL
            url_edit = [self.target_url_edit, self.perf_url_edit, self.a11y_url_edit][current_tab]
            if not url_edit.text().strip():
                QMessageBox.warning(self, "Validation Error", "Please enter a target URL.")
                return False
                
        if current_tab == 0:  # Basic test
            actions = self.get_selected_actions(self.actions_list)
            if not actions:
                QMessageBox.warning(self, "Validation Error", "Please select at least one test action.")
                return False
                
        elif current_tab == 3:  # Custom test
            if not self.custom_script_edit.toPlainText().strip():
                QMessageBox.warning(self, "Validation Error", "Please enter a custom test script.")
                return False
                
        return True
        
    def accept_test(self):
        """Accept and create the test"""
        if not self.validate_test_config():
            return
            
        self.test_config = self.get_test_config()
        self.test_created.emit(self.test_config)
        self.accept()