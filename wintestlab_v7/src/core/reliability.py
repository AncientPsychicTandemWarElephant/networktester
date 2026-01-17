"""
WinTestLab v7.0 - Desktop Reliability Module
Adapted from v6 distributed system reliability for Windows desktop application
Focused on local operations with SQLite, file system, and process reliability
"""

import asyncio
import logging
import time
import json
import traceback
import os
import sqlite3
import psutil
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any, Union
from enum import Enum
from dataclasses import dataclass, field
from collections import defaultdict, deque
import random
import math
from pathlib import Path

logger = logging.getLogger(__name__)

class ErrorSeverity(Enum):
    """Error severity levels for desktop application"""
    LOW = "low"           # Minor UI glitches, non-critical warnings
    MEDIUM = "medium"     # Feature failures, recoverable errors
    HIGH = "high"         # Major component failures, data corruption risk
    CRITICAL = "critical" # Application crashes, data loss, system instability

class CircuitBreakerState(Enum):
    """Circuit breaker states for desktop operations"""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"         # Blocking operations due to failures
    HALF_OPEN = "half_open" # Testing if service recovered

@dataclass
class ErrorMetrics:
    """Error metrics adapted for desktop application monitoring"""
    total_errors: int = 0
    errors_by_type: Dict[str, int] = field(default_factory=dict)
    errors_by_severity: Dict[str, int] = field(default_factory=dict)
    errors_by_component: Dict[str, int] = field(default_factory=dict)
    recovery_success_rate: float = 0.0
    file_operation_failures: int = 0
    database_operation_failures: int = 0
    ui_operation_failures: int = 0
    mttr_seconds: float = 0.0
    last_error_time: Optional[datetime] = None
    error_rate_per_minute: float = 0.0

@dataclass
class ErrorPattern:
    """Pattern detection for desktop error analysis"""
    error_type: str
    component: str
    count: int
    first_seen: datetime
    last_seen: datetime
    frequency_per_hour: float = 0.0
    trend: str = "stable"  # increasing, decreasing, stable
    windows_specific: bool = False

class RetryManager:
    """Desktop-optimized retry mechanism with exponential backoff"""
    
    def __init__(self, max_retries: int = 3, base_delay: float = 0.5, 
                 max_delay: float = 30.0, jitter: bool = True, 
                 backoff_multiplier: float = 2.0):
        # Shorter delays for desktop operations
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.jitter = jitter
        self.backoff_multiplier = backoff_multiplier
        self.retry_stats = defaultdict(int)
        
    async def retry_with_backoff(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with exponential backoff retry for desktop operations"""
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                # Handle both sync and async functions
                if asyncio.iscoroutinefunction(func):
                    result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)
                    
                if attempt > 0:
                    logger.info(f"Desktop operation retry succeeded on attempt {attempt + 1}")
                    self.retry_stats['successful_retries'] += 1
                return result
                
            except Exception as e:
                last_exception = e
                self.retry_stats['total_retries'] += 1
                
                if attempt == self.max_retries:
                    logger.error(f"Max retries ({self.max_retries}) exceeded for desktop operation: {func.__name__}")
                    self.retry_stats['failed_after_retries'] += 1
                    break
                    
                # Calculate delay with exponential backoff (shorter for desktop)
                delay = min(self.base_delay * (self.backoff_multiplier ** attempt), self.max_delay)
                
                # Add jitter to prevent resource contention
                if self.jitter:
                    delay = delay * (0.5 + random.random() * 0.5)
                    
                logger.warning(f"Desktop operation attempt {attempt + 1} failed for {func.__name__}: {str(e)}. Retrying in {delay:.2f}s")
                await asyncio.sleep(delay)
                
        raise last_exception

class CircuitBreaker:
    """Circuit breaker adapted for desktop operations (file, database, UI)"""
    
    def __init__(self, failure_threshold: int = 3, recovery_timeout: int = 30,
                 expected_exception: type = Exception, success_threshold: int = 2):
        # Lower thresholds for desktop responsiveness
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        self.success_threshold = success_threshold
        
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.state = CircuitBreakerState.CLOSED
        self.call_stats = {
            'total_calls': 0,
            'successful_calls': 0,
            'failed_calls': 0,
            'circuit_opened_count': 0,
            'circuit_half_opened_count': 0
        }
        
    def _should_attempt_reset(self) -> bool:
        """Check if circuit should attempt reset from OPEN to HALF_OPEN"""
        return (self.state == CircuitBreakerState.OPEN and 
                self.last_failure_time and
                time.time() - self.last_failure_time >= self.recovery_timeout)
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute desktop operation through circuit breaker protection"""
        self.call_stats['total_calls'] += 1
        
        # Check if circuit should move to HALF_OPEN
        if self._should_attempt_reset():
            self.state = CircuitBreakerState.HALF_OPEN
            self.call_stats['circuit_half_opened_count'] += 1
            logger.info("Circuit breaker moved to HALF_OPEN state for desktop operation")
            
        # Block calls if circuit is OPEN
        if self.state == CircuitBreakerState.OPEN:
            raise Exception("Circuit breaker is OPEN - desktop operation blocked")
            
        try:
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)
            self._on_success()
            return result
            
        except self.expected_exception as e:
            self._on_failure()
            raise
    
    def _on_success(self):
        """Handle successful desktop operation"""
        self.call_stats['successful_calls'] += 1
        self.failure_count = 0
        
        if self.state == CircuitBreakerState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self.state = CircuitBreakerState.CLOSED
                self.success_count = 0
                logger.info("Circuit breaker CLOSED - desktop service recovered")
                
    def _on_failure(self):
        """Handle failed desktop operation"""
        self.call_stats['failed_calls'] += 1
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitBreakerState.OPEN
            self.call_stats['circuit_opened_count'] += 1
            self.success_count = 0
            logger.error(f"Circuit breaker OPENED - too many desktop operation failures ({self.failure_count})")

