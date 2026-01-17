"""
API validation capabilities for testing REST endpoints and network calls
"""
import logging
import time
import json
from typing import Dict, Any, Optional, List, Union
import jsonschema
from urllib.parse import urlparse


class APIValidator:
    """Handles API response validation and network monitoring"""
    
    def __init__(self, page):
        self.page = page
        self.logger = logging.getLogger(__name__)
        self._network_responses = []
    
    def validate_api_response(self, url: str, expected_status: int = 200, 
                             headers: Optional[Dict[str, str]] = None,
                             timeout: int = 30000) -> Dict[str, Any]:
        """
        Validate API response status and return JSON data
        
        Args:
            url: API endpoint URL
            expected_status: Expected HTTP status code
            headers: Optional request headers
            timeout: Request timeout in milliseconds
            
        Returns:
            Response JSON data
            
        Raises:
            AssertionError: If status code doesn't match expected
        """
        self.logger.info(f"Validating API response: {url} (expected status: {expected_status})")
        
        try:
            # Make API request through browser context
            request_options = {"timeout": timeout}
            if headers:
                request_options["headers"] = headers
            
            response = self.page.request.get(url, **request_options)
            
            # Validate status code
            actual_status = response.status
            if actual_status != expected_status:
                raise AssertionError(f"Expected status {expected_status}, got {actual_status}")
            
            # Parse JSON response
            try:
                json_data = response.json()
                self.logger.info(f"API response validated successfully (status: {actual_status})")
                return json_data
                
            except Exception as json_error:
                self.logger.warning(f"Failed to parse JSON response: {json_error}")
                return {"raw_response": response.text()}
                
        except Exception as e:
            self.logger.error(f"API validation failed: {e}")
            raise
    
    def validate_json_schema(self, data: Dict[str, Any], 
                           schema: Dict[str, Any]) -> bool:
        """
        Validate JSON data against a schema
        
        Args:
            data: JSON data to validate
            schema: JSON schema to validate against
            
        Returns:
            True if validation passes
            
        Raises:
            ValueError: If validation fails
        """
        self.logger.info("Validating JSON schema")
        
        try:
            jsonschema.validate(instance=data, schema=schema)
            self.logger.info("JSON schema validation passed")
            return True
            
        except jsonschema.ValidationError as e:
            error_msg = f"JSON schema validation failed: {e.message}"
            self.logger.error(error_msg)
            raise ValueError(error_msg)
            
        except Exception as e:
            self.logger.error(f"Schema validation error: {e}")
            raise
    
    def monitor_network_calls(self, url_pattern: str) -> List[Any]:
        """
        Monitor and capture network calls matching a pattern
        
        Args:
            url_pattern: URL pattern to match (substring)
            
        Returns:
            List of captured response objects
        """
        self.logger.info(f"Monitoring network calls matching: {url_pattern}")
        
        captured_responses = []
        
        def response_handler(response):
            if url_pattern in response.url:
                captured_responses.append(response)
                self.logger.debug(f"Captured network call: {response.url}")
        
        # Register response handler
        self.page.on("response", response_handler)
        
        return captured_responses
    
    def validate_response_time(self, url: str, max_time_ms: int,
                             headers: Optional[Dict[str, str]] = None) -> bool:
        """
        Validate API response time
        
        Args:
            url: API endpoint URL
            max_time_ms: Maximum acceptable response time in milliseconds
            headers: Optional request headers
            
        Returns:
            True if response time is within limit, False otherwise
        """
        self.logger.info(f"Validating response time for {url} (max: {max_time_ms}ms)")
        
        try:
            start_time = time.time()
            
            # Make request
            request_options = {}
            if headers:
                request_options["headers"] = headers
            
            response = self.page.request.get(url, **request_options)
            
            end_time = time.time()
            response_time_ms = (end_time - start_time) * 1000
            
            is_within_limit = response_time_ms <= max_time_ms
            
            self.logger.info(f"Response time: {response_time_ms:.2f}ms, within limit: {is_within_limit}")
            
            return is_within_limit
            
        except Exception as e:
            self.logger.error(f"Response time validation failed: {e}")
            return False
    
    def validate_response_headers(self, url: str, expected_headers: Dict[str, str],
                                 request_headers: Optional[Dict[str, str]] = None) -> bool:
        """
        Validate API response headers
        
        Args:
            url: API endpoint URL
            expected_headers: Dictionary of expected header key-value pairs
            request_headers: Optional request headers
            
        Returns:
            True if all expected headers match, False otherwise
        """
        self.logger.info(f"Validating response headers for {url}")
        
        try:
            request_options = {}
            if request_headers:
                request_options["headers"] = request_headers
            
            response = self.page.request.get(url, **request_options)
            response_headers = response.headers
            
            # Check each expected header
            for header_name, expected_value in expected_headers.items():
                actual_value = response_headers.get(header_name.lower())
                
                if actual_value != expected_value:
                    self.logger.warning(
                        f"Header mismatch - {header_name}: expected '{expected_value}', got '{actual_value}'"
                    )
                    return False
            
            self.logger.info("All response headers validated successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Response header validation failed: {e}")
            return False
    
    def validate_api_sequence(self, api_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Validate a sequence of API calls
        
        Args:
            api_calls: List of API call configurations
                Each dict should contain: url, method, expected_status, headers (optional)
        
        Returns:
            List of results for each API call
        """
        self.logger.info(f"Validating API sequence with {len(api_calls)} calls")
        
        results = []
        
        for i, api_call in enumerate(api_calls):
            self.logger.info(f"Executing API call {i+1}/{len(api_calls)}: {api_call.get('url')}")
            
            try:
                url = api_call["url"]
                method = api_call.get("method", "GET").upper()
                expected_status = api_call.get("expected_status", 200)
                headers = api_call.get("headers")
                data = api_call.get("data")
                
                # Make request based on method
                request_options = {}
                if headers:
                    request_options["headers"] = headers
                if data:
                    request_options["data"] = json.dumps(data) if isinstance(data, dict) else data
                
                if method == "GET":
                    response = self.page.request.get(url, **request_options)
                elif method == "POST":
                    response = self.page.request.post(url, **request_options)
                elif method == "PUT":
                    response = self.page.request.put(url, **request_options)
                elif method == "DELETE":
                    response = self.page.request.delete(url, **request_options)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")
                
                # Validate response
                result = {
                    "call_index": i,
                    "url": url,
                    "method": method,
                    "expected_status": expected_status,
                    "actual_status": response.status,
                    "success": response.status == expected_status,
                    "response_data": None
                }
                
                # Try to parse response data
                try:
                    result["response_data"] = response.json()
                except:
                    result["response_data"] = response.text()
                
                results.append(result)
                
                if not result["success"]:
                    self.logger.warning(f"API call {i+1} failed status validation")
                
            except Exception as e:
                self.logger.error(f"API call {i+1} failed: {e}")
                results.append({
                    "call_index": i,
                    "url": api_call.get("url", "unknown"),
                    "method": api_call.get("method", "GET"),
                    "success": False,
                    "error": str(e)
                })
        
        success_count = sum(1 for r in results if r.get("success", False))
        self.logger.info(f"API sequence completed: {success_count}/{len(results)} successful")
        
        return results
    
    def extract_json_path(self, data: Dict[str, Any], path: str) -> Any:
        """
        Extract value from JSON data using dot notation path
        
        Args:
            data: JSON data dictionary
            path: Dot notation path (e.g., "response.data.items[0].name")
            
        Returns:
            Extracted value
        """
        try:
            keys = path.split('.')
            current = data
            
            for key in keys:
                # Handle array indices
                if '[' in key and ']' in key:
                    array_key = key[:key.index('[')]
                    index = int(key[key.index('[')+1:key.index(']')])
                    current = current[array_key][index]
                else:
                    current = current[key]
            
            return current
            
        except (KeyError, IndexError, TypeError) as e:
            self.logger.error(f"Failed to extract JSON path '{path}': {e}")
            raise ValueError(f"Invalid JSON path: {path}")
    
    def compare_api_responses(self, response1: Dict[str, Any], 
                            response2: Dict[str, Any], 
                            ignore_fields: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Compare two API responses and highlight differences
        
        Args:
            response1: First API response
            response2: Second API response
            ignore_fields: Fields to ignore during comparison
            
        Returns:
            Comparison result with differences
        """
        ignore_fields = ignore_fields or []
        
        self.logger.info("Comparing API responses")
        
        def deep_diff(obj1, obj2, path=""):
            differences = []
            
            if type(obj1) != type(obj2):
                differences.append({
                    "path": path,
                    "type": "type_mismatch",
                    "value1": type(obj1).__name__,
                    "value2": type(obj2).__name__
                })
                return differences
            
            if isinstance(obj1, dict):
                # Check for missing/extra keys
                keys1 = set(obj1.keys()) - set(ignore_fields)
                keys2 = set(obj2.keys()) - set(ignore_fields)
                
                for key in keys1 - keys2:
                    differences.append({
                        "path": f"{path}.{key}" if path else key,
                        "type": "missing_in_second",
                        "value1": obj1[key],
                        "value2": None
                    })
                
                for key in keys2 - keys1:
                    differences.append({
                        "path": f"{path}.{key}" if path else key,
                        "type": "missing_in_first",
                        "value1": None,
                        "value2": obj2[key]
                    })
                
                # Compare common keys
                for key in keys1 & keys2:
                    if key not in ignore_fields:
                        new_path = f"{path}.{key}" if path else key
                        differences.extend(deep_diff(obj1[key], obj2[key], new_path))
            
            elif isinstance(obj1, list):
                if len(obj1) != len(obj2):
                    differences.append({
                        "path": path,
                        "type": "length_mismatch",
                        "value1": len(obj1),
                        "value2": len(obj2)
                    })
                
                # Compare elements
                for i, (item1, item2) in enumerate(zip(obj1, obj2)):
                    new_path = f"{path}[{i}]"
                    differences.extend(deep_diff(item1, item2, new_path))
            
            else:
                # Simple value comparison
                if obj1 != obj2:
                    differences.append({
                        "path": path,
                        "type": "value_mismatch",
                        "value1": obj1,
                        "value2": obj2
                    })
            
            return differences
        
        differences = deep_diff(response1, response2)
        
        result = {
            "identical": len(differences) == 0,
            "difference_count": len(differences),
            "differences": differences
        }
        
        self.logger.info(f"API comparison completed: {len(differences)} differences found")
        
        return result