"""
WINTESTLAB Recording System Integration
Integrates recording/playback with the main WINTESTLAB application
"""

import json
import asyncio
import os
from typing import Dict, List, Any, Optional
from pathlib import Path
import logging
from datetime import datetime

from interaction_capture import RecordingManager, InteractionProcessor
from test_playback import RecordedTestRunner, TestPlayback

class WinTestLabRecordingSystem:
    """
    Main recording system integration for WINTESTLAB
    """
    
    def __init__(self, storage_path: str = "recordings", ai_validator=None):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(exist_ok=True)
        
        # Initialize components
        self.recording_manager = RecordingManager(str(self.storage_path))
        self.test_runner = RecordedTestRunner(self.recording_manager, ai_validator)
        
        # Recording state
        self.active_recordings = {}  # session_id -> recording_data
        
        # Integration settings
        self.auto_inject_toolbar = True
        self.default_browser = "chromium"
        self.recording_timeout = 3600  # 1 hour max recording time
        
        logging.info(f"WinTestLab Recording System initialized with storage: {self.storage_path}")
    
    def get_toolbar_injection_script(self) -> str:
        """
        Get the JavaScript code to inject the recording toolbar
        """
        toolbar_js_path = Path(__file__).parent / "recording_toolbar.js"
        
        if not toolbar_js_path.exists():
            logging.error(f"Recording toolbar JS not found: {toolbar_js_path}")
            return ""
        
        with open(toolbar_js_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    async def start_recording_session(self, session_id: str, context: Dict = None) -> Dict:
        """
        Start a new recording session
        """
        if session_id in self.active_recordings:
            return {
                'success': False,
                'message': f'Recording session {session_id} already active'
            }
        
        session_data = {
            'session_id': session_id,
            'start_time': datetime.now().isoformat(),
            'context': context or {},
            'status': 'recording',
            'interactions': [],
            'assertions': []
        }
        
        self.active_recordings[session_id] = session_data
        
        logging.info(f"Started recording session: {session_id}")
        
        return {
            'success': True,
            'session_id': session_id,
            'message': 'Recording session started',
            'toolbar_script': self.get_toolbar_injection_script()
        }
    
    async def save_recording_data(self, session_id: str, recording_data: Dict) -> Dict:
        """
        Save recording data from JavaScript client
        """
        if session_id not in self.active_recordings:
            return {
                'success': False,
                'message': f'No active recording session: {session_id}'
            }
        
        try:
            # Update session data
            session = self.active_recordings[session_id]
            session.update(recording_data)
            session['end_time'] = datetime.now().isoformat()
            session['status'] = 'completed'
            
            # Generate test name
            test_name = recording_data.get('metadata', {}).get('name')
            if not test_name:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                test_name = f"recorded_test_{timestamp}"
            
            # Save the recording
            test_file_path = self.recording_manager.save_recording(recording_data, test_name)
            
            # Clean up active session
            del self.active_recordings[session_id]
            
            logging.info(f"Saved recording session {session_id} to {test_file_path}")
            
            return {
                'success': True,
                'session_id': session_id,
                'test_name': test_name,
                'test_file': test_file_path,
                'message': 'Recording saved successfully'
            }
            
        except Exception as e:
            logging.error(f"Failed to save recording {session_id}: {e}")
            return {
                'success': False,
                'session_id': session_id,
                'message': f'Failed to save recording: {str(e)}'
            }
    
    async def stop_recording_session(self, session_id: str) -> Dict:
        """
        Stop an active recording session without saving
        """
        if session_id not in self.active_recordings:
            return {
                'success': False,
                'message': f'No active recording session: {session_id}'
            }
        
        session = self.active_recordings[session_id]
        session['status'] = 'stopped'
        session['end_time'] = datetime.now().isoformat()
        
        # Keep in active recordings for potential later save
        logging.info(f"Stopped recording session: {session_id}")
        
        return {
            'success': True,
            'session_id': session_id,
            'message': 'Recording session stopped'
        }
    
    async def list_recordings(self) -> List[Dict]:
        """
        List all available recordings
        """
        return self.recording_manager.list_recordings()
    
    async def get_recording_details(self, test_name: str) -> Dict:
        """
        Get detailed information about a recording
        """
        try:
            test_data = self.recording_manager.load_recording(test_name)
            validation = await self.recording_manager.validate_recording(test_name)
            
            return {
                'success': True,
                'test_name': test_name,
                'metadata': test_data.get('metadata', {}),
                'step_count': len(test_data.get('test_steps', [])),
                'interaction_count': len(test_data.get('original_interactions', [])),
                'validation': validation,
                'processing_info': test_data.get('processing_info', {})
            }
            
        except Exception as e:
            return {
                'success': False,
                'test_name': test_name,
                'message': f'Failed to load recording: {str(e)}'
            }
    
    async def replay_recording(self, test_name: str, options: Dict = None) -> Dict:
        """
        Replay a recorded test
        """
        if not options:
            options = {}
        
        # Set default options
        options.setdefault('browser', self.default_browser)
        options.setdefault('headless', True)
        options.setdefault('speed', 1.0)
        
        logging.info(f"Replaying recording: {test_name} with options: {options}")
        
        try:
            result = await self.test_runner.run_recorded_test(test_name, **options)
            
            # Log result summary
            if result['success']:
                results = result['results']
                logging.info(f"Recording replay completed: {results['passed_steps']}/{results['total_steps']} steps passed")
            else:
                logging.error(f"Recording replay failed: {result.get('error', 'Unknown error')}")
            
            return result
            
        except Exception as e:
            logging.error(f"Recording replay error: {e}")
            return {
                'success': False,
                'test_name': test_name,
                'error': str(e),
                'results': None
            }
    
    async def delete_recording(self, test_name: str) -> Dict:
        """
        Delete a recording
        """
        try:
            deleted = self.recording_manager.delete_recording(test_name)
            
            if deleted:
                logging.info(f"Deleted recording: {test_name}")
                return {
                    'success': True,
                    'test_name': test_name,
                    'message': 'Recording deleted successfully'
                }
            else:
                return {
                    'success': False,
                    'test_name': test_name,
                    'message': 'Recording not found'
                }
                
        except Exception as e:
            logging.error(f"Failed to delete recording {test_name}: {e}")
            return {
                'success': False,
                'test_name': test_name,
                'message': f'Failed to delete recording: {str(e)}'
            }
    
    def get_status(self) -> Dict:
        """
        Get recording system status
        """
        recordings = self.recording_manager.list_recordings()
        
        return {
            'active_sessions': len(self.active_recordings),
            'total_recordings': len(recordings),
            'storage_path': str(self.storage_path),
            'default_browser': self.default_browser,
            'auto_inject_toolbar': self.auto_inject_toolbar,
            'recent_recordings': recordings[:5] if recordings else []
        }
    
    async def validate_recording(self, test_name: str) -> Dict:
        """
        Validate a recording can be replayed
        """
        return await self.recording_manager.validate_recording(test_name)
    
    def cleanup_expired_sessions(self, max_age_hours: int = 24) -> int:
        """
        Clean up expired active recording sessions
        """
        current_time = datetime.now()
        expired_sessions = []
        
        for session_id, session_data in self.active_recordings.items():
            start_time = datetime.fromisoformat(session_data['start_time'])
            age_hours = (current_time - start_time).total_seconds() / 3600
            
            if age_hours > max_age_hours:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self.active_recordings[session_id]
            logging.info(f"Cleaned up expired recording session: {session_id}")
        
        return len(expired_sessions)


class RecordingWebSocketHandler:
    """
    WebSocket handler for recording system integration
    Handles recording commands from the main WINTESTLAB application
    """
    
    def __init__(self, recording_system: WinTestLabRecordingSystem):
        self.recording_system = recording_system
    
    async def handle_recording_command(self, command: Dict) -> Dict:
        """
        Handle recording-related WebSocket commands
        """
        cmd_type = command.get('type')
        
        if cmd_type == 'start_recording':
            return await self._handle_start_recording(command)
        elif cmd_type == 'stop_recording':
            return await self._handle_stop_recording(command)
        elif cmd_type == 'save_recording':
            return await self._handle_save_recording(command)
        elif cmd_type == 'list_recordings':
            return await self._handle_list_recordings(command)
        elif cmd_type == 'replay_recording':
            return await self._handle_replay_recording(command)
        elif cmd_type == 'delete_recording':
            return await self._handle_delete_recording(command)
        elif cmd_type == 'get_recording_details':
            return await self._handle_get_recording_details(command)
        elif cmd_type == 'validate_recording':
            return await self._handle_validate_recording(command)
        elif cmd_type == 'recording_status':
            return self._handle_recording_status(command)
        else:
            return {
                'success': False,
                'message': f'Unknown recording command: {cmd_type}'
            }
    
    async def _handle_start_recording(self, command: Dict) -> Dict:
        session_id = command.get('session_id', f"session_{int(datetime.now().timestamp())}")
        context = command.get('context', {})
        
        return await self.recording_system.start_recording_session(session_id, context)
    
    async def _handle_stop_recording(self, command: Dict) -> Dict:
        session_id = command.get('session_id')
        if not session_id:
            return {'success': False, 'message': 'session_id required'}
        
        return await self.recording_system.stop_recording_session(session_id)
    
    async def _handle_save_recording(self, command: Dict) -> Dict:
        session_id = command.get('session_id')
        recording_data = command.get('recording_data')
        
        if not session_id:
            return {'success': False, 'message': 'session_id required'}
        if not recording_data:
            return {'success': False, 'message': 'recording_data required'}
        
        return await self.recording_system.save_recording_data(session_id, recording_data)
    
    async def _handle_list_recordings(self, command: Dict) -> Dict:
        recordings = await self.recording_system.list_recordings()
        return {
            'success': True,
            'recordings': recordings
        }
    
    async def _handle_replay_recording(self, command: Dict) -> Dict:
        test_name = command.get('test_name')
        options = command.get('options', {})
        
        if not test_name:
            return {'success': False, 'message': 'test_name required'}
        
        return await self.recording_system.replay_recording(test_name, options)
    
    async def _handle_delete_recording(self, command: Dict) -> Dict:
        test_name = command.get('test_name')
        
        if not test_name:
            return {'success': False, 'message': 'test_name required'}
        
        return await self.recording_system.delete_recording(test_name)
    
    async def _handle_get_recording_details(self, command: Dict) -> Dict:
        test_name = command.get('test_name')
        
        if not test_name:
            return {'success': False, 'message': 'test_name required'}
        
        return await self.recording_system.get_recording_details(test_name)
    
    async def _handle_validate_recording(self, command: Dict) -> Dict:
        test_name = command.get('test_name')
        
        if not test_name:
            return {'success': False, 'message': 'test_name required'}
        
        validation = await self.recording_system.validate_recording(test_name)
        return {
            'success': True,
            'test_name': test_name,
            'validation': validation
        }
    
    def _handle_recording_status(self, command: Dict) -> Dict:
        status = self.recording_system.get_status()
        return {
            'success': True,
            'status': status
        }


# Integration example for the main WINTESTLAB application
class WinTestLabRecordingIntegration:
    """
    Integration point for adding recording capabilities to WINTESTLAB
    """
    
    def __init__(self, main_app, ai_validator=None):
        self.main_app = main_app
        self.recording_system = WinTestLabRecordingSystem(ai_validator=ai_validator)
        self.websocket_handler = RecordingWebSocketHandler(self.recording_system)
        
        # Add recording capabilities to main app
        self._integrate_with_main_app()
    
    def _integrate_with_main_app(self):
        """
        Integrate recording system with main WINTESTLAB application
        """
        # Add recording system to main app
        if hasattr(self.main_app, 'recording_system'):
            logging.warning("Main app already has recording_system attribute")
        else:
            self.main_app.recording_system = self.recording_system
        
        # Add WebSocket command handler
        if hasattr(self.main_app, 'websocket_handlers'):
            self.main_app.websocket_handlers['recording'] = self.websocket_handler.handle_recording_command
        
        logging.info("Recording system integrated with main WINTESTLAB application")
    
    async def inject_recording_toolbar(self, playwright_page, session_id: str = None) -> bool:
        """
        Inject recording toolbar into a Playwright page
        """
        try:
            # Start recording session if not provided
            if not session_id:
                session_id = f"auto_session_{int(datetime.now().timestamp())}"
                await self.recording_system.start_recording_session(session_id)
            
            # Get toolbar script
            toolbar_script = self.recording_system.get_toolbar_injection_script()
            
            if not toolbar_script:
                logging.error("Recording toolbar script not available")
                return False
            
            # Inject the script
            await playwright_page.evaluate(toolbar_script)
            
            # Setup API bridge for saving recordings
            await playwright_page.expose_function(
                "WinTestLabAPI_saveRecording",
                lambda recording_data, test_content: asyncio.create_task(
                    self.recording_system.save_recording_data(session_id, recording_data)
                )
            )
            
            logging.info(f"Recording toolbar injected for session: {session_id}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to inject recording toolbar: {e}")
            return False


# Example usage in main WINTESTLAB application
if __name__ == "__main__":
    async def demo_integration():
        # Mock main app
        class MockMainApp:
            def __init__(self):
                self.websocket_handlers = {}
        
        main_app = MockMainApp()
        
        # Create integration
        integration = WinTestLabRecordingIntegration(main_app)
        
        # Demonstrate WebSocket command handling
        commands = [
            {'type': 'recording_status'},
            {'type': 'start_recording', 'session_id': 'demo_session'},
            {'type': 'list_recordings'},
        ]
        
        for command in commands:
            result = await integration.websocket_handler.handle_recording_command(command)
            print(f"Command: {command['type']}")
            print(f"Result: {json.dumps(result, indent=2)}")
            print("-" * 50)
    
    asyncio.run(demo_integration())