class WindowsSpecificHandler:
    """Handle Windows-specific error scenarios and recovery"""
    
    def __init__(self):
        self.windows_errors = {
            'file_access_denied': self._handle_file_access_denied,
            'process_already_running': self._handle_process_already_running,
            'insufficient_privileges': self._handle_insufficient_privileges,
            'file_locked': self._handle_file_locked,
            'path_too_long': self._handle_path_too_long,
            'disk_full': self._handle_disk_full
        }
    
    async def _handle_file_access_denied(self, error: Exception, context: Dict) -> Dict:
        """Handle Windows file access denied errors"""
        file_path = context.get('file_path', 'unknown')
        logger.warning(f"File access denied for: {file_path}")
        
        # Try to change file permissions if possible
        try:
            if os.path.exists(file_path):
                os.chmod(file_path, 0o666)
                return {'recovery_successful': True, 'method': 'permission_fix'}
        except Exception as perm_error:
            logger.error(f"Could not fix permissions: {perm_error}")
            
        return {'recovery_successful': False, 'fallback': 'use_temp_location'}
    
    async def _handle_process_already_running(self, error: Exception, context: Dict) -> Dict:
        """Handle process already running scenarios"""
        process_name = context.get('process_name', 'unknown')
        logger.warning(f"Process already running: {process_name}")
        
        # Try to find and terminate existing process
        try:
            for proc in psutil.process_iter(['pid', 'name']):
                if proc.info['name'].lower() == process_name.lower():
                    proc.terminate()
                    proc.wait(timeout=3)
                    return {'recovery_successful': True, 'method': 'process_terminated'}
        except Exception as proc_error:
            logger.error(f"Could not terminate process: {proc_error}")
            
        return {'recovery_successful': False, 'fallback': 'use_alternative_instance'}
    
    async def _handle_insufficient_privileges(self, error: Exception, context: Dict) -> Dict:
        """Handle insufficient privileges errors"""
        logger.error("Insufficient privileges - operation requires administrator rights")
        return {'recovery_successful': False, 'fallback': 'request_admin_elevation'}
    
    async def _handle_file_locked(self, error: Exception, context: Dict) -> Dict:
        """Handle file locked by another process"""
        file_path = context.get('file_path', 'unknown')
        logger.warning(f"File locked: {file_path}")
        
        # Wait a bit and retry
        await asyncio.sleep(1.0)
        return {'recovery_successful': False, 'fallback': 'retry_with_delay'}
    
    async def _handle_path_too_long(self, error: Exception, context: Dict) -> Dict:
        """Handle Windows long path issues"""
        original_path = context.get('file_path', 'unknown')
        logger.warning(f"Path too long: {original_path}")
        
        # Try to create a shorter path using temp directory
        try:
            import tempfile
            temp_path = os.path.join(tempfile.gettempdir(), f"wtl_{int(time.time())}")
            return {'recovery_successful': True, 'method': 'shortened_path', 'new_path': temp_path}
        except Exception:
            return {'recovery_successful': False, 'fallback': 'use_current_directory'}
    
    async def _handle_disk_full(self, error: Exception, context: Dict) -> Dict:
        """Handle disk full errors"""
        logger.error("Disk space insufficient for operation")
        
        # Try to clean up temp files
        try:
            import tempfile
            temp_dir = tempfile.gettempdir()
            # Basic cleanup of old temp files
            current_time = time.time()
            cleaned = 0
            for file in os.listdir(temp_dir):
                file_path = os.path.join(temp_dir, file)
                if os.path.isfile(file_path):
                    file_age = current_time - os.path.getctime(file_path)
                    if file_age > 3600:  # Older than 1 hour
                        try:
                            os.remove(file_path)
                            cleaned += 1
                        except:
                            pass
            
            if cleaned > 0:
                logger.info(f"Cleaned up {cleaned} temporary files")
                return {'recovery_successful': True, 'method': 'temp_cleanup', 'files_cleaned': cleaned}
                
        except Exception as cleanup_error:
            logger.error(f"Cleanup failed: {cleanup_error}")
            
        return {'recovery_successful': False, 'fallback': 'request_user_cleanup'}

