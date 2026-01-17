"""
File operation handlers for advanced test interactions
"""
import os
import logging
from pathlib import Path
from typing import List, Optional, Union


class FileOperations:
    """Handles file upload, download and file-related test operations"""
    
    def __init__(self, page):
        self.page = page
        self.logger = logging.getLogger(__name__)
    
    def upload_file(self, selector: str, file_path: Union[str, Path]) -> None:
        """
        Upload a file to a file input element
        
        Args:
            selector: CSS selector for the file input element
            file_path: Path to the file to upload
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If selector is empty
        """
        if not selector:
            raise ValueError("Selector cannot be empty")
        
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        self.logger.info(f"Uploading file {file_path} to selector {selector}")
        
        try:
            self.page.set_input_files(selector, str(file_path))
            self.logger.info("File upload successful")
        except Exception as e:
            self.logger.error(f"File upload failed: {e}")
            raise
    
    def upload_multiple_files(self, selector: str, file_paths: List[Union[str, Path]]) -> None:
        """
        Upload multiple files to a file input element
        
        Args:
            selector: CSS selector for the file input element
            file_paths: List of file paths to upload
        """
        if not selector:
            raise ValueError("Selector cannot be empty")
        
        # Validate all files exist
        validated_paths = []
        for file_path in file_paths:
            path = Path(file_path)
            if not path.exists():
                raise FileNotFoundError(f"File not found: {path}")
            validated_paths.append(str(path))
        
        self.logger.info(f"Uploading {len(validated_paths)} files to selector {selector}")
        
        try:
            self.page.set_input_files(selector, validated_paths)
            self.logger.info("Multiple file upload successful")
        except Exception as e:
            self.logger.error(f"Multiple file upload failed: {e}")
            raise
    
    def download_file(self, download_selector: str, expected_filename: Optional[str] = None, 
                     timeout: int = 30000) -> str:
        """
        Handle file download by clicking an element and capturing the download
        
        Args:
            download_selector: CSS selector for the download trigger element
            expected_filename: Expected filename (optional)
            timeout: Download timeout in milliseconds
            
        Returns:
            Path to the downloaded file
        """
        self.logger.info(f"Initiating download via selector {download_selector}")
        
        try:
            # Start waiting for download before clicking
            with self.page.expect_download(timeout=timeout) as download_info:
                self.page.click(download_selector)
            
            download = download_info.value
            
            # Get the suggested filename
            filename = download.suggested_filename
            if expected_filename and filename != expected_filename:
                self.logger.warning(f"Downloaded filename '{filename}' doesn't match expected '{expected_filename}'")
            
            # Save to downloads folder
            downloads_path = Path.home() / "Downloads" / filename
            download.save_as(downloads_path)
            
            self.logger.info(f"File downloaded successfully to {downloads_path}")
            return str(downloads_path)
            
        except Exception as e:
            self.logger.error(f"File download failed: {e}")
            raise
    
    def clear_file_input(self, selector: str) -> None:
        """
        Clear a file input element
        
        Args:
            selector: CSS selector for the file input element
        """
        if not selector:
            raise ValueError("Selector cannot be empty")
        
        self.logger.info(f"Clearing file input {selector}")
        
        try:
            self.page.set_input_files(selector, [])
            self.logger.info("File input cleared successfully")
        except Exception as e:
            self.logger.error(f"Failed to clear file input: {e}")
            raise
    
    def get_file_input_files(self, selector: str) -> List[str]:
        """
        Get the files currently selected in a file input
        
        Args:
            selector: CSS selector for the file input element
            
        Returns:
            List of selected file names
        """
        try:
            # Use JavaScript to get the file names
            files = self.page.evaluate(f"""
                () => {{
                    const input = document.querySelector('{selector}');
                    if (!input || !input.files) return [];
                    return Array.from(input.files).map(file => file.name);
                }}
            """)
            return files or []
        except Exception as e:
            self.logger.error(f"Failed to get file input files: {e}")
            return []
    
    def validate_file_size(self, file_path: Union[str, Path], max_size_mb: float) -> bool:
        """
        Validate that a file is within size limits before upload
        
        Args:
            file_path: Path to the file to validate
            max_size_mb: Maximum allowed size in megabytes
            
        Returns:
            True if file is within limits, False otherwise
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        file_size_mb = file_path.stat().st_size / (1024 * 1024)
        is_valid = file_size_mb <= max_size_mb
        
        self.logger.info(f"File {file_path.name} size: {file_size_mb:.2f}MB, limit: {max_size_mb}MB, valid: {is_valid}")
        
        return is_valid