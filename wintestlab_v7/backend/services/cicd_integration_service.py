"""
CI/CD Integration Service for WinTestLab v7

Provides comprehensive CI/CD platform management, webhook processing,
and integration capabilities for automated testing pipelines.
"""

import asyncio
import hashlib
import hmac
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from urllib.parse import urlparse
import aiohttp
from cryptography.fernet import Fernet
from sqlalchemy import select, update, delete, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_async_session
from models.cicd_models import (
    CICDPlatform, PipelineConfig, WebhookEvent, CICDApiKey
)

logger = logging.getLogger(__name__)


class CICDIntegrationService:
    """
    Service for managing CI/CD platform integrations and webhook processing
    """
    
    def __init__(self):
        self.encryption_key = self._get_encryption_key()
        self.supported_platforms = {
            'jenkins', 'github', 'azure_devops', 'gitlab', 
            'circleci', 'aws_codebuild', 'custom'
        }
        self.webhook_signatures = {
            'github': self._verify_github_signature,
            'gitlab': self._verify_gitlab_signature,
            'jenkins': self._verify_jenkins_signature,
            'azure_devops': self._verify_azure_signature
        }
        
    def _get_encryption_key(self) -> bytes:
        """Get or generate encryption key for secure storage"""
        # In production, this should come from environment variables or key management
        return Fernet.generate_key()
    
    async def create_platform(
        self,
        name: str,
        platform_type: str,
        display_name: str,
        base_url: str,
        auth_config: Dict[str, Any],
        **kwargs
    ) -> Dict[str, Any]:
        """Create a new CI/CD platform configuration"""
        
        if platform_type not in self.supported_platforms:
            raise ValueError(f"Unsupported platform type: {platform_type}")
        
        async with get_async_session() as session:
            # Check if platform name already exists
            existing = await session.execute(
                select(CICDPlatform).where(CICDPlatform.name == name)
            )
            if existing.scalar_one_or_none():
                raise ValueError(f"Platform with name '{name}' already exists")
            
            # Create platform
            platform = CICDPlatform(
                name=name,
                platform_type=platform_type,
                display_name=display_name,
                base_url=base_url,
                auth_config=auth_config,
                description=kwargs.get('description'),
                api_endpoint=kwargs.get('api_endpoint'),
                auth_type=kwargs.get('auth_type', 'token'),
                webhook_url=kwargs.get('webhook_url'),
                webhook_secret=kwargs.get('webhook_secret'),
                supports_parallel_jobs=kwargs.get('supports_parallel_jobs', False),
                supports_test_reports=kwargs.get('supports_test_reports', False),
                supports_artifacts=kwargs.get('supports_artifacts', False),
                rate_limit_per_hour=kwargs.get('rate_limit_per_hour'),
                concurrent_job_limit=kwargs.get('concurrent_job_limit'),
                is_active=kwargs.get('is_active', True)
            )
            
            session.add(platform)
            await session.commit()
            await session.refresh(platform)
            
            logger.info(f"Created CI/CD platform: {name} ({platform_type})")
            
            # Perform initial health check
            health_status = await self.check_platform_health(platform.id)
            
            return {
                "id": platform.id,
                "name": platform.name,
                "platform_type": platform.platform_type,
                "health_status": health_status,
                "created_at": platform.created_at.isoformat()
            }
    
    async def get_platforms(
        self,
        active_only: bool = True,
        platform_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get all CI/CD platforms with optional filtering"""
        
        async with get_async_session() as session:
            query = select(CICDPlatform)
            
            if active_only:
                query = query.where(CICDPlatform.is_active == True)
            
            if platform_type:
                query = query.where(CICDPlatform.platform_type == platform_type)
            
            query = query.order_by(CICDPlatform.name)
            
            result = await session.execute(query)
            platforms = result.scalars().all()
            
            return [
                {
                    "id": p.id,
                    "name": p.name,
                    "platform_type": p.platform_type,
                    "display_name": p.display_name,
                    "description": p.description,
                    "base_url": p.base_url,
                    "health_status": p.health_status,
                    "is_active": p.is_active,
                    "supports_parallel_jobs": p.supports_parallel_jobs,
                    "supports_test_reports": p.supports_test_reports,
                    "supports_artifacts": p.supports_artifacts,
                    "last_health_check": p.last_health_check.isoformat() if p.last_health_check else None,
                    "last_successful_job": p.last_successful_job.isoformat() if p.last_successful_job else None,
                    "created_at": p.created_at.isoformat(),
                    "updated_at": p.updated_at.isoformat()
                }
                for p in platforms
            ]
    
    async def check_platform_health(self, platform_id: int) -> str:
        """Check health status of a CI/CD platform"""
        
        async with get_async_session() as session:
            result = await session.execute(
                select(CICDPlatform).where(CICDPlatform.id == platform_id)
            )
            platform = result.scalar_one_or_none()
            
            if not platform:
                raise ValueError(f"Platform {platform_id} not found")
            
            health_status = "unknown"
            
            try:
                # Perform platform-specific health check
                if platform.platform_type == "jenkins":
                    health_status = await self._check_jenkins_health(platform)
                elif platform.platform_type == "github":
                    health_status = await self._check_github_health(platform)
                elif platform.platform_type == "azure_devops":
                    health_status = await self._check_azure_health(platform)
                elif platform.platform_type == "gitlab":
                    health_status = await self._check_gitlab_health(platform)
                else:
                    health_status = await self._check_generic_health(platform)
                
            except Exception as e:
                logger.error(f"Health check failed for platform {platform.name}: {e}")
                health_status = "unhealthy"
            
            # Update platform health status
            await session.execute(
                update(CICDPlatform)
                .where(CICDPlatform.id == platform_id)
                .values(
                    health_status=health_status,
                    last_health_check=datetime.utcnow()
                )
            )
            await session.commit()
            
            logger.info(f"Platform {platform.name} health check: {health_status}")
            return health_status
    
    async def process_webhook(
        self,
        platform_name: str,
        headers: Dict[str, str],
        payload: Dict[str, Any],
        source_ip: Optional[str] = None
    ) -> Dict[str, Any]:
        """Process incoming webhook from CI/CD platform"""
        
        async with get_async_session() as session:
            # Find platform
            result = await session.execute(
                select(CICDPlatform).where(CICDPlatform.name == platform_name)
            )
            platform = result.scalar_one_or_none()
            
            if not platform:
                raise ValueError(f"Platform '{platform_name}' not found")
            
            # Extract event details
            event_type = self._extract_event_type(platform.platform_type, headers, payload)
            event_id = self._extract_event_id(platform.platform_type, headers, payload)
            
            # Create deduplication key
            dedup_key = self._create_deduplication_key(platform.id, event_type, event_id, payload)
            
            # Check for duplicate events
            existing = await session.execute(
                select(WebhookEvent).where(
                    and_(
                        WebhookEvent.deduplication_key == dedup_key,
                        WebhookEvent.received_at > datetime.utcnow() - timedelta(hours=24)
                    )
                )
            )
            
            if existing.scalar_one_or_none():
                logger.info(f"Duplicate webhook event ignored: {dedup_key}")
                return {"status": "duplicate", "message": "Event already processed"}
            
            # Verify webhook signature
            signature_verified = False
            signature = headers.get('x-hub-signature-256') or headers.get('x-gitlab-token') or headers.get('authorization')
            
            if signature and platform.webhook_secret:
                verify_func = self.webhook_signatures.get(platform.platform_type)
                if verify_func:
                    signature_verified = verify_func(payload, signature, platform.webhook_secret)
            
            # Create webhook event record
            webhook_event = WebhookEvent(
                platform_id=platform.id,
                event_id=event_id,
                event_type=event_type,
                source_platform=platform.platform_type,
                source_ip=source_ip,
                user_agent=headers.get('user-agent'),
                headers=dict(headers),
                payload=payload,
                signature=signature,
                signature_verified=signature_verified,
                deduplication_key=dedup_key,
                processing_status="pending"
            )
            
            session.add(webhook_event)
            await session.commit()
            await session.refresh(webhook_event)
            
            # Process the webhook asynchronously
            asyncio.create_task(self._process_webhook_async(webhook_event.id))
            
            logger.info(f"Webhook event created: {webhook_event.id} ({event_type})")
            
            return {
                "status": "received",
                "event_id": webhook_event.id,
                "event_type": event_type,
                "signature_verified": signature_verified
            }
    
    async def _process_webhook_async(self, webhook_event_id: int):
        """Asynchronously process webhook event"""
        
        start_time = datetime.utcnow()
        
        async with get_async_session() as session:
            try:
                # Get webhook event
                result = await session.execute(
                    select(WebhookEvent).where(WebhookEvent.id == webhook_event_id)
                )
                event = result.scalar_one_or_none()
                
                if not event:
                    logger.error(f"Webhook event {webhook_event_id} not found")
                    return
                
                # Update processing status
                await session.execute(
                    update(WebhookEvent)
                    .where(WebhookEvent.id == webhook_event_id)
                    .values(processing_status="processing")
                )
                await session.commit()
                
                # Process based on event type
                pipeline_triggered = False
                job_created = False
                
                if event.event_type in ["push", "pull_request"]:
                    # Find matching pipeline configurations
                    from services.pipeline_service import PipelineService
                    pipeline_service = PipelineService()
                    
                    triggered_pipelines = await pipeline_service.trigger_pipelines_for_event(
                        event.platform_id, event.event_type, event.payload
                    )
                    
                    if triggered_pipelines:
                        pipeline_triggered = True
                        job_created = len(triggered_pipelines) > 0
                
                # Update webhook processing results
                processing_duration = int((datetime.utcnow() - start_time).total_seconds() * 1000)
                
                await session.execute(
                    update(WebhookEvent)
                    .where(WebhookEvent.id == webhook_event_id)
                    .values(
                        processing_status="completed",
                        processed_at=datetime.utcnow(),
                        processing_duration_ms=processing_duration,
                        pipeline_triggered=pipeline_triggered,
                        job_created=job_created
                    )
                )
                await session.commit()
                
                logger.info(f"Webhook {webhook_event_id} processed successfully")
                
            except Exception as e:
                logger.error(f"Error processing webhook {webhook_event_id}: {e}")
                
                await session.execute(
                    update(WebhookEvent)
                    .where(WebhookEvent.id == webhook_event_id)
                    .values(
                        processing_status="failed",
                        error_message=str(e),
                        retry_count=WebhookEvent.retry_count + 1
                    )
                )
                await session.commit()
    
    async def store_api_key(
        self,
        platform_id: int,
        key_name: str,
        key_type: str,
        key_data: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Securely store API key for platform authentication"""
        
        async with get_async_session() as session:
            # Encrypt the key data
            fernet = Fernet(self.encryption_key)
            salt = hashlib.sha256(f"{platform_id}_{key_name}_{datetime.utcnow()}".encode()).hexdigest()[:100]
            encrypted_key = fernet.encrypt(key_data.encode()).decode()
            
            api_key = CICDApiKey(
                platform_id=platform_id,
                key_name=key_name,
                key_type=key_type,
                description=kwargs.get('description'),
                key_data_encrypted=encrypted_key,
                key_salt=salt,
                key_permissions=kwargs.get('key_permissions', []),
                key_scopes=kwargs.get('key_scopes', []),
                expires_at=kwargs.get('expires_at'),
                rotation_schedule_days=kwargs.get('rotation_schedule_days'),
                created_by=kwargs.get('created_by')
            )
            
            session.add(api_key)
            await session.commit()
            await session.refresh(api_key)
            
            logger.info(f"API key stored for platform {platform_id}: {key_name}")
            
            return {
                "id": api_key.id,
                "key_name": api_key.key_name,
                "key_type": api_key.key_type,
                "created_at": api_key.created_at.isoformat(),
                "expires_at": api_key.expires_at.isoformat() if api_key.expires_at else None
            }
    
    async def get_decrypted_api_key(self, key_id: int) -> str:
        """Retrieve and decrypt API key"""
        
        async with get_async_session() as session:
            result = await session.execute(
                select(CICDApiKey).where(
                    and_(
                        CICDApiKey.id == key_id,
                        CICDApiKey.is_active == True
                    )
                )
            )
            api_key = result.scalar_one_or_none()
            
            if not api_key:
                raise ValueError(f"API key {key_id} not found or inactive")
            
            # Check expiration
            if api_key.expires_at and api_key.expires_at < datetime.utcnow():
                raise ValueError(f"API key {key_id} has expired")
            
            # Decrypt key data
            fernet = Fernet(self.encryption_key)
            decrypted_key = fernet.decrypt(api_key.key_data_encrypted.encode()).decode()
            
            # Update usage tracking
            await session.execute(
                update(CICDApiKey)
                .where(CICDApiKey.id == key_id)
                .values(
                    last_used_at=datetime.utcnow(),
                    usage_count=CICDApiKey.usage_count + 1
                )
            )
            await session.commit()
            
            return decrypted_key
    
    # Platform-specific health check methods
    async def _check_jenkins_health(self, platform: CICDPlatform) -> str:
        """Check Jenkins platform health"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{platform.base_url}/api/json"
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        return "healthy"
                    elif response.status in [401, 403]:
                        return "degraded"  # Authentication issue
                    else:
                        return "unhealthy"
        except Exception:
            return "unhealthy"
    
    async def _check_github_health(self, platform: CICDPlatform) -> str:
        """Check GitHub platform health"""
        try:
            async with aiohttp.ClientSession() as session:
                url = "https://api.github.com/rate_limit"
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        return "healthy"
                    else:
                        return "degraded"
        except Exception:
            return "unhealthy"
    
    async def _check_azure_health(self, platform: CICDPlatform) -> str:
        """Check Azure DevOps platform health"""
        try:
            async with aiohttp.ClientSession() as session:
                # Azure DevOps health check endpoint
                url = f"{platform.base_url}/_health"
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        return "healthy"
                    else:
                        return "degraded"
        except Exception:
            return "unhealthy"
    
    async def _check_gitlab_health(self, platform: CICDPlatform) -> str:
        """Check GitLab platform health"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{platform.base_url}/api/v4/version"
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        return "healthy"
                    else:
                        return "degraded"
        except Exception:
            return "unhealthy"
    
    async def _check_generic_health(self, platform: CICDPlatform) -> str:
        """Generic health check for custom platforms"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(platform.base_url, timeout=10) as response:
                    if response.status < 400:
                        return "healthy"
                    else:
                        return "degraded"
        except Exception:
            return "unhealthy"
    
    # Webhook signature verification methods
    def _verify_github_signature(self, payload: Dict[str, Any], signature: str, secret: str) -> bool:
        """Verify GitHub webhook signature"""
        try:
            expected_signature = "sha256=" + hmac.new(
                secret.encode(),
                json.dumps(payload, separators=(',', ':')).encode(),
                hashlib.sha256
            ).hexdigest()
            return hmac.compare_digest(signature, expected_signature)
        except Exception:
            return False
    
    def _verify_gitlab_signature(self, payload: Dict[str, Any], signature: str, secret: str) -> bool:
        """Verify GitLab webhook signature"""
        return signature == secret
    
    def _verify_jenkins_signature(self, payload: Dict[str, Any], signature: str, secret: str) -> bool:
        """Verify Jenkins webhook signature"""
        # Jenkins doesn't have built-in signature verification
        # This would be custom implementation based on setup
        return True
    
    def _verify_azure_signature(self, payload: Dict[str, Any], signature: str, secret: str) -> bool:
        """Verify Azure DevOps webhook signature"""
        # Azure DevOps uses basic auth or custom validation
        return True
    
    # Helper methods
    def _extract_event_type(self, platform_type: str, headers: Dict[str, str], payload: Dict[str, Any]) -> str:
        """Extract event type from webhook payload"""
        if platform_type == "github":
            return headers.get("x-github-event", "unknown")
        elif platform_type == "gitlab":
            return headers.get("x-gitlab-event", "unknown")
        elif platform_type == "azure_devops":
            return payload.get("eventType", "unknown")
        elif platform_type == "jenkins":
            return payload.get("build", {}).get("phase", "unknown")
        else:
            return payload.get("event_type", "unknown")
    
    def _extract_event_id(self, platform_type: str, headers: Dict[str, str], payload: Dict[str, Any]) -> Optional[str]:
        """Extract unique event ID from webhook payload"""
        if platform_type == "github":
            return headers.get("x-github-delivery")
        elif platform_type == "gitlab":
            return headers.get("x-gitlab-event-uuid")
        elif platform_type == "azure_devops":
            return payload.get("id")
        elif platform_type == "jenkins":
            return payload.get("build", {}).get("number")
        else:
            return payload.get("id")
    
    def _create_deduplication_key(
        self,
        platform_id: int,
        event_type: str,
        event_id: Optional[str],
        payload: Dict[str, Any]
    ) -> str:
        """Create deduplication key for webhook events"""
        key_data = f"{platform_id}_{event_type}_{event_id}"
        
        # Add additional unique identifiers based on payload
        if "repository" in payload:
            key_data += f"_{payload['repository'].get('id', '')}"
        if "pull_request" in payload:
            key_data += f"_{payload['pull_request'].get('id', '')}"
        if "push" in payload or "commits" in payload:
            commits = payload.get("commits", [])
            if commits:
                key_data += f"_{commits[-1].get('id', '')}"
        
        return hashlib.sha256(key_data.encode()).hexdigest()[:64]


# Create service instance
cicd_integration_service = CICDIntegrationService()