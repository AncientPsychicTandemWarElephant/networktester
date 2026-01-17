#!/usr/bin/env python3
"""
Basic Test Manager for WinTestLab
Minimal implementation to prevent import errors
"""

import logging
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime

class TestManager:
    """Basic test manager for handling test execution requests"""
    
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger('WinTestLab.TestManager')
        self.active_tests: Dict[str, Dict[str, Any]] = {}
        self.logger.info("TestManager initialized")
    
    async def execute_test(self, test_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a test with the given configuration"""
        test_id = test_config.get('test_id', f"test_{int(datetime.now().timestamp())}")
        
        self.logger.info(f"Executing test: {test_id}")
        
        # Store test info
        self.active_tests[test_id] = {
            'config': test_config,
            'status': 'running',
            'started_at': datetime.now().isoformat()
        }
        
        try:
            # Basic test simulation - replace with actual test logic
            await asyncio.sleep(1)  # Simulate test execution
            
            # Create basic result
            result = {
                'test_id': test_id,
                'passed': True,
                'message': 'Test executed successfully (basic implementation)',
                'timestamp': datetime.now().isoformat(),
                'url': test_config.get('url', 'unknown'),
                'test_type': test_config.get('test_type', 'unknown')
            }
            
            # Update test status
            self.active_tests[test_id].update({
                'status': 'completed',
                'result': result,
                'completed_at': datetime.now().isoformat()
            })
            
            self.logger.info(f"Test completed: {test_id}")
            return result
            
        except Exception as e:
            self.logger.error(f"Test execution failed: {test_id} - {e}")
            
            # Create error result
            result = {
                'test_id': test_id,
                'passed': False,
                'message': f'Test failed: {str(e)}',
                'error': str(e),
                'timestamp': datetime.now().isoformat(),
                'url': test_config.get('url', 'unknown'),
                'test_type': test_config.get('test_type', 'unknown')
            }
            
            # Update test status
            self.active_tests[test_id].update({
                'status': 'failed',
                'result': result,
                'completed_at': datetime.now().isoformat()
            })
            
            return result
        
        finally:
            # Clean up completed test after some time
            asyncio.create_task(self._cleanup_test(test_id, delay=300))  # 5 minutes
    
    async def _cleanup_test(self, test_id: str, delay: int = 300):
        """Clean up test data after delay"""
        await asyncio.sleep(delay)
        if test_id in self.active_tests:
            del self.active_tests[test_id]
            self.logger.debug(f"Cleaned up test data: {test_id}")
    
    def get_test_status(self, test_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific test"""
        return self.active_tests.get(test_id)
    
    def get_active_tests(self) -> Dict[str, Dict[str, Any]]:
        """Get all active tests"""
        return self.active_tests.copy()
    
    async def cancel_test(self, test_id: str) -> bool:
        """Cancel a running test"""
        if test_id in self.active_tests:
            test_info = self.active_tests[test_id]
            if test_info['status'] == 'running':
                test_info['status'] = 'cancelled'
                test_info['completed_at'] = datetime.now().isoformat()
                self.logger.info(f"Test cancelled: {test_id}")
                return True
        return False
    
    async def cleanup_old_results(self):
        """Clean up old test results"""
        # Basic cleanup - remove tests older than 1 hour
        current_time = datetime.now()
        to_remove = []
        
        for test_id, test_info in self.active_tests.items():
            if test_info['status'] in ['completed', 'failed', 'cancelled']:
                completed_at = test_info.get('completed_at')
                if completed_at:
                    try:
                        completed_time = datetime.fromisoformat(completed_at)
                        if (current_time - completed_time).total_seconds() > 3600:  # 1 hour
                            to_remove.append(test_id)
                    except ValueError:
                        pass
        
        for test_id in to_remove:
            del self.active_tests[test_id]
            self.logger.debug(f"Cleaned up old test: {test_id}")
        
        if to_remove:
            self.logger.info(f"Cleaned up {len(to_remove)} old test results")