class DesktopErrorHandler:
    """Comprehensive error handling system adapted for Windows desktop application"""
    
    def __init__(self, max_error_history: int = 500, pattern_analysis_window: int = 1800):
        # Smaller history for desktop app
        self.max_error_history = max_error_history
        self.pattern_analysis_window = pattern_analysis_window  # 30 minutes
        
        # Error tracking
        self.error_history: deque = deque(maxlen=max_error_history)
        self.error_patterns: Dict[str, ErrorPattern] = {}
        self.metrics = ErrorMetrics()
        
        # Desktop-specific components
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.retry_managers: Dict[str, RetryManager] = {}
        self.fallback_handlers: Dict[str, Callable] = {}
        self.windows_handler = WindowsSpecificHandler()
        
        # Recovery tracking
        self.recovery_attempts = defaultdict(int)
        self.recovery_success = defaultdict(int)
        
        # Background tasks
        self.analysis_task = None
        self.cleanup_task = None
        self.health_check_task = None
        
        # Desktop application paths
        self.app_data_dir = os.path.join(os.path.expanduser("~"), "AppData", "Local", "WinTestLab")
        self.error_log_path = os.path.join(self.app_data_dir, "error_log.json")
        self._ensure_app_directories()
        
    def _ensure_app_directories(self):
        """Ensure application directories exist"""
        try:
            os.makedirs(self.app_data_dir, exist_ok=True)
        except Exception as e:
            logger.error(f"Could not create app directories: {e}")
    
    async def start(self):
        """Start desktop error handler with monitoring tasks"""
        logger.info("Starting Desktop Error Handler with Windows-specific reliability features")
        self.analysis_task = asyncio.create_task(self._periodic_analysis())
        self.cleanup_task = asyncio.create_task(self._cleanup_old_errors())
        self.health_check_task = asyncio.create_task(self._system_health_monitor())
        
        # Load previous error patterns if available
        await self._load_error_history()
        
    async def stop(self):
        """Stop error handler gracefully"""
        logger.info("Stopping Desktop Error Handler")
        
        # Save error history
        await self._save_error_history()
        
        # Cancel tasks
        for task in [self.analysis_task, self.cleanup_task, self.health_check_task]:
            if task and not task.cancelled():
                task.cancel()
                
    def register_circuit_breaker(self, component: str, **kwargs) -> CircuitBreaker:
        """Register a circuit breaker for a desktop component"""
        cb = CircuitBreaker(**kwargs)
        self.circuit_breakers[component] = cb
        logger.info(f"Registered circuit breaker for desktop component: {component}")
        return cb
        
    def register_retry_manager(self, component: str, **kwargs) -> RetryManager:
        """Register a retry manager for a desktop component"""
        rm = RetryManager(**kwargs)
        self.retry_managers[component] = rm
        logger.info(f"Registered retry manager for desktop component: {component}")
        return rm
        
    def register_fallback(self, component: str, handler: Callable):
        """Register a fallback handler for a desktop component"""
        self.fallback_handlers[component] = handler
        logger.info(f"Registered fallback handler for desktop component: {component}")
        
    async def handle_error(self, error: Exception, component: str = "unknown", 
                          severity: ErrorSeverity = ErrorSeverity.MEDIUM,
                          context: Dict = None) -> Dict:
        """Main error handling entry point for desktop operations"""
        error_id = f"desktop_err_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
        timestamp = datetime.now()
        error_type = type(error).__name__
        
        # Enhanced context for desktop environment
        enhanced_context = {
            'windows_version': os.sys.platform,
            'working_directory': os.getcwd(),
            'user_profile': os.environ.get('USERPROFILE', 'unknown'),
            'available_disk_space': self._get_disk_space(),
            'memory_usage': self._get_memory_usage(),
            **(context or {})
        }
        
        # Create error record
        error_record = {
            'id': error_id,
            'timestamp': timestamp.isoformat(),
            'component': component,
            'error_type': error_type,
            'message': str(error),
            'severity': severity.value,
            'context': enhanced_context,
            'traceback': traceback.format_exc(),
            'recovery_attempted': False,
            'recovery_successful': False,
            'windows_specific': self._is_windows_specific_error(error_type)
        }
        
        # Add to history and update metrics
        self.error_history.append(error_record)
        self._update_metrics(error_record)
        self._update_patterns(error_type, component, timestamp, error_record['windows_specific'])
        
        logger.error(f"[DesktopErrorHandler] {severity.value.upper()} error in {component}: {error_type} - {str(error)}")
        
        # Attempt recovery
        recovery_result = await self._attempt_recovery(error, component, error_record)
        error_record.update(recovery_result)
        
        return error_record
    
    def _is_windows_specific_error(self, error_type: str) -> bool:
        """Check if error is Windows-specific"""
        windows_error_types = {
            'PermissionError', 'FileNotFoundError', 'OSError', 'WindowsError',
            'WinError', 'FileExistsError', 'IsADirectoryError', 'NotADirectoryError'
        }
        return error_type in windows_error_types
        
    def _get_disk_space(self) -> Dict[str, int]:
        """Get available disk space"""
        try:
            import shutil
            usage = shutil.disk_usage(os.getcwd())
            return {
                'total': usage.total,
                'used': usage.used,
                'free': usage.free
            }
        except Exception:
            return {'total': 0, 'used': 0, 'free': 0}
            
    def _get_memory_usage(self) -> Dict[str, float]:
        """Get current memory usage"""
        try:
            memory = psutil.virtual_memory()
            return {
                'total_gb': memory.total / (1024**3),
                'available_gb': memory.available / (1024**3),
                'percent_used': memory.percent
            }
        except Exception:
            return {'total_gb': 0, 'available_gb': 0, 'percent_used': 0}
    
    async def _attempt_recovery(self, error: Exception, component: str, error_record: Dict) -> Dict:
        """Attempt automatic recovery using desktop-specific mechanisms"""
        recovery_result = {
            'recovery_attempted': False,
            'recovery_successful': False,
            'recovery_method': None,
            'recovery_time': None
        }
        
        recovery_start = time.time()
        
        try:
            # Try Windows-specific recovery first
            if error_record['windows_specific']:
                recovery_result['recovery_attempted'] = True
                recovery_result['recovery_method'] = 'windows_specific'
                
                error_type = type(error).__name__.lower()
                if error_type in self.windows_handler.windows_errors:
                    windows_result = await self.windows_handler.windows_errors[error_type](error, error_record['context'])
                    if windows_result.get('recovery_successful', False):
                        recovery_result['recovery_successful'] = True
                        recovery_result['windows_recovery_details'] = windows_result
                        self.recovery_success[component] += 1
                        logger.info(f"Windows-specific recovery successful for {component}")
            
            # Try fallback handler if Windows-specific recovery failed
            if not recovery_result['recovery_successful'] and component in self.fallback_handlers:
                recovery_result['recovery_attempted'] = True
                recovery_result['recovery_method'] = 'fallback'
                
                fallback_result = await self.fallback_handlers[component](error, error_record)
                if fallback_result:
                    recovery_result['recovery_successful'] = True
                    self.recovery_success[component] += 1
                    logger.info(f"Fallback recovery successful for {component}")
                    
            # Circuit breaker handling
            elif component in self.circuit_breakers:
                recovery_result['recovery_attempted'] = True
                recovery_result['recovery_method'] = 'circuit_breaker'
                logger.info(f"Circuit breaker handling failure for desktop component: {component}")
                
        except Exception as recovery_error:
            logger.error(f"Desktop recovery attempt failed for {component}: {recovery_error}")
            
        recovery_result['recovery_time'] = time.time() - recovery_start
        self.recovery_attempts[component] += 1
        
        return recovery_result
    
    def _update_metrics(self, error_record: Dict):
        """Update comprehensive error metrics for desktop app"""
        self.metrics.total_errors += 1
        self.metrics.last_error_time = datetime.fromisoformat(error_record['timestamp'])
        
        # Update by type and severity
        error_type = error_record['error_type']
        severity = error_record['severity']
        component = error_record['component']
        
        self.metrics.errors_by_type[error_type] = self.metrics.errors_by_type.get(error_type, 0) + 1
        self.metrics.errors_by_severity[severity] = self.metrics.errors_by_severity.get(severity, 0) + 1
        self.metrics.errors_by_component[component] = self.metrics.errors_by_component.get(component, 0) + 1
        
        # Desktop-specific error categorization
        if 'file' in component.lower() or 'File' in error_type:
            self.metrics.file_operation_failures += 1
        elif 'database' in component.lower() or 'sqlite' in error_record['message'].lower():
            self.metrics.database_operation_failures += 1
        elif 'ui' in component.lower() or 'gui' in component.lower():
            self.metrics.ui_operation_failures += 1
        
        # Calculate error rate
        recent_errors = [e for e in self.error_history 
                        if datetime.fromisoformat(e['timestamp']) > datetime.now() - timedelta(minutes=1)]
        self.metrics.error_rate_per_minute = len(recent_errors)
        
    def _update_patterns(self, error_type: str, component: str, timestamp: datetime, windows_specific: bool):
        """Update error pattern analysis for desktop app"""
        pattern_key = f"{component}:{error_type}"
        
        if pattern_key not in self.error_patterns:
            self.error_patterns[pattern_key] = ErrorPattern(
                error_type=error_type,
                component=component,
                count=1,
                first_seen=timestamp,
                last_seen=timestamp,
                windows_specific=windows_specific
            )
        else:
            pattern = self.error_patterns[pattern_key]
            pattern.count += 1
            pattern.last_seen = timestamp
            
            # Calculate frequency
            time_diff = (timestamp - pattern.first_seen).total_seconds() / 3600  # hours
            if time_diff > 0:
                pattern.frequency_per_hour = pattern.count / time_diff
                
    async def _periodic_analysis(self):
        """Periodic error pattern analysis for desktop app"""
        while True:
            try:
                await asyncio.sleep(180)  # Analyze every 3 minutes for desktop responsiveness
                await self._analyze_patterns()
                await self._calculate_recovery_metrics()
                await self._detect_desktop_anomalies()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in periodic analysis: {e}")
                
    async def _system_health_monitor(self):
        """Monitor system health specific to desktop environment"""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                # Monitor disk space
                disk_info = self._get_disk_space()
                if disk_info['free'] < 1024**3:  # Less than 1GB free
                    logger.warning(f"Low disk space: {disk_info['free'] / (1024**3):.2f} GB remaining")
                
                # Monitor memory
                memory_info = self._get_memory_usage()
                if memory_info['percent_used'] > 90:
                    logger.warning(f"High memory usage: {memory_info['percent_used']:.1f}%")
                
                # Monitor error rates
                if self.metrics.error_rate_per_minute > 5:
                    logger.warning(f"High error rate detected: {self.metrics.error_rate_per_minute} errors/minute")
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in system health monitor: {e}")
    
    async def _detect_desktop_anomalies(self):
        """Detect anomalies specific to desktop application"""
        # High file operation failures
        if self.metrics.file_operation_failures > 20:
            logger.error(f"HIGH FILE OPERATION FAILURES: {self.metrics.file_operation_failures}")
            
        # Database operation issues
        if self.metrics.database_operation_failures > 10:
            logger.error(f"DATABASE OPERATION ISSUES: {self.metrics.database_operation_failures}")
            
        # UI responsiveness issues
        if self.metrics.ui_operation_failures > 15:
            logger.error(f"UI RESPONSIVENESS ISSUES: {self.metrics.ui_operation_failures}")
    
    async def _load_error_history(self):
        """Load previous error history from disk"""
        try:
            if os.path.exists(self.error_log_path):
                with open(self.error_log_path, 'r') as f:
                    saved_data = json.load(f)
                    # Load recent errors only (last 24 hours)
                    cutoff = datetime.now() - timedelta(hours=24)
                    for error_record in saved_data.get('error_history', []):
                        error_time = datetime.fromisoformat(error_record['timestamp'])
                        if error_time > cutoff:
                            self.error_history.append(error_record)
                    logger.info(f"Loaded {len(self.error_history)} recent error records")
        except Exception as e:
            logger.warning(f"Could not load error history: {e}")
    
    async def _save_error_history(self):
        """Save error history to disk for persistence"""
        try:
            save_data = {
                'error_history': list(self.error_history)[-100:],  # Save last 100 errors
                'metrics': {
                    'total_errors': self.metrics.total_errors,
                    'errors_by_type': self.metrics.errors_by_type,
                    'errors_by_component': self.metrics.errors_by_component,
                    'recovery_success_rate': self.metrics.recovery_success_rate
                },
                'saved_at': datetime.now().isoformat()
            }
            
            with open(self.error_log_path, 'w') as f:
                json.dump(save_data, f, indent=2, default=str)
                
        except Exception as e:
            logger.warning(f"Could not save error history: {e}")
    
    async def _cleanup_old_errors(self):
        """Clean up old error patterns and optimize memory for desktop"""
        while True:
            try:
                await asyncio.sleep(1800)  # Clean up every 30 minutes
                
                cutoff_time = datetime.now() - timedelta(hours=12)  # 12 hours for desktop
                
                # Clean up old patterns
                patterns_to_remove = []
                for pattern_key, pattern in self.error_patterns.items():
                    if pattern.last_seen < cutoff_time and pattern.count < 3:
                        patterns_to_remove.append(pattern_key)
                        
                for pattern_key in patterns_to_remove:
                    del self.error_patterns[pattern_key]
                    
                if patterns_to_remove:
                    logger.info(f"Cleaned up {len(patterns_to_remove)} old desktop error patterns")
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup task: {e}")
    
    def get_health_status(self) -> Dict:
        """Get comprehensive health status for desktop application monitoring"""
        circuit_breaker_status = {}
        for name, cb in self.circuit_breakers.items():
            circuit_breaker_status[name] = {
                'state': cb.state.value,
                'failure_count': cb.failure_count,
                'success_count': cb.success_count,
                'stats': cb.call_stats
            }
            
        retry_manager_status = {}
        for name, rm in self.retry_managers.items():
            retry_manager_status[name] = rm.retry_stats
            
        return {
            'desktop_metrics': {
                'total_errors': self.metrics.total_errors,
                'errors_by_type': self.metrics.errors_by_type,
                'errors_by_severity': self.metrics.errors_by_severity,
                'errors_by_component': self.metrics.errors_by_component,
                'file_operation_failures': self.metrics.file_operation_failures,
                'database_operation_failures': self.metrics.database_operation_failures,
                'ui_operation_failures': self.metrics.ui_operation_failures,
                'recovery_success_rate': self.metrics.recovery_success_rate,
                'mttr_seconds': self.metrics.mttr_seconds,
                'error_rate_per_minute': self.metrics.error_rate_per_minute
            },
            'patterns': {name: {
                'count': pattern.count,
                'component': pattern.component,
                'frequency_per_hour': pattern.frequency_per_hour,
                'trend': pattern.trend,
                'windows_specific': pattern.windows_specific,
                'first_seen': pattern.first_seen.isoformat(),
                'last_seen': pattern.last_seen.isoformat()
            } for name, pattern in self.error_patterns.items()},
            'circuit_breakers': circuit_breaker_status,
            'retry_managers': retry_manager_status,
            'recovery_stats': {
                'attempts': dict(self.recovery_attempts),
                'successes': dict(self.recovery_success)
            },
            'system_info': {
                'disk_space': self._get_disk_space(),
                'memory_usage': self._get_memory_usage(),
                'app_data_dir': self.app_data_dir
            }
        }
        
    async def graceful_degradation(self, component: str, error: Exception) -> Any:
        """Implement graceful degradation for desktop operations when normal operation fails"""
        logger.warning(f"Activating graceful degradation for desktop component {component}: {str(error)}")
        
        # Return appropriate fallback response based on component
        if component == "database":
            return {"status": "degraded", "message": "Using temporary file storage", "timestamp": datetime.now().isoformat()}
        elif component == "file_operations":
            return {"status": "degraded", "message": "Using memory storage", "fallback_location": "memory"}
        elif component == "ui":
            return {"status": "degraded", "message": "Basic UI mode activated", "limited_features": True}
        else:
            return {"status": "degraded", "component": component, "reason": str(error), "timestamp": datetime.now().isoformat()}

