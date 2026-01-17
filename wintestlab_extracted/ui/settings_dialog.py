"""
Settings Dialog for WinTestLab
Configuration management interface
"""

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTabWidget,
                            QWidget, QLabel, QLineEdit, QSpinBox, QCheckBox,
                            QComboBox, QTextEdit, QGroupBox, QGridLayout,
                            QPushButton, QFileDialog, QMessageBox, QSlider,
                            QDialogButtonBox, QFormLayout)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

class SettingsDialog(QDialog):
    """Settings configuration dialog"""
    
    # Signals
    settings_changed = pyqtSignal()
    
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.settings = {}
        
        self.init_ui()
        self.load_settings()
        
    def init_ui(self):
        """Initialize the settings UI"""
        self.setWindowTitle("WinTestLab Settings")
        self.setModal(True)
        self.resize(600, 500)
        
        layout = QVBoxLayout(self)
        
        # Tab widget for different setting categories
        self.tab_widget = QTabWidget()
        
        # General settings tab
        self.create_general_tab()
        
        # Network settings tab
        self.create_network_tab()
        
        # Testing settings tab
        self.create_testing_tab()
        
        # Browser settings tab
        self.create_browser_tab()
        
        # Performance settings tab
        self.create_performance_tab()
        
        # Advanced settings tab
        self.create_advanced_tab()
        
        layout.addWidget(self.tab_widget)
        
        # Dialog buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | 
            QDialogButtonBox.StandardButton.Cancel | 
            QDialogButtonBox.StandardButton.Apply |
            QDialogButtonBox.StandardButton.RestoreDefaults
        )
        
        buttons.accepted.connect(self.accept_settings)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply_settings)
        buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults).clicked.connect(self.restore_defaults)
        
        layout.addWidget(buttons)
        
    def create_general_tab(self):
        """Create general settings tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Application settings
        app_group = QGroupBox("Application Settings")
        app_layout = QFormLayout(app_group)
        
        self.app_name_edit = QLineEdit()
        app_layout.addRow("Application Name:", self.app_name_edit)
        
        self.auto_start_checkbox = QCheckBox("Start with Windows")
        app_layout.addRow(self.auto_start_checkbox)
        
        self.minimize_to_tray_checkbox = QCheckBox("Minimize to system tray")
        app_layout.addRow(self.minimize_to_tray_checkbox)
        
        self.save_window_state_checkbox = QCheckBox("Save window state on exit")
        app_layout.addRow(self.save_window_state_checkbox)
        
        layout.addWidget(app_group)
        
        # Logging settings
        log_group = QGroupBox("Logging Settings")
        log_layout = QFormLayout(log_group)
        
        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
        log_layout.addRow("Log Level:", self.log_level_combo)
        
        self.log_file_edit = QLineEdit()
        log_file_button = QPushButton("Browse...")
        log_file_button.clicked.connect(self.browse_log_file)
        
        log_file_layout = QHBoxLayout()
        log_file_layout.addWidget(self.log_file_edit)
        log_file_layout.addWidget(log_file_button)
        log_layout.addRow("Log File:", log_file_layout)
        
        self.max_log_size_spin = QSpinBox()
        self.max_log_size_spin.setRange(1, 1000)
        self.max_log_size_spin.setSuffix(" MB")
        log_layout.addRow("Max Log Size:", self.max_log_size_spin)
        
        layout.addWidget(log_group)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "General")
        
    def create_network_tab(self):
        """Create network settings tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Server settings
        server_group = QGroupBox("Server Settings")
        server_layout = QFormLayout(server_group)
        
        self.server_host_edit = QLineEdit()
        server_layout.addRow("Host:", self.server_host_edit)
        
        self.server_port_spin = QSpinBox()
        self.server_port_spin.setRange(1024, 65535)
        server_layout.addRow("Port:", self.server_port_spin)
        
        self.use_ssl_checkbox = QCheckBox("Use SSL/TLS")
        server_layout.addRow(self.use_ssl_checkbox)
        
        self.max_connections_spin = QSpinBox()
        self.max_connections_spin.setRange(1, 1000)
        server_layout.addRow("Max Connections:", self.max_connections_spin)
        
        layout.addWidget(server_group)
        
        # Proxy settings
        proxy_group = QGroupBox("Proxy Settings")
        proxy_layout = QFormLayout(proxy_group)
        
        self.use_proxy_checkbox = QCheckBox("Use Proxy")
        proxy_layout.addRow(self.use_proxy_checkbox)
        
        self.proxy_host_edit = QLineEdit()
        proxy_layout.addRow("Proxy Host:", self.proxy_host_edit)
        
        self.proxy_port_spin = QSpinBox()
        self.proxy_port_spin.setRange(1, 65535)
        proxy_layout.addRow("Proxy Port:", self.proxy_port_spin)
        
        self.proxy_username_edit = QLineEdit()
        proxy_layout.addRow("Username:", self.proxy_username_edit)
        
        self.proxy_password_edit = QLineEdit()
        self.proxy_password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        proxy_layout.addRow("Password:", self.proxy_password_edit)
        
        layout.addWidget(proxy_group)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "Network")
        
    def create_testing_tab(self):
        """Create testing settings tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Default test settings
        test_group = QGroupBox("Default Test Settings")
        test_layout = QFormLayout(test_group)
        
        self.default_timeout_spin = QSpinBox()
        self.default_timeout_spin.setRange(1, 3600)
        self.default_timeout_spin.setSuffix(" seconds")
        test_layout.addRow("Default Timeout:", self.default_timeout_spin)
        
        self.screenshot_on_failure_checkbox = QCheckBox("Take screenshot on failure")
        test_layout.addRow(self.screenshot_on_failure_checkbox)
        
        self.save_console_logs_checkbox = QCheckBox("Save console logs")
        test_layout.addRow(self.save_console_logs_checkbox)
        
        self.save_network_logs_checkbox = QCheckBox("Save network logs")
        test_layout.addRow(self.save_network_logs_checkbox)
        
        layout.addWidget(test_group)
        
        # Retry settings
        retry_group = QGroupBox("Retry Settings")
        retry_layout = QFormLayout(retry_group)
        
        self.max_retries_spin = QSpinBox()
        self.max_retries_spin.setRange(0, 10)
        retry_layout.addRow("Max Retries:", self.max_retries_spin)
        
        self.retry_delay_spin = QSpinBox()
        self.retry_delay_spin.setRange(0, 60)
        self.retry_delay_spin.setSuffix(" seconds")
        retry_layout.addRow("Retry Delay:", self.retry_delay_spin)
        
        layout.addWidget(retry_group)
        
        # Results settings
        results_group = QGroupBox("Results Settings")
        results_layout = QFormLayout(results_group)
        
        self.results_dir_edit = QLineEdit()
        results_dir_button = QPushButton("Browse...")
        results_dir_button.clicked.connect(self.browse_results_dir)
        
        results_dir_layout = QHBoxLayout()
        results_dir_layout.addWidget(self.results_dir_edit)
        results_dir_layout.addWidget(results_dir_button)
        results_layout.addRow("Results Directory:", results_dir_layout)
        
        self.auto_cleanup_checkbox = QCheckBox("Auto cleanup old results")
        results_layout.addRow(self.auto_cleanup_checkbox)
        
        self.cleanup_days_spin = QSpinBox()
        self.cleanup_days_spin.setRange(1, 365)
        self.cleanup_days_spin.setSuffix(" days")
        results_layout.addRow("Cleanup after:", self.cleanup_days_spin)
        
        layout.addWidget(results_group)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "Testing")
        
    def create_browser_tab(self):
        """Create browser settings tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Browser preferences
        browser_group = QGroupBox("Browser Preferences")
        browser_layout = QFormLayout(browser_group)
        
        self.default_browser_combo = QComboBox()
        self.default_browser_combo.addItems(["chromium", "firefox", "webkit", "chrome", "edge"])
        browser_layout.addRow("Default Browser:", self.default_browser_combo)
        
        self.headless_mode_checkbox = QCheckBox("Run in headless mode by default")
        browser_layout.addRow(self.headless_mode_checkbox)
        
        self.disable_images_checkbox = QCheckBox("Disable image loading")
        browser_layout.addRow(self.disable_images_checkbox)
        
        self.disable_javascript_checkbox = QCheckBox("Disable JavaScript")
        browser_layout.addRow(self.disable_javascript_checkbox)
        
        layout.addWidget(browser_group)
        
        # Window settings
        window_group = QGroupBox("Window Settings")
        window_layout = QFormLayout(window_group)
        
        self.window_width_spin = QSpinBox()
        self.window_width_spin.setRange(320, 4096)
        window_layout.addRow("Default Width:", self.window_width_spin)
        
        self.window_height_spin = QSpinBox()
        self.window_height_spin.setRange(240, 4096)
        window_layout.addRow("Default Height:", self.window_height_spin)
        
        layout.addWidget(window_group)
        
        # Additional browser options
        options_group = QGroupBox("Additional Options")
        options_layout = QVBoxLayout(options_group)
        
        self.browser_args_edit = QTextEdit()
        self.browser_args_edit.setMaximumHeight(100)
        self.browser_args_edit.setPlaceholderText("Enter additional browser arguments, one per line...")
        options_layout.addWidget(QLabel("Browser Arguments:"))
        options_layout.addWidget(self.browser_args_edit)
        
        layout.addWidget(options_group)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "Browser")
        
    def create_performance_tab(self):
        """Create performance settings tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Performance settings
        perf_group = QGroupBox("Performance Settings")
        perf_layout = QFormLayout(perf_group)
        
        self.max_concurrent_tests_spin = QSpinBox()
        self.max_concurrent_tests_spin.setRange(1, 100)
        perf_layout.addRow("Max Concurrent Tests:", self.max_concurrent_tests_spin)
        
        self.worker_threads_spin = QSpinBox()
        self.worker_threads_spin.setRange(1, 64)
        perf_layout.addRow("Worker Threads:", self.worker_threads_spin)
        
        self.memory_limit_spin = QSpinBox()
        self.memory_limit_spin.setRange(512, 32768)
        self.memory_limit_spin.setSuffix(" MB")
        perf_layout.addRow("Memory Limit:", self.memory_limit_spin)
        
        layout.addWidget(perf_group)
        
        # Resource monitoring
        monitor_group = QGroupBox("Resource Monitoring")
        monitor_layout = QFormLayout(monitor_group)
        
        self.enable_monitoring_checkbox = QCheckBox("Enable resource monitoring")
        monitor_layout.addRow(self.enable_monitoring_checkbox)
        
        self.monitoring_interval_spin = QSpinBox()
        self.monitoring_interval_spin.setRange(1, 60)
        self.monitoring_interval_spin.setSuffix(" seconds")
        monitor_layout.addRow("Monitoring Interval:", self.monitoring_interval_spin)
        
        self.cpu_threshold_slider = QSlider(Qt.Orientation.Horizontal)
        self.cpu_threshold_slider.setRange(50, 95)
        self.cpu_threshold_label = QLabel("80%")
        self.cpu_threshold_slider.valueChanged.connect(
            lambda v: self.cpu_threshold_label.setText(f"{v}%")
        )
        
        cpu_layout = QHBoxLayout()
        cpu_layout.addWidget(self.cpu_threshold_slider)
        cpu_layout.addWidget(self.cpu_threshold_label)
        monitor_layout.addRow("CPU Threshold:", cpu_layout)
        
        layout.addWidget(monitor_group)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "Performance")
        
    def create_advanced_tab(self):
        """Create advanced settings tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Debug settings
        debug_group = QGroupBox("Debug Settings")
        debug_layout = QFormLayout(debug_group)
        
        self.debug_mode_checkbox = QCheckBox("Enable debug mode")
        debug_layout.addRow(self.debug_mode_checkbox)
        
        self.verbose_logging_checkbox = QCheckBox("Verbose logging")
        debug_layout.addRow(self.verbose_logging_checkbox)
        
        self.save_debug_info_checkbox = QCheckBox("Save debug information")
        debug_layout.addRow(self.save_debug_info_checkbox)
        
        layout.addWidget(debug_group)
        
        # API settings
        api_group = QGroupBox("API Settings")
        api_layout = QFormLayout(api_group)
        
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        api_layout.addRow("API Key:", self.api_key_edit)
        
        self.api_rate_limit_spin = QSpinBox()
        self.api_rate_limit_spin.setRange(1, 1000)
        self.api_rate_limit_spin.setSuffix(" requests/min")
        api_layout.addRow("Rate Limit:", self.api_rate_limit_spin)
        
        layout.addWidget(api_group)
        
        # Experimental features
        experimental_group = QGroupBox("Experimental Features")
        experimental_layout = QVBoxLayout(experimental_group)
        
        experimental_layout.addWidget(QLabel("⚠️ These features are experimental and may be unstable:"))
        
        self.ai_test_generation_checkbox = QCheckBox("AI-powered test generation")
        experimental_layout.addWidget(self.ai_test_generation_checkbox)
        
        self.auto_healing_checkbox = QCheckBox("Self-healing test selectors")
        experimental_layout.addWidget(self.auto_healing_checkbox)
        
        self.smart_waiting_checkbox = QCheckBox("Smart element waiting")
        experimental_layout.addWidget(self.smart_waiting_checkbox)
        
        layout.addWidget(experimental_group)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "Advanced")
        
    def browse_log_file(self):
        """Browse for log file location"""
        filename, _ = QFileDialog.getSaveFileName(
            self, "Select Log File", self.log_file_edit.text(), "Log Files (*.log);;All Files (*)"
        )
        if filename:
            self.log_file_edit.setText(filename)
            
    def browse_results_dir(self):
        """Browse for results directory"""
        directory = QFileDialog.getExistingDirectory(
            self, "Select Results Directory", self.results_dir_edit.text()
        )
        if directory:
            self.results_dir_edit.setText(directory)
            
    def load_settings(self):
        """Load current settings into the dialog"""
        # Get settings from config manager
        config = self.config_manager.get_config() if hasattr(self.config_manager, 'get_config') else {}
        
        # General settings
        self.app_name_edit.setText(config.get('app_name', 'WinTestLab'))
        self.auto_start_checkbox.setChecked(config.get('auto_start', False))
        self.minimize_to_tray_checkbox.setChecked(config.get('minimize_to_tray', True))
        self.save_window_state_checkbox.setChecked(config.get('save_window_state', True))
        
        # Logging
        self.log_level_combo.setCurrentText(config.get('log_level', 'INFO'))
        self.log_file_edit.setText(config.get('log_file', 'wintestlab.log'))
        self.max_log_size_spin.setValue(config.get('max_log_size', 10))
        
        # Network
        self.server_host_edit.setText(config.get('server_host', '0.0.0.0'))
        self.server_port_spin.setValue(config.get('server_port', 8888))
        self.use_ssl_checkbox.setChecked(config.get('use_ssl', False))
        self.max_connections_spin.setValue(config.get('max_connections', 100))
        
        # Testing
        self.default_timeout_spin.setValue(config.get('default_timeout', 30))
        self.screenshot_on_failure_checkbox.setChecked(config.get('screenshot_on_failure', True))
        self.save_console_logs_checkbox.setChecked(config.get('save_console_logs', True))
        self.save_network_logs_checkbox.setChecked(config.get('save_network_logs', False))
        
        # Browser
        self.default_browser_combo.setCurrentText(config.get('default_browser', 'chromium'))
        self.headless_mode_checkbox.setChecked(config.get('headless_mode', False))
        self.window_width_spin.setValue(config.get('window_width', 1280))
        self.window_height_spin.setValue(config.get('window_height', 720))
        
        # Performance
        self.max_concurrent_tests_spin.setValue(config.get('max_concurrent_tests', 5))
        self.worker_threads_spin.setValue(config.get('worker_threads', 4))
        self.memory_limit_spin.setValue(config.get('memory_limit', 2048))
        
        # Advanced
        self.debug_mode_checkbox.setChecked(config.get('debug_mode', False))
        self.api_key_edit.setText(config.get('api_key', ''))
        
    def get_settings(self):
        """Get current settings from the dialog"""
        return {
            # General
            'app_name': self.app_name_edit.text(),
            'auto_start': self.auto_start_checkbox.isChecked(),
            'minimize_to_tray': self.minimize_to_tray_checkbox.isChecked(),
            'save_window_state': self.save_window_state_checkbox.isChecked(),
            
            # Logging
            'log_level': self.log_level_combo.currentText(),
            'log_file': self.log_file_edit.text(),
            'max_log_size': self.max_log_size_spin.value(),
            
            # Network
            'server_host': self.server_host_edit.text(),
            'server_port': self.server_port_spin.value(),
            'use_ssl': self.use_ssl_checkbox.isChecked(),
            'max_connections': self.max_connections_spin.value(),
            
            # Testing
            'default_timeout': self.default_timeout_spin.value(),
            'screenshot_on_failure': self.screenshot_on_failure_checkbox.isChecked(),
            'save_console_logs': self.save_console_logs_checkbox.isChecked(),
            'save_network_logs': self.save_network_logs_checkbox.isChecked(),
            
            # Browser
            'default_browser': self.default_browser_combo.currentText(),
            'headless_mode': self.headless_mode_checkbox.isChecked(),
            'window_width': self.window_width_spin.value(),
            'window_height': self.window_height_spin.value(),
            
            # Performance
            'max_concurrent_tests': self.max_concurrent_tests_spin.value(),
            'worker_threads': self.worker_threads_spin.value(),
            'memory_limit': self.memory_limit_spin.value(),
            
            # Advanced
            'debug_mode': self.debug_mode_checkbox.isChecked(),
            'api_key': self.api_key_edit.text(),
        }
        
    def apply_settings(self):
        """Apply current settings"""
        settings = self.get_settings()
        
        # Save settings via config manager
        if hasattr(self.config_manager, 'update_config'):
            self.config_manager.update_config(settings)
            
        self.settings_changed.emit()
        
    def accept_settings(self):
        """Accept and apply settings"""
        self.apply_settings()
        self.accept()
        
    def restore_defaults(self):
        """Restore default settings"""
        reply = QMessageBox.question(
            self, "Restore Defaults",
            "This will restore all settings to their default values. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Reset all controls to default values
            self.load_default_settings()
            
    def load_default_settings(self):
        """Load default settings"""
        # General
        self.app_name_edit.setText("WinTestLab")
        self.auto_start_checkbox.setChecked(False)
        self.minimize_to_tray_checkbox.setChecked(True)
        self.save_window_state_checkbox.setChecked(True)
        
        # Logging
        self.log_level_combo.setCurrentText("INFO")
        self.log_file_edit.setText("wintestlab.log")
        self.max_log_size_spin.setValue(10)
        
        # Network
        self.server_host_edit.setText("0.0.0.0")
        self.server_port_spin.setValue(8888)
        self.use_ssl_checkbox.setChecked(False)
        self.max_connections_spin.setValue(100)
        
        # Testing
        self.default_timeout_spin.setValue(30)
        self.screenshot_on_failure_checkbox.setChecked(True)
        self.save_console_logs_checkbox.setChecked(True)
        self.save_network_logs_checkbox.setChecked(False)
        
        # Browser
        self.default_browser_combo.setCurrentText("chromium")
        self.headless_mode_checkbox.setChecked(False)
        self.window_width_spin.setValue(1280)
        self.window_height_spin.setValue(720)
        
        # Performance
        self.max_concurrent_tests_spin.setValue(5)
        self.worker_threads_spin.setValue(4)
        self.memory_limit_spin.setValue(2048)
        
        # Advanced
        self.debug_mode_checkbox.setChecked(False)
        self.api_key_edit.setText("")