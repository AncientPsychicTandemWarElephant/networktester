"""
WinTestLab v7.0 - Scheduler Service
Background service for scheduled tasks and reports
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import json

from ..database.database_manager import DatabaseManager
from .report_generator import ReportGenerator
from .metrics_service import MetricsService

logger = logging.getLogger(__name__)

class SchedulerService:
    """Service for managing scheduled tasks"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.report_generator = ReportGenerator(db_manager)
        self.metrics_service = MetricsService(db_manager)
        self.running = False
        self._tasks: Dict[str, asyncio.Task] = {}
    
    async def start(self):
        """Start the scheduler service"""
        if self.running:
            return
            
        self.running = True
        logger.info("Starting scheduler service")
        
        # Start main scheduler loop
        self._tasks['main_scheduler'] = asyncio.create_task(self._scheduler_loop())
        
        # Start metrics collection
        self._tasks['metrics_collector'] = asyncio.create_task(self.metrics_service.start_collection())
    
    async def stop(self):
        """Stop the scheduler service"""
        if not self.running:
            return
            
        self.running = False
        logger.info("Stopping scheduler service")
        
        # Stop metrics collection
        await self.metrics_service.stop_collection()
        
        # Cancel all tasks
        for task_name, task in self._tasks.items():
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    logger.debug(f"Task {task_name} cancelled")
        
        self._tasks.clear()
    
    async def _scheduler_loop(self):
        """Main scheduler loop"""
        while self.running:
            try:
                await self._process_scheduled_tasks()
                await asyncio.sleep(60)  # Check every minute
            except asyncio.CancelledError:
                logger.info("Scheduler loop cancelled")
                break
            except Exception as e:
                logger.error(f"Error in scheduler loop: {str(e)}")
                await asyncio.sleep(60)  # Continue after error
    
    async def _process_scheduled_tasks(self):
        """Process all scheduled tasks"""
        try:
            # Process scheduled reports
            await self._process_scheduled_reports()
            
            # Process other scheduled tasks if needed
            # await self._process_other_tasks()
            
        except Exception as e:
            logger.error(f"Error processing scheduled tasks: {str(e)}")
    
    async def _process_scheduled_reports(self):
        """Process scheduled reports"""
        try:
            # Generate scheduled reports
            results = await self.report_generator.generate_scheduled_reports()
            
            if results:
                logger.info(f"Processed {len(results)} scheduled reports")
                
                # Log any failures
                failed_reports = [r for r in results if r['status'] == 'error']
                if failed_reports:
                    logger.warning(f"{len(failed_reports)} scheduled reports failed")
                    for failed in failed_reports:
                        logger.error(f"Report {failed['report_id']} failed: {failed.get('error', 'Unknown error')}")
            
        except Exception as e:
            logger.error(f"Error processing scheduled reports: {str(e)}")
    
    async def schedule_report(self, report_id: int, cron_expression: str, 
                            enabled: bool = True) -> bool:
        """Schedule a report for automatic generation"""
        try:
            async with self.db_manager.get_connection() as conn:
                # Calculate next execution time (simplified - would use proper cron parsing)
                next_execution = self._calculate_next_execution(cron_expression)
                
                await conn.execute("""
                    UPDATE reports SET
                        is_scheduled = 1,
                        schedule_expression = ?,
                        schedule_enabled = ?,
                        next_execution = ?,
                        updated_at = ?
                    WHERE id = ?
                """, (
                    cron_expression,
                    1 if enabled else 0,
                    next_execution,
                    datetime.now(),
                    report_id
                ))
                
                await conn.commit()
                logger.info(f"Report {report_id} scheduled with expression: {cron_expression}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to schedule report {report_id}: {str(e)}")
            return False
    
    async def unschedule_report(self, report_id: int) -> bool:
        """Remove report from scheduled execution"""
        try:
            async with self.db_manager.get_connection() as conn:
                await conn.execute("""
                    UPDATE reports SET
                        is_scheduled = 0,
                        schedule_enabled = 0,
                        next_execution = NULL,
                        updated_at = ?
                    WHERE id = ?
                """, (datetime.now(), report_id))
                
                await conn.commit()
                logger.info(f"Report {report_id} unscheduled")
                return True
                
        except Exception as e:
            logger.error(f"Failed to unschedule report {report_id}: {str(e)}")
            return False
    
    async def get_scheduled_reports(self) -> List[Dict[str, Any]]:
        """Get list of all scheduled reports"""
        try:
            async with self.db_manager.get_connection() as conn:
                cursor = await conn.execute("""
                    SELECT 
                        id, name, description, schedule_expression,
                        schedule_enabled, next_execution, last_execution,
                        execution_count, success_rate
                    FROM reports 
                    WHERE is_scheduled = 1
                    ORDER BY next_execution ASC
                """)
                
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Failed to get scheduled reports: {str(e)}")
            return []
    
    async def execute_report_now(self, report_id: int, user_id: int) -> Dict[str, Any]:
        """Execute a scheduled report immediately"""
        try:
            result = await self.report_generator.generate_report(report_id)
            
            # Log the manual execution
            async with self.db_manager.get_connection() as conn:
                await conn.execute("""
                    UPDATE reports SET
                        last_executed_by = ?,
                        updated_at = ?
                    WHERE id = ?
                """, (user_id, datetime.now(), report_id))
                await conn.commit()
            
            logger.info(f"Report {report_id} executed manually by user {user_id}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to execute report {report_id} manually: {str(e)}")
            raise
    
    def _calculate_next_execution(self, cron_expression: str) -> datetime:
        """Calculate next execution time from cron expression (simplified)"""
        # This is a simplified implementation
        # In production, you'd use a proper cron parsing library like croniter
        
        now = datetime.now()
        
        # Simple patterns
        if cron_expression == '@daily' or cron_expression == '0 0 * * *':
            # Daily at midnight
            next_run = now.replace(hour=0, minute=0, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(days=1)
            return next_run
            
        elif cron_expression == '@hourly' or cron_expression == '0 * * * *':
            # Every hour
            next_run = now.replace(minute=0, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(hours=1)
            return next_run
            
        elif cron_expression == '@weekly' or cron_expression == '0 0 * * 0':
            # Weekly on Sunday
            days_until_sunday = (6 - now.weekday()) % 7
            if days_until_sunday == 0 and now.hour >= 0:
                days_until_sunday = 7
            next_run = now + timedelta(days=days_until_sunday)
            next_run = next_run.replace(hour=0, minute=0, second=0, microsecond=0)
            return next_run
            
        else:
            # Default to daily
            logger.warning(f"Unsupported cron expression '{cron_expression}', defaulting to daily")
            next_run = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
            return next_run
    
    async def cleanup_old_export_jobs(self, days_to_keep: int = 7):
        """Clean up old export job records and files"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            async with self.db_manager.get_connection() as conn:
                # Get old export jobs
                cursor = await conn.execute("""
                    SELECT job_id, file_path FROM export_jobs
                    WHERE created_at < ? AND status = 'completed'
                """, (cutoff_date,))
                
                old_jobs = await cursor.fetchall()
                
                # Delete old files
                import os
                for job in old_jobs:
                    file_path = job['file_path']
                    if file_path and os.path.exists(file_path):
                        try:
                            os.remove(file_path)
                            logger.debug(f"Deleted export file: {file_path}")
                        except Exception as e:
                            logger.warning(f"Failed to delete export file {file_path}: {str(e)}")
                
                # Delete old records
                await conn.execute("""
                    DELETE FROM export_jobs 
                    WHERE created_at < ? AND status = 'completed'
                """, (cutoff_date,))
                
                await conn.commit()
                
                if old_jobs:
                    logger.info(f"Cleaned up {len(old_jobs)} old export jobs")
                
        except Exception as e:
            logger.error(f"Failed to cleanup old export jobs: {str(e)}")
    
    async def get_service_status(self) -> Dict[str, Any]:
        """Get current service status"""
        return {
            'running': self.running,
            'active_tasks': len(self._tasks),
            'tasks': {
                name: {
                    'running': not task.done(),
                    'cancelled': task.cancelled() if task.done() else False
                }
                for name, task in self._tasks.items()
            },
            'uptime': 'unknown',  # Would track actual uptime
            'last_scheduled_run': 'unknown'  # Would track last execution
        }