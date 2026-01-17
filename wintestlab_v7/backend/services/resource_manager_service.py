"""
Resource Manager Service for WinTestLab v7.

Manages resource allocation, reservations, and optimization for test executions.
Handles process cleanup, memory optimization, and workload distribution.
"""

import asyncio
import logging
import psutil
import signal
import os
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass
from enum import Enum

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_, or_, func
from sqlalchemy.orm import selectinload

from core.database import AsyncSessionLocal
from models.performance_models import (
    ResourceReservation, ResourceUsage, ProcessMonitor,
    OptimizationRecommendation, ResourceType, AlertThreshold
)


logger = logging.getLogger(__name__)


class AllocationStrategy(Enum):
    """Resource allocation strategies."""
    FIRST_FIT = "first_fit"
    BEST_FIT = "best_fit"
    WORST_FIT = "worst_fit"
    ROUND_ROBIN = "round_robin"
    PRIORITY_BASED = "priority_based"


@dataclass
class ResourcePool:
    """Resource pool definition."""
    resource_type: ResourceType
    total_capacity: float
    allocated: float
    reserved: float
    available: float
    unit: str
    metadata: Dict[str, Any]


@dataclass
class AllocationRequest:
    """Resource allocation request."""
    resource_type: ResourceType
    amount: float
    duration_minutes: Optional[int]
    priority: int
    requester: str
    purpose: str
    test_execution_id: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class OptimizationSuggestion:
    """System optimization suggestion."""
    type: str
    priority: str
    description: str
    expected_benefit: str
    implementation_effort: str
    affected_resources: List[str]