# Retry decorator for external functions
def with_retry(max_attempts: int = 3, delay: float = 1.0, backoff: float = 2.0, exceptions: tuple = (Exception,)):
    """Retry decorator for functions that may fail"""
    def decorator(func):
        if asyncio.iscoroutinefunction(func):
            async def async_wrapper(*args, **kwargs):
                for attempt in range(max_attempts):
                    try:
                        return await func(*args, **kwargs)
                    except exceptions as e:
                        if attempt == max_attempts - 1:
                            raise
                        wait_time = delay * (backoff ** attempt)
                        logger.warning(f"Retry {attempt + 1}/{max_attempts} for {func.__name__}: {str(e)}. Waiting {wait_time}s")
                        await asyncio.sleep(wait_time)
            return async_wrapper
        else:
            def sync_wrapper(*args, **kwargs):
                for attempt in range(max_attempts):
                    try:
                        return func(*args, **kwargs)
                    except exceptions as e:
                        if attempt == max_attempts - 1:
                            raise
                        wait_time = delay * (backoff ** attempt)
                        logger.warning(f"Retry {attempt + 1}/{max_attempts} for {func.__name__}: {str(e)}. Waiting {wait_time}s")
                        time.sleep(wait_time)
            return sync_wrapper
    return decorator

def handle_errors(component: str = "unknown", severity: ErrorSeverity = ErrorSeverity.MEDIUM):
    """Error handling decorator"""
    def decorator(func):
        if asyncio.iscoroutinefunction(func):
            async def async_wrapper(*args, **kwargs):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    logger.error(f"Error in {component}.{func.__name__}: {str(e)}", exc_info=True)
                    # Here you could integrate with error handler if available
                    raise
            return async_wrapper
        else:
            def sync_wrapper(*args, **kwargs):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    logger.error(f"Error in {component}.{func.__name__}: {str(e)}", exc_info=True)
                    # Here you could integrate with error handler if available
                    raise
            return sync_wrapper
    return decorator