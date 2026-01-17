"""
Pipeline Service for WinTestLab v7

Manages pipeline configurations, execution orchestration, and integration 
with CI/CD platforms for automated testing workflows.
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from sqlalchemy import select, update, delete, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_async_session
from models.cicd_models import (
    PipelineConfig, PipelineExecution, TestExecutionJob, CICDPlatform
)
from services.job_queue_service import job_queue_service
from services.test_execution_service import test_execution_service

logger = logging.getLogger(__name__)


class PipelineService:
    """
    Service for managing CI/CD pipeline configurations and executions
    """
    
    def __init__(self):
        self.supported_pipeline_types = {
            'test_automation', 'build', 'deploy', 'security_scan', 
            'performance_test', 'custom'
        }
        self.supported_trigger_events = {
            'push', 'pull_request', 'schedule', 'manual', 'webhook', 'api'
        }
        
    async def create_pipeline_config(
        self,
        platform_id: int,
        name: str,
        display_name: str,
        pipeline_type: str,
        config_data: Dict[str, Any],
        **kwargs
    ) -> Dict[str, Any]:
        """Create a new pipeline configuration"""
        
        if pipeline_type not in self.supported_pipeline_types:
            raise ValueError(f"Unsupported pipeline type: {pipeline_type}")
        
        async with get_async_session() as session:
            # Verify platform exists
            platform_result = await session.execute(
                select(CICDPlatform).where(CICDPlatform.id == platform_id)
            )
            if not platform_result.scalar_one_or_none():
                raise ValueError(f"Platform {platform_id} not found")
            
            # Check for duplicate names within platform
            existing = await session.execute(
                select(PipelineConfig).where(
                    and_(
                        PipelineConfig.platform_id == platform_id,
                        PipelineConfig.name == name
                    )
                )
            )
            if existing.scalar_one_or_none():
                raise ValueError(f"Pipeline '{name}' already exists for this platform")
            
            # Validate trigger events
            trigger_events = kwargs.get('trigger_events', [])
            invalid_events = set(trigger_events) - self.supported_trigger_events
            if invalid_events:
                raise ValueError(f"Unsupported trigger events: {invalid_events}")
            
            # Create pipeline configuration
            pipeline_config = PipelineConfig(
                platform_id=platform_id,
                name=name,
                display_name=display_name,
                description=kwargs.get('description'),
                pipeline_type=pipeline_type,
                config_data=config_data,
                environment_variables=kwargs.get('environment_variables', {}),
                trigger_events=trigger_events,
                trigger_branches=kwargs.get('trigger_branches', []),
                trigger_paths=kwargs.get('trigger_paths'),
                parallel_execution=kwargs.get('parallel_execution', False),
                max_parallel_jobs=kwargs.get('max_parallel_jobs', 1),
                timeout_minutes=kwargs.get('timeout_minutes', 60),
                retry_attempts=kwargs.get('retry_attempts', 0),
                quality_gates=kwargs.get('quality_gates', {}),
                notification_settings=kwargs.get('notification_settings', {}),
                is_active=kwargs.get('is_active', True),
                created_by=kwargs.get('created_by')
            )
            
            session.add(pipeline_config)
            await session.commit()
            await session.refresh(pipeline_config)
            
            logger.info(f"Created pipeline config: {name} (ID: {pipeline_config.id})")
            
            return {
                "id": pipeline_config.id,
                "name": pipeline_config.name,
                "display_name": pipeline_config.display_name,
                "pipeline_type": pipeline_config.pipeline_type,
                "platform_id": pipeline_config.platform_id,
                "is_active": pipeline_config.is_active,
                "created_at": pipeline_config.created_at.isoformat()
            }
    
    async def get_pipeline_configs(
        self,
        platform_id: Optional[int] = None,
        pipeline_type: Optional[str] = None,
        active_only: bool = True
    ) -> List[Dict[str, Any]]:
        """Get pipeline configurations with optional filtering"""
        
        async with get_async_session() as session:
            query = select(PipelineConfig).join(CICDPlatform)
            
            if platform_id:
                query = query.where(PipelineConfig.platform_id == platform_id)
            
            if pipeline_type:
                query = query.where(PipelineConfig.pipeline_type == pipeline_type)
            
            if active_only:
                query = query.where(PipelineConfig.is_active == True)
            
            query = query.order_by(PipelineConfig.name)
            
            result = await session.execute(query)
            configs = result.scalars().all()
            
            return [
                {
                    "id": config.id,
                    "platform_id": config.platform_id,
                    "platform_name": config.platform.name if config.platform else None,
                    "name": config.name,
                    "display_name": config.display_name,
                    "description": config.description,
                    "pipeline_type": config.pipeline_type,
                    "trigger_events": config.trigger_events,
                    "trigger_branches": config.trigger_branches,
                    "parallel_execution": config.parallel_execution,
                    "max_parallel_jobs": config.max_parallel_jobs,
                    "timeout_minutes": config.timeout_minutes,
                    "quality_gates": config.quality_gates,
                    "is_active": config.is_active,
                    "last_execution": config.last_execution.isoformat() if config.last_execution else None,
                    "success_rate": config.success_rate,
                    "created_at": config.created_at.isoformat(),
                    "updated_at": config.updated_at.isoformat()
                }
                for config in configs
            ]
    
    async def trigger_pipeline(
        self,
        pipeline_config_id: int,
        trigger_type: str,
        trigger_data: Dict[str, Any],
        **kwargs
    ) -> Dict[str, Any]:
        """Trigger a pipeline execution"""
        
        async with get_async_session() as session:
            # Get pipeline configuration
            result = await session.execute(
                select(PipelineConfig)
                .where(PipelineConfig.id == pipeline_config_id)
            )
            config = result.scalar_one_or_none()
            
            if not config:
                raise ValueError(f"Pipeline config {pipeline_config_id} not found")
            
            if not config.is_active:
                raise ValueError(f"Pipeline config {pipeline_config_id} is not active")
            
            # Generate unique execution ID
            execution_id = str(uuid.uuid4())
            
            # Create pipeline execution record
            execution = PipelineExecution(
                pipeline_config_id=pipeline_config_id,
                execution_id=execution_id,
                external_execution_id=kwargs.get('external_execution_id'),
                trigger_type=trigger_type,
                trigger_data=trigger_data,
                repository_url=trigger_data.get('repository_url'),
                branch=trigger_data.get('branch'),
                commit_hash=trigger_data.get('commit_hash'),
                commit_message=trigger_data.get('commit_message'),
                environment=kwargs.get('environment', 'default'),
                environment_variables=kwargs.get('environment_variables', {}),
                status="pending"
            )
            
            session.add(execution)
            await session.commit()
            await session.refresh(execution)
            
            # Create job queue entry for pipeline execution
            job_data = {
                "pipeline_execution_id": execution.id,
                "pipeline_config_id": pipeline_config_id,
                "trigger_type": trigger_type,
                "trigger_data": trigger_data,
                "environment": execution.environment,
                "config_data": config.config_data
            }
            
            # Determine job priority based on trigger type
            priority = self._get_job_priority(trigger_type, trigger_data)
            
            await job_queue_service.add_job(
                job_type="pipeline_execution",
                job_name=f"Pipeline: {config.display_name} - {execution_id[:8]}",
                job_data=job_data,
                priority=priority,
                pipeline_config_id=pipeline_config_id
            )
            
            logger.info(f"Pipeline execution triggered: {execution_id}")
            
            return {
                "execution_id": execution_id,
                "pipeline_config_id": pipeline_config_id,
                "trigger_type": trigger_type,
                "status": "pending",
                "created_at": execution.created_at.isoformat()
            }
    
    async def trigger_pipelines_for_event(
        self,
        platform_id: int,
        event_type: str,
        event_payload: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Trigger all matching pipelines for a webhook event"""
        
        triggered_pipelines = []
        
        async with get_async_session() as session:
            # Find matching pipeline configurations
            query = select(PipelineConfig).where(
                and_(
                    PipelineConfig.platform_id == platform_id,
                    PipelineConfig.is_active == True,
                    PipelineConfig.trigger_events.contains([event_type])
                )
            )
            
            result = await session.execute(query)
            matching_configs = result.scalars().all()
            
            for config in matching_configs:
                # Check branch matching
                if self._should_trigger_for_branch(config, event_payload):
                    # Check path matching
                    if self._should_trigger_for_paths(config, event_payload):
                        try:
                            execution_result = await self.trigger_pipeline(
                                pipeline_config_id=config.id,
                                trigger_type="webhook",
                                trigger_data={
                                    "event_type": event_type,
                                    "repository_url": event_payload.get("repository", {}).get("clone_url"),
                                    "branch": self._extract_branch(event_payload),
                                    "commit_hash": self._extract_commit_hash(event_payload),
                                    "commit_message": self._extract_commit_message(event_payload),
                                    "webhook_payload": event_payload
                                }
                            )
                            triggered_pipelines.append(execution_result)
                            
                        except Exception as e:
                            logger.error(f"Failed to trigger pipeline {config.name}: {e}")
            
            logger.info(f"Triggered {len(triggered_pipelines)} pipelines for {event_type} event")
            
        return triggered_pipelines
    
    async def execute_pipeline(self, execution_id: str) -> Dict[str, Any]:
        """Execute a pipeline and manage its lifecycle"""
        
        async with get_async_session() as session:
            # Get pipeline execution
            result = await session.execute(
                select(PipelineExecution)
                .where(PipelineExecution.execution_id == execution_id)
            )
            execution = result.scalar_one_or_none()
            
            if not execution:
                raise ValueError(f"Pipeline execution {execution_id} not found")
            
            # Get pipeline configuration
            config_result = await session.execute(
                select(PipelineConfig)
                .where(PipelineConfig.id == execution.pipeline_config_id)
            )
            config = config_result.scalar_one_or_none()
            
            if not config:
                raise ValueError(f"Pipeline config {execution.pipeline_config_id} not found")
            
            try:
                # Update execution status
                await session.execute(
                    update(PipelineExecution)
                    .where(PipelineExecution.id == execution.id)
                    .values(
                        status="running",
                        started_at=datetime.utcnow()
                    )
                )
                await session.commit()
                
                # Execute pipeline steps
                execution_result = await self._execute_pipeline_steps(execution, config)
                
                # Update execution results
                await session.execute(
                    update(PipelineExecution)
                    .where(PipelineExecution.id == execution.id)
                    .values(
                        status="completed" if execution_result["success"] else "failed",
                        completed_at=datetime.utcnow(),
                        duration_seconds=execution_result["duration_seconds"],
                        success=execution_result["success"],
                        test_results=execution_result.get("test_results"),
                        tests_total=execution_result.get("tests_total"),
                        tests_passed=execution_result.get("tests_passed"),
                        tests_failed=execution_result.get("tests_failed"),
                        tests_skipped=execution_result.get("tests_skipped"),
                        coverage_percentage=execution_result.get("coverage_percentage"),
                        error_message=execution_result.get("error_message"),
                        error_details=execution_result.get("error_details")
                    )
                )
                
                # Update pipeline config last execution
                await session.execute(
                    update(PipelineConfig)
                    .where(PipelineConfig.id == config.id)
                    .values(last_execution=datetime.utcnow())
                )
                
                await session.commit()
                
                # Check quality gates
                quality_gate_result = await self._check_quality_gates(execution_result, config.quality_gates)
                
                logger.info(f"Pipeline execution completed: {execution_id} (Success: {execution_result['success']})")
                
                return {
                    "execution_id": execution_id,
                    "status": "completed" if execution_result["success"] else "failed",
                    "success": execution_result["success"],
                    "duration_seconds": execution_result["duration_seconds"],
                    "quality_gate_passed": quality_gate_result["passed"],
                    "test_results": execution_result.get("test_results"),
                    "completed_at": datetime.utcnow().isoformat()
                }
                
            except Exception as e:
                # Update execution with error
                await session.execute(
                    update(PipelineExecution)
                    .where(PipelineExecution.id == execution.id)
                    .values(
                        status="failed",
                        completed_at=datetime.utcnow(),
                        error_message=str(e)
                    )
                )
                await session.commit()
                
                logger.error(f"Pipeline execution failed: {execution_id} - {e}")
                raise
    
    async def get_pipeline_execution(self, execution_id: str) -> Dict[str, Any]:
        """Get pipeline execution details"""
        
        async with get_async_session() as session:
            result = await session.execute(
                select(PipelineExecution)
                .where(PipelineExecution.execution_id == execution_id)
            )
            execution = result.scalar_one_or_none()
            
            if not execution:
                raise ValueError(f"Pipeline execution {execution_id} not found")
            
            # Get test jobs
            jobs_result = await session.execute(
                select(TestExecutionJob)
                .where(TestExecutionJob.pipeline_execution_id == execution.id)
                .order_by(TestExecutionJob.created_at)
            )
            test_jobs = jobs_result.scalars().all()
            
            return {
                "id": execution.id,
                "execution_id": execution.execution_id,
                "pipeline_config_id": execution.pipeline_config_id,
                "trigger_type": execution.trigger_type,
                "trigger_data": execution.trigger_data,
                "repository_url": execution.repository_url,
                "branch": execution.branch,
                "commit_hash": execution.commit_hash,
                "commit_message": execution.commit_message,
                "status": execution.status,
                "started_at": execution.started_at.isoformat() if execution.started_at else None,
                "completed_at": execution.completed_at.isoformat() if execution.completed_at else None,
                "duration_seconds": execution.duration_seconds,
                "success": execution.success,
                "test_results": execution.test_results,
                "tests_total": execution.tests_total,
                "tests_passed": execution.tests_passed,
                "tests_failed": execution.tests_failed,
                "tests_skipped": execution.tests_skipped,
                "coverage_percentage": execution.coverage_percentage,
                "environment": execution.environment,
                "error_message": execution.error_message,
                "test_jobs": [
                    {
                        "id": job.id,
                        "job_name": job.job_name,
                        "job_type": job.job_type,
                        "test_suite": job.test_suite,
                        "status": job.status,
                        "duration_seconds": job.duration_seconds,
                        "success": job.success,
                        "tests_run": job.tests_run,
                        "tests_passed": job.tests_passed,
                        "tests_failed": job.tests_failed,
                        "error_message": job.error_message
                    }
                    for job in test_jobs
                ],
                "created_at": execution.created_at.isoformat()
            }
    
    async def get_pipeline_executions(
        self,
        pipeline_config_id: Optional[int] = None,
        status: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get pipeline executions with optional filtering"""
        
        async with get_async_session() as session:
            query = select(PipelineExecution)
            
            if pipeline_config_id:
                query = query.where(PipelineExecution.pipeline_config_id == pipeline_config_id)
            
            if status:
                query = query.where(PipelineExecution.status == status)
            
            query = query.order_by(PipelineExecution.created_at.desc()).limit(limit)
            
            result = await session.execute(query)
            executions = result.scalars().all()
            
            return [
                {
                    "id": exec.id,
                    "execution_id": exec.execution_id,
                    "pipeline_config_id": exec.pipeline_config_id,
                    "trigger_type": exec.trigger_type,
                    "branch": exec.branch,
                    "commit_hash": exec.commit_hash,
                    "status": exec.status,
                    "started_at": exec.started_at.isoformat() if exec.started_at else None,
                    "completed_at": exec.completed_at.isoformat() if exec.completed_at else None,
                    "duration_seconds": exec.duration_seconds,
                    "success": exec.success,
                    "tests_total": exec.tests_total,
                    "tests_passed": exec.tests_passed,
                    "tests_failed": exec.tests_failed,
                    "created_at": exec.created_at.isoformat()
                }
                for exec in executions
            ]
    
    async def _execute_pipeline_steps(
        self,
        execution: PipelineExecution,
        config: PipelineConfig
    ) -> Dict[str, Any]:
        """Execute individual pipeline steps"""
        
        start_time = datetime.utcnow()
        
        try:
            # Parse pipeline configuration steps
            steps = config.config_data.get("steps", [])
            if not steps:
                raise ValueError("No pipeline steps defined")
            
            total_tests = 0
            passed_tests = 0
            failed_tests = 0
            skipped_tests = 0
            
            # Execute each step
            for step_index, step in enumerate(steps):
                step_name = step.get("name", f"Step {step_index + 1}")
                step_type = step.get("type", "custom")
                
                logger.info(f"Executing step: {step_name} ({step_type})")
                
                if step_type == "test_execution":
                    # Execute test step
                    test_result = await self._execute_test_step(execution, step)
                    total_tests += test_result.get("tests_run", 0)
                    passed_tests += test_result.get("tests_passed", 0)
                    failed_tests += test_result.get("tests_failed", 0)
                    skipped_tests += test_result.get("tests_skipped", 0)
                
                elif step_type == "build":
                    # Execute build step
                    await self._execute_build_step(execution, step)
                
                elif step_type == "deploy":
                    # Execute deployment step
                    await self._execute_deploy_step(execution, step)
                
                else:
                    # Execute custom step
                    await self._execute_custom_step(execution, step)
            
            # Calculate results
            duration_seconds = int((datetime.utcnow() - start_time).total_seconds())
            success = failed_tests == 0
            
            return {
                "success": success,
                "duration_seconds": duration_seconds,
                "tests_total": total_tests,
                "tests_passed": passed_tests,
                "tests_failed": failed_tests,
                "tests_skipped": skipped_tests,
                "test_results": {
                    "summary": f"{passed_tests}/{total_tests} tests passed",
                    "pass_rate": round(passed_tests / total_tests * 100, 2) if total_tests > 0 else 0
                }
            }
            
        except Exception as e:
            duration_seconds = int((datetime.utcnow() - start_time).total_seconds())
            return {
                "success": False,
                "duration_seconds": duration_seconds,
                "error_message": str(e),
                "error_details": {"step": "pipeline_execution", "error": str(e)}
            }
    
    async def _execute_test_step(self, execution: PipelineExecution, step: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a test step within pipeline"""
        
        async with get_async_session() as session:
            # Create test execution job
            test_job = TestExecutionJob(
                pipeline_execution_id=execution.id,
                job_name=step.get("name", "Test Execution"),
                job_type=step.get("test_type", "integration_test"),
                test_suite=step.get("test_suite"),
                test_environment=execution.environment,
                test_parameters=step.get("parameters", {}),
                status="running",
                started_at=datetime.utcnow()
            )
            
            session.add(test_job)
            await session.commit()
            await session.refresh(test_job)
            
            try:
                # Execute tests using test execution service
                test_result = await test_execution_service.execute_test_suite(
                    test_suite=test_job.test_suite,
                    environment=test_job.test_environment,
                    parameters=test_job.test_parameters
                )
                
                # Update test job results
                await session.execute(
                    update(TestExecutionJob)
                    .where(TestExecutionJob.id == test_job.id)
                    .values(
                        status="completed",
                        completed_at=datetime.utcnow(),
                        duration_seconds=test_result.get("duration_seconds"),
                        success=test_result.get("success"),
                        tests_run=test_result.get("tests_run"),
                        tests_passed=test_result.get("tests_passed"),
                        tests_failed=test_result.get("tests_failed"),
                        tests_skipped=test_result.get("tests_skipped"),
                        test_report_url=test_result.get("report_url")
                    )
                )
                await session.commit()
                
                return test_result
                
            except Exception as e:
                # Update test job with error
                await session.execute(
                    update(TestExecutionJob)
                    .where(TestExecutionJob.id == test_job.id)
                    .values(
                        status="failed",
                        completed_at=datetime.utcnow(),
                        error_message=str(e)
                    )
                )
                await session.commit()
                raise
    
    async def _execute_build_step(self, execution: PipelineExecution, step: Dict[str, Any]):
        """Execute a build step within pipeline"""
        # Placeholder for build step execution
        logger.info(f"Executing build step: {step.get('name')}")
        await asyncio.sleep(1)  # Simulate build time
    
    async def _execute_deploy_step(self, execution: PipelineExecution, step: Dict[str, Any]):
        """Execute a deployment step within pipeline"""
        # Placeholder for deployment step execution
        logger.info(f"Executing deploy step: {step.get('name')}")
        await asyncio.sleep(1)  # Simulate deploy time
    
    async def _execute_custom_step(self, execution: PipelineExecution, step: Dict[str, Any]):
        """Execute a custom step within pipeline"""
        # Placeholder for custom step execution
        logger.info(f"Executing custom step: {step.get('name')}")
        await asyncio.sleep(0.5)  # Simulate custom step time
    
    async def _check_quality_gates(
        self,
        execution_result: Dict[str, Any],
        quality_gates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Check quality gates against execution results"""
        
        passed = True
        failures = []
        
        # Check minimum pass rate
        min_pass_rate = quality_gates.get("min_pass_rate", 0.0)
        if execution_result.get("test_results", {}).get("pass_rate", 0) < min_pass_rate * 100:
            passed = False
            failures.append(f"Pass rate below threshold ({min_pass_rate * 100}%)")
        
        # Check maximum execution time
        max_execution_time = quality_gates.get("max_execution_time", float('inf'))
        if execution_result.get("duration_seconds", 0) > max_execution_time * 60:
            passed = False
            failures.append(f"Execution time exceeded {max_execution_time} minutes")
        
        # Check for critical test failures
        if quality_gates.get("block_on_critical_failures", False):
            if execution_result.get("tests_failed", 0) > 0:
                passed = False
                failures.append("Critical test failures detected")
        
        return {
            "passed": passed,
            "failures": failures
        }
    
    # Helper methods
    def _should_trigger_for_branch(self, config: PipelineConfig, event_payload: Dict[str, Any]) -> bool:
        """Check if pipeline should trigger for the given branch"""
        if not config.trigger_branches:
            return True  # No branch restrictions
        
        branch = self._extract_branch(event_payload)
        if not branch:
            return False
        
        # Support wildcards in branch patterns
        for pattern in config.trigger_branches:
            if pattern == branch:
                return True
            if pattern.endswith("*") and branch.startswith(pattern[:-1]):
                return True
        
        return False
    
    def _should_trigger_for_paths(self, config: PipelineConfig, event_payload: Dict[str, Any]) -> bool:
        """Check if pipeline should trigger based on changed paths"""
        if not config.trigger_paths:
            return True  # No path restrictions
        
        # Extract changed files from event payload
        changed_files = []
        commits = event_payload.get("commits", [])
        for commit in commits:
            changed_files.extend(commit.get("added", []))
            changed_files.extend(commit.get("modified", []))
        
        if not changed_files:
            return True  # No file information available
        
        # Check if any changed file matches trigger paths
        for file_path in changed_files:
            for pattern in config.trigger_paths:
                if pattern in file_path or file_path.startswith(pattern):
                    return True
        
        return False
    
    def _extract_branch(self, event_payload: Dict[str, Any]) -> Optional[str]:
        """Extract branch name from webhook payload"""
        # GitHub
        if "ref" in event_payload:
            ref = event_payload["ref"]
            if ref.startswith("refs/heads/"):
                return ref[11:]  # Remove "refs/heads/"
        
        # GitLab
        if "object_attributes" in event_payload:
            return event_payload["object_attributes"].get("source_branch")
        
        # Azure DevOps
        if "resource" in event_payload:
            return event_payload["resource"].get("sourceBranch", "").replace("refs/heads/", "")
        
        return None
    
    def _extract_commit_hash(self, event_payload: Dict[str, Any]) -> Optional[str]:
        """Extract commit hash from webhook payload"""
        # GitHub
        if "after" in event_payload:
            return event_payload["after"]
        
        # GitLab
        if "checkout_sha" in event_payload:
            return event_payload["checkout_sha"]
        
        # Azure DevOps
        if "resource" in event_payload:
            return event_payload["resource"].get("sourceVersion")
        
        return None
    
    def _extract_commit_message(self, event_payload: Dict[str, Any]) -> Optional[str]:
        """Extract commit message from webhook payload"""
        commits = event_payload.get("commits", [])
        if commits:
            return commits[-1].get("message")
        
        return None
    
    def _get_job_priority(self, trigger_type: str, trigger_data: Dict[str, Any]) -> int:
        """Determine job priority based on trigger type and data"""
        if trigger_type == "manual":
            return 1  # Highest priority
        elif trigger_type == "pull_request":
            return 2  # High priority
        elif trigger_type == "push":
            branch = trigger_data.get("branch", "")
            if branch in ["main", "master", "production"]:
                return 2  # High priority for main branches
            else:
                return 4  # Medium priority for feature branches
        elif trigger_type == "schedule":
            return 6  # Lower priority for scheduled jobs
        else:
            return 5  # Default priority


# Create service instance
pipeline_service = PipelineService()