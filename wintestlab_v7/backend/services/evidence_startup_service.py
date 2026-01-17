"""
WinTestLab v7 - Evidence System Startup Service
Initializes and validates all evidence management components during application startup.
Ensures network storage connectivity and system readiness.
"""

import asyncio
import os
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path
import structlog

from .network_storage_service import get_network_storage_service
from .enhanced_evidence_service import get_enhanced_evidence_service
from .evidence_analysis_service import get_evidence_analysis_service
from .evidence_integration_service import get_evidence_integration_service
from ..core.database import get_db_session

logger = structlog.get_logger(__name__)


class EvidenceStartupService:
    """Manages startup and validation of evidence management system"""
    
    def __init__(self):
        self.initialization_results = {}
        self.startup_errors = []
        self.system_ready = False
        
    async def initialize_evidence_system(self) -> Dict[str, Any]:
        """Initialize all evidence management components"""
        
        logger.info("Starting evidence management system initialization")
        
        startup_start_time = datetime.utcnow()
        
        try:
            # Initialize services in order
            await self._initialize_network_storage()
            await self._initialize_enhanced_evidence_service()
            await self._initialize_analysis_service()
            await self._initialize_integration_service()
            
            # Validate system components
            await self._validate_system_components()
            
            # Create required directories
            await self._create_required_directories()
            
            # Test network connectivity
            await self._test_network_connectivity()
            
            # Verify database schema
            await self._verify_database_schema()
            
            startup_duration = (datetime.utcnow() - startup_start_time).total_seconds()
            
            self.system_ready = len(self.startup_errors) == 0
            
            self.initialization_results = {
                "system_ready": self.system_ready,
                "startup_duration_seconds": startup_duration,
                "initialized_services": list(self.initialization_results.keys()),
                "errors": self.startup_errors,
                "network_storage_status": await self._get_network_storage_status(),
                "local_directories_created": await self._get_directory_status(),
                "database_schema_valid": await self._check_database_schema(),
                "initialization_timestamp": datetime.utcnow().isoformat()
            }
            
            if self.system_ready:
                logger.info("Evidence management system initialization completed successfully",
                           duration_seconds=startup_duration,
                           services_count=len(self.initialization_results))
            else:
                logger.error("Evidence management system initialization completed with errors",
                           duration_seconds=startup_duration,
                           error_count=len(self.startup_errors),
                           errors=self.startup_errors)
            
            return self.initialization_results
            
        except Exception as e:
            self.startup_errors.append(f"Critical initialization error: {str(e)}")
            logger.error("Evidence system initialization failed critically", error=str(e))
            
            return {
                "system_ready": False,
                "startup_duration_seconds": (datetime.utcnow() - startup_start_time).total_seconds(),
                "errors": self.startup_errors,
                "critical_error": str(e),
                "initialization_timestamp": datetime.utcnow().isoformat()
            }
    
    async def _initialize_network_storage(self):
        """Initialize network storage service"""
        
        try:
            logger.info("Initializing network storage service")
            
            network_storage = await get_network_storage_service()
            
            # Start health monitoring
            await network_storage.start_health_monitoring()
            
            # Initial health check
            status = await network_storage.check_network_health()
            
            self.initialization_results["network_storage"] = {
                "initialized": True,
                "health_monitoring_active": True,
                "initial_status": {
                    "is_online": status.is_online,
                    "response_time_ms": status.response_time_ms,
                    "connectivity_score": status.connectivity_score
                }
            }
            
            if not status.is_online:
                self.startup_errors.append(f"Network storage offline: {status.error_message}")
                logger.warning("Network storage is offline but fallback is available")
            
            logger.info("Network storage service initialized", is_online=status.is_online)
            
        except Exception as e:
            error_msg = f"Network storage initialization failed: {str(e)}"
            self.startup_errors.append(error_msg)
            logger.error("Network storage initialization failed", error=str(e))
    
    async def _initialize_enhanced_evidence_service(self):
        """Initialize enhanced evidence service"""
        
        try:
            logger.info("Initializing enhanced evidence service")
            
            evidence_service = await get_enhanced_evidence_service()
            await evidence_service.initialize()
            
            self.initialization_results["enhanced_evidence_service"] = {
                "initialized": True,
                "screenshot_capture_ready": evidence_service.screenshot_capture is not None,
                "video_recorder_ready": evidence_service.video_recorder is not None,
                "har_collector_ready": evidence_service.har_collector is not None
            }
            
            logger.info("Enhanced evidence service initialized")
            
        except Exception as e:
            error_msg = f"Enhanced evidence service initialization failed: {str(e)}"
            self.startup_errors.append(error_msg)
            logger.error("Enhanced evidence service initialization failed", error=str(e))
    
    async def _initialize_analysis_service(self):
        """Initialize evidence analysis service"""
        
        try:
            logger.info("Initializing evidence analysis service")
            
            analysis_service = await get_evidence_analysis_service()
            
            self.initialization_results["analysis_service"] = {
                "initialized": True,
                "visual_analyzer_ready": analysis_service.visual_analyzer is not None,
                "performance_analyzer_ready": analysis_service.performance_analyzer is not None,
                "log_analyzer_ready": analysis_service.log_analyzer is not None
            }
            
            logger.info("Evidence analysis service initialized")
            
        except Exception as e:
            error_msg = f"Evidence analysis service initialization failed: {str(e)}"
            self.startup_errors.append(error_msg)
            logger.error("Evidence analysis service initialization failed", error=str(e))
    
    async def _initialize_integration_service(self):
        """Initialize evidence integration service"""
        
        try:
            logger.info("Initializing evidence integration service")
            
            integration_service = await get_evidence_integration_service()
            await integration_service.initialize()
            
            self.initialization_results["integration_service"] = {
                "initialized": True,
                "enhanced_evidence_integrated": integration_service.enhanced_evidence_service is not None,
                "analysis_service_integrated": integration_service.analysis_service is not None,
                "network_storage_integrated": integration_service.network_storage is not None
            }
            
            logger.info("Evidence integration service initialized")
            
        except Exception as e:
            error_msg = f"Evidence integration service initialization failed: {str(e)}"
            self.startup_errors.append(error_msg)
            logger.error("Evidence integration service initialization failed", error=str(e))
    
    async def _validate_system_components(self):
        """Validate all system components are properly initialized"""
        
        try:
            logger.info("Validating system components")
            
            required_services = [
                "network_storage",
                "enhanced_evidence_service", 
                "analysis_service",
                "integration_service"
            ]
            
            missing_services = []
            for service in required_services:
                if service not in self.initialization_results:
                    missing_services.append(service)
            
            if missing_services:
                error_msg = f"Missing required services: {', '.join(missing_services)}"
                self.startup_errors.append(error_msg)
                logger.error("System component validation failed", missing_services=missing_services)
            else:
                logger.info("All required services initialized successfully")
            
        except Exception as e:
            error_msg = f"System validation failed: {str(e)}"
            self.startup_errors.append(error_msg)
            logger.error("System component validation failed", error=str(e))
    
    async def _create_required_directories(self):
        """Create all required directories for evidence storage"""
        
        try:
            logger.info("Creating required directories")
            
            directories_to_create = [
                "./temp_evidence",
                "./temp_screenshots", 
                "./temp_videos",
                "./temp_har",
                "./temp_uploads",
                "./temp_downloads",
                "./temp_analysis",
                "./local_evidence_storage"
            ]
            
            created_directories = []
            failed_directories = []
            
            for dir_path in directories_to_create:
                try:
                    Path(dir_path).mkdir(parents=True, exist_ok=True)
                    created_directories.append(dir_path)
                except Exception as e:
                    failed_directories.append(f"{dir_path}: {str(e)}")
                    logger.warning("Failed to create directory", path=dir_path, error=str(e))
            
            self.initialization_results["directories"] = {
                "created": created_directories,
                "failed": failed_directories
            }
            
            if failed_directories:
                error_msg = f"Failed to create directories: {', '.join(failed_directories)}"
                self.startup_errors.append(error_msg)
            
            logger.info("Directory creation completed", 
                       created_count=len(created_directories),
                       failed_count=len(failed_directories))
            
        except Exception as e:
            error_msg = f"Directory creation failed: {str(e)}"
            self.startup_errors.append(error_msg)
            logger.error("Directory creation failed", error=str(e))
    
    async def _test_network_connectivity(self):
        """Test network connectivity to shared folder"""
        
        try:
            logger.info("Testing network connectivity")
            
            network_storage = await get_network_storage_service()
            
            # Perform comprehensive network test
            health_status = await network_storage.check_network_health()
            
            connectivity_test = {
                "network_reachable": health_status.is_online,
                "response_time_ms": health_status.response_time_ms,
                "connectivity_score": health_status.connectivity_score,
                "error_message": health_status.error_message
            }
            
            self.initialization_results["network_connectivity"] = connectivity_test
            
            if not health_status.is_online:
                warning_msg = f"Network storage not accessible: {health_status.error_message}"
                self.startup_errors.append(warning_msg)
                logger.warning("Network connectivity test failed", 
                             response_time=health_status.response_time_ms,
                             error=health_status.error_message)
            else:
                logger.info("Network connectivity test passed",
                           response_time_ms=health_status.response_time_ms,
                           connectivity_score=health_status.connectivity_score)
            
        except Exception as e:
            error_msg = f"Network connectivity test failed: {str(e)}"
            self.startup_errors.append(error_msg)
            logger.error("Network connectivity test failed", error=str(e))
    
    async def _verify_database_schema(self):
        """Verify database schema for evidence management"""
        
        try:
            logger.info("Verifying database schema")
            
            async with get_db_session() as db:
                # Check required tables exist
                required_tables = [
                    "evidence_storage",
                    "network_storage_config",
                    "evidence_analysis", 
                    "evidence_thumbnails",
                    "evidence_retention"
                ]
                
                existing_tables = []
                missing_tables = []
                
                for table in required_tables:
                    try:
                        # Test table existence with a simple query
                        result = await db.execute(f"SELECT COUNT(*) FROM {table} LIMIT 1")
                        existing_tables.append(table)
                    except Exception:
                        missing_tables.append(table)
                
                schema_validation = {
                    "existing_tables": existing_tables,
                    "missing_tables": missing_tables,
                    "schema_complete": len(missing_tables) == 0
                }
                
                self.initialization_results["database_schema"] = schema_validation
                
                if missing_tables:
                    error_msg = f"Missing database tables: {', '.join(missing_tables)}"
                    self.startup_errors.append(error_msg)
                    logger.error("Database schema validation failed", missing_tables=missing_tables)
                else:
                    logger.info("Database schema validation passed", tables_count=len(existing_tables))
            
        except Exception as e:
            error_msg = f"Database schema verification failed: {str(e)}"
            self.startup_errors.append(error_msg)
            logger.error("Database schema verification failed", error=str(e))
    
    async def _get_network_storage_status(self) -> Dict[str, Any]:
        """Get current network storage status"""
        
        try:
            network_storage = await get_network_storage_service()
            return await network_storage.get_storage_info()
        except Exception as e:
            logger.warning("Failed to get network storage status", error=str(e))
            return {"error": str(e)}
    
    async def _get_directory_status(self) -> List[str]:
        """Get list of created directories"""
        
        return self.initialization_results.get("directories", {}).get("created", [])
    
    async def _check_database_schema(self) -> bool:
        """Check if database schema is valid"""
        
        schema_info = self.initialization_results.get("database_schema", {})
        return schema_info.get("schema_complete", False)
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get current system status"""
        
        if not self.initialization_results:
            return {
                "initialized": False,
                "message": "System not yet initialized"
            }
        
        # Refresh network status
        try:
            current_network_status = await self._get_network_storage_status()
            self.initialization_results["current_network_status"] = current_network_status
        except Exception as e:
            logger.warning("Failed to refresh network status", error=str(e))
        
        return {
            "initialized": True,
            "system_ready": self.system_ready,
            "last_check": datetime.utcnow().isoformat(),
            **self.initialization_results
        }
    
    async def shutdown_evidence_system(self):
        """Cleanup and shutdown evidence system"""
        
        logger.info("Shutting down evidence management system")
        
        try:
            # Stop network health monitoring
            network_storage = await get_network_storage_service()
            await network_storage.stop_health_monitoring()
            
            # Cleanup enhanced evidence service
            enhanced_evidence_service = await get_enhanced_evidence_service()
            await enhanced_evidence_service.cleanup()
            
            logger.info("Evidence management system shutdown completed")
            
        except Exception as e:
            logger.error("Error during evidence system shutdown", error=str(e))


# Global instance
evidence_startup_service = EvidenceStartupService()

async def get_evidence_startup_service() -> EvidenceStartupService:
    """Dependency to get evidence startup service"""
    return evidence_startup_service

async def initialize_evidence_system_on_startup() -> Dict[str, Any]:
    """Function to be called during application startup"""
    return await evidence_startup_service.initialize_evidence_system()

async def shutdown_evidence_system_on_exit():
    """Function to be called during application shutdown"""
    await evidence_startup_service.shutdown_evidence_system()