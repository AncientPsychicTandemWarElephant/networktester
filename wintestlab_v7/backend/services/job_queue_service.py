"""
Job Queue Service for WinTestLab v7

Provides priority-based job queue processing, worker management,
and async execution capabilities for CI/CD pipeline orchestration.
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from asyncio import Queue, Event
from sqlalchemy import select, update, delete, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_async_session
from models.cicd_models import JobQueue, PipelineConfig

logger = logging.getLogger(__name__)


class JobQueueService:
    """
    Service for managing priority-based job queue processing
    """
    
    def __init__(self, max_workers: int = 5):
        self.max_workers = max_workers
        self.workers: List[asyncio.Task] = []
        self.worker_queues: List[Queue] = []
        self.is_running = False
        self.shutdown_event = Event()
        self.job_handlers: Dict[str, Callable] = {}
        self.worker_stats = {
            "active_workers": 0,
            "jobs_processed": 0,
            "jobs_failed": 0,
            "last_job_at": None
        }
        
        # Register default job handlers
        self._register_default_handlers()
        
    def _register_default_handlers(self):
        """Register default job type handlers"""
        from services.pipeline_service import pipeline_service
        
        self.job_handlers.update({
            "pipeline_execution": self._handle_pipeline_execution,
            "test_execution": self._handle_test_execution,
            "webhook_processing": self._handle_webhook_processing,
            "health_check": self._handle_health_check,
            "cleanup": self._handle_cleanup
        })
    
    async def start_workers(self):
        """Start background worker processes"""
        if self.is_running:
            logger.warning("Job queue workers already running")
            return
        
        self.is_running = True
        self.shutdown_event.clear()
        
        # Create worker queues
        self.worker_queues = [Queue() for _ in range(self.max_workers)]
        
        # Start worker tasks
        for i in range(self.max_workers):
            worker_task = asyncio.create_task(
                self._worker_loop(worker_id=f"worker-{i+1}", queue_index=i)
            )
            self.workers.append(worker_task)
        
        # Start job dispatcher
        dispatcher_task = asyncio.create_task(self._job_dispatcher_loop())
        self.workers.append(dispatcher_task)
        
        logger.info(f"Started {self.max_workers} job queue workers")
    
    async def stop_workers(self):
        """Stop background worker processes"""
        if not self.is_running:
            logger.warning("Job queue workers not running")
            return
        
        self.is_running = False
        self.shutdown_event.set()
        
        # Cancel all worker tasks
        for worker in self.workers:
            worker.cancel()
        
        # Wait for workers to complete
        await asyncio.gather(*self.workers, return_exceptions=True)
        
        self.workers.clear()
        self.worker_queues.clear()
        
        logger.info("Stopped job queue workers")
    
    async def add_job(
        self,
        job_type: str,
        job_name: str,
        job_data: Dict[str, Any],
        priority: int = 5,
        scheduled_time: Optional[datetime] = None,
        pipeline_config_id: Optional[int] = None,
        max_attempts: int = 3
    ) -> Dict[str, Any]:
        """Add a new job to the queue"""
        
        if priority < 1 or priority > 10:
            raise ValueError("Priority must be between 1 (highest) and 10 (lowest)")
        
        async with get_async_session() as session:
            job = JobQueue(
                job_type=job_type,
                job_name=job_name,
                job_data=job_data,
                priority=priority,
                scheduled_time=scheduled_time or datetime.utcnow(),
                pipeline_config_id=pipeline_config_id,
                max_attempts=max_attempts,
                status="pending"
            )
            
            session.add(job)
            await session.commit()
            await session.refresh(job)
            
            logger.info(f"Added job to queue: {job_name} (ID: {job.id}, Priority: {priority})")
            
            return {
                "id": job.id,
                "job_type": job_type,
                "job_name": job_name,
                "priority": priority,
                "status": "pending",
                "created_at": job.created_at.isoformat()
            }
    
    async def get_queue_status(self) -> Dict[str, Any]:
        """Get current queue status and statistics"""
        
        async with get_async_session() as session:
            # Count jobs by status
            pending_count = await session.scalar(
                select(func.count()).select_from(JobQueue)
                .where(JobQueue.status == "pending")
            )
            
            running_count = await session.scalar(
                select(func.count()).select_from(JobQueue)
                .where(JobQueue.status == "running")
            )
            
            completed_count = await session.scalar(
                select(func.count()).select_from(JobQueue)
                .where(
                    and_(
                        JobQueue.status == "completed",
                        JobQueue.completed_at > datetime.utcnow() - timedelta(hours=24)
                    )
                )
            )
            
            failed_count = await session.scalar(
                select(func.count()).select_from(JobQueue)
                .where(
                    and_(
                        JobQueue.status == "failed",
                        JobQueue.completed_at > datetime.utcnow() - timedelta(hours=24)
                    )
                )
            )
            
            # Get oldest pending job
            oldest_pending = await session.execute(
                select(JobQueue.created_at)
                .where(JobQueue.status == "pending")
                .order_by(JobQueue.created_at)
                .limit(1)
            )
            oldest_pending_time = oldest_pending.scalar_one_or_none()
            
            return {
                "queue_depth": {
                    "pending": pending_count or 0,
                    "running": running_count or 0,
                    "completed_24h": completed_count or 0,
                    "failed_24h": failed_count or 0
                },
                "workers": {
                    "total": self.max_workers,
                    "active": self.worker_stats["active_workers"],
                    "running": self.is_running
                },
                "statistics": {
                    "jobs_processed": self.worker_stats["jobs_processed"],
                    "jobs_failed": self.worker_stats["jobs_failed"],
                    "last_job_at": self.worker_stats["last_job_at"],
                    "oldest_pending": oldest_pending_time.isoformat() if oldest_pending_time else None
                }
            }
    
    async def get_jobs(
        self,
        status: Optional[str] = None,
        job_type: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get jobs with optional filtering"""
        
        async with get_async_session() as session:
            query = select(JobQueue)
            
            if status:
                query = query.where(JobQueue.status == status)
            
            if job_type:
                query = query.where(JobQueue.job_type == job_type)
            
            query = query.order_by(
                JobQueue.priority.asc(),
                JobQueue.created_at.asc()
            ).limit(limit)
            
            result = await session.execute(query)
            jobs = result.scalars().all()
            
            return [
                {
                    "id": job.id,
                    "job_type": job.job_type,
                    "job_name": job.job_name,
                    "priority": job.priority,
                    "status": job.status,
                    "scheduled_time": job.scheduled_time.isoformat() if job.scheduled_time else None,
                    "started_at": job.started_at.isoformat() if job.started_at else None,
                    "completed_at": job.completed_at.isoformat() if job.completed_at else None,
                    "attempts": job.attempts,
                    "max_attempts": job.max_attempts,
                    "progress_percentage": job.progress_percentage,
                    "current_step": job.current_step,
                    "worker_id": job.worker_id,
                    "last_error": job.last_error,
                    "created_at": job.created_at.isoformat()
                }
                for job in jobs
            ]
    
    async def cancel_job(self, job_id: int) -> Dict[str, Any]:
        """Cancel a pending job"""
        
        async with get_async_session() as session:
            result = await session.execute(
                select(JobQueue).where(JobQueue.id == job_id)
            )
            job = result.scalar_one_or_none()
            
            if not job:
                raise ValueError(f"Job {job_id} not found")
            
            if job.status not in ["pending", "running"]:
                raise ValueError(f"Cannot cancel job in status: {job.status}")
            
            await session.execute(
                update(JobQueue)
                .where(JobQueue.id == job_id)
                .values(
                    status="cancelled",
                    completed_at=datetime.utcnow()
                )
            )
            await session.commit()
            
            logger.info(f"Cancelled job: {job.job_name} (ID: {job_id})")
            
            return {
                "id": job_id,
                "status": "cancelled",
                "cancelled_at": datetime.utcnow().isoformat()
            }
    
    async def retry_job(self, job_id: int) -> Dict[str, Any]:
        """Retry a failed job"""
        
        async with get_async_session() as session:
            result = await session.execute(
                select(JobQueue).where(JobQueue.id == job_id)
            )
            job = result.scalar_one_or_none()
            
            if not job:
                raise ValueError(f"Job {job_id} not found")
            
            if job.status != "failed":
                raise ValueError(f"Cannot retry job in status: {job.status}")
            
            if job.attempts >= job.max_attempts:
                raise ValueError(f"Job has exceeded maximum retry attempts")
            
            await session.execute(
                update(JobQueue)
                .where(JobQueue.id == job_id)
                .values(
                    status="pending",
                    started_at=None,
                    completed_at=None,
                    worker_id=None,
                    last_error=None,
                    progress_percentage=None,
                    current_step=None
                )
            )
            await session.commit()
            
            logger.info(f"Retrying job: {job.job_name} (ID: {job_id})")
            
            return {
                "id": job_id,
                "status": "pending",
                "retried_at": datetime.utcnow().isoformat()
            }
    
    async def update_job_progress(
        self,
        job_id: int,
        progress_percentage: int,
        current_step: Optional[str] = None
    ):
        """Update job progress"""
        
        async with get_async_session() as session:
            await session.execute(
                update(JobQueue)
                .where(JobQueue.id == job_id)
                .values(
                    progress_percentage=progress_percentage,
                    current_step=current_step,
                    updated_at=datetime.utcnow()
                )
            )
            await session.commit()
    
    async def _job_dispatcher_loop(self):
        """Main job dispatcher loop"""
        logger.info("Job dispatcher started")
        
        while self.is_running:
            try:
                # Get next batch of jobs to process
                jobs = await self._get_next_jobs()
                
                if jobs:
                    # Distribute jobs to worker queues
                    for job in jobs:
                        # Find least busy worker queue
                        queue_index = min(
                            range(len(self.worker_queues)),
                            key=lambda i: self.worker_queues[i].qsize()
                        )
                        
                        # Add job to worker queue
                        await self.worker_queues[queue_index].put(job)
                        
                        # Mark job as assigned
                        await self._mark_job_assigned(job.id)
                
                # Wait before next iteration
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"Error in job dispatcher: {e}")
                await asyncio.sleep(5)
        
        logger.info("Job dispatcher stopped")
    
    async def _worker_loop(self, worker_id: str, queue_index: int):
        """Individual worker loop"""
        logger.info(f"Worker {worker_id} started")
        
        while self.is_running:
            try:
                # Wait for job with timeout
                try:
                    job = await asyncio.wait_for(
                        self.worker_queues[queue_index].get(),
                        timeout=1.0
                    )
                except asyncio.TimeoutError:
                    continue
                
                # Process the job
                await self._process_job(job, worker_id)
                
            except Exception as e:
                logger.error(f"Error in worker {worker_id}: {e}")
                await asyncio.sleep(1)
        
        logger.info(f"Worker {worker_id} stopped")
    
    async def _get_next_jobs(self, batch_size: int = 10) -> List[JobQueue]:
        """Get next batch of jobs to process"""
        
        async with get_async_session() as session:
            # Get pending jobs that are ready to run
            result = await session.execute(
                select(JobQueue)
                .where(
                    and_(
                        JobQueue.status == "pending",
                        JobQueue.scheduled_time <= datetime.utcnow()
                    )
                )
                .order_by(
                    JobQueue.priority.asc(),
                    JobQueue.created_at.asc()
                )
                .limit(batch_size)
            )
            
            return result.scalars().all()
    
    async def _mark_job_assigned(self, job_id: int):
        """Mark job as assigned to worker"""
        
        async with get_async_session() as session:
            await session.execute(
                update(JobQueue)
                .where(JobQueue.id == job_id)
                .values(status="running")
            )
            await session.commit()
    
    async def _process_job(self, job: JobQueue, worker_id: str):
        """Process individual job"""
        
        start_time = datetime.utcnow()
        
        async with get_async_session() as session:
            try:
                # Update job status
                await session.execute(
                    update(JobQueue)
                    .where(JobQueue.id == job.id)
                    .values(
                        status="running",
                        started_at=start_time,
                        worker_id=worker_id,
                        attempts=JobQueue.attempts + 1
                    )
                )
                await session.commit()
                
                self.worker_stats["active_workers"] += 1
                
                logger.info(f"Worker {worker_id} processing job: {job.job_name} (ID: {job.id})")
                
                # Get job handler
                handler = self.job_handlers.get(job.job_type)
                if not handler:
                    raise ValueError(f"No handler found for job type: {job.job_type}")
                
                # Execute job
                await handler(job)
                
                # Mark job as completed
                await session.execute(
                    update(JobQueue)
                    .where(JobQueue.id == job.id)
                    .values(
                        status="completed",
                        completed_at=datetime.utcnow(),
                        progress_percentage=100
                    )
                )
                await session.commit()
                
                self.worker_stats["jobs_processed"] += 1
                self.worker_stats["last_job_at"] = datetime.utcnow().isoformat()
                
                logger.info(f"Job completed: {job.job_name} (ID: {job.id})")
                
            except Exception as e:
                # Mark job as failed
                error_message = str(e)
                
                # Check if we should retry
                should_retry = job.attempts < job.max_attempts
                
                await session.execute(
                    update(JobQueue)
                    .where(JobQueue.id == job.id)
                    .values(
                        status="retrying" if should_retry else "failed",
                        completed_at=None if should_retry else datetime.utcnow(),
                        last_error=error_message
                    )
                )
                await session.commit()
                
                self.worker_stats["jobs_failed"] += 1
                
                if should_retry:
                    # Schedule retry with exponential backoff
                    retry_delay = min(300, 30 * (2 ** (job.attempts - 1)))  # Max 5 minutes
                    retry_time = datetime.utcnow() + timedelta(seconds=retry_delay)
                    
                    await session.execute(
                        update(JobQueue)
                        .where(JobQueue.id == job.id)
                        .values(
                            status="pending",
                            scheduled_time=retry_time,
                            worker_id=None
                        )
                    )
                    await session.commit()
                    
                    logger.warning(f"Job will retry in {retry_delay}s: {job.job_name} (ID: {job.id}) - {error_message}")
                else:
                    logger.error(f"Job failed permanently: {job.job_name} (ID: {job.id}) - {error_message}")
                
            finally:
                self.worker_stats["active_workers"] = max(0, self.worker_stats["active_workers"] - 1)
    
    # Job handler methods
    async def _handle_pipeline_execution(self, job: JobQueue):
        """Handle pipeline execution job"""
        from services.pipeline_service import pipeline_service
        
        execution_id = job.job_data.get("pipeline_execution_id")
        if not execution_id:
            raise ValueError("Missing pipeline_execution_id in job data")
        
        # Update progress
        await self.update_job_progress(job.id, 10, "Starting pipeline execution")
        
        # Execute pipeline
        result = await pipeline_service.execute_pipeline(execution_id)
        
        # Update progress
        await self.update_job_progress(job.id, 100, "Pipeline execution completed")
        
        return result
    
    async def _handle_test_execution(self, job: JobQueue):
        """Handle test execution job"""
        from services.test_execution_service import test_execution_service
        
        test_suite = job.job_data.get("test_suite")
        environment = job.job_data.get("environment", "default")
        parameters = job.job_data.get("parameters", {})
        
        # Update progress
        await self.update_job_progress(job.id, 10, "Starting test execution")
        
        # Execute tests
        result = await test_execution_service.execute_test_suite(
            test_suite=test_suite,
            environment=environment,
            parameters=parameters
        )
        
        # Update progress
        await self.update_job_progress(job.id, 100, "Test execution completed")
        
        return result
    
    async def _handle_webhook_processing(self, job: JobQueue):
        """Handle webhook processing job"""
        from services.cicd_integration_service import cicd_integration_service
        
        webhook_event_id = job.job_data.get("webhook_event_id")
        if not webhook_event_id:
            raise ValueError("Missing webhook_event_id in job data")
        
        # Update progress
        await self.update_job_progress(job.id, 10, "Processing webhook event")
        
        # Process webhook
        await cicd_integration_service._process_webhook_async(webhook_event_id)
        
        # Update progress
        await self.update_job_progress(job.id, 100, "Webhook processing completed")
    
    async def _handle_health_check(self, job: JobQueue):
        """Handle health check job"""
        from services.cicd_integration_service import cicd_integration_service
        
        platform_id = job.job_data.get("platform_id")
        if not platform_id:
            raise ValueError("Missing platform_id in job data")
        
        # Update progress
        await self.update_job_progress(job.id, 50, "Checking platform health")
        
        # Perform health check
        health_status = await cicd_integration_service.check_platform_health(platform_id)
        
        # Update progress
        await self.update_job_progress(job.id, 100, f"Health check completed: {health_status}")
        
        return {"health_status": health_status}
    
    async def _handle_cleanup(self, job: JobQueue):
        """Handle cleanup job"""
        cleanup_type = job.job_data.get("cleanup_type")
        
        # Update progress
        await self.update_job_progress(job.id, 10, f"Starting cleanup: {cleanup_type}")
        
        if cleanup_type == "old_jobs":
            await self._cleanup_old_jobs()
        elif cleanup_type == "failed_jobs":
            await self._cleanup_failed_jobs()
        elif cleanup_type == "artifacts":
            await self._cleanup_old_artifacts()
        else:
            raise ValueError(f"Unknown cleanup type: {cleanup_type}")
        
        # Update progress
        await self.update_job_progress(job.id, 100, "Cleanup completed")
    
    async def _cleanup_old_jobs(self):
        """Clean up old completed jobs"""
        async with get_async_session() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=30)
            
            await session.execute(
                delete(JobQueue).where(
                    and_(
                        JobQueue.status.in_(["completed", "cancelled"]),
                        JobQueue.completed_at < cutoff_date
                    )
                )
            )
            await session.commit()
            
            logger.info("Cleaned up old completed jobs")
    
    async def _cleanup_failed_jobs(self):
        """Clean up old failed jobs"""
        async with get_async_session() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=7)
            
            await session.execute(
                delete(JobQueue).where(
                    and_(
                        JobQueue.status == "failed",
                        JobQueue.completed_at < cutoff_date
                    )
                )
            )
            await session.commit()
            
            logger.info("Cleaned up old failed jobs")
    
    async def _cleanup_old_artifacts(self):
        """Clean up old build artifacts"""
        from services.artifact_service import artifact_service
        
        await artifact_service.cleanup_expired_artifacts()
        logger.info("Cleaned up old artifacts")


# Create service instance
job_queue_service = JobQueueService()