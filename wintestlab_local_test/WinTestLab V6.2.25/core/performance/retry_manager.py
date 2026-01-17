"""
Advanced Retry and Timeout Manager for WinTestLab v6.1.0+
Intelligent retry strategies, adaptive timeouts, and failure handling
"""

import asyncio
import logging
import time
import random
import math
from typing import Dict, List, Optional, Any, Callable, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from collections import defaultdict, deque
import traceback


class RetryStrategy(Enum):
    """Retry strategy types"""
    FIXED_DELAY = "fixed_delay"
    LINEAR_BACKOFF = "linear_backoff"
    EXPONENTIAL_BACKOFF = "exponential_backoff"
    FIBONACCI_BACKOFF = "fibonacci_backoff"
    ADAPTIVE = "adaptive"
    CIRCUIT_BREAKER = "circuit_breaker"


class CircuitState(Enum):
    """Circuit breaker states"""
    CLOSED = "closed"    # Normal operation
    OPEN = "open"        # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if service recovered


@dataclass
class RetryConfig:
    """Configuration for retry behavior"""
    max_attempts: int = 3
    base_delay: float = 1.0  # seconds
    max_delay: float = 60.0  # seconds
    backoff_multiplier: float = 2.0
    jitter: bool = True
    jitter_range: float = 0.1  # +/- 10%
    retry_exceptions: List[type] = field(default_factory=lambda: [Exception])
    no_retry_exceptions: List[type] = field(default_factory=list)
    timeout: Optional[float] = None
    adaptive_timeout: bool = False
    circuit_breaker_enabled: bool = False
    circuit_failure_threshold: int = 5
    circuit_recovery_timeout: float = 60.0


@dataclass
class RetryAttempt:
    """Information about a retry attempt"""
    attempt_number: int
    delay: float
    exception: Optional[Exception]
    start_time: datetime
    end_time: Optional[datetime] = None
    duration: Optional[float] = None
    success: bool = False
    
    def complete(self, success: bool = True, exception: Optional[Exception] = None):
        """Mark attempt as complete"""
        self.end_time = datetime.now()
        self.duration = (self.end_time - self.start_time).total_seconds()
        self.success = success
        if exception:
            self.exception = exception


@dataclass
class RetrySession:
    """Complete retry session tracking"""
    operation_id: str
    operation_name: str
    config: RetryConfig
    attempts: List[RetryAttempt] = field(default_factory=list)
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    final_success: bool = False
    total_duration: Optional[float] = None
    
    @property
    def attempt_count(self) -> int:
        return len(self.attempts)
    
    @property
    def failure_count(self) -> int:
        return sum(1 for attempt in self.attempts if not attempt.success)
    
    def complete(self, success: bool = True):
        """Mark session as complete"""
        self.end_time = datetime.now()
        self.total_duration = (self.end_time - self.start_time).total_seconds()
        self.final_success = success


@dataclass
class CircuitBreakerState:
    """Circuit breaker state tracking"""
    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    last_failure_time: Optional[datetime] = None
    next_attempt_time: Optional[datetime] = None
    success_count: int = 0
    total_requests: int = 0


