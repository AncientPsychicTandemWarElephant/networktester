"""
Workflow Engine for WinTestLab v6.0.9+
Executes Plan DSL workflows step by step with progress tracking
"""

import asyncio
import logging
import time
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

from .plan_parser import WorkflowPlan, WorkflowStep, FailureAction
from .step_executor import StepExecutor, StepResult


class WorkflowStatus(Enum):
    """Workflow execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


@dataclass
class ExecutionContext:
    """Context for workflow execution"""
    variables: Dict[str, Any] = field(default_factory=dict)
    step_results: Dict[str, StepResult] = field(default_factory=dict)
    start_time: Optional[datetime] = None
    current_step: Optional[int] = None
    page: Optional[Any] = None  # Playwright Page object
    screenshots: Dict[str, str] = field(default_factory=dict)  # name -> path
    
    def update_variable(self, name: str, value: Any) -> None:
        """Update a variable in the context"""
        self.variables[name] = value
    
    def get_variable(self, name: str, default: Any = None) -> Any:
        """Get a variable from the context"""
        return self.variables.get(name, default)
    
    def substitute_variables(self, text: str) -> str:
        """Substitute variables in text using ${variable_name} format"""
        import re
        
        def replacer(match):
            var_name = match.group(1)
            return str(self.variables.get(var_name, match.group(0)))
        
        return re.sub(r'\$\{(\w+)\}', replacer, text)
    
    def update_from_step_result(self, step_result: StepResult) -> None:
        """Update context from step execution result"""
        self.step_results[step_result.step_name] = step_result
        
        # Update variables from step result if provided
        if hasattr(step_result, 'variables_to_set') and step_result.variables_to_set:
            for var_name, var_value in step_result.variables_to_set.items():
                self.update_variable(var_name, var_value)
        
        # Store screenshot paths
        if hasattr(step_result, 'screenshot_path') and step_result.screenshot_path:
            screenshot_name = getattr(step_result, 'screenshot_name', f'step_{self.current_step}')
            self.screenshots[screenshot_name] = step_result.screenshot_path


@dataclass
class WorkflowResult:
    """Result of workflow execution"""
    workflow_name: str
    status: WorkflowStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    steps_completed: int = 0
    steps_total: int = 0
    step_results: List[StepResult] = field(default_factory=list)
    error_message: Optional[str] = None
    context: Optional[ExecutionContext] = None
    execution_time_seconds: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary"""
        return {
            'workflow_name': self.workflow_name,
            'status': self.status.value,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'steps_completed': self.steps_completed,
            'steps_total': self.steps_total,
            'step_results': [result.to_dict() for result in self.step_results],
            'error_message': self.error_message,
            'execution_time_seconds': self.execution_time_seconds,
            'screenshots': self.context.screenshots if self.context else {},
            'final_variables': self.context.variables if self.context else {}
        }


