"""
Test data manager that coordinates all capture modules.
Provides unified interface for capturing and saving all test data.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
import asyncio

from .console_capture import ConsoleCapture
from .network_capture import NetworkCapture
from .dom_capture import DOMCapture
from .performance_capture import PerformanceCapture


class TestDataManager:
    """Manages all test data capture and storage."""
    
    def __init__(self, test_id: str, logger: Optional[logging.Logger] = None):
        """
        Initialize data manager.
        
        Args:
            test_id: Unique test identifier
            logger: Optional logger instance
        """
        self.test_id = test_id
        self.logger = logger or logging.getLogger(__name__)
        self.start_time = datetime.now()
        
        # Initialize capture modules
        self.console = ConsoleCapture(logger)
        self.network = NetworkCapture(logger)
        self.dom = DOMCapture(logger)
        self.performance = PerformanceCapture(logger)
        
        # Samba configuration
        self.samba_base = Path(r"\\10.0.0.26\SharedFolder\WinTestLab\Test Results")
        self.local_fallback = Path("test_results")
        
        # Track saved data
        self.saved_data = {}
        
    def setup(self, page) -> None:
        """
        Setup all capture modules for the given page.
        
        Args:
            page: Playwright page object
        """
        self.logger.info(f"Setting up test data capture for test: {self.test_id}")
        
        # Setup console capture
        self.console.setup(page)
        
        # Setup network capture
        self.network.setup(page)
        
        # Store page reference for async captures
        self.page = page
        
    async def capture_checkpoint(self, action_name: str = "checkpoint") -> Dict[str, Any]:
        """
        Capture all data at a specific checkpoint.
        
        Args:
            action_name: Name of the action/checkpoint
            
        Returns:
            Dictionary with capture status
        """
        self.logger.info(f"Capturing checkpoint: {action_name}")
        
        captures = {}
        
        # DOM snapshot
        try:
            captures['dom'] = await self.dom.capture_snapshot(self.page, action_name)
        except Exception as e:
            self.logger.error(f"DOM capture failed: {e}")
            captures['dom'] = {'error': str(e)}
            
        # Performance metrics
        try:
            captures['performance'] = await self.performance.capture_metrics(self.page, action_name)
        except Exception as e:
            self.logger.error(f"Performance capture failed: {e}")
            captures['performance'] = {'error': str(e)}
            
        # Console and network are continuous captures
        captures['console_errors'] = len(self.console.console_data['errors'])
        captures['network_failures'] = len(self.network.failures)
        
        return captures
        
    async def capture_before_action(self, action_name: str) -> None:
        """Capture state before an action."""
        await self.capture_checkpoint(f"before_{action_name}")
        
    async def capture_after_action(self, action_name: str) -> None:
        """Capture state after an action."""
        await self.capture_checkpoint(f"after_{action_name}")
        
    async def capture_on_error(self, error: Exception, context: str = "") -> Dict[str, Any]:
        """
        Capture comprehensive data when an error occurs.
        
        Args:
            error: The exception that occurred
            context: Additional context about the error
            
        Returns:
            Dictionary with error capture data
        """
        self.logger.error(f"Capturing error state: {error}")
        
        error_data = {
            'error': str(error),
            'error_type': type(error).__name__,
            'context': context,
            'timestamp': datetime.now().isoformat()
        }
        
        # Capture all current state
        try:
            # Take error screenshot
            screenshot_path = Path("screenshots") / f"error_{self.test_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            screenshot_path.parent.mkdir(exist_ok=True)
            await self.page.screenshot(path=str(screenshot_path), full_page=True)
            error_data['screenshot'] = str(screenshot_path)
        except:
            pass
            
        # Capture checkpoint
        checkpoint = await self.capture_checkpoint("error")
        error_data['checkpoint'] = checkpoint
        
        # Get console errors
        error_data['console_errors'] = self.console.get_error_summary()
        
        # Get network failures
        error_data['network_failures'] = self.network.get_failure_summary()
        
        return error_data
        
    def save_all_data(self) -> Dict[str, Any]:
        """
        Save all captured data to Samba share.
        
        Returns:
            Dictionary with paths to all saved data
        """
        self.logger.info(f"Saving all test data for: {self.test_id}")
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        test_dir_name = f"{self.test_id}_{timestamp}"
        
        # Create unified test directory
        try:
            test_dir = self.samba_base / test_dir_name
            test_dir.mkdir(parents=True, exist_ok=True)
            base_path = self.samba_base
            using_samba = True
            self.logger.info(f"Using Samba share: {test_dir}")
        except Exception as e:
            self.logger.warning(f"Samba unavailable: {e}, using local storage")
            test_dir = self.local_fallback / test_dir_name
            test_dir.mkdir(parents=True, exist_ok=True)
            base_path = self.local_fallback
            using_samba = False
            
        # Save each module's data
        saved_files = {
            'test_id': self.test_id,
            'timestamp': timestamp,
            'storage': 'samba' if using_samba else 'local',
            'base_path': str(test_dir)
        }
        
        # Console data
        try:
            console_files = self.console.save_to_samba(self.test_id, base_path, self.local_fallback)
            saved_files['console'] = console_files
        except Exception as e:
            self.logger.error(f"Failed to save console data: {e}")
            
        # Network data
        try:
            network_files = self.network.save_to_samba(self.test_id, base_path, self.local_fallback)
            saved_files['network'] = network_files
        except Exception as e:
            self.logger.error(f"Failed to save network data: {e}")
            
        # DOM snapshots
        try:
            dom_files = self.dom.save_to_samba(self.test_id, base_path, self.local_fallback)
            saved_files['dom'] = dom_files
        except Exception as e:
            self.logger.error(f"Failed to save DOM data: {e}")
            
        # Performance data
        try:
            perf_files = self.performance.save_to_samba(self.test_id, base_path, self.local_fallback)
            saved_files['performance'] = perf_files
        except Exception as e:
            self.logger.error(f"Failed to save performance data: {e}")
            
        # Create master index file
        self._create_master_index(test_dir, saved_files)
        
        # Create summary report
        self._create_summary_report(test_dir, saved_files)
        
        self.saved_data = saved_files
        return saved_files
        
    def _create_master_index(self, test_dir: Path, saved_files: Dict[str, Any]) -> None:
        """Create master index file for all test data."""
        index_data = {
            'test_id': self.test_id,
            'start_time': self.start_time.isoformat(),
            'end_time': datetime.now().isoformat(),
            'duration': (datetime.now() - self.start_time).total_seconds(),
            'files': saved_files,
            'summary': {
                'console_errors': len(self.console.console_data['errors']),
                'console_warnings': len(self.console.console_data['warnings']),
                'network_requests': len(self.network.requests),
                'network_failures': len(self.network.failures),
                'dom_snapshots': len(self.dom.snapshots),
                'performance_metrics': len(self.performance.metrics)
            }
        }
        
        index_file = test_dir / "index.json"
        with open(index_file, 'w') as f:
            json.dump(index_data, f, indent=2)
            
    def _create_summary_report(self, test_dir: Path, saved_files: Dict[str, Any]) -> None:
        """Create human-readable summary report."""
        report_file = test_dir / "TEST_SUMMARY.txt"
        
        with open(report_file, 'w') as f:
            f.write(f"Test Data Capture Summary\n")
            f.write(f"{'=' * 80}\n\n")
            
            f.write(f"Test ID: {self.test_id}\n")
            f.write(f"Start Time: {self.start_time}\n")
            f.write(f"End Time: {datetime.now()}\n")
            f.write(f"Duration: {(datetime.now() - self.start_time).total_seconds():.2f} seconds\n")
            f.write(f"Storage: {saved_files.get('storage', 'unknown').upper()}\n\n")
            
            f.write("Data Captured:\n")
            f.write("-" * 40 + "\n")
            
            # Console summary
            console_summary = self.console.get_error_summary()
            f.write(f"Console:\n")
            f.write(f"  - Total messages: {len(self.console.console_data['all'])}\n")
            f.write(f"  - Errors: {console_summary['error_count']}\n")
            f.write(f"  - Warnings: {console_summary['warning_count']}\n")
            if console_summary.get('first_error'):
                f.write(f"  - First error: {console_summary['first_error'].get('text', 'N/A')}\n")
            f.write("\n")
            
            # Network summary
            network_summary = self.network.get_failure_summary()
            f.write(f"Network:\n")
            f.write(f"  - Total requests: {network_summary['total_requests']}\n")
            f.write(f"  - Failed requests: {network_summary['failed_requests']}\n")
            f.write(f"  - Failure rate: {network_summary['failure_rate']:.1%}\n")
            f.write("\n")
            
            # DOM summary
            f.write(f"DOM:\n")
            f.write(f"  - Snapshots captured: {len(self.dom.snapshots)}\n")
            if self.dom.snapshots:
                f.write(f"  - Actions: {', '.join([s['action'] for s in self.dom.snapshots])}\n")
            f.write("\n")
            
            # Performance summary
            perf_analysis = self.performance.analyze_performance()
            if perf_analysis:
                f.write(f"Performance:\n")
                f.write(f"  - Score: {perf_analysis['score']}/100 ({perf_analysis['grade']})\n")
                if perf_analysis.get('issues'):
                    f.write(f"  - Issues: {len(perf_analysis['issues'])}\n")
            f.write("\n")
            
            f.write("File Locations:\n")
            f.write("-" * 40 + "\n")
            f.write(f"Base Directory: {test_dir}\n")
            f.write(f"  /console/     - Console logs and errors\n")
            f.write(f"  /network/     - HAR files and API responses\n")
            f.write(f"  /dom/         - HTML snapshots and state\n")
            f.write(f"  /performance/ - Metrics and analysis\n")
            f.write(f"  index.json    - Master index file\n")
            
    def get_data_for_agent_instructions(self) -> str:
        """
        Get formatted instructions for Linux VM agents.
        
        Returns:
            String with instructions on accessing test data
        """
        if not self.saved_data:
            return "No test data saved yet. Run save_all_data() first."
            
        instructions = f"""
