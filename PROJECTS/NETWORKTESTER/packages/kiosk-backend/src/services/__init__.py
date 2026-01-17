"""Services package."""

# SOW-102: Domain-specific agent clients
from .agent import AgentClient, get_agent_client, AgentClientError, close_agent_client
from .iperf3_runner import Iperf3Runner, get_iperf3_runner
from .interface_manager import InterfaceManager, get_interface_manager
from .session_manager import SessionManager, get_session_manager
from .config_service import ConfigService, get_config_service
from .coordinator import TestCoordinator, get_test_coordinator
from .agent_connection import AgentConnectionManager, get_connection_manager
from .results_storage import ResultsStorage, get_results_storage
from .usb_export import USBExportService, get_usb_export_service
from .test_manager import TestManager, get_test_manager
from .traffic_profiles import TRAFFIC_PROFILES
from .video_stream import VideoStreamService, get_video_stream_service
from .deferred_analysis import (
    DeferredAnalysisOrchestrator,
    get_deferred_orchestrator,
    calculate_video_load,
    requires_deferred_analysis,
    estimate_analysis_time,
    PortConfig,
    DeferredEventInfo,
    AnalysisProgress,
)
from .rs485_command import RS485CommandService, get_rs485_command_service
from .lidar_simulator import LidarSimulatorService, get_lidar_simulator_service
from .route_manager import RouteManager, get_route_manager, RouteResult

# SOW-106: System checks for pre-test validation
from .system_checks import (
    check_udp_buffers,
    check_memory_pressure,
    check_storage_for_video_test,
    get_interface_link_speed,
    calculate_threshold,
    run_pre_test_checks,
    has_video_events,
    has_lidar_events,
)

# SOW-107: Report generation and category testing
from .report_generator import (
    ReportGenerator,
    get_report_generator,
    StressTestReport,
    export_json,
    export_markdown,
    export_csv,
    DEFAULT_THRESHOLDS,
)
from .category_runner import (
    CategoryRunner,
    get_category_runner,
    CategoryResult,
    ProfileResult,
    SuiteProgress,
    load_categories,
    load_thresholds,
)

__all__ = [
    "AgentClient",
    "get_agent_client",
    "AgentClientError",
    "close_agent_client",
    "Iperf3Runner",
    "get_iperf3_runner",
    "InterfaceManager",
    "get_interface_manager",
    "SessionManager",
    "get_session_manager",
    "ConfigService",
    "get_config_service",
    "TestCoordinator",
    "get_test_coordinator",
    "AgentConnectionManager",
    "get_connection_manager",
    "ResultsStorage",
    "get_results_storage",
    "USBExportService",
    "get_usb_export_service",
    "TestManager",
    "get_test_manager",
    "TRAFFIC_PROFILES",
    "VideoStreamService",
    "get_video_stream_service",
    "DeferredAnalysisOrchestrator",
    "get_deferred_orchestrator",
    "calculate_video_load",
    "requires_deferred_analysis",
    "estimate_analysis_time",
    "PortConfig",
    "DeferredEventInfo",
    "AnalysisProgress",
    "RS485CommandService",
    "get_rs485_command_service",
    "LidarSimulatorService",
    "get_lidar_simulator_service",
    "RouteManager",
    "get_route_manager",
    "RouteResult",
    # SOW-106: System checks
    "check_udp_buffers",
    "check_memory_pressure",
    "check_storage_for_video_test",
    "get_interface_link_speed",
    "calculate_threshold",
    "run_pre_test_checks",
    "has_video_events",
    "has_lidar_events",
    # SOW-107: Reporting and category testing
    "ReportGenerator",
    "get_report_generator",
    "StressTestReport",
    "export_json",
    "export_markdown",
    "export_csv",
    "DEFAULT_THRESHOLDS",
    "CategoryRunner",
    "get_category_runner",
    "CategoryResult",
    "ProfileResult",
    "SuiteProgress",
    "load_categories",
    "load_thresholds",
]
