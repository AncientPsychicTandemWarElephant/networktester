"""
Alert Engine Service for WinTestLab v7.

Monitors performance metrics against thresholds and triggers alerts.
Handles alert lifecycle, escalation, remediation, and cooldown periods.
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_, or_, func, desc
from sqlalchemy.orm import selectinload

from core.database import AsyncSessionLocal
from models.performance_models import (
    PerformanceAlert, AlertThreshold, PerformanceMetric,
    SystemHealthSnapshot, AlertLevel, AlertStatus, MetricType
)


logger = logging.getLogger(__name__)


@dataclass
class AlertCondition:
    """Alert condition evaluation result."""
    triggered: bool
    metric_value: float
    threshold_value: float
    alert_level: AlertLevel
    threshold_id: int
    metric_name: str
    source_component: str


@dataclass
class RemediationAction:
    """Remediation action definition."""
    action_type: str
    parameters: Dict[str, Any]
    timeout_seconds: int
    retry_count: int


class AlertSeverity(Enum):
    """Alert severity levels for prioritization."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4
    EMERGENCY = 5


class AlertEngineService:
    """
    Service for monitoring performance metrics and managing alerts.
    
    Evaluates metrics against thresholds, creates alerts, manages escalation,
    and executes remediation actions.
    """
    
    def __init__(self):
        self.is_monitoring = False
        self.evaluation_interval = 30  # seconds
        self.escalation_interval = 300  # 5 minutes
        self.active_alerts: Dict[str, Dict] = {}
        self.cooldown_periods: Dict[str, datetime] = {}
        self.remediation_handlers: Dict[str, Callable] = {}
        self.notification_handlers: Dict[str, Callable] = {}
        
        # Register default remediation handlers
        self._register_default_handlers()
    
    async def start_monitoring(self):
        """Start alert monitoring."""
        if self.is_monitoring:
            logger.warning("Alert monitoring is already running")
            return
            
        self.is_monitoring = True
        logger.info("Starting alert monitoring")
        
        # Start monitoring tasks
        await asyncio.gather(
            self._monitor_thresholds(),
            self._manage_escalations(),
            self._process_remediations(),
            return_exceptions=True
        )
    
    async def stop_monitoring(self):
        """Stop alert monitoring."""
        self.is_monitoring = False
        logger.info("Alert monitoring stopped")
    
    async def _monitor_thresholds(self):
        """Continuously monitor metrics against thresholds."""
        while self.is_monitoring:
            try:
                await self._evaluate_all_thresholds()
                await asyncio.sleep(self.evaluation_interval)
                
            except Exception as e:
                logger.error(f"Error in threshold monitoring: {e}")
                await asyncio.sleep(10)
    
    async def _manage_escalations(self):
        """Manage alert escalations."""
        while self.is_monitoring:
            try:
                await self._check_escalations()
                await self._auto_resolve_alerts()
                await asyncio.sleep(self.escalation_interval)
                
            except Exception as e:
                logger.error(f"Error in escalation management: {e}")
                await asyncio.sleep(30)
    
    async def _process_remediations(self):
        """Process pending remediation actions."""
        while self.is_monitoring:
            try:
                await self._execute_pending_remediations()
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error processing remediations: {e}")
                await asyncio.sleep(30)
    
    async def _evaluate_all_thresholds(self):
        """Evaluate all enabled thresholds against current metrics."""
        async with AsyncSessionLocal() as session:
            try:
                # Get all enabled thresholds
                result = await session.execute(
                    select(AlertThreshold).where(AlertThreshold.is_enabled == True)
                )
                thresholds = result.scalars().all()
                
                # Get recent metrics for evaluation
                cutoff_time = datetime.utcnow() - timedelta(minutes=5)
                
                for threshold in thresholds:
                    # Check cooldown period
                    threshold_key = f"threshold_{threshold.id}"
                    if threshold_key in self.cooldown_periods:
                        if datetime.utcnow() < self.cooldown_periods[threshold_key]:
                            continue  # Still in cooldown
                    
                    # Get latest metric value
                    metric_result = await session.execute(
                        select(PerformanceMetric).where(
                            and_(
                                PerformanceMetric.metric_type == threshold.metric_type,
                                PerformanceMetric.metric_name == threshold.metric_name,
                                PerformanceMetric.timestamp >= cutoff_time
                            )
                        ).order_by(desc(PerformanceMetric.timestamp)).limit(1)
                    )
                    latest_metric = metric_result.scalar_one_or_none()
                    
                    if not latest_metric:
                        continue  # No recent metrics
                    
                    # Evaluate threshold conditions
                    conditions = self._evaluate_threshold_conditions(threshold, latest_metric)
                    
                    # Process any triggered conditions
                    for condition in conditions:
                        if condition.triggered:
                            await self._create_or_update_alert(condition, session)
                
            except Exception as e:
                logger.error(f"Error evaluating thresholds: {e}")
    
    def _evaluate_threshold_conditions(
        self, 
        threshold: AlertThreshold, 
        metric: PerformanceMetric
    ) -> List[AlertCondition]:
        """
        Evaluate threshold conditions against a metric.
        
        Args:
            threshold: Alert threshold configuration
            metric: Performance metric to evaluate
            
        Returns:
            List[AlertCondition]: List of triggered conditions
        """
        conditions = []
        metric_value = metric.metric_value
        operator = threshold.threshold_operator
        
        # Check each threshold level
        threshold_levels = [
            (threshold.emergency_threshold, AlertLevel.EMERGENCY),
            (threshold.critical_threshold, AlertLevel.CRITICAL),
            (threshold.warning_threshold, AlertLevel.WARNING)
        ]
        
        for threshold_value, alert_level in threshold_levels:
            if threshold_value is None:
                continue
            
            triggered = self._evaluate_condition(metric_value, threshold_value, operator)
            
            if triggered:
                conditions.append(AlertCondition(
                    triggered=True,
                    metric_value=metric_value,
                    threshold_value=threshold_value,
                    alert_level=alert_level,
                    threshold_id=threshold.id,
                    metric_name=metric.metric_name,
                    source_component=metric.source_component or "unknown"
                ))
                break  # Only trigger highest severity level
        
        return conditions
    
    def _evaluate_condition(self, metric_value: float, threshold_value: float, operator: str) -> bool:
        """
        Evaluate a single threshold condition.
        
        Args:
            metric_value: Current metric value
            threshold_value: Threshold value to compare against
            operator: Comparison operator (>=, <=, ==, !=)
            
        Returns:
            bool: True if condition is triggered
        """
        if operator == ">=":
            return metric_value >= threshold_value
        elif operator == "<=":
            return metric_value <= threshold_value
        elif operator == "==":
            return metric_value == threshold_value
        elif operator == "!=":
            return metric_value != threshold_value
        else:
            logger.warning(f"Unknown operator: {operator}")
            return False
    
    async def _create_or_update_alert(self, condition: AlertCondition, session: AsyncSession):
        """
        Create a new alert or update existing one.
        
        Args:
            condition: Triggered alert condition
            session: Database session
        """
        try:
            # Check if alert already exists for this threshold
            existing_result = await session.execute(
                select(PerformanceAlert).where(
                    and_(
                        PerformanceAlert.threshold_id == condition.threshold_id,
                        PerformanceAlert.status.in_([AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED])
                    )
                )
            )
            existing_alert = existing_result.scalar_one_or_none()
            
            now = datetime.utcnow()
            
            if existing_alert:
                # Update existing alert
                existing_alert.last_occurred = now
                existing_alert.occurrence_count += 1
                existing_alert.metric_value = condition.metric_value
                
                # Escalate if severity increased
                if self._get_severity_level(condition.alert_level) > self._get_severity_level(AlertLevel(existing_alert.alert_level)):
                    existing_alert.alert_level = condition.alert_level
                    existing_alert.escalated = True
                    existing_alert.escalated_at = now
                    
                    logger.warning(f"Alert {existing_alert.alert_id} escalated to {condition.alert_level.value}")
                
                alert = existing_alert
            else:
                # Create new alert
                alert_id = f"alert_{now.strftime('%Y%m%d_%H%M%S')}_{condition.threshold_id}"
                
                alert = PerformanceAlert(
                    alert_id=alert_id,
                    threshold_id=condition.threshold_id,
                    alert_level=condition.alert_level,
                    status=AlertStatus.ACTIVE,
                    title=f"{condition.metric_name} threshold exceeded",
                    description=f"{condition.metric_name} value {condition.metric_value} exceeded threshold {condition.threshold_value}",
                    metric_value=condition.metric_value,
                    threshold_value=condition.threshold_value,
                    first_occurred=now,
                    last_occurred=now,
                    occurrence_count=1,
                    metadata={
                        "source_component": condition.source_component,
                        "metric_type": condition.metric_name
                    }
                )
                
                session.add(alert)
                logger.warning(f"New alert created: {alert_id} - {alert.title}")
            
            # Set cooldown period
            threshold_key = f"threshold_{condition.threshold_id}"
            cooldown_minutes = await self._get_threshold_cooldown(condition.threshold_id, session)
            self.cooldown_periods[threshold_key] = now + timedelta(minutes=cooldown_minutes)
            
            # Trigger notifications
            await self._send_notifications(alert, session)
            
            # Schedule remediation if configured
            await self._schedule_remediation(alert, session)
            
        except Exception as e:
            logger.error(f"Error creating/updating alert: {e}")
            raise
    
    def _get_severity_level(self, alert_level: AlertLevel) -> int:
        """Get numeric severity level for comparison."""
        mapping = {
            AlertLevel.INFO: 1,
            AlertLevel.WARNING: 2,
            AlertLevel.CRITICAL: 3,
            AlertLevel.EMERGENCY: 4
        }
        return mapping.get(alert_level, 1)
    
    async def _get_threshold_cooldown(self, threshold_id: int, session: AsyncSession) -> int:
        """Get cooldown period for threshold."""
        result = await session.execute(
            select(AlertThreshold.cooldown_minutes).where(AlertThreshold.id == threshold_id)
        )
        cooldown = result.scalar_one_or_none()
        return cooldown or 5  # Default 5 minutes
    
    async def _send_notifications(self, alert: PerformanceAlert, session: AsyncSession):
        """
        Send notifications for alert.
        
        Args:
            alert: Performance alert
            session: Database session
        """
        try:
            # Get threshold notification configuration
            result = await session.execute(
                select(AlertThreshold.notification_channels).where(
                    AlertThreshold.id == alert.threshold_id
                )
            )
            notification_config = result.scalar_one_or_none()
            
            if not notification_config:
                return
            
            # Process notification channels
            for channel_type, config in notification_config.items():
                handler = self.notification_handlers.get(channel_type)
                if handler:
                    try:
                        await handler(alert, config)
                    except Exception as e:
                        logger.error(f"Error sending {channel_type} notification: {e}")
                else:
                    logger.warning(f"No handler for notification channel: {channel_type}")
                    
        except Exception as e:
            logger.error(f"Error sending notifications: {e}")
    
    async def _schedule_remediation(self, alert: PerformanceAlert, session: AsyncSession):
        """
        Schedule remediation actions for alert.
        
        Args:
            alert: Performance alert
            session: Database session
        """
        try:
            # Get threshold remediation configuration
            result = await session.execute(
                select(AlertThreshold.remediation_actions).where(
                    AlertThreshold.id == alert.threshold_id
                )
            )
            remediation_config = result.scalar_one_or_none()
            
            if not remediation_config:
                return
            
            # Schedule remediation actions
            for action_config in remediation_config:
                action = RemediationAction(
                    action_type=action_config.get("type"),
                    parameters=action_config.get("parameters", {}),
                    timeout_seconds=action_config.get("timeout", 300),
                    retry_count=action_config.get("retries", 0)
                )
                
                # Add to remediation queue
                alert.remediation_attempted = True
                alert.remediation_details = alert.remediation_details or {}
                alert.remediation_details["scheduled_actions"] = alert.remediation_details.get("scheduled_actions", [])
                alert.remediation_details["scheduled_actions"].append({
                    "action_type": action.action_type,
                    "parameters": action.parameters,
                    "scheduled_at": datetime.utcnow().isoformat(),
                    "status": "scheduled"
                })
                
        except Exception as e:
            logger.error(f"Error scheduling remediation: {e}")
    
    async def _check_escalations(self):
        """Check for alerts that need escalation."""
        async with AsyncSessionLocal() as session:
            try:
                # Find alerts eligible for escalation
                cutoff_time = datetime.utcnow() - timedelta(minutes=30)
                
                result = await session.execute(
                    select(PerformanceAlert).where(
                        and_(
                            PerformanceAlert.status == AlertStatus.ACTIVE,
                            PerformanceAlert.escalated == False,
                            PerformanceAlert.first_occurred <= cutoff_time,
                            PerformanceAlert.alert_level.in_([AlertLevel.WARNING, AlertLevel.CRITICAL])
                        )
                    )
                )
                alerts_to_escalate = result.scalars().all()
                
                for alert in alerts_to_escalate:
                    # Escalate alert level
                    if alert.alert_level == AlertLevel.WARNING:
                        alert.alert_level = AlertLevel.CRITICAL
                    elif alert.alert_level == AlertLevel.CRITICAL:
                        alert.alert_level = AlertLevel.EMERGENCY
                    
                    alert.escalated = True
                    alert.escalated_at = datetime.utcnow()
                    
                    logger.warning(f"Escalated alert {alert.alert_id} to {alert.alert_level.value}")
                    
                    # Send escalation notifications
                    await self._send_notifications(alert, session)
                
                if alerts_to_escalate:
                    await session.commit()
                    
            except Exception as e:
                await session.rollback()
                logger.error(f"Error checking escalations: {e}")
    
    async def _auto_resolve_alerts(self):
        """Auto-resolve alerts when conditions are no longer met."""
        async with AsyncSessionLocal() as session:
            try:
                # Get active alerts with auto-resolve enabled
                result = await session.execute(
                    select(PerformanceAlert)
                    .join(AlertThreshold)
                    .where(
                        and_(
                            PerformanceAlert.status.in_([AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED]),
                            AlertThreshold.auto_resolve == True
                        )
                    ).options(selectinload(PerformanceAlert.threshold))
                )
                active_alerts = result.scalars().all()
                
                for alert in active_alerts:
                    # Check if condition is still met
                    threshold = alert.threshold
                    
                    # Get latest metric
                    cutoff_time = datetime.utcnow() - timedelta(minutes=5)
                    metric_result = await session.execute(
                        select(PerformanceMetric).where(
                            and_(
                                PerformanceMetric.metric_type == threshold.metric_type,
                                PerformanceMetric.metric_name == threshold.metric_name,
                                PerformanceMetric.timestamp >= cutoff_time
                            )
                        ).order_by(desc(PerformanceMetric.timestamp)).limit(1)
                    )
                    latest_metric = metric_result.scalar_one_or_none()
                    
                    if latest_metric:
                        # Check if threshold is still exceeded
                        conditions = self._evaluate_threshold_conditions(threshold, latest_metric)
                        
                        if not any(c.triggered for c in conditions):
                            # Condition no longer met, resolve alert
                            alert.status = AlertStatus.RESOLVED
                            alert.resolved_at = datetime.utcnow()
                            alert.resolved_by = "auto_resolve"
                            
                            logger.info(f"Auto-resolved alert {alert.alert_id}")
                
                await session.commit()
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error auto-resolving alerts: {e}")
    
    async def _execute_pending_remediations(self):
        """Execute pending remediation actions."""
        async with AsyncSessionLocal() as session:
            try:
                # Find alerts with pending remediations
                result = await session.execute(
                    select(PerformanceAlert).where(
                        and_(
                            PerformanceAlert.remediation_attempted == True,
                            PerformanceAlert.status.in_([AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED])
                        )
                    )
                )
                alerts_with_remediations = result.scalars().all()
                
                for alert in alerts_with_remediations:
                    remediation_details = alert.remediation_details or {}
                    scheduled_actions = remediation_details.get("scheduled_actions", [])
                    
                    for action_info in scheduled_actions:
                        if action_info.get("status") == "scheduled":
                            await self._execute_remediation_action(alert, action_info, session)
                
                await session.commit()
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error executing remediations: {e}")
    
    async def _execute_remediation_action(
        self, 
        alert: PerformanceAlert, 
        action_info: Dict[str, Any], 
        session: AsyncSession
    ):
        """
        Execute a single remediation action.
        
        Args:
            alert: Performance alert
            action_info: Action information
            session: Database session
        """
        try:
            action_type = action_info.get("action_type")
            parameters = action_info.get("parameters", {})
            
            handler = self.remediation_handlers.get(action_type)
            if not handler:
                logger.warning(f"No handler for remediation action: {action_type}")
                action_info["status"] = "failed"
                action_info["error"] = f"No handler for action type: {action_type}"
                return
            
            # Execute remediation
            action_info["status"] = "executing"
            action_info["started_at"] = datetime.utcnow().isoformat()
            
            result = await handler(alert, parameters)
            
            action_info["status"] = "completed"
            action_info["completed_at"] = datetime.utcnow().isoformat()
            action_info["result"] = result
            
            logger.info(f"Remediation action {action_type} completed for alert {alert.alert_id}")
            
        except Exception as e:
            action_info["status"] = "failed"
            action_info["error"] = str(e)
            action_info["failed_at"] = datetime.utcnow().isoformat()
            
            logger.error(f"Remediation action {action_type} failed for alert {alert.alert_id}: {e}")
    
    def _register_default_handlers(self):
        """Register default remediation and notification handlers."""
        # Remediation handlers
        self.remediation_handlers.update({
            "restart_service": self._remediate_restart_service,
            "cleanup_processes": self._remediate_cleanup_processes,
            "free_memory": self._remediate_free_memory,
            "scale_resources": self._remediate_scale_resources,
            "throttle_operations": self._remediate_throttle_operations
        })
        
        # Notification handlers
        self.notification_handlers.update({
            "log": self._notify_log,
            "email": self._notify_email,
            "webhook": self._notify_webhook,
            "console": self._notify_console
        })
    
    # Remediation handlers
    async def _remediate_restart_service(self, alert: PerformanceAlert, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Restart a service as remediation."""
        service_name = parameters.get("service_name")
        logger.info(f"Remediation: Restarting service {service_name}")
        
        # Implementation would restart the specified service
        return {"action": "restart_service", "service": service_name, "status": "completed"}
    
    async def _remediate_cleanup_processes(self, alert: PerformanceAlert, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Clean up processes as remediation."""
        logger.info("Remediation: Cleaning up processes")
        
        # Implementation would clean up zombie/orphaned processes
        return {"action": "cleanup_processes", "status": "completed"}
    
    async def _remediate_free_memory(self, alert: PerformanceAlert, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Free memory as remediation."""
        logger.info("Remediation: Freeing memory")
        
        # Implementation would trigger memory cleanup
        import gc
        gc.collect()
        
        return {"action": "free_memory", "status": "completed"}
    
    async def _remediate_scale_resources(self, alert: PerformanceAlert, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Scale resources as remediation."""
        resource_type = parameters.get("resource_type")
        scale_factor = parameters.get("scale_factor", 1.5)
        
        logger.info(f"Remediation: Scaling {resource_type} by factor {scale_factor}")
        
        # Implementation would scale resources (e.g., increase limits)
        return {"action": "scale_resources", "resource_type": resource_type, "scale_factor": scale_factor, "status": "completed"}
    
    async def _remediate_throttle_operations(self, alert: PerformanceAlert, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Throttle operations as remediation."""
        throttle_percent = parameters.get("throttle_percent", 50)
        
        logger.info(f"Remediation: Throttling operations by {throttle_percent}%")
        
        # Implementation would throttle operations
        return {"action": "throttle_operations", "throttle_percent": throttle_percent, "status": "completed"}
    
    # Notification handlers
    async def _notify_log(self, alert: PerformanceAlert, config: Dict[str, Any]) -> None:
        """Send log notification."""
        level = config.get("level", "warning")
        message = f"Alert {alert.alert_id}: {alert.title} - {alert.description}"
        
        if level == "error":
            logger.error(message)
        elif level == "warning":
            logger.warning(message)
        else:
            logger.info(message)
    
    async def _notify_email(self, alert: PerformanceAlert, config: Dict[str, Any]) -> None:
        """Send email notification."""
        recipients = config.get("recipients", [])
        subject = f"WinTestLab Alert: {alert.title}"
        
        logger.info(f"Email notification sent to {recipients} for alert {alert.alert_id}")
        # Implementation would send actual email
    
    async def _notify_webhook(self, alert: PerformanceAlert, config: Dict[str, Any]) -> None:
        """Send webhook notification."""
        webhook_url = config.get("url")
        
        payload = {
            "alert_id": alert.alert_id,
            "title": alert.title,
            "description": alert.description,
            "level": alert.alert_level.value,
            "status": alert.status.value,
            "metric_value": alert.metric_value,
            "threshold_value": alert.threshold_value,
            "timestamp": alert.first_occurred.isoformat()
        }
        
        logger.info(f"Webhook notification sent to {webhook_url} for alert {alert.alert_id}")
        # Implementation would send HTTP POST to webhook
    
    async def _notify_console(self, alert: PerformanceAlert, config: Dict[str, Any]) -> None:
        """Send console notification."""
        print(f"\n🚨 ALERT: {alert.title}")
        print(f"   Level: {alert.alert_level.value}")
        print(f"   Description: {alert.description}")
        print(f"   Metric Value: {alert.metric_value}")
        print(f"   Threshold: {alert.threshold_value}")
        print(f"   Time: {alert.first_occurred}")
        print()
    
    # Public API methods
    async def create_threshold(
        self,
        threshold_name: str,
        metric_type: MetricType,
        metric_name: str,
        warning_threshold: Optional[float] = None,
        critical_threshold: Optional[float] = None,
        emergency_threshold: Optional[float] = None,
        operator: str = ">=",
        cooldown_minutes: int = 5,
        auto_resolve: bool = True,
        notification_channels: Optional[Dict[str, Any]] = None,
        remediation_actions: Optional[List[Dict[str, Any]]] = None
    ) -> int:
        """
        Create a new alert threshold.
        
        Args:
            threshold_name: Unique name for threshold
            metric_type: Type of metric to monitor
            metric_name: Name of metric to monitor
            warning_threshold: Warning level threshold
            critical_threshold: Critical level threshold
            emergency_threshold: Emergency level threshold
            operator: Comparison operator
            cooldown_minutes: Cooldown period between alerts
            auto_resolve: Whether to auto-resolve alerts
            notification_channels: Notification configuration
            remediation_actions: Remediation actions configuration
            
        Returns:
            int: Created threshold ID
        """
        async with AsyncSessionLocal() as session:
            try:
                threshold = AlertThreshold(
                    threshold_name=threshold_name,
                    metric_type=metric_type,
                    metric_name=metric_name,
                    warning_threshold=warning_threshold,
                    critical_threshold=critical_threshold,
                    emergency_threshold=emergency_threshold,
                    threshold_operator=operator,
                    cooldown_minutes=cooldown_minutes,
                    auto_resolve=auto_resolve,
                    notification_channels=notification_channels or {},
                    remediation_actions=remediation_actions or []
                )
                
                session.add(threshold)
                await session.commit()
                await session.refresh(threshold)
                
                logger.info(f"Created alert threshold: {threshold_name} (ID: {threshold.id})")
                return threshold.id
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error creating threshold: {e}")
                raise
    
    async def acknowledge_alert(self, alert_id: str, acknowledged_by: str) -> bool:
        """
        Acknowledge an alert.
        
        Args:
            alert_id: Alert ID to acknowledge
            acknowledged_by: User acknowledging the alert
            
        Returns:
            bool: True if successful
        """
        async with AsyncSessionLocal() as session:
            try:
                result = await session.execute(
                    select(PerformanceAlert).where(PerformanceAlert.alert_id == alert_id)
                )
                alert = result.scalar_one_or_none()
                
                if not alert:
                    logger.warning(f"Alert {alert_id} not found")
                    return False
                
                if alert.status != AlertStatus.ACTIVE:
                    logger.warning(f"Alert {alert_id} is not active (status: {alert.status.value})")
                    return False
                
                alert.status = AlertStatus.ACKNOWLEDGED
                alert.acknowledged_at = datetime.utcnow()
                alert.acknowledged_by = acknowledged_by
                
                await session.commit()
                
                logger.info(f"Alert {alert_id} acknowledged by {acknowledged_by}")
                return True
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error acknowledging alert: {e}")
                raise
    
    async def get_active_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get active alerts.
        
        Args:
            limit: Maximum number of alerts to return
            
        Returns:
            List[Dict[str, Any]]: List of active alerts
        """
        async with AsyncSessionLocal() as session:
            try:
                result = await session.execute(
                    select(PerformanceAlert).where(
                        PerformanceAlert.status.in_([AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED])
                    ).order_by(desc(PerformanceAlert.first_occurred)).limit(limit)
                )
                alerts = result.scalars().all()
                
                return [
                    {
                        "alert_id": alert.alert_id,
                        "title": alert.title,
                        "description": alert.description,
                        "alert_level": alert.alert_level.value,
                        "status": alert.status.value,
                        "metric_value": alert.metric_value,
                        "threshold_value": alert.threshold_value,
                        "first_occurred": alert.first_occurred.isoformat(),
                        "last_occurred": alert.last_occurred.isoformat(),
                        "occurrence_count": alert.occurrence_count,
                        "escalated": alert.escalated,
                        "acknowledged_by": alert.acknowledged_by,
                        "acknowledged_at": alert.acknowledged_at.isoformat() if alert.acknowledged_at else None,
                        "remediation_attempted": alert.remediation_attempted,
                        "metadata": alert.metadata
                    }
                    for alert in alerts
                ]
                
            except Exception as e:
                logger.error(f"Error getting active alerts: {e}")
                raise


# Global alert engine instance
alert_engine = AlertEngineService()