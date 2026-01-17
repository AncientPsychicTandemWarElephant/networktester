"""
Message Schemas and Validation for WinTestLab
Defines WebSocket message types and validation functions
"""

import logging
from enum import Enum
from typing import Dict, Any, Optional, Set, List
from dataclasses import dataclass
import json

class MessageType(Enum):
    """WebSocket message types"""
    # Connection management
    CONNECT = "connect"
    WELCOME = "welcome"
    HEARTBEAT = "heartbeat"
    DISCONNECT = "disconnect"
    
    # Authentication
    AUTHENTICATE = "authenticate"
    AUTH_RESPONSE = "auth_response"
    
    # Test execution
    TEST_REQUEST = "test_request"
    TEST_RESPONSE = "test_response"
    TEST_RESULT = "test_result"
    COMPREHENSIVE_TEST_REQUEST = "comprehensive_test_request"
    TEST_PLAN_REQUEST = "test_plan_request"
    CUSTOM_SCRIPT_REQUEST = "custom_script_request"
    
    # Test lifecycle
    ACTION_STARTED = "action_started"
    ACTION_COMPLETED = "action_completed"
    SCREENSHOT_CAPTURED = "screenshot_captured"
    TEST_COMPLETED = "test_completed"
    
    # Status and monitoring
    STATUS_UPDATE = "status_update"
    CAPABILITY_UPDATE = "capability_update"
    PERFORMANCE_DATA = "performance_data"
    
    # Error handling
    ERROR = "error"
    VALIDATION_ERROR = "validation_error"

@dataclass
class MessageSchema:
    """Schema definition for message validation"""
    message_type: MessageType
    required_fields: Set[str]
    optional_fields: Set[str] = None
    field_types: Dict[str, type] = None
    max_size: int = 1024 * 1024  # 1MB default
    
    def __post_init__(self):
        if self.optional_fields is None:
            self.optional_fields = set()
        if self.field_types is None:
            self.field_types = {}

