"""
WinTestLab v7.0 - Desktop Service
Main service for Windows desktop application coordination
"""

import asyncio
import logging
import os
import sys
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

from ..core.reliability import DesktopErrorHandler, ErrorSeverity
from ..database import DatabaseManager, initialize_database

logger = logging.getLogger(__name__)

class DesktopService:
    """
    Main desktop service that coordinates all desktop-specific functionality
    """
    
    def __init__(self, error_handler: Optional[DesktopErrorHandler] = None):
        self.error_handler = error_handler
        self.is_running = False
        self.start_time = None
        
        # Desktop application paths
        self.app_data_dir = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "WinTestLab")
        self.temp_dir = os.path.join(self.app_data_dir, "temp")
        self.logs_dir = os.path.join(self.app_data_dir, "logs")
        self.artifacts_dir = os.path.join(self.app_data_dir, "artifacts")
        self.screenshots_dir = os.path.join(self.artifacts_dir, "screenshots")
        self.reports_dir = os.path.join(self.app_data_dir, "reports")
        self.backups_dir = os.path.join(self.app_data_dir, "backups")
        
        # Service state
        self.services_status = {
            "desktop_service": "stopped",
            "file_system": "unknown",
            "notification_service": "unknown",
            "browser_manager": "unknown"
        }
        
        # Background tasks
        self.maintenance_task = None
        self.health_monitor_task = None
    
    async def start(self):
        """Start the desktop service"""
        try:
            logger.info("Starting WinTestLab Desktop Service...")
            self.start_time = datetime.now()
            
            # Ensure directories exist
            await self._ensure_directories()
            
            # Initialize components
            await self._initialize_components()
            
            # Start background tasks
            await self._start_background_tasks()
            
            self.is_running = True
            self.services_status["desktop_service"] = "running"
            
            logger.info("Desktop Service started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start Desktop Service: {e}")
            if self.error_handler:
                await self.error_handler.handle_error(
                    e, 
                    component="desktop_service",
                    severity=ErrorSeverity.CRITICAL,
                    context={"operation": "service_startup"}
                )
            raise
    
    async def stop(self):
        """Stop the desktop service"""
        try:
            logger.info("Stopping Desktop Service...")
            self.is_running = False
            
            # Stop background tasks
            if self.maintenance_task and not self.maintenance_task.cancelled():
                self.maintenance_task.cancel()
            
            if self.health_monitor_task and not self.health_monitor_task.cancelled():
                self.health_monitor_task.cancel()
            
            self.services_status["desktop_service"] = "stopped"
            
            logger.info("Desktop Service stopped")
            
        except Exception as e:
            logger.error(f"Error stopping Desktop Service: {e}")
            if self.error_handler:
                await self.error_handler.handle_error(
                    e,
                    component="desktop_service",
                    severity=ErrorSeverity.HIGH,
                    context={"operation": "service_shutdown"}
                )
    
    async def _ensure_directories(self):
        """Ensure all required directories exist"""
        directories = [
            self.app_data_dir,
            self.temp_dir,
            self.logs_dir,
            self.artifacts_dir,
            self.screenshots_dir,
            self.reports_dir,
            self.backups_dir
        ]
        
        try:
            for directory in directories:
                Path(directory).mkdir(parents=True, exist_ok=True)
            
            self.services_status["file_system"] = "healthy"
            logger.info("Directory structure verified")
            
        except Exception as e:
            self.services_status["file_system"] = "error"
            logger.error(f"Failed to create directories: {e}")
            raise
    
    async def _initialize_components(self):
        """Initialize desktop-specific components"""
        try:
            # Initialize notification service
            await self._initialize_notifications()
            
            # Initialize browser manager (placeholder)
            await self._initialize_browser_manager()
            
            logger.info("Desktop components initialized")
            
        except Exception as e:
            logger.error(f"Component initialization failed: {e}")
            raise
    
    async def _initialize_notifications(self):
        """Initialize Windows notification system"""
        try:
            # Check if we can send notifications
            if sys.platform == "win32":
                try:
                    # Try to import Windows notification libraries
                    import plyer
                    self.services_status["notification_service"] = "available"
                    logger.info("Windows notifications available")
                except ImportError:
                    self.services_status["notification_service"] = "unavailable"
                    logger.warning("Notification libraries not available")
            else:
                self.services_status["notification_service"] = "unsupported"
                logger.warning("Notifications not supported on this platform")
                
        except Exception as e:
            self.services_status["notification_service"] = "error"
            logger.error(f"Notification service initialization failed: {e}")
    
    async def _initialize_browser_manager(self):
        """Initialize browser management system"""
        try:
            # Check for Playwright installation
            try:
                import playwright
                self.services_status["browser_manager"] = "available"
                logger.info("Browser automation (Playwright) available")
            except ImportError:
                self.services_status["browser_manager"] = "unavailable"
                logger.warning("Playwright not installed - browser automation unavailable")
                
        except Exception as e:
            self.services_status["browser_manager"] = "error"
            logger.error(f"Browser manager initialization failed: {e}")
    
    async def _start_background_tasks(self):
        """Start background maintenance tasks"""
        try:
            # Start maintenance task
            self.maintenance_task = asyncio.create_task(self._maintenance_loop())
            
            # Start health monitoring task
            self.health_monitor_task = asyncio.create_task(self._health_monitor_loop())
            
            logger.info("Background tasks started")
            
        except Exception as e:
            logger.error(f"Failed to start background tasks: {e}")
            raise
    
    async def _maintenance_loop(self):
        """Background maintenance task"""
        while self.is_running:
            try:
                await asyncio.sleep(3600)  # Run every hour
                
                # Clean up temporary files
                await self._cleanup_temp_files()
                
                # Rotate logs if needed
                await self._rotate_logs()
                
                # Check disk space
                await self._check_disk_space()
                
                logger.debug("Maintenance cycle completed")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Maintenance task error: {e}")
                if self.error_handler:
                    await self.error_handler.handle_error(
                        e,
                        component="desktop_service",
                        severity=ErrorSeverity.MEDIUM,
                        context={"operation": "maintenance"}
                    )
                await asyncio.sleep(300)  # Wait 5 minutes before retrying
    
    async def _health_monitor_loop(self):
        """Background health monitoring task"""
        while self.is_running:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                # Update service status
                await self._update_service_status()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Health monitor error: {e}")
                await asyncio.sleep(30)  # Wait 30 seconds before retrying
    
    async def _cleanup_temp_files(self):
        """Clean up old temporary files"""
        try:
            import time
            current_time = time.time()
            cleaned = 0
            
            # Clean files older than 24 hours
            for file_path in Path(self.temp_dir).glob("*"):
                if file_path.is_file():
                    file_age = current_time - file_path.stat().st_mtime
                    if file_age > 86400:  # 24 hours
                        try:
                            file_path.unlink()
                            cleaned += 1
                        except Exception:
                            pass
            
            if cleaned > 0:
                logger.info(f"Cleaned up {cleaned} temporary files")
                
        except Exception as e:
            logger.warning(f"Temp file cleanup failed: {e}")
    
    async def _rotate_logs(self):
        """Rotate log files if they get too large"""
        try:
            log_file = Path(self.logs_dir) / "app.log"
            if log_file.exists():
                # Rotate if larger than 10MB
                if log_file.stat().st_size > 10 * 1024 * 1024:
                    backup_name = f"app.log.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    backup_path = log_file.parent / backup_name
                    log_file.rename(backup_path)
                    logger.info(f"Log rotated to {backup_name}")
                    
        except Exception as e:
            logger.warning(f"Log rotation failed: {e}")
    
    async def _check_disk_space(self):
        """Check available disk space"""
        try:
            import shutil
            usage = shutil.disk_usage(self.app_data_dir)
            free_gb = usage.free / (1024**3)
            
            if free_gb < 1.0:  # Less than 1GB free
                logger.warning(f"Low disk space: {free_gb:.2f} GB remaining")
                
        except Exception as e:
            logger.warning(f"Disk space check failed: {e}")
    
    async def _update_service_status(self):
        """Update the status of various services"""
        try:
            # Check file system access
            try:
                test_file = Path(self.temp_dir) / "health_check.tmp"
                test_file.touch()
                test_file.unlink()
                self.services_status["file_system"] = "healthy"
            except Exception:
                self.services_status["file_system"] = "error"
            
            # Add more service checks as needed
            
        except Exception as e:
            logger.error(f"Service status update failed: {e}")
    
    async def send_desktop_notification(self, title: str, message: str, 
                                      icon: str = "info", duration: int = 5000) -> bool:
        """Send a desktop notification"""
        try:
            if self.services_status["notification_service"] != "available":
                logger.warning("Notification service not available")
                return False
            
            import plyer
            plyer.notification.notify(
                title=title,
                message=message,
                timeout=duration / 1000  # plyer uses seconds
            )
            
            logger.info(f"Desktop notification sent: {title}")
            return True
            
        except Exception as e:
            logger.error(f"Desktop notification failed: {e}")
            if self.error_handler:
                await self.error_handler.handle_error(
                    e,
                    component="notification_service",
                    severity=ErrorSeverity.LOW,
                    context={"title": title, "message": message}
                )
            return False
    
    def get_service_status(self) -> Dict[str, Any]:
        """Get current service status"""
        uptime_seconds = 0
        if self.start_time:
            uptime_seconds = (datetime.now() - self.start_time).total_seconds()
        
        return {
            "is_running": self.is_running,
            "uptime_seconds": int(uptime_seconds),
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "services": self.services_status.copy(),
            "directories": {
                "app_data": self.app_data_dir,
                "temp": self.temp_dir,
                "logs": self.logs_dir,
                "artifacts": self.artifacts_dir,
                "reports": self.reports_dir,
                "backups": self.backups_dir
            }
        }
    
    async def create_backup(self, include_artifacts: bool = False) -> str:
        """Create a backup of application data"""
        try:
            import zipfile
            import tempfile
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"wintestlab_backup_{timestamp}.zip"
            backup_path = os.path.join(self.backups_dir, backup_filename)
            
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as backup_zip:
                # Always include database
                db_files = ["wintestlab.db", "wintestlab.db-wal", "wintestlab.db-shm"]
                for db_file in db_files:
                    db_path = os.path.join(self.app_data_dir, db_file)
                    if os.path.exists(db_path):
                        backup_zip.write(db_path, db_file)
                
                # Include logs
                for log_file in Path(self.logs_dir).glob("*.log*"):
                    backup_zip.write(log_file, f"logs/{log_file.name}")
                
                # Include artifacts if requested
                if include_artifacts:
                    for artifact in Path(self.artifacts_dir).rglob("*"):
                        if artifact.is_file():
                            rel_path = artifact.relative_to(Path(self.artifacts_dir))
                            backup_zip.write(artifact, f"artifacts/{rel_path}")
            
            logger.info(f"Backup created: {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"Backup creation failed: {e}")
            if self.error_handler:
                await self.error_handler.handle_error(
                    e,
                    component="desktop_service",
                    severity=ErrorSeverity.MEDIUM,
                    context={"operation": "backup"}
                )
            raise