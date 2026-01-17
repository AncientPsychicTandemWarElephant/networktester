"""
Webhook Handlers for WinTestLab v7

Platform-specific webhook handlers for GitHub, Jenkins, Azure DevOps,
GitLab, and other CI/CD systems with signature verification and event processing.
"""

import hashlib
import hmac
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class BaseWebhookHandler(ABC):
    """Base class for platform-specific webhook handlers"""
    
    def __init__(self, platform_name: str):
        self.platform_name = platform_name
    
    @abstractmethod
    def verify_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """Verify webhook signature"""
        pass
    
    @abstractmethod
    def extract_event_type(self, headers: Dict[str, str], payload: Dict[str, Any]) -> str:
        """Extract event type from webhook"""
        pass
    
    @abstractmethod
    def extract_event_data(self, headers: Dict[str, str], payload: Dict[str, Any]) -> Dict[str, Any]:
        """Extract relevant data from webhook event"""
        pass
    
    @abstractmethod
    def should_process_event(self, event_type: str, event_data: Dict[str, Any]) -> bool:
        """Determine if event should trigger pipeline processing"""
        pass


class GitHubWebhookHandler(BaseWebhookHandler):
    """GitHub webhook handler"""
    
    def __init__(self):
        super().__init__("github")
        self.supported_events = {
            "push", "pull_request", "release", "create", "delete",
            "workflow_run", "workflow_job", "check_run", "check_suite"
        }
    
    def verify_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """Verify GitHub webhook signature"""
        if not signature.startswith("sha256="):
            return False
        
        expected_signature = "sha256=" + hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(signature, expected_signature)
    
    def extract_event_type(self, headers: Dict[str, str], payload: Dict[str, Any]) -> str:
        """Extract event type from GitHub webhook"""
        return headers.get("x-github-event", "unknown")
    
    def extract_event_data(self, headers: Dict[str, str], payload: Dict[str, Any]) -> Dict[str, Any]:
        """Extract GitHub event data"""
        event_type = self.extract_event_type(headers, payload)
        
        base_data = {
            "event_type": event_type,
            "event_id": headers.get("x-github-delivery"),
            "repository": payload.get("repository", {}),
            "sender": payload.get("sender", {}),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if event_type == "push":
            return {
                **base_data,
                "ref": payload.get("ref"),
                "branch": payload.get("ref", "").replace("refs/heads/", ""),
                "before": payload.get("before"),
                "after": payload.get("after"),
                "commits": payload.get("commits", []),
                "pusher": payload.get("pusher", {}),
                "forced": payload.get("forced", False),
                "created": payload.get("created", False),
                "deleted": payload.get("deleted", False)
            }
        
        elif event_type == "pull_request":
            pr = payload.get("pull_request", {})
            return {
                **base_data,
                "action": payload.get("action"),
                "number": pr.get("number"),
                "title": pr.get("title"),
                "state": pr.get("state"),
                "merged": pr.get("merged", False),
                "base_branch": pr.get("base", {}).get("ref"),
                "head_branch": pr.get("head", {}).get("ref"),
                "head_sha": pr.get("head", {}).get("sha"),
                "base_sha": pr.get("base", {}).get("sha"),
                "user": pr.get("user", {}),
                "labels": [label.get("name") for label in pr.get("labels", [])]
            }
        
        elif event_type == "release":
            release = payload.get("release", {})
            return {
                **base_data,
                "action": payload.get("action"),
                "tag_name": release.get("tag_name"),
                "name": release.get("name"),
                "draft": release.get("draft", False),
                "prerelease": release.get("prerelease", False),
                "published_at": release.get("published_at")
            }
        
        elif event_type in ["workflow_run", "workflow_job"]:
            workflow = payload.get("workflow_run") or payload.get("workflow_job", {})
            return {
                **base_data,
                "action": payload.get("action"),
                "workflow_id": workflow.get("id"),
                "workflow_name": workflow.get("name"),
                "status": workflow.get("status"),
                "conclusion": workflow.get("conclusion"),
                "branch": workflow.get("head_branch"),
                "commit_sha": workflow.get("head_sha"),
                "run_number": workflow.get("run_number"),
                "url": workflow.get("html_url")
            }
        
        return base_data
    
    def should_process_event(self, event_type: str, event_data: Dict[str, Any]) -> bool:
        """Determine if GitHub event should be processed"""
        if event_type not in self.supported_events:
            return False
        
        # Always process push events to main branches
        if event_type == "push":
            branch = event_data.get("branch", "")
            if branch in ["main", "master", "develop"]:
                return True
            # Process feature branch pushes
            return not event_data.get("deleted", False)
        
        # Process PR events for opened, synchronized, and closed actions
        if event_type == "pull_request":
            action = event_data.get("action", "")
            return action in ["opened", "synchronize", "closed", "reopened"]
        
        # Process successful workflow runs
        if event_type == "workflow_run":
            action = event_data.get("action", "")
            status = event_data.get("status", "")
            return action == "completed" and status == "completed"
        
        # Process release events
        if event_type == "release":
            action = event_data.get("action", "")
            return action in ["published", "released"]
        
        return True


class GitLabWebhookHandler(BaseWebhookHandler):
    """GitLab webhook handler"""
    
    def __init__(self):
        super().__init__("gitlab")
        self.supported_events = {
            "push", "merge_request", "pipeline", "job", "release", "tag_push"
        }
    
    def verify_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """Verify GitLab webhook signature (token-based)"""
        return signature == secret
    
    def extract_event_type(self, headers: Dict[str, str], payload: Dict[str, Any]) -> str:
        """Extract event type from GitLab webhook"""
        # GitLab uses object_kind to indicate event type
        object_kind = payload.get("object_kind", "")
        
        # Map GitLab object kinds to standard event types
        event_mapping = {
            "push": "push",
            "merge_request": "pull_request",
            "pipeline": "pipeline",
            "build": "job",
            "release": "release",
            "tag_push": "tag_push"
        }
        
        return event_mapping.get(object_kind, object_kind)
    
    def extract_event_data(self, headers: Dict[str, str], payload: Dict[str, Any]) -> Dict[str, Any]:
        """Extract GitLab event data"""
        event_type = self.extract_event_type(headers, payload)
        
        base_data = {
            "event_type": event_type,
            "event_id": headers.get("x-gitlab-event-uuid"),
            "project": payload.get("project", {}),
            "user": payload.get("user", {}),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if event_type == "push":
            return {
                **base_data,
                "ref": payload.get("ref"),
                "branch": payload.get("ref", "").replace("refs/heads/", ""),
                "before": payload.get("before"),
                "after": payload.get("after"),
                "commits": payload.get("commits", []),
                "total_commits_count": payload.get("total_commits_count", 0),
                "checkout_sha": payload.get("checkout_sha")
            }
        
        elif event_type == "pull_request":  # merge_request in GitLab
            mr = payload.get("object_attributes", {})
            return {
                **base_data,
                "action": mr.get("action"),
                "iid": mr.get("iid"),
                "title": mr.get("title"),
                "state": mr.get("state"),
                "merge_status": mr.get("merge_status"),
                "source_branch": mr.get("source_branch"),
                "target_branch": mr.get("target_branch"),
                "source_sha": mr.get("last_commit", {}).get("id"),
                "target_sha": mr.get("target", {}).get("sha"),
                "user": mr.get("author", {}),
                "labels": [label.get("title") for label in payload.get("labels", [])]
            }
        
        elif event_type == "pipeline":
            pipeline = payload.get("object_attributes", {})
            return {
                **base_data,
                "pipeline_id": pipeline.get("id"),
                "status": pipeline.get("status"),
                "stage": pipeline.get("stage"),
                "ref": pipeline.get("ref"),
                "sha": pipeline.get("sha"),
                "duration": pipeline.get("duration"),
                "finished_at": pipeline.get("finished_at"),
                "variables": pipeline.get("variables", [])
            }
        
        return base_data
    
    def should_process_event(self, event_type: str, event_data: Dict[str, Any]) -> bool:
        """Determine if GitLab event should be processed"""
        if event_type not in self.supported_events:
            return False
        
        if event_type == "push":
            branch = event_data.get("branch", "")
            # Process main branch pushes and feature branches
            return branch and not event_data.get("after", "").startswith("0000000")
        
        if event_type == "pull_request":
            action = event_data.get("action", "")
            return action in ["open", "update", "merge", "close", "reopen"]
        
        if event_type == "pipeline":
            status = event_data.get("status", "")
            return status in ["success", "failed", "canceled"]
        
        return True


class JenkinsWebhookHandler(BaseWebhookHandler):
    """Jenkins webhook handler"""
    
    def __init__(self):
        super().__init__("jenkins")
        self.supported_events = {
            "build", "job", "pipeline"
        }
    
    def verify_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """Jenkins doesn't have built-in signature verification"""
        # Jenkins typically relies on network security or basic auth
        # Custom implementation would depend on specific Jenkins setup
        return True
    
    def extract_event_type(self, headers: Dict[str, str], payload: Dict[str, Any]) -> str:
        """Extract event type from Jenkins webhook"""
        # Jenkins notifications typically indicate build events
        if "build" in payload:
            return "build"
        elif "job" in payload:
            return "job"
        else:
            return "pipeline"
    
    def extract_event_data(self, headers: Dict[str, str], payload: Dict[str, Any]) -> Dict[str, Any]:
        """Extract Jenkins event data"""
        event_type = self.extract_event_type(headers, payload)
        
        base_data = {
            "event_type": event_type,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if "build" in payload:
            build = payload["build"]
            return {
                **base_data,
                "job_name": payload.get("name"),
                "build_number": build.get("number"),
                "build_url": build.get("full_url"),
                "status": build.get("status"),
                "phase": build.get("phase"),
                "result": build.get("result"),
                "duration": build.get("duration"),
                "timestamp": build.get("timestamp"),
                "parameters": build.get("parameters", {}),
                "scm": build.get("scm", {})
            }
        
        return base_data
    
    def should_process_event(self, event_type: str, event_data: Dict[str, Any]) -> bool:
        """Determine if Jenkins event should be processed"""
        if event_type not in self.supported_events:
            return False
        
        # Process completed builds
        phase = event_data.get("phase", "")
        return phase in ["COMPLETED", "FINALIZED"]


class AzureDevOpsWebhookHandler(BaseWebhookHandler):
    """Azure DevOps webhook handler"""
    
    def __init__(self):
        super().__init__("azure_devops")
        self.supported_events = {
            "git.push", "git.pullrequest.created", "git.pullrequest.updated",
            "build.complete", "release.deployment.completed"
        }
    
    def verify_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """Azure DevOps uses basic auth or custom verification"""
        # Implementation depends on Azure DevOps configuration
        return True
    
    def extract_event_type(self, headers: Dict[str, str], payload: Dict[str, Any]) -> str:
        """Extract event type from Azure DevOps webhook"""
        return payload.get("eventType", "unknown")
    
    def extract_event_data(self, headers: Dict[str, str], payload: Dict[str, Any]) -> Dict[str, Any]:
        """Extract Azure DevOps event data"""
        event_type = self.extract_event_type(headers, payload)
        resource = payload.get("resource", {})
        
        base_data = {
            "event_type": event_type,
            "event_id": payload.get("id"),
            "subscription_id": payload.get("subscriptionId"),
            "notification_id": payload.get("notificationId"),
            "timestamp": payload.get("createdDate", datetime.utcnow().isoformat())
        }
        
        if event_type == "git.push":
            return {
                **base_data,
                "repository": resource.get("repository", {}),
                "pushed_by": resource.get("pushedBy", {}),
                "ref_updates": resource.get("refUpdates", []),
                "commits": resource.get("commits", []),
                "push_id": resource.get("pushId"),
                "date": resource.get("date")
            }
        
        elif event_type.startswith("git.pullrequest"):
            return {
                **base_data,
                "pull_request_id": resource.get("pullRequestId"),
                "title": resource.get("title"),
                "status": resource.get("status"),
                "source_branch": resource.get("sourceRefName"),
                "target_branch": resource.get("targetRefName"),
                "created_by": resource.get("createdBy", {}),
                "repository": resource.get("repository", {})
            }
        
        elif event_type == "build.complete":
            return {
                **base_data,
                "build_id": resource.get("id"),
                "build_number": resource.get("buildNumber"),
                "status": resource.get("status"),
                "result": resource.get("result"),
                "queue_time": resource.get("queueTime"),
                "start_time": resource.get("startTime"),
                "finish_time": resource.get("finishTime"),
                "repository": resource.get("repository", {}),
                "definition": resource.get("definition", {})
            }
        
        return base_data
    
    def should_process_event(self, event_type: str, event_data: Dict[str, Any]) -> bool:
        """Determine if Azure DevOps event should be processed"""
        if event_type not in self.supported_events:
            return False
        
        if event_type == "git.push":
            # Process pushes to monitored branches
            ref_updates = event_data.get("ref_updates", [])
            return any(
                ref.get("name", "").startswith("refs/heads/")
                for ref in ref_updates
            )
        
        if event_type.startswith("git.pullrequest"):
            return True
        
        if event_type == "build.complete":
            status = event_data.get("status", "")
            return status == "completed"
        
        return True


class CircleCIWebhookHandler(BaseWebhookHandler):
    """CircleCI webhook handler"""
    
    def __init__(self):
        super().__init__("circleci")
        self.supported_events = {
            "workflow-completed", "job-completed"
        }
    
    def verify_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """CircleCI webhook signature verification"""
        expected_signature = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(signature, expected_signature)
    
    def extract_event_type(self, headers: Dict[str, str], payload: Dict[str, Any]) -> str:
        """Extract event type from CircleCI webhook"""
        return payload.get("type", "unknown")
    
    def extract_event_data(self, headers: Dict[str, str], payload: Dict[str, Any]) -> Dict[str, Any]:
        """Extract CircleCI event data"""
        event_type = self.extract_event_type(headers, payload)
        
        base_data = {
            "event_type": event_type,
            "event_id": payload.get("id"),
            "timestamp": payload.get("happened_at", datetime.utcnow().isoformat())
        }
        
        if event_type == "workflow-completed":
            workflow = payload.get("workflow", {})
            return {
                **base_data,
                "workflow_id": workflow.get("id"),
                "workflow_name": workflow.get("name"),
                "status": workflow.get("status"),
                "created_at": workflow.get("created_at"),
                "stopped_at": workflow.get("stopped_at"),
                "url": workflow.get("url"),
                "project": payload.get("project", {})
            }
        
        elif event_type == "job-completed":
            job = payload.get("job", {})
            return {
                **base_data,
                "job_id": job.get("id"),
                "job_name": job.get("name"),
                "status": job.get("status"),
                "started_at": job.get("started_at"),
                "stopped_at": job.get("stopped_at"),
                "project": payload.get("project", {})
            }
        
        return base_data
    
    def should_process_event(self, event_type: str, event_data: Dict[str, Any]) -> bool:
        """Determine if CircleCI event should be processed"""
        if event_type not in self.supported_events:
            return False
        
        # Process completed workflows and jobs
        status = event_data.get("status", "")
        return status in ["success", "failed", "canceled"]


class WebhookHandlerFactory:
    """Factory for creating platform-specific webhook handlers"""
    
    handlers = {
        "github": GitHubWebhookHandler,
        "gitlab": GitLabWebhookHandler,
        "jenkins": JenkinsWebhookHandler,
        "azure_devops": AzureDevOpsWebhookHandler,
        "circleci": CircleCIWebhookHandler
    }
    
    @classmethod
    def get_handler(cls, platform_type: str) -> BaseWebhookHandler:
        """Get webhook handler for platform type"""
        handler_class = cls.handlers.get(platform_type)
        if not handler_class:
            raise ValueError(f"No webhook handler available for platform: {platform_type}")
        
        return handler_class()
    
    @classmethod
    def get_supported_platforms(cls) -> List[str]:
        """Get list of supported platform types"""
        return list(cls.handlers.keys())


# Webhook processing utilities
class WebhookProcessor:
    """Main webhook processing coordinator"""
    
    def __init__(self):
        self.handlers = {}
        self._initialize_handlers()
    
    def _initialize_handlers(self):
        """Initialize all webhook handlers"""
        for platform_type in WebhookHandlerFactory.get_supported_platforms():
            self.handlers[platform_type] = WebhookHandlerFactory.get_handler(platform_type)
    
    async def process_webhook(
        self,
        platform_type: str,
        headers: Dict[str, str],
        payload: Dict[str, Any],
        secret: Optional[str] = None
    ) -> Dict[str, Any]:
        """Process webhook event"""
        
        if platform_type not in self.handlers:
            raise ValueError(f"Unsupported platform: {platform_type}")
        
        handler = self.handlers[platform_type]
        
        # Verify signature if secret provided
        signature_verified = True
        if secret:
            signature = headers.get("x-hub-signature-256") or headers.get("x-gitlab-token") or headers.get("authorization")
            if signature:
                payload_bytes = json.dumps(payload, separators=(',', ':')).encode()
                signature_verified = handler.verify_signature(payload_bytes, signature, secret)
        
        # Extract event information
        event_type = handler.extract_event_type(headers, payload)
        event_data = handler.extract_event_data(headers, payload)
        
        # Determine if event should be processed
        should_process = handler.should_process_event(event_type, event_data)
        
        result = {
            "platform_type": platform_type,
            "event_type": event_type,
            "event_data": event_data,
            "signature_verified": signature_verified,
            "should_process": should_process,
            "processed_at": datetime.utcnow().isoformat()
        }
        
        logger.info(f"Processed {platform_type} webhook: {event_type} (should_process: {should_process})")
        
        return result


# Create global webhook processor
webhook_processor = WebhookProcessor()