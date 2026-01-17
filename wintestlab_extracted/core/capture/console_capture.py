"""
Console log capture for browser testing.
Captures all console output including errors, warnings, and stack traces.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional


class ConsoleCapture:
    """Captures and organizes browser console output."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """Initialize console capture."""
        self.logger = logger or logging.getLogger(__name__)
        self.console_data: Dict[str, List[Dict[str, Any]]] = {
            'errors': [],
            'warnings': [],
            'info': [],
            'debug': [],
            'all': []
        }
        self.page_errors: List[Dict[str, Any]] = []
        
    def setup(self, page) -> None:
        """
        Attach console listeners to Playwright page.
        
        Args:
            page: Playwright page object
        """
        self.logger.info("Setting up console capture")
        
        # Capture console messages
        page.on('console', self._handle_console_message)
        
        # Capture page errors (uncaught exceptions)
        page.on('pageerror', self._handle_page_error)
        
        # Capture request failures that might log errors
        page.on('requestfailed', self._handle_request_failure)
        
    def _handle_console_message(self, msg) -> None:
        """Process console messages from the browser."""
        try:
            # Extract message details
            message_data = {
                'type': msg.type,
                'text': msg.text,
                'timestamp': datetime.now().isoformat(),
                'args': [],
                'location': {
                    'url': msg.location.get('url', '') if hasattr(msg.location, 'get') else '',
                    'line': msg.location.get('lineNumber', 0) if hasattr(msg.location, 'get') else 0,
                    'column': msg.location.get('columnNumber', 0) if hasattr(msg.location, 'get') else 0
                }
            }
            
            # Try to get argument values
            try:
                for arg in msg.args:
                    message_data['args'].append(arg.json_value())
            except:
                # Fallback if args can't be serialized
                message_data['args'] = ['<unable to serialize>']
            
            # Add to appropriate category
            self.console_data['all'].append(message_data)
            
            if msg.type == 'error':
                self.console_data['errors'].append(message_data)
                self.logger.error(f"Console error: {msg.text}")
            elif msg.type == 'warning':
                self.console_data['warnings'].append(message_data)
                self.logger.warning(f"Console warning: {msg.text}")
            elif msg.type in ['log', 'info']:
                self.console_data['info'].append(message_data)
            elif msg.type == 'debug':
                self.console_data['debug'].append(message_data)
                
        except Exception as e:
            self.logger.error(f"Error handling console message: {e}")
            
    def _handle_page_error(self, error) -> None:
        """Handle uncaught page errors."""
        error_data = {
            'type': 'page_error',
            'message': str(error),
            'timestamp': datetime.now().isoformat(),
            'stack': error.stack if hasattr(error, 'stack') else None
        }
        
        self.page_errors.append(error_data)
        self.console_data['errors'].append(error_data)
        self.logger.error(f"Page error: {error}")
        
    def _handle_request_failure(self, request) -> None:
        """Log network request failures that might indicate errors."""
        failure_data = {
            'type': 'network_error',
            'url': request.url,
            'method': request.method,
            'failure': request.failure,
            'timestamp': datetime.now().isoformat()
        }
        
        self.console_data['errors'].append(failure_data)
        
    def get_error_summary(self) -> Dict[str, Any]:
        """Get a summary of errors for quick analysis."""
        return {
            'error_count': len(self.console_data['errors']),
            'warning_count': len(self.console_data['warnings']),
            'page_errors': len(self.page_errors),
            'first_error': self.console_data['errors'][0] if self.console_data['errors'] else None,
            'unique_errors': self._get_unique_errors()
        }
        
    def _get_unique_errors(self) -> List[str]:
        """Get list of unique error messages."""
        unique_errors = set()
        for error in self.console_data['errors']:
            if 'text' in error:
                unique_errors.add(error['text'])
            elif 'message' in error:
                unique_errors.add(error['message'])
        return list(unique_errors)
        
    def save_to_samba(self, test_id: str, samba_base: Path, local_fallback: Path) -> Dict[str, str]:
        """
        Save console data to Samba share with local fallback.
        
        Args:
            test_id: Unique test identifier
            samba_base: Base path for Samba share
            local_fallback: Local path if Samba unavailable
            
        Returns:
            Dictionary with paths to saved files
        """
        saved_files = {}
        
        # Create test-specific directory
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        test_dir = f"{test_id}_{timestamp}"
        
        # Try Samba first
        try:
            console_dir = samba_base / test_dir / "console"
            console_dir.mkdir(parents=True, exist_ok=True)
            base_path = console_dir
            using_samba = True
        except Exception as e:
            self.logger.warning(f"Samba unavailable: {e}, using local storage")
            console_dir = local_fallback / test_dir / "console"
            console_dir.mkdir(parents=True, exist_ok=True)
            base_path = console_dir
            using_samba = False
            
        # Save all console data
        all_console_file = base_path / "console_full.json"
        with open(all_console_file, 'w') as f:
            json.dump(self.console_data, f, indent=2)
        saved_files['console_full'] = str(all_console_file)
        
        # Save errors separately for quick access
        if self.console_data['errors']:
            errors_file = base_path / "console_errors.json"
            with open(errors_file, 'w') as f:
                json.dump({
                    'errors': self.console_data['errors'],
                    'page_errors': self.page_errors,
                    'summary': self.get_error_summary()
                }, f, indent=2)
            saved_files['console_errors'] = str(errors_file)
            
        # Save warnings if any
        if self.console_data['warnings']:
            warnings_file = base_path / "console_warnings.json"
            with open(warnings_file, 'w') as f:
                json.dump(self.console_data['warnings'], f, indent=2)
            saved_files['console_warnings'] = str(warnings_file)
            
        # Create a human-readable summary
        summary_file = base_path / "console_summary.txt"
        with open(summary_file, 'w') as f:
            f.write(f"Console Capture Summary for Test: {test_id}\n")
            f.write(f"{'=' * 60}\n")
            f.write(f"Timestamp: {timestamp}\n")
            f.write(f"Total Messages: {len(self.console_data['all'])}\n")
            f.write(f"Errors: {len(self.console_data['errors'])}\n")
            f.write(f"Warnings: {len(self.console_data['warnings'])}\n")
            f.write(f"Info: {len(self.console_data['info'])}\n")
            f.write(f"Debug: {len(self.console_data['debug'])}\n")
            f.write(f"\nStorage: {'Samba Share' if using_samba else 'Local Fallback'}\n")
            
            if self.console_data['errors']:
                f.write(f"\nFirst Error:\n{'-' * 40}\n")
                first_error = self.console_data['errors'][0]
                f.write(f"Type: {first_error.get('type', 'unknown')}\n")
                f.write(f"Message: {first_error.get('text', first_error.get('message', 'unknown'))}\n")
                if 'location' in first_error:
                    f.write(f"Location: {first_error['location'].get('url', 'unknown')}\n")
                    f.write(f"Line: {first_error['location'].get('line', 0)}\n")
                    
        saved_files['console_summary'] = str(summary_file)
        
        self.logger.info(f"Console data saved to: {base_path}")
        return saved_files
        
    def clear(self) -> None:
        """Clear all captured console data."""
        self.console_data = {
            'errors': [],
            'warnings': [],
            'info': [],
            'debug': [],
            'all': []
        }
        self.page_errors = []