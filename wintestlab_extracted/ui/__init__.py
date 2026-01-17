"""
UI module for WinTestLab
Contains all user interface widgets and dialogs
"""

# Import all UI components to make them available
from .main_window import MainWindow
from .dashboard_widget import DashboardWidget
from .connections_widget import ConnectionsWidget
from .test_queue_widget import TestQueueWidget
from .results_widget import ResultsWidget
from .settings_dialog import SettingsDialog
from .quick_test_dialog import QuickTestDialog

__all__ = [
    'MainWindow',
    'DashboardWidget', 
    'ConnectionsWidget',
    'TestQueueWidget',
    'ResultsWidget',
    'SettingsDialog',
    'QuickTestDialog'
]