"""
WinTestLab v7 - Network Storage Service
Handles network shared folder operations for evidence storage at \\10.0.0.24\SharedFolder\WinTestLab\results\
Critical architecture component for remote coding agent access.
"""

import os
import asyncio
import aiofiles
import platform
import time
import socket
import shutil
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path, PurePath, WindowsPath
from typing import Dict, List, Optional, Any, Tuple, Union
import structlog
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, insert
from ..core.database import get_db_session

logger = structlog.get_logger(__name__)

# Network storage constants
NETWORK_BASE_PATH = r"\\10.0.0.24\SharedFolder\WinTestLab\results"
NETWORK_SERVER = "10.0.0.24"
NETWORK_TIMEOUT = 30  # seconds
MAX_RETRY_ATTEMPTS = 3
RETRY_DELAY = 5  # seconds
HEALTH_CHECK_INTERVAL = 60  # seconds


@dataclass
class NetworkStorageStatus:
    """Network storage status information"""
    is_online: bool
    response_time_ms: float
    last_check: datetime
    error_message: Optional[str] = None
    available_space_gb: Optional[float] = None
    total_space_gb: Optional[float] = None
    connectivity_score: float = 0.0


@dataclass 
class UploadResult:
    """Result of file upload operation"""
    success: bool
    local_path: str
    network_path: str
    file_size: int
    upload_duration_ms: int
    checksum: str
    error_message: Optional[str] = None
    retry_count: int = 0


class NetworkPathHandler:
    """Handles Windows UNC path operations across platforms"""
    
    @staticmethod
    def normalize_network_path(path: str) -> str:
        """Normalize network path for cross-platform compatibility"""
        if not path:
            return ""
        
        # Convert forward slashes to backslashes for Windows UNC paths
        normalized = path.replace('/', '\\')
        
        # Ensure proper UNC path format
        if not normalized.startswith('\\\\'):
            if normalized.startswith('\\'):
                normalized = '\\' + normalized
            else:
                normalized = '\\\\' + normalized
        
        # Remove trailing slashes
        normalized = normalized.rstrip('\\')
        
        return normalized
    
    @staticmethod
    def create_folder_structure(base_path: str, execution_id: int) -> str:
        """Create organized folder structure for evidence"""
        now = datetime.utcnow()
        year = now.strftime("%Y")
        month = now.strftime("%m")
        day = now.strftime("%d")
        
        folder_path = os.path.join(base_path, year, month, day, f"execution_{execution_id}")
        return NetworkPathHandler.normalize_network_path(folder_path)
    
    @staticmethod
    def generate_filename(evidence_type: str, execution_id: int, original_name: str = None) -> str:
        """Generate standardized filename for evidence"""
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
        
        if original_name:
            name, ext = os.path.splitext(original_name)
            filename = f"{evidence_type}_{execution_id}_{timestamp}{ext}"
        else:
            filename = f"{evidence_type}_{execution_id}_{timestamp}"
        
        # Sanitize filename for Windows compatibility
        filename = "".join(c for c in filename if c.isalnum() or c in "._-")
        return filename
    
    @staticmethod
    def validate_path_length(path: str) -> bool:
        """Validate path length for Windows compatibility"""
        # Windows has a 260 character path limit (can be extended but better to stay safe)
        return len(path) <= 240


