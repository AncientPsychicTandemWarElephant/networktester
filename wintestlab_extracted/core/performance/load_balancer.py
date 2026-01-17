"""
Advanced Load Balancer for WinTestLab v6.1.0+
Intelligent request distribution, worker health monitoring, and adaptive scaling
"""

import asyncio
import logging
import time
import math
from typing import Dict, List, Optional, Any, Callable, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from collections import defaultdict, deque
import statistics


class LoadBalancingStrategy(Enum):
    """Load balancing strategies"""
    ROUND_ROBIN = "round_robin"
    LEAST_CONNECTIONS = "least_connections" 
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"
    RESPONSE_TIME = "response_time"
    CPU_USAGE = "cpu_usage"
    ADAPTIVE = "adaptive"


class WorkerStatus(Enum):
    """Worker status states"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    OVERLOADED = "overloaded"
    FAILED = "failed"
    OFFLINE = "offline"


@dataclass
class WorkerMetrics:
    """Comprehensive worker metrics"""
    worker_id: str
    
    # Connection metrics
    active_connections: int = 0
    total_connections: int = 0
    max_connections: int = 100
    
    # Performance metrics
    average_response_time: float = 0.0
    response_times: deque = field(default_factory=lambda: deque(maxlen=100))
    requests_per_second: float = 0.0
    
    # Resource metrics
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    disk_usage: float = 0.0
    
    # Error metrics
    error_rate: float = 0.0
    total_errors: int = 0
    consecutive_errors: int = 0
    
    # Health metrics
    status: WorkerStatus = WorkerStatus.HEALTHY
    last_health_check: datetime = field(default_factory=datetime.now)
    uptime: timedelta = field(default_factory=lambda: timedelta())
    
    # Capability metrics
    capabilities: List[str] = field(default_factory=list)
    supported_browsers: List[str] = field(default_factory=list)
    max_concurrent_tests: int = 5
    
    # Weight for load balancing
    weight: float = 1.0
    dynamic_weight: float = 1.0


@dataclass
class LoadBalancingDecision:
    """Result of load balancing decision"""
    worker_id: str
    confidence: float
    reason: str
    alternative_workers: List[str] = field(default_factory=list)
    estimated_completion_time: float = 0.0


class AdvancedLoadBalancer:
    """Intelligent load balancer with adaptive algorithms"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize advanced load balancer"""
        self.config = config or {}
        self.logger = logging.getLogger('WinTestLab.LoadBalancer')
        
        # Configuration
        self.strategy = LoadBalancingStrategy(
            self.config.get('strategy', 'adaptive')
        )
        self.health_check_interval = self.config.get('health_check_interval', 30.0)
        self.metrics_window = self.config.get('metrics_window', 300)  # 5 minutes
        self.adaptive_window = self.config.get('adaptive_window', 60)  # 1 minute
        self.overload_threshold = self.config.get('overload_threshold', 0.8)
        self.degraded_threshold = self.config.get('degraded_threshold', 0.6)
        self.error_rate_threshold = self.config.get('error_rate_threshold', 0.1)
        self.response_time_threshold = self.config.get('response_time_threshold', 5000.0)
        
        # Worker tracking
        self.workers: Dict[str, WorkerMetrics] = {}
        self.worker_history: Dict[str, List[float]] = defaultdict(list)
        self.round_robin_index = 0
        self.request_counts: Dict[str, int] = defaultdict(int)
        
        # Health monitoring
        self.health_check_task: Optional[asyncio.Task] = None
        self.running = False
        
        # Performance tracking
        self.global_metrics = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'average_response_time': 0.0,
            'requests_per_second': 0.0,
            'last_reset': datetime.now()
        }
        
    async def start(self):
        """Start the load balancer"""
        self.running = True
        self.health_check_task = asyncio.create_task(self._health_check_loop())
        self.logger.info(f"Load balancer started with strategy: {self.strategy.value}")
    
    async def stop(self):
        """Stop the load balancer"""
        self.running = False
        
        if self.health_check_task:
            self.health_check_task.cancel()
            try:
                await self.health_check_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Load balancer stopped")
    
    def add_worker(self, worker_id: str, capabilities: List[str] = None, **metadata):
        """Add worker to load balancer"""
        if worker_id not in self.workers:
            self.workers[worker_id] = WorkerMetrics(
                worker_id=worker_id,
                capabilities=capabilities or [],
                supported_browsers=metadata.get('supported_browsers', ['chromium']),
                max_concurrent_tests=metadata.get('max_concurrent_tests', 5),
                max_connections=metadata.get('max_connections', 100),
                weight=metadata.get('weight', 1.0)
            )
            
            self.logger.info(f"Added worker: {worker_id} with capabilities: {capabilities}")
        else:
            # Update existing worker
            worker = self.workers[worker_id]
            if capabilities:
                worker.capabilities = capabilities
            worker.status = WorkerStatus.HEALTHY
            worker.consecutive_errors = 0
    
    def remove_worker(self, worker_id: str):
        """Remove worker from load balancer"""
        if worker_id in self.workers:
            del self.workers[worker_id]
            if worker_id in self.worker_history:
                del self.worker_history[worker_id]
            if worker_id in self.request_counts:
                del self.request_counts[worker_id]
            
            self.logger.info(f"Removed worker: {worker_id}")
    
    async def select_worker(self, 
                           test_requirements: Dict[str, Any] = None,
                           exclude_workers: List[str] = None) -> Optional[LoadBalancingDecision]:
        """Select best worker based on current strategy and requirements"""
        
        if not self.workers:
            return None
        
        test_requirements = test_requirements or {}
        exclude_workers = exclude_workers or []
        
        # Filter available workers
        available_workers = await self._get_available_workers(test_requirements, exclude_workers)
        
        if not available_workers:
            return None
        
        # Apply load balancing strategy
        if self.strategy == LoadBalancingStrategy.ROUND_ROBIN:
            decision = await self._round_robin_selection(available_workers)
        elif self.strategy == LoadBalancingStrategy.LEAST_CONNECTIONS:
            decision = await self._least_connections_selection(available_workers)
        elif self.strategy == LoadBalancingStrategy.WEIGHTED_ROUND_ROBIN:
            decision = await self._weighted_round_robin_selection(available_workers)
        elif self.strategy == LoadBalancingStrategy.RESPONSE_TIME:
            decision = await self._response_time_selection(available_workers)
        elif self.strategy == LoadBalancingStrategy.CPU_USAGE:
            decision = await self._cpu_usage_selection(available_workers)
        elif self.strategy == LoadBalancingStrategy.ADAPTIVE:
            decision = await self._adaptive_selection(available_workers, test_requirements)
        else:
            decision = await self._round_robin_selection(available_workers)
        
        # Update request tracking
        if decision:
            self.request_counts[decision.worker_id] += 1
            self.global_metrics['total_requests'] += 1
            
            # Estimate completion time
            worker = self.workers[decision.worker_id]
            decision.estimated_completion_time = self._estimate_completion_time(
                worker, test_requirements
            )
        
        return decision
    
    async def update_worker_metrics(self, worker_id: str, metrics: Dict[str, Any]):
        """Update worker metrics from health check or performance data"""
        if worker_id not in self.workers:
            return
        
        worker = self.workers[worker_id]
        
        # Update connection metrics
        if 'active_connections' in metrics:
            worker.active_connections = metrics['active_connections']
        if 'total_connections' in metrics:
            worker.total_connections = metrics['total_connections']
        
        # Update performance metrics
        if 'response_time' in metrics:
            response_time = metrics['response_time']
            worker.response_times.append(response_time)
            
            # Calculate average response time
            if worker.response_times:
                worker.average_response_time = statistics.mean(worker.response_times)
        
        if 'requests_per_second' in metrics:
            worker.requests_per_second = metrics['requests_per_second']
        
        # Update resource metrics
        if 'cpu_usage' in metrics:
            worker.cpu_usage = metrics['cpu_usage']
        if 'memory_usage' in metrics:
            worker.memory_usage = metrics['memory_usage']
        if 'disk_usage' in metrics:
            worker.disk_usage = metrics['disk_usage']
        
        # Update error metrics
        if 'error_rate' in metrics:
            worker.error_rate = metrics['error_rate']
        if 'total_errors' in metrics:
            error_delta = metrics['total_errors'] - worker.total_errors
            worker.total_errors = metrics['total_errors']
            
            if error_delta > 0:
                worker.consecutive_errors += error_delta
            else:
                worker.consecutive_errors = 0
        
        # Update health status
        worker.last_health_check = datetime.now()
        await self._update_worker_status(worker)
        
        # Update dynamic weight based on performance
        await self._update_dynamic_weight(worker)
        
        # Store historical data
        self.worker_history[worker_id].append(time.time())
        if len(self.worker_history[worker_id]) > self.metrics_window:
            self.worker_history[worker_id].pop(0)
    
    async def report_task_completion(self, worker_id: str, success: bool, response_time: float):
        """Report task completion for metrics updates"""
        if worker_id not in self.workers:
            return
        
        worker = self.workers[worker_id]
        worker.active_connections = max(0, worker.active_connections - 1)
        
        # Update response time metrics
        worker.response_times.append(response_time)
        if worker.response_times:
            worker.average_response_time = statistics.mean(worker.response_times)
        
        # Update global metrics
        if success:
            self.global_metrics['successful_requests'] += 1
            worker.consecutive_errors = 0
        else:
            self.global_metrics['failed_requests'] += 1
            worker.total_errors += 1
            worker.consecutive_errors += 1
        
        # Update error rate
        total_requests = worker.total_connections + 1
        worker.error_rate = worker.total_errors / total_requests if total_requests > 0 else 0.0
        
        # Update status based on performance
        await self._update_worker_status(worker)
        await self._update_dynamic_weight(worker)
    
    async def _get_available_workers(self, 
                                   test_requirements: Dict[str, Any],
                                   exclude_workers: List[str]) -> List[str]:
        """Get list of available workers matching requirements"""
        available = []
        
        required_capabilities = test_requirements.get('capabilities', [])
        required_browser = test_requirements.get('browser', 'chromium')
        min_concurrent_tests = test_requirements.get('min_concurrent_tests', 1)
        
        for worker_id, worker in self.workers.items():
            # Skip excluded workers
            if worker_id in exclude_workers:
                continue
            
            # Check worker status
            if worker.status in [WorkerStatus.FAILED, WorkerStatus.OFFLINE]:
                continue
            
            # Check capability requirements
            if required_capabilities:
                if not all(cap in worker.capabilities for cap in required_capabilities):
                    continue
            
            # Check browser support
            if required_browser not in worker.supported_browsers:
                continue
            
            # Check capacity
            available_capacity = worker.max_concurrent_tests - worker.active_connections
            if available_capacity < min_concurrent_tests:
                continue
            
            # Check if overloaded
            load_ratio = worker.active_connections / worker.max_connections
            if load_ratio >= self.overload_threshold:
                continue
            
            available.append(worker_id)
        
        return available
    
    async def _round_robin_selection(self, available_workers: List[str]) -> LoadBalancingDecision:
        """Round-robin worker selection"""
        worker_id = available_workers[self.round_robin_index % len(available_workers)]
        self.round_robin_index = (self.round_robin_index + 1) % len(available_workers)
        
        return LoadBalancingDecision(
            worker_id=worker_id,
            confidence=1.0,
            reason="Round-robin selection",
            alternative_workers=available_workers[:3]
        )
    
    async def _least_connections_selection(self, available_workers: List[str]) -> LoadBalancingDecision:
        """Select worker with least active connections"""
        worker_connections = [(worker_id, self.workers[worker_id].active_connections) 
                            for worker_id in available_workers]
        worker_connections.sort(key=lambda x: x[1])
        
        worker_id = worker_connections[0][0]
        confidence = 1.0 - (worker_connections[0][1] / self.workers[worker_id].max_connections)
        
        return LoadBalancingDecision(
            worker_id=worker_id,
            confidence=confidence,
            reason=f"Least connections ({worker_connections[0][1]})",
            alternative_workers=[w[0] for w in worker_connections[1:4]]
        )
    
    async def _weighted_round_robin_selection(self, available_workers: List[str]) -> LoadBalancingDecision:
        """Weighted round-robin selection based on dynamic weights"""
        # Calculate cumulative weights
        weights = []
        total_weight = 0
        
        for worker_id in available_workers:
            weight = self.workers[worker_id].dynamic_weight
            total_weight += weight
            weights.append((worker_id, total_weight))
        
        # Select based on weight
        import random
        target = random.uniform(0, total_weight)
        
        for worker_id, cumulative_weight in weights:
            if target <= cumulative_weight:
                return LoadBalancingDecision(
                    worker_id=worker_id,
                    confidence=self.workers[worker_id].dynamic_weight / max(w.dynamic_weight for w in self.workers.values()),
                    reason=f"Weighted selection (weight: {self.workers[worker_id].dynamic_weight:.2f})",
                    alternative_workers=available_workers[:3]
                )
        
        # Fallback to first worker
        return LoadBalancingDecision(
            worker_id=available_workers[0],
            confidence=0.5,
            reason="Weighted selection fallback",
            alternative_workers=available_workers[1:4]
        )
    
    async def _response_time_selection(self, available_workers: List[str]) -> LoadBalancingDecision:
        """Select worker with best response time"""
        worker_times = [(worker_id, self.workers[worker_id].average_response_time) 
                       for worker_id in available_workers]
        worker_times.sort(key=lambda x: x[1])
        
        worker_id = worker_times[0][0]
        best_time = worker_times[0][1]
        worst_time = max(w[1] for w in worker_times)
        
        confidence = 1.0 - (best_time / worst_time) if worst_time > 0 else 1.0
        
        return LoadBalancingDecision(
            worker_id=worker_id,
            confidence=confidence,
            reason=f"Best response time ({best_time:.1f}ms)",
            alternative_workers=[w[0] for w in worker_times[1:4]]
        )
    
    async def _cpu_usage_selection(self, available_workers: List[str]) -> LoadBalancingDecision:
        """Select worker with lowest CPU usage"""
        worker_cpu = [(worker_id, self.workers[worker_id].cpu_usage) 
                     for worker_id in available_workers]
        worker_cpu.sort(key=lambda x: x[1])
        
        worker_id = worker_cpu[0][0]
        cpu_usage = worker_cpu[0][1]
        
        confidence = 1.0 - cpu_usage
        
        return LoadBalancingDecision(
            worker_id=worker_id,
            confidence=confidence,
            reason=f"Lowest CPU usage ({cpu_usage:.1%})",
            alternative_workers=[w[0] for w in worker_cpu[1:4]]
        )
    
    async def _adaptive_selection(self, 
                                 available_workers: List[str],
                                 test_requirements: Dict[str, Any]) -> LoadBalancingDecision:
        """Adaptive selection combining multiple factors"""
        scores = {}
        
        for worker_id in available_workers:
            worker = self.workers[worker_id]
            score = 0.0
            
            # Connection load factor (30%)
            load_factor = 1.0 - (worker.active_connections / worker.max_connections)
            score += 0.3 * load_factor
            
            # Response time factor (25%)
            if worker.average_response_time > 0:
                max_response_time = max(w.average_response_time for w in self.workers.values() if w.average_response_time > 0)
                response_factor = 1.0 - (worker.average_response_time / max_response_time)
            else:
                response_factor = 1.0
            score += 0.25 * response_factor
            
            # Error rate factor (20%)
            error_factor = 1.0 - worker.error_rate
            score += 0.2 * error_factor
            
            # Resource utilization factor (15%)
            resource_factor = 1.0 - ((worker.cpu_usage + worker.memory_usage) / 2.0)
            score += 0.15 * resource_factor
            
            # Dynamic weight factor (10%)
            max_weight = max(w.dynamic_weight for w in self.workers.values())
            weight_factor = worker.dynamic_weight / max_weight if max_weight > 0 else 1.0
            score += 0.1 * weight_factor
            
            scores[worker_id] = score
        
        # Select worker with highest score
        best_worker = max(scores.items(), key=lambda x: x[1])
        worker_id, score = best_worker
        
        # Sort alternatives by score
        sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        alternatives = [w[0] for w in sorted_scores[1:4]]
        
        return LoadBalancingDecision(
            worker_id=worker_id,
            confidence=score,
            reason=f"Adaptive selection (score: {score:.3f})",
            alternative_workers=alternatives
        )
    
    async def _update_worker_status(self, worker: WorkerMetrics):
        """Update worker status based on current metrics"""
        # Check for failure conditions
        if worker.consecutive_errors >= 5:
            worker.status = WorkerStatus.FAILED
            return
        
        # Check response time
        if worker.average_response_time > self.response_time_threshold:
            if worker.status != WorkerStatus.OVERLOADED:
                worker.status = WorkerStatus.DEGRADED
        
        # Check error rate
        if worker.error_rate > self.error_rate_threshold:
            if worker.status != WorkerStatus.FAILED:
                worker.status = WorkerStatus.DEGRADED
        
        # Check load
        load_ratio = worker.active_connections / worker.max_connections
        if load_ratio >= self.overload_threshold:
            worker.status = WorkerStatus.OVERLOADED
        elif load_ratio >= self.degraded_threshold:
            if worker.status == WorkerStatus.HEALTHY:
                worker.status = WorkerStatus.DEGRADED
        else:
            # Worker is performing well
            if worker.status in [WorkerStatus.DEGRADED, WorkerStatus.OVERLOADED]:
                worker.status = WorkerStatus.HEALTHY
    
    async def _update_dynamic_weight(self, worker: WorkerMetrics):
        """Update worker's dynamic weight based on performance"""
        base_weight = worker.weight
        
        # Factors affecting weight
        performance_factor = 1.0
        
        # Response time factor
        if worker.average_response_time > 0:
            # Penalize slow response times
            if worker.average_response_time > 1000:  # > 1 second
                performance_factor *= 0.8
            elif worker.average_response_time > 2000:  # > 2 seconds
                performance_factor *= 0.6
        
        # Error rate factor
        if worker.error_rate > 0:
            performance_factor *= (1.0 - worker.error_rate)
        
        # Load factor
        load_ratio = worker.active_connections / worker.max_connections
        if load_ratio > 0.7:
            performance_factor *= (1.0 - load_ratio)
        
        # CPU usage factor
        if worker.cpu_usage > 0.8:
            performance_factor *= (1.0 - worker.cpu_usage * 0.5)
        
        # Status factor
        status_factors = {
            WorkerStatus.HEALTHY: 1.0,
            WorkerStatus.DEGRADED: 0.7,
            WorkerStatus.OVERLOADED: 0.3,
            WorkerStatus.FAILED: 0.0,
            WorkerStatus.OFFLINE: 0.0
        }
        performance_factor *= status_factors.get(worker.status, 0.5)
        
        # Update dynamic weight
        worker.dynamic_weight = max(0.1, base_weight * performance_factor)
    
    def _estimate_completion_time(self, worker: WorkerMetrics, test_requirements: Dict[str, Any]) -> float:
        """Estimate task completion time for worker"""
        base_time = worker.average_response_time if worker.average_response_time > 0 else 1000.0
        
        # Adjust for current load
        load_factor = 1.0 + (worker.active_connections / worker.max_connections)
        
        # Adjust for test complexity (if provided)
        complexity_factor = 1.0
        if test_requirements:
            step_count = test_requirements.get('step_count', 1)
            complexity_factor = 1.0 + (step_count * 0.1)
        
        return base_time * load_factor * complexity_factor
    
    async def _health_check_loop(self):
        """Background health check loop"""
        while self.running:
            try:
                await asyncio.sleep(self.health_check_interval)
                await self._perform_health_checks()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Health check error: {e}")
    
    async def _perform_health_checks(self):
        """Perform health checks on all workers"""
        now = datetime.now()
        
        for worker_id, worker in self.workers.items():
            # Check if worker has been silent too long
            silence_duration = now - worker.last_health_check
            if silence_duration > timedelta(seconds=self.health_check_interval * 3):
                if worker.status != WorkerStatus.OFFLINE:
                    self.logger.warning(f"Worker {worker_id} appears offline (last check: {silence_duration})")
                    worker.status = WorkerStatus.OFFLINE
            
            # Update uptime
            worker.uptime = now - worker.last_health_check
    
    def get_load_balancer_stats(self) -> Dict[str, Any]:
        """Get comprehensive load balancer statistics"""
        total_workers = len(self.workers)
        healthy_workers = sum(1 for w in self.workers.values() if w.status == WorkerStatus.HEALTHY)
        
        # Calculate global averages
        if self.workers:
            avg_response_time = statistics.mean(w.average_response_time for w in self.workers.values() if w.average_response_time > 0) or 0
            avg_cpu_usage = statistics.mean(w.cpu_usage for w in self.workers.values())
            avg_error_rate = statistics.mean(w.error_rate for w in self.workers.values())
        else:
            avg_response_time = avg_cpu_usage = avg_error_rate = 0
        
        return {
            "strategy": self.strategy.value,
            "total_workers": total_workers,
            "healthy_workers": healthy_workers,
            "worker_distribution": {
                status.value: sum(1 for w in self.workers.values() if w.status == status)
                for status in WorkerStatus
            },
            "global_metrics": {
                **self.global_metrics,
                "success_rate": (
                    self.global_metrics['successful_requests'] / 
                    max(1, self.global_metrics['total_requests'])
                ),
                "average_response_time": avg_response_time,
                "average_cpu_usage": avg_cpu_usage,
                "average_error_rate": avg_error_rate
            },
            "workers": [
                {
                    "worker_id": worker.worker_id,
                    "status": worker.status.value,
                    "active_connections": worker.active_connections,
                    "total_connections": worker.total_connections,
                    "load_ratio": worker.active_connections / worker.max_connections,
                    "average_response_time": worker.average_response_time,
                    "error_rate": worker.error_rate,
                    "cpu_usage": worker.cpu_usage,
                    "memory_usage": worker.memory_usage,
                    "weight": worker.weight,
                    "dynamic_weight": worker.dynamic_weight,
                    "capabilities": worker.capabilities,
                    "last_health_check": worker.last_health_check.isoformat()
                }
                for worker in self.workers.values()
            ]
        }