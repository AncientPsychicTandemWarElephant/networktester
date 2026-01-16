"""Services package."""

# Legacy agent client (backwards compatibility)
from .agent_client import AgentClient, get_agent_client, AgentClientError

# SOW-102: New domain-specific agent clients available via:
#   from services.agent import get_agent_client, AgentClient, AgentClientError
#   client = get_agent_client()
#   await client.iperf3.start_server(port=5201)
#   await client.video.start_validation(port=5230, profile="video-hd", duration=10)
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

__all__ = [
    "AgentClient",
    "get_agent_client",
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
]