class NetworkConnectivityManager:
    """Manages network connectivity monitoring and diagnostics"""
    
    def __init__(self):
        self.last_status = None
        self.consecutive_failures = 0
        self.max_failures = 5
        self.is_degraded = False
        
    async def check_server_connectivity(self, server_ip: str, timeout: int = 10) -> Tuple[bool, float, str]:
        """Check basic network connectivity to server"""
        try:
            start_time = time.time()
            
            # Use socket connection test for quick connectivity check
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            
            try:
                result = sock.connect_ex((server_ip, 445))  # SMB port
                response_time = (time.time() - start_time) * 1000
                
                if result == 0:
                    return True, response_time, "Connected successfully"
                else:
                    return False, response_time, f"Connection failed (error {result})"
            finally:
                sock.close()
                
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            return False, response_time, f"Network error: {str(e)}"
    
    async def ping_server(self, server_ip: str) -> Tuple[bool, float]:
        """Ping server to check basic connectivity"""
        try:
            start_time = time.time()
            
            if platform.system().lower() == "windows":
                ping_cmd = f"ping -n 1 -w 3000 {server_ip}"
            else:
                ping_cmd = f"ping -c 1 -W 3 {server_ip}"
            
            process = await asyncio.create_subprocess_shell(
                ping_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            response_time = (time.time() - start_time) * 1000
            
            return process.returncode == 0, response_time
            
        except Exception as e:
            logger.error("Failed to ping server", server_ip=server_ip, error=str(e))
            return False, 0.0
    
    async def check_smb_share_access(self, network_path: str) -> Tuple[bool, str]:
        """Check if SMB share is accessible"""
        try:
            # Platform-specific share access check
            if platform.system().lower() == "windows":
                return await self._check_windows_share(network_path)
            else:
                return await self._check_linux_share(network_path)
                
        except Exception as e:
            return False, f"SMB access check failed: {str(e)}"
    
    async def _check_windows_share(self, network_path: str) -> Tuple[bool, str]:
        """Check Windows SMB share access"""
        try:
            # Use dir command to check share accessibility
            cmd = f'dir "{network_path}" /A'
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                shell=True
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                return True, "Share accessible"
            else:
                error_msg = stderr.decode().strip() if stderr else "Unknown error"
                return False, f"Share not accessible: {error_msg}"
                
        except Exception as e:
            return False, f"Windows share check failed: {str(e)}"
    
    async def _check_linux_share(self, network_path: str) -> Tuple[bool, str]:
        """Check Linux SMB share access (if smbclient available)"""
        try:
            # Check if smbclient is available
            which_process = await asyncio.create_subprocess_shell(
                "which smbclient",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            await which_process.communicate()
            
            if which_process.returncode != 0:
                return False, "smbclient not available on Linux system"
            
            # Use smbclient to test connection
            server_ip = NETWORK_SERVER
            cmd = f"smbclient -L {server_ip} -N -T 10"
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                return True, "Share accessible via smbclient"
            else:
                error_msg = stderr.decode().strip() if stderr else "Unknown error"
                return False, f"SMB connection failed: {error_msg}"
                
        except Exception as e:
            return False, f"Linux share check failed: {str(e)}"


class NetworkStorageService:
    """Main network storage service for evidence management"""
    
    def __init__(self):
        self.base_network_path = NETWORK_BASE_PATH
        self.path_handler = NetworkPathHandler()
        self.connectivity_manager = NetworkConnectivityManager()
        self.current_status = NetworkStorageStatus(
            is_online=False,
            response_time_ms=0.0,
            last_check=datetime.utcnow(),
            connectivity_score=0.0
        )
        self._health_check_task = None
        self.fallback_enabled = True
        self.fallback_path = "./local_evidence_storage"
        
        # Create fallback directory
        Path(self.fallback_path).mkdir(parents=True, exist_ok=True)
        
        logger.info("NetworkStorageService initialized", 
                   network_path=self.base_network_path,
                   fallback_path=self.fallback_path)
    
    async def start_health_monitoring(self):
        """Start background health monitoring"""
        if self._health_check_task is None:
            self._health_check_task = asyncio.create_task(self._health_check_loop())
            logger.info("Network storage health monitoring started")
    
    async def stop_health_monitoring(self):
        """Stop background health monitoring"""
        if self._health_check_task:
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass
            self._health_check_task = None
            logger.info("Network storage health monitoring stopped")
    
    async def _health_check_loop(self):
        """Background health check loop"""
        while True:
            try:
                await self.check_network_health()
                await asyncio.sleep(HEALTH_CHECK_INTERVAL)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Health check loop error", error=str(e))
                await asyncio.sleep(HEALTH_CHECK_INTERVAL)
    
    async def check_network_health(self) -> NetworkStorageStatus:
        """Comprehensive network storage health check"""
        try:
            start_time = time.time()
            
            # Check basic connectivity
            ping_success, ping_time = await self.connectivity_manager.ping_server(NETWORK_SERVER)
            
            # Check socket connectivity
            sock_success, sock_time, sock_msg = await self.connectivity_manager.check_server_connectivity(NETWORK_SERVER)
            
            # Check SMB share access
            share_success, share_msg = await self.connectivity_manager.check_smb_share_access(self.base_network_path)
            
            # Calculate overall health
            total_time = (time.time() - start_time) * 1000
            is_healthy = ping_success and sock_success and share_success
            
            # Calculate connectivity score
            connectivity_score = 0.0
            if ping_success:
                connectivity_score += 0.3
            if sock_success:
                connectivity_score += 0.3
            if share_success:
                connectivity_score += 0.4
            
            # Adjust score based on response time
            if sock_time < 100:
                connectivity_score += 0.1
            elif sock_time < 500:
                connectivity_score += 0.05
            
            # Get space information if possible
            available_space, total_space = await self._get_space_info()
            
            status = NetworkStorageStatus(
                is_online=is_healthy,
                response_time_ms=sock_time,
                last_check=datetime.utcnow(),
                error_message=None if is_healthy else f"Ping: {ping_success}, Socket: {sock_msg}, Share: {share_msg}",
                available_space_gb=available_space,
                total_space_gb=total_space,
                connectivity_score=connectivity_score
            )
            
            self.current_status = status
            
            # Update database with health status
            await self._update_network_config_status(status)
            
            logger.info("Network health check completed",
                       is_online=is_healthy,
                       response_time_ms=sock_time,
                       connectivity_score=connectivity_score)
            
            return status
            
        except Exception as e:
            logger.error("Network health check failed", error=str(e))
            
            error_status = NetworkStorageStatus(
                is_online=False,
                response_time_ms=999999.0,
                last_check=datetime.utcnow(),
                error_message=str(e),
                connectivity_score=0.0
            )
            
            self.current_status = error_status
            return error_status
    
    async def _get_space_info(self) -> Tuple[Optional[float], Optional[float]]:
        """Get disk space information from network storage"""
        try:
            if platform.system().lower() == "windows":
                # Use wmic or PowerShell to get remote disk space
                cmd = f'wmic /node:"{NETWORK_SERVER}" logicaldisk get size,freespace,caption'
                
                process = await asyncio.create_subprocess_shell(
                    cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                stdout, stderr = await process.communicate()
                
                if process.returncode == 0:
                    output = stdout.decode()
                    # Parse wmic output to extract space info
                    # This is simplified - real implementation would parse the output properly
                    return None, None  # Placeholder
                
            return None, None
            
        except Exception as e:
            logger.warning("Failed to get space info", error=str(e))
            return None, None
    
    async def upload_file(
        self, 
        local_file_path: str, 
        execution_id: int, 
        evidence_type: str,
        original_filename: str = None,
        metadata: Dict[str, Any] = None
    ) -> UploadResult:
        """Upload file to network storage with retry logic"""
        
        start_time = time.time()
        retry_count = 0
        last_error = None
        
        # Validate local file
        local_path = Path(local_file_path)
        if not local_path.exists():
            return UploadResult(
                success=False,
                local_path=str(local_path),
                network_path="",
                file_size=0,
                upload_duration_ms=0,
                checksum="",
                error_message="Local file not found",
                retry_count=0
            )
        
        file_size = local_path.stat().st_size
        
        # Generate checksum
        checksum = await self._calculate_file_checksum(str(local_path))
        
        # Create network path structure
        network_folder = self.path_handler.create_folder_structure(self.base_network_path, execution_id)
        filename = self.path_handler.generate_filename(evidence_type, execution_id, original_filename or local_path.name)
        network_file_path = os.path.join(network_folder, filename)
        
        # Validate path length
        if not self.path_handler.validate_path_length(network_file_path):
            return UploadResult(
                success=False,
                local_path=str(local_path),
                network_path=network_file_path,
                file_size=file_size,
                upload_duration_ms=0,
                checksum=checksum,
                error_message="Network path too long for Windows compatibility",
                retry_count=0
            )
        
        # Attempt upload with retry logic
        for attempt in range(MAX_RETRY_ATTEMPTS):
            try:
                retry_count = attempt
                
                # Check network health before upload
                if not self.current_status.is_online:
                    await self.check_network_health()
                    
                    if not self.current_status.is_online:
                        if self.fallback_enabled:
                            return await self._upload_to_fallback(local_path, execution_id, evidence_type, checksum, file_size)
                        else:
                            raise Exception("Network storage offline and fallback disabled")
                
                # Create network directory structure
                await self._create_network_directory(network_folder)
                
                # Perform the actual file copy
                await self._copy_file_to_network(str(local_path), network_file_path)
                
                # Verify upload
                if await self._verify_network_file(network_file_path, checksum):
                    duration_ms = int((time.time() - start_time) * 1000)
                    
                    logger.info("File uploaded successfully",
                               local_path=str(local_path),
                               network_path=network_file_path,
                               file_size=file_size,
                               duration_ms=duration_ms,
                               retry_count=retry_count)
                    
                    return UploadResult(
                        success=True,
                        local_path=str(local_path),
                        network_path=network_file_path,
                        file_size=file_size,
                        upload_duration_ms=duration_ms,
                        checksum=checksum,
                        retry_count=retry_count
                    )
                else:
                    raise Exception("Upload verification failed")
                    
            except Exception as e:
                last_error = str(e)
                logger.warning(f"Upload attempt {attempt + 1} failed",
                             error=str(e),
                             local_path=str(local_path),
                             network_path=network_file_path)
                
                if attempt < MAX_RETRY_ATTEMPTS - 1:
                    await asyncio.sleep(RETRY_DELAY * (attempt + 1))  # Exponential backoff
        
        # All retries failed
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Try fallback if enabled
        if self.fallback_enabled:
            logger.info("Attempting fallback upload after network failure")
            return await self._upload_to_fallback(local_path, execution_id, evidence_type, checksum, file_size)
        
        return UploadResult(
            success=False,
            local_path=str(local_path),
            network_path=network_file_path,
            file_size=file_size,
            upload_duration_ms=duration_ms,
            checksum=checksum,
            error_message=f"Upload failed after {MAX_RETRY_ATTEMPTS} attempts: {last_error}",
            retry_count=retry_count
        )
    
    async def _upload_to_fallback(
        self, 
        local_path: Path, 
        execution_id: int, 
        evidence_type: str, 
        checksum: str, 
        file_size: int
    ) -> UploadResult:
        """Upload file to fallback local storage"""
        try:
            start_time = time.time()
            
            # Create fallback directory structure
            fallback_folder = Path(self.fallback_path) / f"execution_{execution_id}"
            fallback_folder.mkdir(parents=True, exist_ok=True)
            
            filename = self.path_handler.generate_filename(evidence_type, execution_id, local_path.name)
            fallback_file_path = fallback_folder / filename
            
            # Copy to fallback location
            shutil.copy2(str(local_path), str(fallback_file_path))
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            logger.info("File uploaded to fallback storage",
                       local_path=str(local_path),
                       fallback_path=str(fallback_file_path),
                       file_size=file_size,
                       duration_ms=duration_ms)
            
            return UploadResult(
                success=True,
                local_path=str(local_path),
                network_path=str(fallback_file_path),  # Using fallback path as network path
                file_size=file_size,
                upload_duration_ms=duration_ms,
                checksum=checksum,
                retry_count=0
            )
            
        except Exception as e:
            logger.error("Fallback upload failed", error=str(e))
            return UploadResult(
                success=False,
                local_path=str(local_path),
                network_path="",
                file_size=file_size,
                upload_duration_ms=0,
                checksum=checksum,
                error_message=f"Fallback upload failed: {str(e)}",
                retry_count=0
            )
    
    async def _create_network_directory(self, network_path: str):
        """Create directory structure on network storage"""
        try:
            if platform.system().lower() == "windows":
                # Use mkdir command with UNC path
                cmd = f'mkdir "{network_path}"'
                
                process = await asyncio.create_subprocess_shell(
                    cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    shell=True
                )
                
                stdout, stderr = await process.communicate()
                
                # Directory creation can fail if it already exists (which is OK)
                if process.returncode != 0:
                    error_output = stderr.decode().strip() if stderr else ""
                    if "already exists" not in error_output.lower():
                        logger.warning("Directory creation warning", 
                                     path=network_path, 
                                     error=error_output)
            else:
                # On Linux, try to create via mounted share or smbclient
                # This is a simplified implementation
                logger.warning("Network directory creation on Linux not fully implemented")
                
        except Exception as e:
            logger.error("Failed to create network directory", path=network_path, error=str(e))
            # Don't raise exception - the copy operation might still succeed
    
    async def _copy_file_to_network(self, local_path: str, network_path: str):
        """Copy file to network storage"""
        try:
            if platform.system().lower() == "windows":
                # Use robocopy for reliable file copying
                network_dir = os.path.dirname(network_path)
                filename = os.path.basename(network_path)
                local_dir = os.path.dirname(local_path)
                local_filename = os.path.basename(local_path)
                
                cmd = f'robocopy "{local_dir}" "{network_dir}" "{local_filename}" /R:2 /W:5'
                
                process = await asyncio.create_subprocess_shell(
                    cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    shell=True
                )
                
                stdout, stderr = await process.communicate()
                
                # Robocopy returns different exit codes (0-7 are success levels)
                if process.returncode > 7:
                    error_msg = stderr.decode().strip() if stderr else "Unknown error"
                    raise Exception(f"Robocopy failed: {error_msg}")
                
                # Rename file if needed
                if local_filename != filename:
                    old_path = os.path.join(network_dir, local_filename)
                    rename_cmd = f'ren "{old_path}" "{filename}"'
                    
                    rename_process = await asyncio.create_subprocess_shell(
                        rename_cmd,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE,
                        shell=True
                    )
                    
                    await rename_process.communicate()
                    
            else:
                # On Linux, try using smbclient or direct copy if mounted
                cmd = f'cp "{local_path}" "{network_path}"'
                
                process = await asyncio.create_subprocess_shell(
                    cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                stdout, stderr = await process.communicate()
                
                if process.returncode != 0:
                    error_msg = stderr.decode().strip() if stderr else "Unknown error"
                    raise Exception(f"File copy failed: {error_msg}")
                
        except Exception as e:
            logger.error("File copy to network failed", 
                        local_path=local_path,
                        network_path=network_path,
                        error=str(e))
            raise
    
    async def _verify_network_file(self, network_path: str, expected_checksum: str) -> bool:
        """Verify uploaded file integrity"""
        try:
            # Check if file exists and calculate checksum
            if platform.system().lower() == "windows":
                # Use PowerShell to check file and calculate hash
                ps_cmd = f'powershell -Command "if (Test-Path \'{network_path}\') {{ Get-FileHash \'{network_path}\' -Algorithm SHA256 | Select-Object -ExpandProperty Hash }} else {{ Write-Output \'FILE_NOT_FOUND\' }}"'
                
                process = await asyncio.create_subprocess_shell(
                    ps_cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    shell=True
                )
                
                stdout, stderr = await process.communicate()
                
                if process.returncode == 0:
                    output = stdout.decode().strip()
                    if output == "FILE_NOT_FOUND":
                        return False
                    
                    # Compare checksums (case-insensitive)
                    return output.lower() == expected_checksum.lower()
                    
            return False  # Simplified for non-Windows
            
        except Exception as e:
            logger.error("File verification failed", path=network_path, error=str(e))
            return False
    
    async def _calculate_file_checksum(self, file_path: str) -> str:
        """Calculate SHA-256 checksum of file"""
        try:
            sha256_hash = hashlib.sha256()
            
            async with aiofiles.open(file_path, 'rb') as f:
                while chunk := await f.read(8192):
                    sha256_hash.update(chunk)
            
            return sha256_hash.hexdigest().upper()
            
        except Exception as e:
            logger.error("Checksum calculation failed", file_path=file_path, error=str(e))
            return ""
    
    async def download_file(self, network_path: str, local_path: str) -> bool:
        """Download file from network storage"""
        try:
            if platform.system().lower() == "windows":
                cmd = f'copy "{network_path}" "{local_path}"'
            else:
                cmd = f'cp "{network_path}" "{local_path}"'
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                shell=True
            )
            
            stdout, stderr = await process.communicate()
            
            success = process.returncode == 0
            
            if success:
                logger.info("File downloaded successfully", 
                           network_path=network_path, 
                           local_path=local_path)
            else:
                error_msg = stderr.decode().strip() if stderr else "Unknown error"
                logger.error("File download failed", 
                           network_path=network_path, 
                           local_path=local_path,
                           error=error_msg)
            
            return success
            
        except Exception as e:
            logger.error("Download operation failed", error=str(e))
            return False
    
    async def delete_file(self, network_path: str) -> bool:
        """Delete file from network storage"""
        try:
            if platform.system().lower() == "windows":
                cmd = f'del "{network_path}"'
            else:
                cmd = f'rm "{network_path}"'
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                shell=True
            )
            
            stdout, stderr = await process.communicate()
            
            success = process.returncode == 0
            
            if success:
                logger.info("File deleted successfully", network_path=network_path)
            else:
                error_msg = stderr.decode().strip() if stderr else "Unknown error"
                logger.warning("File deletion failed", network_path=network_path, error=error_msg)
            
            return success
            
        except Exception as e:
            logger.error("Delete operation failed", error=str(e))
            return False
    
    async def list_files(self, network_path: str) -> List[Dict[str, Any]]:
        """List files in network directory"""
        try:
            files = []
            
            if platform.system().lower() == "windows":
                cmd = f'dir "{network_path}" /A:-D /B'  # Files only, bare format
                
                process = await asyncio.create_subprocess_shell(
                    cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    shell=True
                )
                
                stdout, stderr = await process.communicate()
                
                if process.returncode == 0:
                    output = stdout.decode().strip()
                    if output:
                        filenames = output.split('\n')
                        for filename in filenames:
                            filename = filename.strip()
                            if filename:
                                file_path = os.path.join(network_path, filename)
                                files.append({
                                    'name': filename,
                                    'path': file_path,
                                    'type': 'file'
                                })
            
            return files
            
        except Exception as e:
            logger.error("File listing failed", path=network_path, error=str(e))
            return []
    
    async def get_storage_info(self) -> Dict[str, Any]:
        """Get comprehensive storage information"""
        return {
            'network_path': self.base_network_path,
            'status': {
                'is_online': self.current_status.is_online,
                'response_time_ms': self.current_status.response_time_ms,
                'last_check': self.current_status.last_check.isoformat(),
                'connectivity_score': self.current_status.connectivity_score,
                'error_message': self.current_status.error_message
            },
            'space': {
                'available_gb': self.current_status.available_space_gb,
                'total_gb': self.current_status.total_space_gb
            },
            'fallback': {
                'enabled': self.fallback_enabled,
                'path': self.fallback_path
            },
            'settings': {
                'server': NETWORK_SERVER,
                'timeout': NETWORK_TIMEOUT,
                'max_retries': MAX_RETRY_ATTEMPTS,
                'retry_delay': RETRY_DELAY,
                'health_check_interval': HEALTH_CHECK_INTERVAL
            }
        }
    
    async def _update_network_config_status(self, status: NetworkStorageStatus):
        """Update network storage configuration in database"""
        try:
            async with get_db_session() as db:
                # Update network storage config table with current status
                update_query = """
                UPDATE network_storage_config 
                SET 
                    status = ?,
                    last_check = ?,
                    last_successful_check = CASE WHEN ? THEN ? ELSE last_successful_check END,
                    ping_ms = ?,
                    error_rate_percent = ?,
                    consecutive_failures = CASE WHEN ? THEN 0 ELSE consecutive_failures + 1 END,
                    updated_at = ?
                WHERE config_name = 'default_shared_storage'
                """
                
                await db.execute(update_query, (
                    'online' if status.is_online else 'offline',
                    status.last_check,
                    status.is_online,
                    status.last_check if status.is_online else None,
                    status.response_time_ms,
                    (1.0 - status.connectivity_score) * 100,  # Convert to error rate
                    status.is_online,
                    datetime.utcnow()
                ))
                
                await db.commit()
                
        except Exception as e:
            logger.error("Failed to update network config status", error=str(e))


# Global instance
network_storage_service = NetworkStorageService()

async def get_network_storage_service() -> NetworkStorageService:
    """Dependency to get network storage service"""
    return network_storage_service