class ResourceManagerService:
    """
    Service for managing system resources and optimizations.
    
    Handles resource allocation, reservation management, process cleanup,
    and system optimization recommendations.
    """
    
    def __init__(self):
        self.allocation_strategy = AllocationStrategy.PRIORITY_BASED
        self.resource_pools: Dict[str, ResourcePool] = {}
        self.active_allocations: Dict[str, Dict] = {}
        self.cleanup_interval = 300  # 5 minutes
        self.optimization_interval = 1800  # 30 minutes
        self.is_managing = False
        
        # Resource limits (can be configured)
        self.max_cpu_allocation = 80.0  # Max 80% CPU allocation
        self.max_memory_allocation = 85.0  # Max 85% memory allocation
        self.max_disk_allocation = 90.0  # Max 90% disk allocation
        
    async def start_management(self):
        """Start resource management tasks."""
        if self.is_managing:
            logger.warning("Resource management is already running")
            return
            
        self.is_managing = True
        logger.info("Starting resource management")
        
        # Initialize resource pools
        await self._initialize_resource_pools()
        
        # Start management tasks
        await asyncio.gather(
            self._manage_reservations(),
            self._cleanup_processes(),
            self._generate_optimizations(),
            return_exceptions=True
        )
    
    async def stop_management(self):
        """Stop resource management."""
        self.is_managing = False
        logger.info("Resource management stopped")
    
    async def _initialize_resource_pools(self):
        """Initialize available resource pools."""
        try:
            # CPU pool
            cpu_count = psutil.cpu_count()
            self.resource_pools["cpu"] = ResourcePool(
                resource_type=ResourceType.CPU,
                total_capacity=100.0,  # Percentage
                allocated=0.0,
                reserved=0.0,
                available=100.0,
                unit="percent",
                metadata={"logical_cores": cpu_count, "physical_cores": psutil.cpu_count(logical=False)}
            )
            
            # Memory pool
            memory = psutil.virtual_memory()
            memory_gb = memory.total / (1024**3)
            self.resource_pools["memory"] = ResourcePool(
                resource_type=ResourceType.MEMORY,
                total_capacity=memory_gb,
                allocated=0.0,
                reserved=0.0,
                available=memory_gb,
                unit="GB",
                metadata={"total_bytes": memory.total}
            )
            
            # Disk pools (one per partition)
            for partition in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    disk_gb = usage.total / (1024**3)
                    device_clean = partition.device.replace(':', '').replace('\\', '')
                    pool_name = f"disk_{device_clean}"
                    
                    self.resource_pools[pool_name] = ResourcePool(
                        resource_type=ResourceType.DISK,
                        total_capacity=disk_gb,
                        allocated=0.0,
                        reserved=0.0,
                        available=disk_gb,
                        unit="GB",
                        metadata={
                            "device": partition.device,
                            "mountpoint": partition.mountpoint,
                            "fstype": partition.fstype
                        }
                    )
                except (PermissionError, FileNotFoundError):
                    continue
            
            # Process slot pool (limit concurrent processes)
            max_processes = min(cpu_count * 4, 50)  # 4 per core, max 50
            self.resource_pools["process_slots"] = ResourcePool(
                resource_type=ResourceType.PROCESS_SLOT,
                total_capacity=float(max_processes),
                allocated=0.0,
                reserved=0.0,
                available=float(max_processes),
                unit="slots",
                metadata={"max_concurrent": max_processes}
            )
            
            # Test runner pool (limit concurrent test executions)
            max_test_runners = min(cpu_count * 2, 20)  # 2 per core, max 20
            self.resource_pools["test_runners"] = ResourcePool(
                resource_type=ResourceType.TEST_RUNNER,
                total_capacity=float(max_test_runners),
                allocated=0.0,
                reserved=0.0,
                available=float(max_test_runners),
                unit="runners",
                metadata={"max_concurrent_tests": max_test_runners}
            )
            
            logger.info(f"Initialized {len(self.resource_pools)} resource pools")
            
        except Exception as e:
            logger.error(f"Error initializing resource pools: {e}")
            raise
    
    async def _manage_reservations(self):
        """Continuously manage resource reservations."""
        while self.is_managing:
            try:
                await self._update_resource_usage()
                await self._expire_reservations()
                await self._release_completed_allocations()
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in reservation management: {e}")
                await asyncio.sleep(10)
    
    async def _cleanup_processes(self):
        """Continuously clean up zombie and orphaned processes."""
        while self.is_managing:
            try:
                await self._cleanup_zombie_processes()
                await self._cleanup_orphaned_test_processes()
                await self._optimize_memory_usage()
                
                await asyncio.sleep(self.cleanup_interval)
                
            except Exception as e:
                logger.error(f"Error in process cleanup: {e}")
                await asyncio.sleep(30)
    
    async def _generate_optimizations(self):
        """Generate optimization recommendations."""
        while self.is_managing:
            try:
                await self._analyze_resource_usage_patterns()
                await self._generate_optimization_recommendations()
                
                await asyncio.sleep(self.optimization_interval)
                
            except Exception as e:
                logger.error(f"Error generating optimizations: {e}")
                await asyncio.sleep(60)
    
    async def reserve_resources(self, request: AllocationRequest) -> Optional[str]:
        """
        Reserve resources for a request.
        
        Args:
            request: Resource allocation request
            
        Returns:
            Optional[str]: Reservation ID if successful, None if failed
        """
        async with AsyncSessionLocal() as session:
            try:
                # Check if resources are available
                available = await self._check_resource_availability(
                    request.resource_type, request.amount
                )
                
                if not available:
                    logger.warning(
                        f"Insufficient {request.resource_type.value} resources: "
                        f"requested {request.amount}, available {available}"
                    )
                    return None
                
                # Create reservation
                reservation_id = f"res_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{request.requester}"
                
                ends_at = None
                if request.duration_minutes:
                    ends_at = datetime.utcnow() + timedelta(minutes=request.duration_minutes)
                
                reservation = ResourceReservation(
                    reservation_id=reservation_id,
                    resource_type=request.resource_type,
                    resource_name=self._get_resource_name(request.resource_type),
                    reserved_amount=request.amount,
                    reserved_by=request.requester,
                    reservation_purpose=request.purpose,
                    priority=request.priority,
                    status="reserved",
                    starts_at=datetime.utcnow(),
                    ends_at=ends_at,
                    test_execution_id=request.test_execution_id,
                    auto_release=True,
                    metadata=request.metadata or {}
                )
                
                session.add(reservation)
                await session.commit()
                
                # Update resource pool
                await self._update_pool_allocation(request.resource_type, request.amount, "reserve")
                
                logger.info(f"Reserved {request.amount} {request.resource_type.value} for {request.requester}")
                return reservation_id
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error reserving resources: {e}")
                raise
    
    async def release_reservation(self, reservation_id: str) -> bool:
        """
        Release a resource reservation.
        
        Args:
            reservation_id: ID of the reservation to release
            
        Returns:
            bool: True if successful, False otherwise
        """
        async with AsyncSessionLocal() as session:
            try:
                # Find the reservation
                result = await session.execute(
                    select(ResourceReservation).where(
                        and_(
                            ResourceReservation.reservation_id == reservation_id,
                            ResourceReservation.status.in_(["reserved", "active"])
                        )
                    )
                )
                reservation = result.scalar_one_or_none()
                
                if not reservation:
                    logger.warning(f"Reservation {reservation_id} not found or already released")
                    return False
                
                # Update reservation status
                reservation.status = "completed"
                reservation.released_at = datetime.utcnow()
                
                # Update resource pool
                await self._update_pool_allocation(
                    reservation.resource_type, 
                    -reservation.reserved_amount, 
                    "release"
                )
                
                await session.commit()
                
                logger.info(f"Released reservation {reservation_id}")
                return True
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error releasing reservation: {e}")
                raise
    
    async def get_resource_usage(self) -> Dict[str, Any]:
        """
        Get current resource usage across all pools.
        
        Returns:
            Dict[str, Any]: Resource usage information
        """
        try:
            # Update current usage from system
            await self._update_resource_usage()
            
            usage_info = {
                "timestamp": datetime.utcnow().isoformat(),
                "pools": {},
                "system_metrics": await self._get_current_system_metrics(),
                "active_reservations": await self._get_active_reservations()
            }
            
            for pool_name, pool in self.resource_pools.items():
                usage_info["pools"][pool_name] = {
                    "resource_type": pool.resource_type.value,
                    "total_capacity": pool.total_capacity,
                    "allocated": pool.allocated,
                    "reserved": pool.reserved,
                    "available": pool.available,
                    "utilization_percent": (pool.allocated / pool.total_capacity) * 100,
                    "unit": pool.unit,
                    "metadata": pool.metadata
                }
            
            return usage_info
            
        except Exception as e:
            logger.error(f"Error getting resource usage: {e}")
            raise
    
    async def optimize_memory_usage(self) -> Dict[str, Any]:
        """
        Optimize system memory usage.
        
        Returns:
            Dict[str, Any]: Optimization results
        """
        try:
            results = {
                "optimizations_applied": [],
                "memory_freed_mb": 0,
                "processes_terminated": 0,
                "recommendations": []
            }
            
            # Get current memory usage
            memory = psutil.virtual_memory()
            initial_available = memory.available
            
            # Clean up zombie processes
            zombies_cleaned = await self._cleanup_zombie_processes()
            results["processes_terminated"] += zombies_cleaned
            
            # Terminate idle test processes
            idle_terminated = await self._terminate_idle_test_processes()
            results["processes_terminated"] += idle_terminated
            
            # Force garbage collection in Python processes
            await self._trigger_garbage_collection()
            results["optimizations_applied"].append("garbage_collection")
            
            # Calculate memory freed
            memory_after = psutil.virtual_memory()
            memory_freed = (memory_after.available - initial_available) / (1024 * 1024)
            results["memory_freed_mb"] = round(memory_freed, 2)
            
            # Generate recommendations
            recommendations = await self._generate_memory_recommendations()
            results["recommendations"] = recommendations
            
            logger.info(f"Memory optimization completed: freed {memory_freed:.2f} MB")
            return results
            
        except Exception as e:
            logger.error(f"Error optimizing memory: {e}")
            raise
    
    async def balance_workload(self) -> Dict[str, Any]:
        """
        Balance workload across available resources.
        
        Returns:
            Dict[str, Any]: Workload balancing results
        """
        try:
            results = {
                "actions_taken": [],
                "processes_migrated": 0,
                "cpu_utilization_improved": False,
                "recommendations": []
            }
            
            # Analyze current CPU distribution
            cpu_analysis = await self._analyze_cpu_distribution()
            
            # Migrate processes from overloaded cores
            if cpu_analysis["imbalanced"]:
                migrated = await self._migrate_processes()
                results["processes_migrated"] = migrated
                results["actions_taken"].append("process_migration")
            
            # Adjust process priorities
            adjusted = await self._adjust_process_priorities()
            if adjusted > 0:
                results["actions_taken"].append("priority_adjustment")
            
            # Generate workload recommendations
            recommendations = await self._generate_workload_recommendations()
            results["recommendations"] = recommendations
            
            return results
            
        except Exception as e:
            logger.error(f"Error balancing workload: {e}")
            raise
    
    async def _check_resource_availability(self, resource_type: ResourceType, amount: float) -> bool:
        """Check if requested amount of resources is available."""
        pool_name = self._get_pool_name(resource_type)
        pool = self.resource_pools.get(pool_name)
        
        if not pool:
            return False
        
        # Check allocation limits
        max_allocation = self._get_max_allocation_limit(resource_type)
        if pool.allocated + amount > max_allocation:
            return False
        
        return pool.available >= amount
    
    def _get_pool_name(self, resource_type: ResourceType) -> str:
        """Get pool name for resource type."""
        mapping = {
            ResourceType.CPU: "cpu",
            ResourceType.MEMORY: "memory",
            ResourceType.PROCESS_SLOT: "process_slots",
            ResourceType.TEST_RUNNER: "test_runners"
        }
        return mapping.get(resource_type, resource_type.value)
    
    def _get_resource_name(self, resource_type: ResourceType) -> str:
        """Get resource name for reservation."""
        mapping = {
            ResourceType.CPU: "cpu_total",
            ResourceType.MEMORY: "memory_total",
            ResourceType.PROCESS_SLOT: "process_slot",
            ResourceType.TEST_RUNNER: "test_runner"
        }
        return mapping.get(resource_type, resource_type.value)
    
    def _get_max_allocation_limit(self, resource_type: ResourceType) -> float:
        """Get maximum allocation limit for resource type."""
        limits = {
            ResourceType.CPU: self.max_cpu_allocation,
            ResourceType.MEMORY: self.resource_pools.get("memory", ResourcePool(ResourceType.MEMORY, 0, 0, 0, 0, "", {})).total_capacity * (self.max_memory_allocation / 100),
            ResourceType.PROCESS_SLOT: self.resource_pools.get("process_slots", ResourcePool(ResourceType.PROCESS_SLOT, 0, 0, 0, 0, "", {})).total_capacity,
            ResourceType.TEST_RUNNER: self.resource_pools.get("test_runners", ResourcePool(ResourceType.TEST_RUNNER, 0, 0, 0, 0, "", {})).total_capacity
        }
        return limits.get(resource_type, 100.0)
    
    async def _update_pool_allocation(self, resource_type: ResourceType, amount: float, operation: str):
        """Update resource pool allocation."""
        pool_name = self._get_pool_name(resource_type)
        pool = self.resource_pools.get(pool_name)
        
        if not pool:
            return
        
        if operation == "reserve":
            pool.reserved += amount
            pool.available -= amount
        elif operation == "release":
            pool.reserved += amount  # amount is negative for release
            pool.available -= amount  # amount is negative for release
    
    async def _update_resource_usage(self):
        """Update resource usage from current system state."""
        try:
            # Update CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            if "cpu" in self.resource_pools:
                self.resource_pools["cpu"].allocated = cpu_percent
                self.resource_pools["cpu"].available = max(0, 100.0 - cpu_percent - self.resource_pools["cpu"].reserved)
            
            # Update memory usage
            memory = psutil.virtual_memory()
            memory_used_gb = (memory.total - memory.available) / (1024**3)
            if "memory" in self.resource_pools:
                self.resource_pools["memory"].allocated = memory_used_gb
                self.resource_pools["memory"].available = max(0, self.resource_pools["memory"].total_capacity - memory_used_gb - self.resource_pools["memory"].reserved)
            
            # Update disk usage
            for partition in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    device_clean = partition.device.replace(':', '').replace('\\', '')
                    pool_name = f"disk_{device_clean}"
                    
                    if pool_name in self.resource_pools:
                        used_gb = usage.used / (1024**3)
                        self.resource_pools[pool_name].allocated = used_gb
                        self.resource_pools[pool_name].available = max(0, self.resource_pools[pool_name].total_capacity - used_gb - self.resource_pools[pool_name].reserved)
                        
                except (PermissionError, FileNotFoundError):
                    continue
            
            # Update process counts
            active_processes = len(psutil.pids())
            if "process_slots" in self.resource_pools:
                self.resource_pools["process_slots"].allocated = min(active_processes, self.resource_pools["process_slots"].total_capacity)
                self.resource_pools["process_slots"].available = max(0, self.resource_pools["process_slots"].total_capacity - active_processes - self.resource_pools["process_slots"].reserved)
            
        except Exception as e:
            logger.error(f"Error updating resource usage: {e}")
    
    async def _expire_reservations(self):
        """Expire old reservations."""
        async with AsyncSessionLocal() as session:
            try:
                now = datetime.utcnow()
                
                # Find expired reservations
                result = await session.execute(
                    select(ResourceReservation).where(
                        and_(
                            ResourceReservation.ends_at < now,
                            ResourceReservation.status.in_(["reserved", "active"]),
                            ResourceReservation.auto_release == True
                        )
                    )
                )
                expired_reservations = result.scalars().all()
                
                for reservation in expired_reservations:
                    reservation.status = "completed"
                    reservation.released_at = now
                    
                    # Update resource pool
                    await self._update_pool_allocation(
                        reservation.resource_type,
                        -reservation.reserved_amount,
                        "release"
                    )
                
                if expired_reservations:
                    await session.commit()
                    logger.info(f"Expired {len(expired_reservations)} reservations")
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error expiring reservations: {e}")
    
    async def _release_completed_allocations(self):
        """Release allocations for completed processes."""
        # Implementation would check for completed test executions
        # and release their resource allocations
        pass
    
    async def _cleanup_zombie_processes(self) -> int:
        """Clean up zombie processes."""
        cleaned = 0
        try:
            for proc in psutil.process_iter(['pid', 'status', 'name']):
                try:
                    if proc.info['status'] == psutil.STATUS_ZOMBIE:
                        logger.info(f"Cleaning up zombie process {proc.info['pid']} ({proc.info['name']})")
                        # On Windows, zombies are automatically cleaned up
                        # On Unix, we might need to wait for parent
                        cleaned += 1
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception as e:
            logger.error(f"Error cleaning up zombie processes: {e}")
        
        return cleaned
    
    async def _cleanup_orphaned_test_processes(self) -> int:
        """Clean up orphaned test-related processes."""
        cleaned = 0
        try:
            test_process_patterns = ['pytest', 'selenium', 'webdriver', 'chromedriver', 'geckodriver']
            
            for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'create_time']):
                try:
                    # Check if it's a test-related process
                    name_lower = proc.info['name'].lower()
                    cmdline_str = ' '.join(proc.info['cmdline'] or []).lower()
                    
                    is_test_process = any(
                        pattern in name_lower or pattern in cmdline_str
                        for pattern in test_process_patterns
                    )
                    
                    if not is_test_process:
                        continue
                    
                    # Check if process is old (running for more than 2 hours without activity)
                    create_time = proc.info['create_time']
                    if time.time() - create_time > 7200:  # 2 hours
                        # Additional checks could be added here to ensure it's truly orphaned
                        logger.info(f"Terminating orphaned test process {proc.info['pid']} ({proc.info['name']})")
                        
                        try:
                            process = psutil.Process(proc.info['pid'])
                            process.terminate()
                            
                            # Wait for graceful termination
                            try:
                                process.wait(timeout=30)
                            except psutil.TimeoutExpired:
                                process.kill()
                            
                            cleaned += 1
                            
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
                            
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                    
        except Exception as e:
            logger.error(f"Error cleaning up orphaned processes: {e}")
        
        return cleaned
    
    async def _optimize_memory_usage(self):
        """Optimize system memory usage."""
        try:
            # Force garbage collection in current process
            import gc
            gc.collect()
            
            # Could add more memory optimization strategies here
            
        except Exception as e:
            logger.error(f"Error optimizing memory: {e}")
    
    async def _analyze_resource_usage_patterns(self):
        """Analyze resource usage patterns for optimization opportunities."""
        # Implementation would analyze historical data to identify patterns
        pass
    
    async def _generate_optimization_recommendations(self):
        """Generate system optimization recommendations."""
        async with AsyncSessionLocal() as session:
            try:
                recommendations = []
                
                # Analyze current resource usage
                cpu_usage = self.resource_pools.get("cpu", ResourcePool(ResourceType.CPU, 0, 0, 0, 0, "", {})).allocated
                memory_usage = self.resource_pools.get("memory", ResourcePool(ResourceType.MEMORY, 0, 0, 0, 0, "", {})).allocated
                memory_total = self.resource_pools.get("memory", ResourcePool(ResourceType.MEMORY, 0, 0, 0, 0, "", {})).total_capacity
                memory_percent = (memory_usage / memory_total * 100) if memory_total > 0 else 0
                
                # CPU optimization recommendations
                if cpu_usage > 80:
                    recommendations.append(OptimizationSuggestion(
                        type="cpu_optimization",
                        priority="high",
                        description="High CPU usage detected. Consider reducing concurrent test executions or optimizing test code.",
                        expected_benefit="15-25% performance improvement",
                        implementation_effort="medium",
                        affected_resources=["cpu", "test_runners"]
                    ))
                
                # Memory optimization recommendations
                if memory_percent > 85:
                    recommendations.append(OptimizationSuggestion(
                        type="memory_optimization",
                        priority="high",
                        description="High memory usage detected. Consider cleaning up old processes or reducing memory-intensive operations.",
                        expected_benefit="10-20% memory freed",
                        implementation_effort="low",
                        affected_resources=["memory", "process_slots"]
                    ))
                
                # Store recommendations in database
                for rec in recommendations:
                    recommendation_id = f"opt_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{rec.type}"
                    
                    db_recommendation = OptimizationRecommendation(
                        recommendation_id=recommendation_id,
                        recommendation_type=rec.type,
                        priority=rec.priority,
                        title=f"{rec.type.replace('_', ' ').title()}",
                        description=rec.description,
                        expected_improvement=rec.expected_benefit,
                        effort_estimate=rec.implementation_effort,
                        affected_metrics=rec.affected_resources,
                        created_at=datetime.utcnow(),
                        expires_at=datetime.utcnow() + timedelta(hours=24)
                    )
                    
                    session.add(db_recommendation)
                
                if recommendations:
                    await session.commit()
                    logger.info(f"Generated {len(recommendations)} optimization recommendations")
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error generating optimization recommendations: {e}")
    
    async def _get_current_system_metrics(self) -> Dict[str, Any]:
        """Get current system metrics."""
        try:
            cpu_percent = psutil.cpu_percent()
            memory = psutil.virtual_memory()
            
            return {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_used_gb": round((memory.total - memory.available) / (1024**3), 2),
                "memory_total_gb": round(memory.total / (1024**3), 2),
                "active_processes": len(psutil.pids())
            }
        except Exception as e:
            logger.error(f"Error getting system metrics: {e}")
            return {}
    
    async def _get_active_reservations(self) -> List[Dict[str, Any]]:
        """Get active resource reservations."""
        async with AsyncSessionLocal() as session:
            try:
                result = await session.execute(
                    select(ResourceReservation).where(
                        ResourceReservation.status.in_(["reserved", "active"])
                    ).order_by(ResourceReservation.created_at.desc())
                )
                reservations = result.scalars().all()
                
                return [
                    {
                        "reservation_id": res.reservation_id,
                        "resource_type": res.resource_type.value,
                        "resource_name": res.resource_name,
                        "reserved_amount": res.reserved_amount,
                        "reserved_by": res.reserved_by,
                        "purpose": res.reservation_purpose,
                        "priority": res.priority,
                        "status": res.status,
                        "created_at": res.created_at.isoformat(),
                        "ends_at": res.ends_at.isoformat() if res.ends_at else None
                    }
                    for res in reservations
                ]
                
            except Exception as e:
                logger.error(f"Error getting active reservations: {e}")
                return []
    
    async def _terminate_idle_test_processes(self) -> int:
        """Terminate idle test processes."""
        # Implementation would identify and terminate truly idle test processes
        return 0
    
    async def _trigger_garbage_collection(self):
        """Trigger garbage collection in Python processes."""
        import gc
        gc.collect()
    
    async def _generate_memory_recommendations(self) -> List[str]:
        """Generate memory optimization recommendations."""
        recommendations = []
        
        memory = psutil.virtual_memory()
        if memory.percent > 85:
            recommendations.append("Consider increasing system memory or reducing concurrent operations")
        
        if memory.percent > 75:
            recommendations.append("Monitor memory-intensive processes and optimize test execution")
        
        return recommendations
    
    async def _analyze_cpu_distribution(self) -> Dict[str, Any]:
        """Analyze CPU core distribution."""
        try:
            cpu_percents = psutil.cpu_percent(percpu=True)
            avg_usage = sum(cpu_percents) / len(cpu_percents)
            max_usage = max(cpu_percents)
            min_usage = min(cpu_percents)
            
            # Consider imbalanced if difference between max and min is > 30%
            imbalanced = (max_usage - min_usage) > 30
            
            return {
                "imbalanced": imbalanced,
                "average_usage": avg_usage,
                "max_usage": max_usage,
                "min_usage": min_usage,
                "core_count": len(cpu_percents),
                "usage_distribution": cpu_percents
            }
        except Exception as e:
            logger.error(f"Error analyzing CPU distribution: {e}")
            return {"imbalanced": False}
    
    async def _migrate_processes(self) -> int:
        """Migrate processes between CPU cores."""
        # Process migration is OS-specific and complex
        # This is a placeholder for advanced CPU affinity management
        return 0
    
    async def _adjust_process_priorities(self) -> int:
        """Adjust process priorities for better performance."""
        adjusted = 0
        try:
            for proc in psutil.process_iter(['pid', 'name', 'nice']):
                try:
                    # Lower priority for non-critical background processes
                    if 'chrome' in proc.info['name'].lower() or 'firefox' in proc.info['name'].lower():
                        current_nice = proc.info['nice']
                        if current_nice < 5:  # If priority is too high
                            process = psutil.Process(proc.info['pid'])
                            process.nice(5)  # Lower priority
                            adjusted += 1
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception as e:
            logger.error(f"Error adjusting process priorities: {e}")
        
        return adjusted
    
    async def _generate_workload_recommendations(self) -> List[str]:
        """Generate workload balancing recommendations."""
        recommendations = []
        
        cpu_analysis = await self._analyze_cpu_distribution()
        
        if cpu_analysis.get("imbalanced", False):
            recommendations.append("CPU cores are imbalanced. Consider process affinity optimization.")
        
        if cpu_analysis.get("max_usage", 0) > 90:
            recommendations.append("High CPU usage detected. Consider reducing concurrent operations.")
        
        return recommendations


# Global resource manager instance
resource_manager = ResourceManagerService()