# Test Data Location for Analysis

Test ID: {self.test_id}
Base Path: {self.saved_data['base_path']}

## Available Data:

### 1. Console Logs
- Full logs: {self.saved_data.get('console', {}).get('console_full', 'N/A')}
- Errors only: {self.saved_data.get('console', {}).get('console_errors', 'N/A')}
- Summary: {self.saved_data.get('console', {}).get('console_summary', 'N/A')}

### 2. Network Data
- HAR file: {self.saved_data.get('network', {}).get('har', 'N/A')}
- Failed requests: {self.saved_data.get('network', {}).get('failures', 'N/A')}

### 3. DOM Snapshots
- All snapshots: {self.saved_data.get('dom', {}).get('all_snapshots', 'N/A')}
- HTML files: Check dom/ directory

### 4. Performance Metrics
- Raw metrics: {self.saved_data.get('performance', {}).get('metrics', 'N/A')}
- Analysis: {self.saved_data.get('performance', {}).get('analysis', 'N/A')}
- Report: {self.saved_data.get('performance', {}).get('report', 'N/A')}

## Quick Access Commands:

```bash
# View test summary
cat "{self.saved_data['base_path']}/TEST_SUMMARY.txt"

# Check for errors
jq '.errors' "{self.saved_data['base_path']}/console/console_errors.json"

# View network failures
jq '.failures' "{self.saved_data['base_path']}/network/failed_requests.json"

# Check performance score
jq '.score' "{self.saved_data['base_path']}/performance/analysis.json"
```
"""
        return instructions
        
    def clear_all(self) -> None:
        """Clear all captured data from memory."""
        self.console.clear()
        self.network.clear()
        self.dom.clear()
        self.performance.clear()
        self.saved_data = {}