class AdvancedRetryManager:
    """Intelligent retry and timeout management"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize retry manager"""
        self.config = config or {}
        self.logger = logging.getLogger('WinTestLab.RetryManager')
        
        # Default retry configuration
        self.default_config = RetryConfig(
            max_attempts=self.config.get('default_max_attempts', 3),
            base_delay=self.config.get('default_base_delay', 1.0),
            max_delay=self.config.get('default_max_delay', 60.0),
            backoff_multiplier=self.config.get('default_backoff_multiplier', 2.0),
            jitter=self.config.get('default_jitter', True),
            timeout=self.config.get('default_timeout', 60.0),  # Increased from 30s to 60s for complex tests
            adaptive_timeout=self.config.get('adaptive_timeout', True)
        )
        
        # Session tracking
        self.active_sessions: Dict[str, RetrySession] = {}
        self.completed_sessions: deque = deque(maxlen=1000)
        self.session_history: Dict[str, List[RetrySession]] = defaultdict(list)
        
        # Circuit breaker tracking
        self.circuit_breakers: Dict[str, CircuitBreakerState] = {}
        
        # Performance metrics
        self.operation_metrics: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            'total_attempts': 0,
            'successful_operations': 0,
            'failed_operations': 0,
            'average_duration': 0.0,
            'average_attempts': 0.0,
            'response_times': deque(maxlen=100)
        })
        
        # Adaptive timeout tracking
        self.timeout_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=50))
        
        # Statistics
        self.stats = {
            'total_operations': 0,
            'successful_operations': 0,
            'failed_operations': 0,
            'total_retry_attempts': 0,
            'circuit_breaker_trips': 0,
            'adaptive_timeout_adjustments': 0
        }
    
    def start(self):
        """Start the retry manager (no-op for compatibility)"""
        self.logger.info("Retry manager started")
        pass
    
    def create_retry_config(self, 
                           operation_name: str = None,
                           **overrides) -> RetryConfig:
        """Create retry configuration with operation-specific overrides"""
        
        # Start with default config
        config_dict = {
            'max_attempts': self.default_config.max_attempts,
            'base_delay': self.default_config.base_delay,
            'max_delay': self.default_config.max_delay,
            'backoff_multiplier': self.default_config.backoff_multiplier,
            'jitter': self.default_config.jitter,
            'timeout': self.default_config.timeout,
            'adaptive_timeout': self.default_config.adaptive_timeout
        }
        
        # Apply operation-specific configuration
        if operation_name:
            operation_config = self.config.get('operations', {}).get(operation_name, {})
            config_dict.update(operation_config)
        
        # Apply direct overrides
        config_dict.update(overrides)
        
        return RetryConfig(**config_dict)
    
    async def retry_operation(self,
                             operation: Callable,
                             operation_name: str = None,
                             config: Optional[RetryConfig] = None,
                             operation_args: Tuple = (),
                             operation_kwargs: Dict = None,
                             **config_overrides) -> Any:
        """Execute operation with retry logic"""
        
        if operation_kwargs is None:
            operation_kwargs = {}
        
        if operation_name is None:
            operation_name = getattr(operation, '__name__', 'unknown_operation')
        
        if config is None:
            config = self.create_retry_config(operation_name, **config_overrides)
        
        # Check circuit breaker
        if config.circuit_breaker_enabled:
            if not await self._check_circuit_breaker(operation_name):
                raise Exception(f"Circuit breaker is OPEN for operation: {operation_name}")
        
        # Create retry session
        operation_id = f"{operation_name}_{int(time.time() * 1000)}_{id(operation)}"
        session = RetrySession(
            operation_id=operation_id,
            operation_name=operation_name,
            config=config
        )
        
        self.active_sessions[operation_id] = session
        self.stats['total_operations'] += 1
        
        try:
            result = await self._execute_with_retries(
                operation, operation_args, operation_kwargs, session
            )
            
            session.complete(success=True)
            self.stats['successful_operations'] += 1
            
            # Update circuit breaker on success
            if config.circuit_breaker_enabled:
                await self._record_circuit_breaker_success(operation_name)
            
            # Update performance metrics
            self._update_operation_metrics(session)
            
            return result
            
        except Exception as e:
            session.complete(success=False)
            self.stats['failed_operations'] += 1
            
            # Update circuit breaker on failure
            if config.circuit_breaker_enabled:
                await self._record_circuit_breaker_failure(operation_name)
            
            # Update performance metrics
            self._update_operation_metrics(session)
            
            raise e
        
        finally:
            # Move session to completed
            if operation_id in self.active_sessions:
                del self.active_sessions[operation_id]
            
            self.completed_sessions.append(session)
            self.session_history[operation_name].append(session)
    
    async def _execute_with_retries(self,
                                   operation: Callable,
                                   args: Tuple,
                                   kwargs: Dict,
                                   session: RetrySession) -> Any:
        """Execute operation with retry attempts"""
        
        last_exception = None
        
        for attempt_num in range(1, session.config.max_attempts + 1):
            attempt = RetryAttempt(
                attempt_number=attempt_num,
                delay=0.0,
                start_time=datetime.now()
            )
            
            session.attempts.append(attempt)
            self.stats['total_retry_attempts'] += 1
            
            try:
                # Calculate timeout for this attempt
                timeout = await self._calculate_timeout(session.operation_name, session.config)
                
                # Execute operation with timeout
                if asyncio.iscoroutinefunction(operation):
                    if timeout:
                        result = await asyncio.wait_for(
                            operation(*args, **kwargs), 
                            timeout=timeout
                        )
                    else:
                        result = await operation(*args, **kwargs)
                else:
                    # For sync operations, run in thread pool
                    if timeout:
                        result = await asyncio.wait_for(
                            asyncio.get_event_loop().run_in_executor(
                                None, lambda: operation(*args, **kwargs)
                            ),
                            timeout=timeout
                        )
                    else:
                        result = await asyncio.get_event_loop().run_in_executor(
                            None, lambda: operation(*args, **kwargs)
                        )
                
                # Operation succeeded
                attempt.complete(success=True)
                
                # Record response time for adaptive timeout
                if session.config.adaptive_timeout:
                    response_time = attempt.duration
                    self.timeout_history[session.operation_name].append(response_time)
                
                return result
                
            except Exception as e:
                last_exception = e
                attempt.complete(success=False, exception=e)
                
                # Check if this exception should not be retried
                if self._should_not_retry(e, session.config):
                    self.logger.info(f"Not retrying {session.operation_name} due to non-retryable exception: {type(e).__name__}")
                    raise e
                
                # If this was the last attempt, raise the exception
                if attempt_num >= session.config.max_attempts:
                    self.logger.error(
                        f"Operation {session.operation_name} failed after {attempt_num} attempts. "
                        f"Final error: {e}"
                    )
                    raise e
                
                # Calculate delay for next attempt
                delay = await self._calculate_delay(
                    attempt_num, session.config, session.operation_name
                )
                attempt.delay = delay
                
                self.logger.warning(
                    f"Attempt {attempt_num}/{session.config.max_attempts} failed for "
                    f"{session.operation_name}: {e}. Retrying in {delay:.2f}s"
                )
                
                # Wait before retry
                if delay > 0:
                    await asyncio.sleep(delay)
        
        # This should never be reached, but just in case
        raise last_exception or Exception("Maximum retry attempts exceeded")
    
    async def _calculate_delay(self, 
                              attempt_num: int,
                              config: RetryConfig,
                              operation_name: str) -> float:
        """Calculate delay for retry attempt"""
        
        if config.retry_strategy == RetryStrategy.FIXED_DELAY:
            delay = config.base_delay
            
        elif config.retry_strategy == RetryStrategy.LINEAR_BACKOFF:
            delay = config.base_delay * attempt_num
            
        elif config.retry_strategy == RetryStrategy.EXPONENTIAL_BACKOFF:
            delay = config.base_delay * (config.backoff_multiplier ** (attempt_num - 1))
            
        elif config.retry_strategy == RetryStrategy.FIBONACCI_BACKOFF:
            delay = config.base_delay * self._fibonacci(attempt_num)
            
        elif config.retry_strategy == RetryStrategy.ADAPTIVE:
            delay = await self._calculate_adaptive_delay(attempt_num, operation_name, config)
            
        else:
            # Default to exponential backoff
            delay = config.base_delay * (config.backoff_multiplier ** (attempt_num - 1))
        
        # Apply max delay limit
        delay = min(delay, config.max_delay)
        
        # Apply jitter if enabled
        if config.jitter:
            jitter_amount = delay * config.jitter_range
            delay += random.uniform(-jitter_amount, jitter_amount)
        
        return max(0.0, delay)
    
    async def _calculate_adaptive_delay(self,
                                       attempt_num: int,
                                       operation_name: str,
                                       config: RetryConfig) -> float:
        """Calculate adaptive delay based on historical performance"""
        
        # Get recent session history
        recent_sessions = self.session_history[operation_name][-10:]
        
        if not recent_sessions:
            # No history, use exponential backoff
            return config.base_delay * (config.backoff_multiplier ** (attempt_num - 1))
        
        # Calculate average time to success
        successful_sessions = [s for s in recent_sessions if s.final_success]
        if successful_sessions:
            avg_success_time = sum(s.total_duration for s in successful_sessions) / len(successful_sessions)
            # Use percentage of average success time as base delay
            base_adaptive_delay = avg_success_time * 0.1  # 10% of average success time
        else:
            base_adaptive_delay = config.base_delay
        
        # Calculate failure rate
        failure_rate = 1.0 - (len(successful_sessions) / len(recent_sessions))
        
        # Adjust delay based on failure rate
        failure_multiplier = 1.0 + (failure_rate * 2.0)  # Higher failure rate = longer delays
        
        # Combine with exponential backoff
        exponential_component = config.backoff_multiplier ** (attempt_num - 1)
        
        return base_adaptive_delay * failure_multiplier * exponential_component
    
    async def _calculate_timeout(self, operation_name: str, config: RetryConfig) -> Optional[float]:
        """Calculate timeout for operation attempt"""
        
        if not config.adaptive_timeout:
            return config.timeout
        
        if config.timeout is None:
            return None
        
        # Get recent response times
        recent_times = list(self.timeout_history[operation_name])
        
        if len(recent_times) < 5:
            # Not enough history, use configured timeout
            return config.timeout
        
        # Calculate adaptive timeout based on percentiles
        recent_times.sort()
        p95_time = recent_times[int(len(recent_times) * 0.95)]  # 95th percentile
        p99_time = recent_times[int(len(recent_times) * 0.99)]  # 99th percentile
        
        # Use 95th percentile + 50% buffer, but cap at 2x configured timeout
        adaptive_timeout = p95_time * 1.5
        max_timeout = config.timeout * 2.0
        
        calculated_timeout = min(adaptive_timeout, max_timeout)
        
        # Ensure minimum timeout
        min_timeout = config.timeout * 0.5
        calculated_timeout = max(calculated_timeout, min_timeout)
        
        self.stats['adaptive_timeout_adjustments'] += 1
        
        return calculated_timeout
    
    async def _check_circuit_breaker(self, operation_name: str) -> bool:
        """Check if circuit breaker allows operation"""
        
        if operation_name not in self.circuit_breakers:
            self.circuit_breakers[operation_name] = CircuitBreakerState()
        
        breaker = self.circuit_breakers[operation_name]
        now = datetime.now()
        
        if breaker.state == CircuitState.CLOSED:
            return True  # Normal operation
        
        elif breaker.state == CircuitState.OPEN:
            # Check if recovery timeout has passed
            if (breaker.next_attempt_time and 
                now >= breaker.next_attempt_time):
                # Move to half-open state
                breaker.state = CircuitState.HALF_OPEN
                self.logger.info(f"Circuit breaker for {operation_name} moved to HALF_OPEN")
                return True
            else:
                return False  # Still in failure state
        
        elif breaker.state == CircuitState.HALF_OPEN:
            return True  # Allow test request
        
        return False
    
    async def _record_circuit_breaker_success(self, operation_name: str):
        """Record successful operation for circuit breaker"""
        
        if operation_name not in self.circuit_breakers:
            return
        
        breaker = self.circuit_breakers[operation_name]
        breaker.success_count += 1
        breaker.total_requests += 1
        
        if breaker.state == CircuitState.HALF_OPEN:
            # Success in half-open state, return to closed
            breaker.state = CircuitState.CLOSED
            breaker.failure_count = 0
            self.logger.info(f"Circuit breaker for {operation_name} returned to CLOSED")
        elif breaker.state == CircuitState.CLOSED:
            # Reset failure count on successful operation
            breaker.failure_count = max(0, breaker.failure_count - 1)
    
    async def _record_circuit_breaker_failure(self, operation_name: str):
        """Record failed operation for circuit breaker"""
        
        if operation_name not in self.circuit_breakers:
            self.circuit_breakers[operation_name] = CircuitBreakerState()
        
        breaker = self.circuit_breakers[operation_name]
        breaker.failure_count += 1
        breaker.total_requests += 1
        breaker.last_failure_time = datetime.now()
        
        # Get circuit breaker config
        failure_threshold = self.config.get('circuit_breaker', {}).get('failure_threshold', 5)
        recovery_timeout = self.config.get('circuit_breaker', {}).get('recovery_timeout', 60.0)
        
        if breaker.state == CircuitState.HALF_OPEN:
            # Failure in half-open state, return to open
            breaker.state = CircuitState.OPEN
            breaker.next_attempt_time = datetime.now() + timedelta(seconds=recovery_timeout)
            self.stats['circuit_breaker_trips'] += 1
            self.logger.warning(f"Circuit breaker for {operation_name} tripped to OPEN (half-open failure)")
        
        elif (breaker.state == CircuitState.CLOSED and 
              breaker.failure_count >= failure_threshold):
            # Too many failures, trip circuit breaker
            breaker.state = CircuitState.OPEN
            breaker.next_attempt_time = datetime.now() + timedelta(seconds=recovery_timeout)
            self.stats['circuit_breaker_trips'] += 1
            self.logger.warning(
                f"Circuit breaker for {operation_name} tripped to OPEN "
                f"({breaker.failure_count} failures)"
            )
    
    def _should_not_retry(self, exception: Exception, config: RetryConfig) -> bool:
        """Check if exception should not be retried"""
        
        # Check no-retry exceptions
        for exc_type in config.no_retry_exceptions:
            if isinstance(exception, exc_type):
                return True
        
        # Check if exception is in retry list
        if config.retry_exceptions:
            for exc_type in config.retry_exceptions:
                if isinstance(exception, exc_type):
                    return False
            # If retry_exceptions is specified but exception not in list, don't retry
            return True
        
        return False
    
    def _fibonacci(self, n: int) -> int:
        """Calculate fibonacci number for backoff"""
        if n <= 1:
            return 1
        elif n == 2:
            return 1
        
        a, b = 1, 1
        for _ in range(2, n):
            a, b = b, a + b
        return b
    
    def _update_operation_metrics(self, session: RetrySession):
        """Update operation performance metrics"""
        
        metrics = self.operation_metrics[session.operation_name]
        
        metrics['total_attempts'] += session.attempt_count
        
        if session.final_success:
            metrics['successful_operations'] += 1
        else:
            metrics['failed_operations'] += 1
        
        # Update average duration
        if session.total_duration:
            total_ops = metrics['successful_operations'] + metrics['failed_operations']
            if total_ops == 1:
                metrics['average_duration'] = session.total_duration
            else:
                # Exponential moving average
                alpha = 0.1
                metrics['average_duration'] = (
                    alpha * session.total_duration + 
                    (1 - alpha) * metrics['average_duration']
                )
        
        # Update average attempts
        total_ops = metrics['successful_operations'] + metrics['failed_operations']
        if total_ops == 1:
            metrics['average_attempts'] = session.attempt_count
        else:
            alpha = 0.1
            metrics['average_attempts'] = (
                alpha * session.attempt_count +
                (1 - alpha) * metrics['average_attempts']
            )
        
        # Store response time
        if session.total_duration:
            metrics['response_times'].append(session.total_duration)
    
    def get_retry_stats(self) -> Dict[str, Any]:
        """Get comprehensive retry statistics"""
        
        # Circuit breaker states
        circuit_states = {
            operation: breaker.state.value
            for operation, breaker in self.circuit_breakers.items()
        }
        
        # Operation performance
        operation_performance = {}
        for operation, metrics in self.operation_metrics.items():
            total_ops = metrics['successful_operations'] + metrics['failed_operations']
            success_rate = (
                metrics['successful_operations'] / total_ops 
                if total_ops > 0 else 0.0
            )
            
            operation_performance[operation] = {
                'success_rate': success_rate,
                'average_duration': metrics['average_duration'],
                'average_attempts': metrics['average_attempts'],
                'total_operations': total_ops
            }
        
        return {
            'global_stats': self.stats,
            'active_sessions': len(self.active_sessions),
            'completed_sessions': len(self.completed_sessions),
            'circuit_breakers': circuit_states,
            'operation_performance': operation_performance,
            'adaptive_timeouts_enabled': self.default_config.adaptive_timeout
        }
    
    def get_operation_history(self, operation_name: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent history for specific operation"""
        
        sessions = self.session_history[operation_name][-limit:]
        
        return [
            {
                'operation_id': session.operation_id,
                'success': session.final_success,
                'duration': session.total_duration,
                'attempts': session.attempt_count,
                'start_time': session.start_time.isoformat(),
                'end_time': session.end_time.isoformat() if session.end_time else None,
                'attempt_details': [
                    {
                        'attempt': attempt.attempt_number,
                        'success': attempt.success,
                        'duration': attempt.duration,
                        'delay': attempt.delay,
                        'exception': str(attempt.exception) if attempt.exception else None
                    }
                    for attempt in session.attempts
                ]
            }
            for session in sessions
        ]