class WorkflowEngine:
    """Execute Plan DSL workflows step by step"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize workflow engine"""
        self.config = config or {}
        self.logger = logging.getLogger('WinTestLab.WorkflowEngine')
        
        # Initialize step executor
        self.step_executor = StepExecutor(self.config.get('step_executor', {}))
        
        # Engine configuration
        self.max_execution_time = self.config.get('max_execution_time_minutes', 30) * 60  # seconds
        self.step_retry_delay = self.config.get('step_retry_delay_ms', 1000) / 1000  # seconds
        self.enable_screenshots = self.config.get('enable_screenshots', True)
        self.screenshot_dir = self.config.get('screenshot_dir', './screenshots')
        
    async def execute_workflow(
        self, 
        plan: WorkflowPlan, 
        page: Any,  # Playwright Page object
        progress_callback: Optional[Callable] = None
    ) -> WorkflowResult:
        """Execute complete workflow with progress tracking"""
        
        start_time = datetime.now()
        
        # Initialize execution context
        context = ExecutionContext(
            variables=plan.variables.copy(),
            start_time=start_time,
            page=page
        )
        
        # Create result object
        result = WorkflowResult(
            workflow_name=plan.name,
            status=WorkflowStatus.RUNNING,
            start_time=start_time,
            steps_total=len(plan.steps),
            context=context
        )
        
        self.logger.info(f"Starting workflow '{plan.name}' with {len(plan.steps)} steps")
        
        try:
            # Send workflow started notification
            if progress_callback:
                await progress_callback({
                    'type': 'workflow_started',
                    'workflow_name': plan.name,
                    'total_steps': len(plan.steps),
                    'start_time': start_time.isoformat()
                })
            
            # Execute each step
            for i, step in enumerate(plan.steps):
                context.current_step = i + 1
                
                # Check for workflow timeout
                elapsed_seconds = (datetime.now() - start_time).total_seconds()
                if elapsed_seconds > self.max_execution_time:
                    raise TimeoutError(f"Workflow exceeded maximum execution time of {self.max_execution_time/60:.1f} minutes")
                
                # Send step started notification
                if progress_callback:
                    await progress_callback({
                        'type': 'step_started',
                        'step_number': i + 1,
                        'total_steps': len(plan.steps),
                        'step_name': step.name,
                        'action': step.action,
                        'description': step.description
                    })
                
                try:
                    # Execute step with retries
                    step_result = await self.execute_step_with_retries(
                        step, context, plan.on_failure
                    )
                    
                    result.step_results.append(step_result)
                    result.steps_completed = i + 1
                    
                    # Update context with step result
                    context.update_from_step_result(step_result)
                    
                    # Send step completed notification
                    if progress_callback:
                        await progress_callback({
                            'type': 'step_completed',
                            'step_number': i + 1,
                            'step_name': step.name,
                            'action': step.action,
                            'success': step_result.success,
                            'result': step_result.to_dict(),
                            'execution_time_ms': step_result.execution_time_ms
                        })
                    
                    self.logger.info(f"Step {i+1}/{len(plan.steps)} '{step.name}' completed: "
                                   f"success={step_result.success}, time={step_result.execution_time_ms:.1f}ms")
                    
                except Exception as step_error:
                    # Handle step failure
                    failure_result = StepResult(
                        step_name=step.name,
                        action=step.action,
                        success=False,
                        error=str(step_error),
                        start_time=datetime.now(),
                        end_time=datetime.now()
                    )
                    
                    result.step_results.append(failure_result)
                    
                    # Send step failed notification
                    if progress_callback:
                        await progress_callback({
                            'type': 'step_failed',
                            'step_number': i + 1,
                            'step_name': step.name,
                            'action': step.action,
                            'error': str(step_error)
                        })
                    
                    # Determine failure action
                    failure_action = step.on_failure if step.on_failure != FailureAction.INHERIT else plan.on_failure
                    
                    if failure_action == FailureAction.STOP:
                        raise step_error
                    elif failure_action == FailureAction.CONTINUE:
                        self.logger.warning(f"Step {i+1} failed but continuing: {step_error}")
                        continue
                    # RETRY is handled in execute_step_with_retries
            
            # All steps completed successfully
            result.status = WorkflowStatus.COMPLETED
            result.end_time = datetime.now()
            result.execution_time_seconds = (result.end_time - result.start_time).total_seconds()
            
            # Send workflow completed notification
            if progress_callback:
                await progress_callback({
                    'type': 'workflow_completed',
                    'workflow_name': plan.name,
                    'status': 'completed',
                    'steps_completed': result.steps_completed,
                    'execution_time_seconds': result.execution_time_seconds
                })
            
            self.logger.info(f"Workflow '{plan.name}' completed successfully in "
                           f"{result.execution_time_seconds:.1f} seconds")
            
        except TimeoutError as e:
            result.status = WorkflowStatus.TIMEOUT
            result.error_message = str(e)
            result.end_time = datetime.now()
            result.execution_time_seconds = (result.end_time - result.start_time).total_seconds()
            
            self.logger.error(f"Workflow '{plan.name}' timed out: {e}")
            
        except Exception as e:
            result.status = WorkflowStatus.FAILED
            result.error_message = str(e)
            result.end_time = datetime.now()
            result.execution_time_seconds = (result.end_time - result.start_time).total_seconds()
            
            self.logger.error(f"Workflow '{plan.name}' failed: {e}")
            
            # Send workflow failed notification
            if progress_callback:
                await progress_callback({
                    'type': 'workflow_failed',
                    'workflow_name': plan.name,
                    'error': str(e),
                    'steps_completed': result.steps_completed,
                    'execution_time_seconds': result.execution_time_seconds
                })
        
        return result
    
    async def execute_step_with_retries(
        self,
        step: WorkflowStep,
        context: ExecutionContext,
        default_failure_action: FailureAction
    ) -> StepResult:
        """Execute step with retry logic"""
        
        max_retries = step.retry_count + 1  # +1 for initial attempt
        last_error = None
        
        for attempt in range(max_retries):
            try:
                # Wait before step if specified
                if step.wait_before > 0:
                    await asyncio.sleep(step.wait_before / 1000.0)
                
                # Execute step
                step_result = await self.step_executor.execute_step(step, context)
                
                # Wait after step if specified
                if step.wait_after > 0:
                    await asyncio.sleep(step.wait_after / 1000.0)
                
                return step_result
                
            except Exception as e:
                last_error = e
                
                if attempt < max_retries - 1:  # Not the last attempt
                    self.logger.warning(f"Step '{step.name}' attempt {attempt + 1} failed, retrying: {e}")
                    
                    # Wait before retry
                    await asyncio.sleep(self.step_retry_delay)
                    continue
                else:
                    # Last attempt failed
                    failure_action = step.on_failure if step.on_failure != FailureAction.INHERIT else default_failure_action
                    
                    if failure_action == FailureAction.CONTINUE:
                        # Create failed result but don't raise exception
                        return StepResult(
                            step_name=step.name,
                            action=step.action,
                            success=False,
                            error=str(e),
                            start_time=datetime.now(),
                            end_time=datetime.now()
                        )
                    else:
                        # Re-raise the last error
                        raise e
        
        # Should never reach here, but just in case
        raise last_error or Exception("Unknown error in step execution")
    
    async def validate_workflow_execution(self, plan: WorkflowPlan) -> Dict[str, Any]:
        """Validate that workflow can be executed"""
        validation_result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'estimated_duration_seconds': 0
        }
        
        try:
            # Estimate execution time
            total_timeout = 0
            for step in plan.steps:
                total_timeout += step.timeout + step.wait_before + step.wait_after
                
                # Add retry time estimates
                if step.retry_count > 0:
                    total_timeout += (step.retry_count * step.timeout)
            
            validation_result['estimated_duration_seconds'] = total_timeout / 1000.0
            
            # Check for workflow timeout issues
            workflow_timeout_seconds = plan.timeout_minutes * 60
            if validation_result['estimated_duration_seconds'] > workflow_timeout_seconds:
                validation_result['warnings'].append(
                    f"Estimated execution time ({validation_result['estimated_duration_seconds']:.1f}s) "
                    f"exceeds workflow timeout ({workflow_timeout_seconds}s)"
                )
            
            # Validate step executor can handle all actions
            unsupported_actions = []
            for step in plan.steps:
                if not self.step_executor.can_execute_action(step.action):
                    unsupported_actions.append(step.action)
            
            if unsupported_actions:
                validation_result['errors'].append(
                    f"Unsupported actions: {', '.join(set(unsupported_actions))}"
                )
                validation_result['valid'] = False
            
        except Exception as e:
            validation_result['valid'] = False
            validation_result['errors'].append(f"Validation error: {str(e)}")
        
        return validation_result
    
    def get_execution_stats(self, result: WorkflowResult) -> Dict[str, Any]:
        """Get detailed execution statistics"""
        if not result.step_results:
            return {}
        
        successful_steps = sum(1 for r in result.step_results if r.success)
        failed_steps = len(result.step_results) - successful_steps
        
        # Calculate timing statistics
        step_times = [r.execution_time_ms for r in result.step_results if r.execution_time_ms]
        
        stats = {
            'total_steps': len(result.step_results),
            'successful_steps': successful_steps,
            'failed_steps': failed_steps,
            'success_rate': (successful_steps / len(result.step_results)) * 100,
            'total_execution_time_seconds': result.execution_time_seconds or 0,
            'average_step_time_ms': sum(step_times) / len(step_times) if step_times else 0,
            'min_step_time_ms': min(step_times) if step_times else 0,
            'max_step_time_ms': max(step_times) if step_times else 0,
            'screenshots_captured': len(result.context.screenshots) if result.context else 0
        }
        
        # Action breakdown
        action_counts = {}
        action_times = {}
        
        for step_result in result.step_results:
            action = step_result.action
            action_counts[action] = action_counts.get(action, 0) + 1
            
            if step_result.execution_time_ms:
                if action not in action_times:
                    action_times[action] = []
                action_times[action].append(step_result.execution_time_ms)
        
        stats['action_breakdown'] = {
            'counts': action_counts,
            'average_times': {
                action: sum(times) / len(times) 
                for action, times in action_times.items()
            }
        }
        
        return stats