"""
Build Artifact Service for WinTestLab v7

Manages build artifacts, storage backends, retention policies,
and lifecycle management for CI/CD pipeline outputs.
"""

import asyncio
import hashlib
import json
import logging
import os
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, BinaryIO, Union
from urllib.parse import urlparse
import aiofiles
from sqlalchemy import select, update, delete, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_async_session
from models.cicd_models import BuildArtifact, PipelineExecution

logger = logging.getLogger(__name__)


class StorageBackend:
    """Base class for storage backends"""
    
    async def store_file(self, file_path: str, content: BinaryIO, metadata: Dict[str, Any]) -> str:
        """Store file and return storage path"""
        raise NotImplementedError
    
    async def retrieve_file(self, storage_path: str) -> BinaryIO:
        """Retrieve file from storage"""
        raise NotImplementedError
    
    async def delete_file(self, storage_path: str) -> bool:
        """Delete file from storage"""
        raise NotImplementedError
    
    async def get_file_info(self, storage_path: str) -> Dict[str, Any]:
        """Get file information"""
        raise NotImplementedError


class LocalStorageBackend(StorageBackend):
    """Local filesystem storage backend"""
    
    def __init__(self, base_path: str = "/tmp/wintestlab/artifacts"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    async def store_file(self, file_path: str, content: BinaryIO, metadata: Dict[str, Any]) -> str:
        """Store file locally"""
        # Create subdirectory structure based on date
        today = datetime.now().strftime("%Y/%m/%d")
        storage_dir = self.base_path / today
        storage_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate unique filename
        file_name = Path(file_path).name
        storage_path = storage_dir / file_name
        
        # Handle filename conflicts
        counter = 1
        while storage_path.exists():
            name_parts = file_name.rsplit(".", 1)
            if len(name_parts) == 2:
                new_name = f"{name_parts[0]}_{counter}.{name_parts[1]}"
            else:
                new_name = f"{file_name}_{counter}"
            storage_path = storage_dir / new_name
            counter += 1
        
        # Write file
        async with aiofiles.open(storage_path, 'wb') as f:
            if hasattr(content, 'read'):
                data = content.read()
                if isinstance(data, str):
                    data = data.encode()
                await f.write(data)
            else:
                await f.write(content)
        
        return str(storage_path.relative_to(self.base_path))
    
    async def retrieve_file(self, storage_path: str) -> bytes:
        """Retrieve file from local storage"""
        full_path = self.base_path / storage_path
        if not full_path.exists():
            raise FileNotFoundError(f"Artifact not found: {storage_path}")
        
        async with aiofiles.open(full_path, 'rb') as f:
            return await f.read()
    
    async def delete_file(self, storage_path: str) -> bool:
        """Delete file from local storage"""
        try:
            full_path = self.base_path / storage_path
            if full_path.exists():
                full_path.unlink()
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete file {storage_path}: {e}")
            return False
    
    async def get_file_info(self, storage_path: str) -> Dict[str, Any]:
        """Get local file information"""
        full_path = self.base_path / storage_path
        if not full_path.exists():
            raise FileNotFoundError(f"Artifact not found: {storage_path}")
        
        stat = full_path.stat()
        return {
            "size": stat.st_size,
            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            "exists": True
        }


class S3StorageBackend(StorageBackend):
    """AWS S3 storage backend (placeholder implementation)"""
    
    def __init__(self, bucket_name: str, access_key: str, secret_key: str, region: str = "us-east-1"):
        self.bucket_name = bucket_name
        self.access_key = access_key
        self.secret_key = secret_key
        self.region = region
        # In a real implementation, initialize boto3 client here
    
    async def store_file(self, file_path: str, content: BinaryIO, metadata: Dict[str, Any]) -> str:
        """Store file in S3"""
        # Placeholder implementation
        # In real implementation, use boto3 to upload to S3
        key = f"artifacts/{datetime.now().strftime('%Y/%m/%d')}/{Path(file_path).name}"
        logger.info(f"Would upload to S3: s3://{self.bucket_name}/{key}")
        return key
    
    async def retrieve_file(self, storage_path: str) -> bytes:
        """Retrieve file from S3"""
        # Placeholder implementation
        raise NotImplementedError("S3 retrieval not implemented")
    
    async def delete_file(self, storage_path: str) -> bool:
        """Delete file from S3"""
        # Placeholder implementation
        logger.info(f"Would delete from S3: s3://{self.bucket_name}/{storage_path}")
        return True
    
    async def get_file_info(self, storage_path: str) -> Dict[str, Any]:
        """Get S3 file information"""
        # Placeholder implementation
        return {"size": 0, "exists": False}


class ArtifactService:
    """
    Service for managing build artifacts and storage
    """
    
    def __init__(self):
        self.storage_backends = {
            "local": LocalStorageBackend(),
            "s3": None,  # Initialize when needed
            "azure_blob": None,  # Initialize when needed
            "gcs": None  # Initialize when needed
        }
        self.default_backend = "local"
        self.supported_types = {
            "binary", "test_report", "coverage_report", "logs", 
            "documentation", "container_image", "package", "custom"
        }
    
    def _get_storage_backend(self, backend_type: str) -> StorageBackend:
        """Get storage backend instance"""
        if backend_type not in self.storage_backends:
            raise ValueError(f"Unsupported storage backend: {backend_type}")
        
        backend = self.storage_backends[backend_type]
        if backend is None:
            raise ValueError(f"Storage backend not configured: {backend_type}")
        
        return backend
    
    async def store_artifact(
        self,
        name: str,
        file_path: str,
        content: Union[bytes, BinaryIO],
        artifact_type: str,
        pipeline_execution_id: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Store a build artifact"""
        
        if artifact_type not in self.supported_types:
            raise ValueError(f"Unsupported artifact type: {artifact_type}")
        
        # Calculate file hash
        if isinstance(content, bytes):
            file_content = content
        else:
            if hasattr(content, 'read'):
                file_content = content.read()
                if isinstance(file_content, str):
                    file_content = file_content.encode()
            else:
                file_content = content
        
        md5_hash = hashlib.md5(file_content).hexdigest()
        sha256_hash = hashlib.sha256(file_content).hexdigest()
        file_size = len(file_content)
        
        # Determine storage backend
        storage_backend_type = kwargs.get("storage_backend", self.default_backend)
        storage_backend = self._get_storage_backend(storage_backend_type)
        
        # Store file
        storage_metadata = {
            "artifact_type": artifact_type,
            "original_name": name,
            "pipeline_execution_id": pipeline_execution_id,
            "upload_time": datetime.utcnow().isoformat()
        }
        
        try:
            storage_path = await storage_backend.store_file(file_path, file_content, storage_metadata)
        except Exception as e:
            logger.error(f"Failed to store artifact {name}: {e}")
            raise
        
        # Create database record
        async with get_async_session() as session:
            # Calculate retention
            retention_days = kwargs.get("retention_days", 30)
            expires_at = datetime.utcnow() + timedelta(days=retention_days) if retention_days else None
            
            artifact = BuildArtifact(
                pipeline_execution_id=pipeline_execution_id,
                name=name,
                display_name=kwargs.get("display_name", name),
                artifact_type=artifact_type,
                version=kwargs.get("version"),
                file_path=file_path,
                file_name=Path(file_path).name,
                file_size_bytes=file_size,
                mime_type=kwargs.get("mime_type"),
                storage_backend=storage_backend_type,
                storage_path=storage_path,
                storage_metadata=storage_metadata,
                md5_hash=md5_hash,
                sha256_hash=sha256_hash,
                is_public=kwargs.get("is_public", False),
                retention_days=retention_days,
                expires_at=expires_at,
                build_number=kwargs.get("build_number"),
                branch=kwargs.get("branch"),
                commit_hash=kwargs.get("commit_hash"),
                tags=kwargs.get("tags", []),
                description=kwargs.get("description"),
                metadata=kwargs.get("metadata", {})
            )
            
            session.add(artifact)
            await session.commit()
            await session.refresh(artifact)
            
            logger.info(f"Stored artifact: {name} (ID: {artifact.id}, Size: {file_size} bytes)")
            
            return {
                "id": artifact.id,
                "name": artifact.name,
                "artifact_type": artifact.artifact_type,
                "file_size_bytes": artifact.file_size_bytes,
                "storage_backend": artifact.storage_backend,
                "storage_path": artifact.storage_path,
                "md5_hash": artifact.md5_hash,
                "sha256_hash": artifact.sha256_hash,
                "expires_at": artifact.expires_at.isoformat() if artifact.expires_at else None,
                "created_at": artifact.created_at.isoformat()
            }
    
    async def get_artifact(self, artifact_id: int) -> Dict[str, Any]:
        """Get artifact metadata"""
        
        async with get_async_session() as session:
            result = await session.execute(
                select(BuildArtifact).where(BuildArtifact.id == artifact_id)
            )
            artifact = result.scalar_one_or_none()
            
            if not artifact:
                raise ValueError(f"Artifact {artifact_id} not found")
            
            return {
                "id": artifact.id,
                "pipeline_execution_id": artifact.pipeline_execution_id,
                "name": artifact.name,
                "display_name": artifact.display_name,
                "artifact_type": artifact.artifact_type,
                "version": artifact.version,
                "file_path": artifact.file_path,
                "file_name": artifact.file_name,
                "file_size_bytes": artifact.file_size_bytes,
                "mime_type": artifact.mime_type,
                "storage_backend": artifact.storage_backend,
                "storage_path": artifact.storage_path,
                "md5_hash": artifact.md5_hash,
                "sha256_hash": artifact.sha256_hash,
                "is_public": artifact.is_public,
                "download_count": artifact.download_count,
                "last_accessed": artifact.last_accessed.isoformat() if artifact.last_accessed else None,
                "retention_days": artifact.retention_days,
                "expires_at": artifact.expires_at.isoformat() if artifact.expires_at else None,
                "archived": artifact.archived,
                "archived_at": artifact.archived_at.isoformat() if artifact.archived_at else None,
                "build_number": artifact.build_number,
                "branch": artifact.branch,
                "commit_hash": artifact.commit_hash,
                "tags": artifact.tags,
                "description": artifact.description,
                "metadata": artifact.metadata,
                "created_at": artifact.created_at.isoformat(),
                "updated_at": artifact.updated_at.isoformat()
            }
    
    async def download_artifact(self, artifact_id: int) -> Tuple[bytes, Dict[str, Any]]:
        """Download artifact content"""
        
        async with get_async_session() as session:
            result = await session.execute(
                select(BuildArtifact).where(BuildArtifact.id == artifact_id)
            )
            artifact = result.scalar_one_or_none()
            
            if not artifact:
                raise ValueError(f"Artifact {artifact_id} not found")
            
            if artifact.archived:
                raise ValueError(f"Artifact {artifact_id} is archived")
            
            # Check expiration
            if artifact.expires_at and artifact.expires_at < datetime.utcnow():
                raise ValueError(f"Artifact {artifact_id} has expired")
            
            # Get storage backend and retrieve file
            storage_backend = self._get_storage_backend(artifact.storage_backend)
            
            try:
                file_content = await storage_backend.retrieve_file(artifact.storage_path)
                
                # Update download statistics
                await session.execute(
                    update(BuildArtifact)
                    .where(BuildArtifact.id == artifact_id)
                    .values(
                        download_count=BuildArtifact.download_count + 1,
                        last_accessed=datetime.utcnow()
                    )
                )
                await session.commit()
                
                metadata = {
                    "name": artifact.name,
                    "file_name": artifact.file_name,
                    "mime_type": artifact.mime_type,
                    "file_size": artifact.file_size_bytes,
                    "md5_hash": artifact.md5_hash,
                    "sha256_hash": artifact.sha256_hash
                }
                
                logger.info(f"Downloaded artifact: {artifact.name} (ID: {artifact_id})")
                
                return file_content, metadata
                
            except Exception as e:
                logger.error(f"Failed to download artifact {artifact_id}: {e}")
                raise
    
    async def get_artifacts(
        self,
        pipeline_execution_id: Optional[int] = None,
        artifact_type: Optional[str] = None,
        branch: Optional[str] = None,
        archived: bool = False,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get artifacts with optional filtering"""
        
        async with get_async_session() as session:
            query = select(BuildArtifact)
            
            if pipeline_execution_id:
                query = query.where(BuildArtifact.pipeline_execution_id == pipeline_execution_id)
            
            if artifact_type:
                query = query.where(BuildArtifact.artifact_type == artifact_type)
            
            if branch:
                query = query.where(BuildArtifact.branch == branch)
            
            query = query.where(BuildArtifact.archived == archived)
            
            query = query.order_by(BuildArtifact.created_at.desc()).limit(limit)
            
            result = await session.execute(query)
            artifacts = result.scalars().all()
            
            return [
                {
                    "id": artifact.id,
                    "pipeline_execution_id": artifact.pipeline_execution_id,
                    "name": artifact.name,
                    "display_name": artifact.display_name,
                    "artifact_type": artifact.artifact_type,
                    "version": artifact.version,
                    "file_size_bytes": artifact.file_size_bytes,
                    "storage_backend": artifact.storage_backend,
                    "is_public": artifact.is_public,
                    "download_count": artifact.download_count,
                    "last_accessed": artifact.last_accessed.isoformat() if artifact.last_accessed else None,
                    "expires_at": artifact.expires_at.isoformat() if artifact.expires_at else None,
                    "archived": artifact.archived,
                    "build_number": artifact.build_number,
                    "branch": artifact.branch,
                    "commit_hash": artifact.commit_hash,
                    "tags": artifact.tags,
                    "created_at": artifact.created_at.isoformat()
                }
                for artifact in artifacts
            ]
    
    async def delete_artifact(self, artifact_id: int) -> Dict[str, Any]:
        """Delete an artifact"""
        
        async with get_async_session() as session:
            result = await session.execute(
                select(BuildArtifact).where(BuildArtifact.id == artifact_id)
            )
            artifact = result.scalar_one_or_none()
            
            if not artifact:
                raise ValueError(f"Artifact {artifact_id} not found")
            
            # Delete from storage
            storage_backend = self._get_storage_backend(artifact.storage_backend)
            storage_deleted = await storage_backend.delete_file(artifact.storage_path)
            
            # Delete from database
            await session.execute(
                delete(BuildArtifact).where(BuildArtifact.id == artifact_id)
            )
            await session.commit()
            
            logger.info(f"Deleted artifact: {artifact.name} (ID: {artifact_id})")
            
            return {
                "id": artifact_id,
                "name": artifact.name,
                "storage_deleted": storage_deleted,
                "deleted_at": datetime.utcnow().isoformat()
            }
    
    async def archive_artifact(self, artifact_id: int) -> Dict[str, Any]:
        """Archive an artifact (mark as archived without deleting)"""
        
        async with get_async_session() as session:
            result = await session.execute(
                select(BuildArtifact).where(BuildArtifact.id == artifact_id)
            )
            artifact = result.scalar_one_or_none()
            
            if not artifact:
                raise ValueError(f"Artifact {artifact_id} not found")
            
            if artifact.archived:
                raise ValueError(f"Artifact {artifact_id} is already archived")
            
            # Mark as archived
            await session.execute(
                update(BuildArtifact)
                .where(BuildArtifact.id == artifact_id)
                .values(
                    archived=True,
                    archived_at=datetime.utcnow()
                )
            )
            await session.commit()
            
            logger.info(f"Archived artifact: {artifact.name} (ID: {artifact_id})")
            
            return {
                "id": artifact_id,
                "name": artifact.name,
                "archived_at": datetime.utcnow().isoformat()
            }
    
    async def cleanup_expired_artifacts(self) -> Dict[str, Any]:
        """Clean up expired artifacts"""
        
        cleanup_stats = {
            "artifacts_deleted": 0,
            "storage_freed_bytes": 0,
            "errors": []
        }
        
        async with get_async_session() as session:
            # Find expired artifacts
            result = await session.execute(
                select(BuildArtifact).where(
                    and_(
                        BuildArtifact.expires_at <= datetime.utcnow(),
                        BuildArtifact.archived == False
                    )
                )
            )
            expired_artifacts = result.scalars().all()
            
            for artifact in expired_artifacts:
                try:
                    # Delete from storage
                    storage_backend = self._get_storage_backend(artifact.storage_backend)
                    await storage_backend.delete_file(artifact.storage_path)
                    
                    # Delete from database
                    await session.execute(
                        delete(BuildArtifact).where(BuildArtifact.id == artifact.id)
                    )
                    
                    cleanup_stats["artifacts_deleted"] += 1
                    cleanup_stats["storage_freed_bytes"] += artifact.file_size_bytes
                    
                except Exception as e:
                    error_msg = f"Failed to delete expired artifact {artifact.id}: {e}"
                    cleanup_stats["errors"].append(error_msg)
                    logger.error(error_msg)
            
            await session.commit()
        
        logger.info(f"Cleanup completed: {cleanup_stats['artifacts_deleted']} artifacts deleted, "
                   f"{cleanup_stats['storage_freed_bytes']} bytes freed")
        
        return cleanup_stats
    
    async def get_storage_statistics(self) -> Dict[str, Any]:
        """Get storage statistics"""
        
        async with get_async_session() as session:
            # Total artifacts
            total_artifacts = await session.scalar(
                select(func.count()).select_from(BuildArtifact)
            )
            
            # Total storage used
            total_size = await session.scalar(
                select(func.sum(BuildArtifact.file_size_bytes)).select_from(BuildArtifact)
            ) or 0
            
            # Artifacts by type
            type_stats = await session.execute(
                select(
                    BuildArtifact.artifact_type,
                    func.count().label("count"),
                    func.sum(BuildArtifact.file_size_bytes).label("total_size")
                )
                .group_by(BuildArtifact.artifact_type)
            )
            
            # Artifacts by storage backend
            backend_stats = await session.execute(
                select(
                    BuildArtifact.storage_backend,
                    func.count().label("count"),
                    func.sum(BuildArtifact.file_size_bytes).label("total_size")
                )
                .group_by(BuildArtifact.storage_backend)
            )
            
            # Expiring soon (next 7 days)
            expiring_soon = await session.scalar(
                select(func.count()).select_from(BuildArtifact)
                .where(
                    and_(
                        BuildArtifact.expires_at <= datetime.utcnow() + timedelta(days=7),
                        BuildArtifact.expires_at > datetime.utcnow(),
                        BuildArtifact.archived == False
                    )
                )
            ) or 0
            
            return {
                "total_artifacts": total_artifacts or 0,
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size / (1024 * 1024), 2),
                "expiring_soon": expiring_soon,
                "by_type": [
                    {
                        "artifact_type": row.artifact_type,
                        "count": row.count,
                        "total_size_bytes": row.total_size or 0
                    }
                    for row in type_stats
                ],
                "by_storage_backend": [
                    {
                        "storage_backend": row.storage_backend,
                        "count": row.count,
                        "total_size_bytes": row.total_size or 0
                    }
                    for row in backend_stats
                ]
            }


# Create service instance
artifact_service = ArtifactService()