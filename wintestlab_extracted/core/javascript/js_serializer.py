"""
JavaScript Result Serializer for WinTestLab v6.0.8+
Handles serialization of JavaScript execution results with proper type conversion
"""

import json
import logging
from typing import Any, Dict, List, Union, Optional
from datetime import datetime, date
from decimal import Decimal
from dataclasses import dataclass

@dataclass
class SerializationResult:
    """Result of serialization operation"""
    success: bool
    serialized_data: Optional[str] = None
    error: Optional[str] = None
    warnings: List[str] = None
    original_type: Optional[str] = None
    size_bytes: Optional[int] = None

class JavaScriptResultSerializer:
    """Serializes JavaScript execution results to JSON safely"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize serializer with configuration"""
        self.config = config or {}
        self.logger = logging.getLogger('WinTestLab.JSSerializer')
        
        # Configuration options
        self.max_depth = self.config.get('max_depth', 10)
        self.max_string_length = self.config.get('max_string_length', 1000000)  # 1MB
        self.max_array_items = self.config.get('max_array_items', 10000)
        self.max_object_keys = self.config.get('max_object_keys', 1000)
        self.preserve_functions = self.config.get('preserve_functions', False)
        self.preserve_undefined = self.config.get('preserve_undefined', True)
        self.date_format = self.config.get('date_format', 'iso')  # 'iso', 'timestamp', 'string'
        
    def serialize_result(self, result: Any) -> SerializationResult:
        """
        Serialize JavaScript execution result to JSON string
        
        Args:
            result: The result from JavaScript execution
            
        Returns:
            SerializationResult with success/failure information
        """
        try:
            warnings = []
            
            # Pre-process the result
            processed_result = self._process_value(result, depth=0, warnings=warnings)
            
            # Convert to JSON string
            json_string = json.dumps(
                processed_result,
                ensure_ascii=False,
                separators=(',', ':'),  # Compact format
                default=self._json_default_handler
            )
            
            # Calculate size
            size_bytes = len(json_string.encode('utf-8'))
            
            # Log results
            self.logger.info(f"Serialized result: {size_bytes} bytes, "
                           f"{len(warnings)} warnings")
            
            return SerializationResult(
                success=True,
                serialized_data=json_string,
                warnings=warnings,
                original_type=type(result).__name__,
                size_bytes=size_bytes
            )
            
        except Exception as e:
            error_msg = f"Serialization failed: {str(e)}"
            self.logger.error(error_msg)
            
            # Try to create a minimal error result
            try:
                error_result = {
                    'serialization_error': str(e),
                    'original_type': type(result).__name__,
                    'timestamp': datetime.now().isoformat()
                }
                error_json = json.dumps(error_result)
                
                return SerializationResult(
                    success=False,
                    serialized_data=error_json,
                    error=error_msg,
                    original_type=type(result).__name__
                )
            except:
                # Last resort - return basic error
                return SerializationResult(
                    success=False,
                    error=error_msg,
                    original_type='unknown'
                )
    
    def _process_value(self, value: Any, depth: int = 0, warnings: List[str] = None) -> Any:
        """Process a value for serialization, handling special cases"""
        if warnings is None:
            warnings = []
        
        # Depth protection
        if depth > self.max_depth:
            warnings.append(f"Maximum nesting depth ({self.max_depth}) exceeded")
            return f"<max_depth_exceeded at level {depth}>"
        
        # Handle None/null
        if value is None:
            return None
        
        # Handle basic types that JSON can handle natively
        if isinstance(value, (bool, int, float)):
            return value
        
        # Handle strings with length limits
        if isinstance(value, str):
            if len(value) > self.max_string_length:
                warnings.append(f"String truncated from {len(value)} to {self.max_string_length} characters")
                return value[:self.max_string_length] + "..."
            return value
        
        # Handle dates and timestamps
        if isinstance(value, (datetime, date)):
            return self._format_date(value)
        
        # Handle Decimal numbers
        if isinstance(value, Decimal):
            return float(value)
        
        # Handle lists/arrays
        if isinstance(value, (list, tuple)):
            if len(value) > self.max_array_items:
                warnings.append(f"Array truncated from {len(value)} to {self.max_array_items} items")
                truncated_list = value[:self.max_array_items]
            else:
                truncated_list = value
            
            return [self._process_value(item, depth + 1, warnings) for item in truncated_list]
        
        # Handle dictionaries/objects
        if isinstance(value, dict):
            if len(value) > self.max_object_keys:
                warnings.append(f"Object truncated from {len(value)} to {self.max_object_keys} keys")
                # Keep first N keys
                keys = list(value.keys())[:self.max_object_keys]
                truncated_dict = {k: value[k] for k in keys}
            else:
                truncated_dict = value
            
            processed_dict = {}
            for key, val in truncated_dict.items():
                # Ensure key is string
                str_key = str(key)
                processed_dict[str_key] = self._process_value(val, depth + 1, warnings)
            
            return processed_dict
        
        # Handle sets
        if isinstance(value, set):
            return list(value)  # Convert set to list
        
        # Handle JavaScript-specific types that might come through
        if hasattr(value, '__dict__'):
            # Handle object-like structures
            try:
                return self._process_value(value.__dict__, depth + 1, warnings)
            except:
                return str(value)
        
        # Handle functions (if preservation is enabled)
        if callable(value):
            if self.preserve_functions:
                return {
                    '_type': 'function',
                    'name': getattr(value, '__name__', 'anonymous'),
                    'string_representation': str(value)
                }
            else:
                return None  # Functions are not serializable by default
        
        # Handle unknown types
        try:
            # Try to convert to string as last resort
            string_value = str(value)
            warnings.append(f"Unknown type {type(value).__name__} converted to string")
            return string_value
        except:
            warnings.append(f"Failed to serialize type {type(value).__name__}")
            return f"<unserializable: {type(value).__name__}>"
    
    def _format_date(self, date_value: Union[datetime, date]) -> str:
        """Format date according to configuration"""
        if self.date_format == 'iso':
            return date_value.isoformat()
        elif self.date_format == 'timestamp':
            if isinstance(date_value, datetime):
                return date_value.timestamp()
            else:
                return datetime.combine(date_value, datetime.min.time()).timestamp()
        else:  # 'string'
            return str(date_value)
    
    def _json_default_handler(self, obj: Any) -> Any:
        """Default handler for objects that JSON can't serialize"""
        # This should rarely be called due to preprocessing, but provides safety net
        if isinstance(obj, (datetime, date)):
            return self._format_date(obj)
        elif isinstance(obj, Decimal):
            return float(obj)
        elif hasattr(obj, 'isoformat'):  # Date-like objects
            return obj.isoformat()
        elif hasattr(obj, '__dict__'):
            return obj.__dict__
        else:
            return str(obj)
    
    def deserialize_result(self, json_string: str) -> Dict[str, Any]:
        """
        Deserialize JSON string back to Python object
        
        Args:
            json_string: JSON string to deserialize
            
        Returns:
            Dictionary with deserialized data or error information
        """
        try:
            result = json.loads(json_string)
            return {
                'success': True,
                'data': result
            }
        except json.JSONDecodeError as e:
            return {
                'success': False,
                'error': f"JSON decode error: {str(e)}",
                'raw_data': json_string[:1000] + "..." if len(json_string) > 1000 else json_string
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"Deserialization error: {str(e)}"
            }
    
    def validate_json(self, json_string: str) -> Dict[str, Any]:
        """
        Validate JSON string without full deserialization
        
        Returns:
            Dictionary with validation results
        """
        try:
            json.loads(json_string)
            return {
                'valid': True,
                'size_bytes': len(json_string.encode('utf-8')),
                'char_count': len(json_string)
            }
        except json.JSONDecodeError as e:
            return {
                'valid': False,
                'error': str(e),
                'error_position': e.pos if hasattr(e, 'pos') else None,
                'size_bytes': len(json_string.encode('utf-8'))
            }
    
    def create_error_result(self, error_message: str, 
                          original_result: Any = None) -> SerializationResult:
        """Create a serialized error result"""
        error_data = {
            'success': False,
            'error': error_message,
            'timestamp': datetime.now().isoformat()
        }
        
        if original_result is not None:
            error_data['original_type'] = type(original_result).__name__
        
        try:
            json_string = json.dumps(error_data)
            return SerializationResult(
                success=True,  # Serialization succeeded, even though original execution failed
                serialized_data=json_string,
                original_type='error'
            )
        except Exception as e:
            return SerializationResult(
                success=False,
                error=f"Failed to serialize error: {str(e)}"
            )