class MessageValidator:
    """Validates WebSocket messages according to schemas"""
    
    def __init__(self):
        self.logger = logging.getLogger('WinTestLab.MessageValidator')
        self.schemas = self._initialize_schemas()
        
        # Validation statistics
        self.validation_stats = {
            'total_validated': 0,
            'validation_failures': 0,
            'type_errors': 0,
            'schema_errors': 0
        }
    
    def _initialize_schemas(self) -> Dict[MessageType, MessageSchema]:
        """Initialize message schemas"""
        schemas = {}
        
        # Connection messages
        schemas[MessageType.CONNECT] = MessageSchema(
            message_type=MessageType.CONNECT,
            required_fields={'type', 'client_id'},
            optional_fields={'version', 'capabilities', 'metadata'},
            field_types={'client_id': str}
        )
        
        schemas[MessageType.WELCOME] = MessageSchema(
            message_type=MessageType.WELCOME,
            required_fields={'type', 'session_id'},
            optional_fields={'server_version', 'supported_features'},
            field_types={'session_id': str}
        )
        
        schemas[MessageType.HEARTBEAT] = MessageSchema(
            message_type=MessageType.HEARTBEAT,
            required_fields={'type'},
            optional_fields={'timestamp', 'client_id'},
            max_size=1024
        )
        
        # Authentication messages
        schemas[MessageType.AUTHENTICATE] = MessageSchema(
            message_type=MessageType.AUTHENTICATE,
            required_fields={'type', 'credentials'},
            optional_fields={'client_info'},
            field_types={'credentials': dict}
        )
        
        schemas[MessageType.AUTH_RESPONSE] = MessageSchema(
            message_type=MessageType.AUTH_RESPONSE,
            required_fields={'type', 'success'},
            optional_fields={'token', 'error', 'permissions'},
            field_types={'success': bool}
        )
        
        # Test execution messages
        schemas[MessageType.TEST_REQUEST] = MessageSchema(
            message_type=MessageType.TEST_REQUEST,
            required_fields={'type', 'test_id', 'test_type', 'test_data'},
            optional_fields={'priority', 'timeout', 'metadata', 'scheduled_at'},
            field_types={
                'test_id': str,
                'test_type': str,
                'test_data': dict,
                'timeout': int
            }
        )
        
        schemas[MessageType.COMPREHENSIVE_TEST_REQUEST] = MessageSchema(
            message_type=MessageType.COMPREHENSIVE_TEST_REQUEST,
            required_fields={'type', 'test_id', 'test_plan'},
            optional_fields={'configuration', 'environment', 'callbacks'},
            field_types={
                'test_id': str,
                'test_plan': dict
            },
            max_size=5 * 1024 * 1024  # 5MB for comprehensive tests
        )
        
        schemas[MessageType.TEST_PLAN_REQUEST] = MessageSchema(
            message_type=MessageType.TEST_PLAN_REQUEST,
            required_fields={'type', 'plan_id', 'plan_dsl'},
            optional_fields={'variables', 'environment'},
            field_types={
                'plan_id': str,
                'plan_dsl': str
            }
        )
        
        schemas[MessageType.CUSTOM_SCRIPT_REQUEST] = MessageSchema(
            message_type=MessageType.CUSTOM_SCRIPT_REQUEST,
            required_fields={'type', 'script_id', 'script_content'},
            optional_fields={'script_type', 'parameters', 'timeout'},
            field_types={
                'script_id': str,
                'script_content': str
            }
        )
        
        schemas[MessageType.TEST_RESPONSE] = MessageSchema(
            message_type=MessageType.TEST_RESPONSE,
            required_fields={'type', 'test_id', 'status'},
            optional_fields={'message', 'estimated_completion'},
            field_types={
                'test_id': str,
                'status': str
            }
        )
        
        schemas[MessageType.TEST_RESULT] = MessageSchema(
            message_type=MessageType.TEST_RESULT,
            required_fields={'type', 'test_id', 'status', 'result_data'},
            optional_fields={
                'duration', 'error_message', 'screenshots', 'logs',
                'performance_data', 'metadata'
            },
            field_types={
                'test_id': str,
                'status': str,
                'result_data': dict,
                'duration': (int, float)
            },
            max_size=10 * 1024 * 1024  # 10MB for test results
        )
        
        # Test lifecycle messages
        schemas[MessageType.ACTION_STARTED] = MessageSchema(
            message_type=MessageType.ACTION_STARTED,
            required_fields={'type', 'test_id', 'action'},
            optional_fields={'timestamp', 'details'},
            field_types={
                'test_id': str,
                'action': str
            }
        )
        
        schemas[MessageType.ACTION_COMPLETED] = MessageSchema(
            message_type=MessageType.ACTION_COMPLETED,
            required_fields={'type', 'test_id', 'action', 'result'},
            optional_fields={'duration', 'details'},
            field_types={
                'test_id': str,
                'action': str,
                'result': dict
            }
        )
        
        schemas[MessageType.SCREENSHOT_CAPTURED] = MessageSchema(
            message_type=MessageType.SCREENSHOT_CAPTURED,
            required_fields={'type', 'test_id', 'screenshot_data'},
            optional_fields={'timestamp', 'metadata'},
            field_types={
                'test_id': str,
                'screenshot_data': str  # Base64 encoded
            },
            max_size=20 * 1024 * 1024  # 20MB for screenshots
        )
        
        schemas[MessageType.TEST_COMPLETED] = MessageSchema(
            message_type=MessageType.TEST_COMPLETED,
            required_fields={'type', 'test_id', 'final_status'},
            optional_fields={'summary', 'artifacts'},
            field_types={
                'test_id': str,
                'final_status': str
            }
        )
        
        # Status and monitoring messages
        schemas[MessageType.STATUS_UPDATE] = MessageSchema(
            message_type=MessageType.STATUS_UPDATE,
            required_fields={'type', 'status'},
            optional_fields={'details', 'timestamp'},
            field_types={'status': str}
        )
        
        schemas[MessageType.CAPABILITY_UPDATE] = MessageSchema(
            message_type=MessageType.CAPABILITY_UPDATE,
            required_fields={'type', 'capabilities'},
            optional_fields={'client_id'},
            field_types={'capabilities': list}
        )
        
        schemas[MessageType.PERFORMANCE_DATA] = MessageSchema(
            message_type=MessageType.PERFORMANCE_DATA,
            required_fields={'type', 'metrics'},
            optional_fields={'timestamp', 'test_id'},
            field_types={'metrics': dict}
        )
        
        # Error messages
        schemas[MessageType.ERROR] = MessageSchema(
            message_type=MessageType.ERROR,
            required_fields={'type', 'error', 'message'},
            optional_fields={'details', 'error_code', 'timestamp'},
            field_types={
                'error': str,
                'message': str
            }
        )
        
        schemas[MessageType.VALIDATION_ERROR] = MessageSchema(
            message_type=MessageType.VALIDATION_ERROR,
            required_fields={'type', 'validation_errors'},
            optional_fields={'original_message'},
            field_types={'validation_errors': list}
        )
        
        return schemas
    
    def validate_message(self, message_data: Dict[str, Any]) -> tuple[bool, str]:
        """
        Validate a WebSocket message
        
        Args:
            message_data: Message data to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        self.validation_stats['total_validated'] += 1
        
        try:
            # Check if message is a dictionary
            if not isinstance(message_data, dict):
                self._record_validation_failure('type_errors')
                return False, "Message must be a JSON object"
            
            # Check message type
            if 'type' not in message_data:
                self._record_validation_failure('schema_errors')
                return False, "Message type is required"
            
            message_type_str = message_data['type']
            
            # Convert string to MessageType enum
            try:
                message_type = MessageType(message_type_str)
            except ValueError:
                self._record_validation_failure('schema_errors')
                return False, f"Unknown message type: {message_type_str}"
            
            # Get schema for message type
            if message_type not in self.schemas:
                self._record_validation_failure('schema_errors')
                return False, f"No schema defined for message type: {message_type_str}"
            
            schema = self.schemas[message_type]
            
            # Validate message size
            message_size = len(json.dumps(message_data))
            if message_size > schema.max_size:
                self._record_validation_failure('schema_errors')
                return False, f"Message size ({message_size}) exceeds limit ({schema.max_size})"
            
            # Validate required fields
            missing_fields = schema.required_fields - set(message_data.keys())
            if missing_fields:
                self._record_validation_failure('schema_errors')
                return False, f"Missing required fields: {', '.join(missing_fields)}"
            
            # Validate field types
            for field, expected_type in schema.field_types.items():
                if field in message_data:
                    value = message_data[field]
                    if not isinstance(value, expected_type):
                        # Special handling for union types
                        if isinstance(expected_type, tuple):
                            if not any(isinstance(value, t) for t in expected_type):
                                self._record_validation_failure('type_errors')
                                return False, f"Field '{field}' must be one of types {expected_type}, got {type(value)}"
                        else:
                            self._record_validation_failure('type_errors')
                            return False, f"Field '{field}' must be {expected_type.__name__}, got {type(value).__name__}"
            
            # Check for unexpected fields (only warn, don't fail)
            all_allowed_fields = schema.required_fields | schema.optional_fields
            unexpected_fields = set(message_data.keys()) - all_allowed_fields
            if unexpected_fields:
                self.logger.warning(f"Unexpected fields in {message_type_str}: {', '.join(unexpected_fields)}")
            
            return True, "Valid message"
            
        except Exception as e:
            self._record_validation_failure('validation_failures')
            self.logger.error(f"Validation error: {e}")
            return False, f"Validation error: {str(e)}"
    
    def _record_validation_failure(self, failure_type: str):
        """Record a validation failure in statistics"""
        self.validation_stats['validation_failures'] += 1
        if failure_type in self.validation_stats:
            self.validation_stats[failure_type] += 1
    
    def get_message_schema(self, message_type: MessageType) -> Optional[MessageSchema]:
        """Get schema for a specific message type"""
        return self.schemas.get(message_type)
    
    def get_supported_message_types(self) -> List[str]:
        """Get list of supported message types"""
        return [msg_type.value for msg_type in self.schemas.keys()]
    
    def get_validation_stats(self) -> Dict[str, int]:
        """Get validation statistics"""
        return self.validation_stats.copy()
    
    def reset_validation_stats(self):
        """Reset validation statistics"""
        for key in self.validation_stats:
            self.validation_stats[key] = 0

# Global validator instance
_message_validator = MessageValidator()

def validate_message(message_data: Dict[str, Any]) -> tuple[bool, str]:
    """
    Global function to validate a WebSocket message
    
    Args:
        message_data: Message data to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    return _message_validator.validate_message(message_data)

def get_message_validator() -> MessageValidator:
    """Get the global message validator instance"""
    return _message_validator

def create_error_message(error: str, message: str, details: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Create a standardized error message
    
    Args:
        error: Error type
        message: Error message
        details: Optional error details
        
    Returns:
        Formatted error message
    """
    error_msg = {
        'type': MessageType.ERROR.value,
        'error': error,
        'message': message,
        'timestamp': str(datetime.utcnow())
    }
    
    if details:
        error_msg['details'] = details
    
    return error_msg

def create_validation_error_message(validation_errors: List[str], 
                                   original_message: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Create a validation error message
    
    Args:
        validation_errors: List of validation errors
        original_message: Original message that failed validation
        
    Returns:
        Formatted validation error message
    """
    error_msg = {
        'type': MessageType.VALIDATION_ERROR.value,
        'validation_errors': validation_errors,
        'timestamp': str(datetime.utcnow())
    }
    
    if original_message:
        error_msg['original_message'] = original_message
    
    return error_msg

# Import datetime for error messages
from datetime import datetime