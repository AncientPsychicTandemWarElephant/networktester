"""
Network activity capture for browser testing.
Captures all network requests/responses and generates HAR files.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import base64


class NetworkCapture:
    """Captures network activity and generates HAR files."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """Initialize network capture."""
        self.logger = logger or logging.getLogger(__name__)
        self.requests: List[Dict[str, Any]] = []
        self.responses: List[Dict[str, Any]] = []
        self.failures: List[Dict[str, Any]] = []
        self.har_entries: List[Dict[str, Any]] = []
        self.start_time = None
        
    def setup(self, page) -> None:
        """
        Attach network listeners to Playwright page.
        
        Args:
            page: Playwright page object
        """
        self.logger.info("Setting up network capture")
        self.start_time = datetime.now()
        
        # Capture requests
        page.on('request', self._handle_request)
        
        # Capture responses
        page.on('response', self._handle_response)
        
        # Capture failures
        page.on('requestfailed', self._handle_request_failure)
        
        # Capture WebSocket frames if available
        page.on('websocket', self._handle_websocket)
        
    def _handle_request(self, request) -> None:
        """Capture outgoing requests."""
        try:
            request_data = {
                'id': len(self.requests),
                'url': request.url,
                'method': request.method,
                'headers': dict(request.headers),
                'post_data': request.post_data,
                'timestamp': datetime.now().isoformat(),
                'resource_type': request.resource_type,
                'frame': {
                    'url': request.frame.url if request.frame else None,
                    'name': request.frame.name if request.frame else None
                }
            }
            
            self.requests.append(request_data)
            
            # Store for HAR generation
            request._capture_id = request_data['id']
            request._capture_timestamp = datetime.now()
            
        except Exception as e:
            self.logger.error(f"Error capturing request: {e}")
            
    def _handle_response(self, response) -> None:
        """Capture responses."""
        try:
            response_data = {
                'request_id': getattr(response.request, '_capture_id', -1),
                'url': response.url,
                'status': response.status,
                'status_text': response.status_text,
                'headers': dict(response.headers),
                'timestamp': datetime.now().isoformat(),
                'timing': self._get_timing_info(response)
            }
            
            # Try to capture response body for API calls
            if self._should_capture_body(response):
                try:
                    response_data['body'] = response.text()
                except:
                    response_data['body'] = '<unable to capture>'
                    
            self.responses.append(response_data)
            
            # Generate HAR entry
            self._create_har_entry(response)
            
        except Exception as e:
            self.logger.error(f"Error capturing response: {e}")
            
    def _handle_request_failure(self, request) -> None:
        """Capture failed requests."""
        failure_data = {
            'url': request.url,
            'method': request.method,
            'failure': request.failure,
            'timestamp': datetime.now().isoformat(),
            'resource_type': request.resource_type,
            'error_text': str(request.failure) if request.failure else 'Unknown error'
        }
        
        self.failures.append(failure_data)
        self.logger.error(f"Request failed: {request.url} - {failure_data['error_text']}")
        
    def _handle_websocket(self, ws) -> None:
        """Capture WebSocket events."""
        self.logger.info(f"WebSocket opened: {ws.url}")
        
        ws.on('framesent', lambda frame: self._capture_ws_frame('sent', frame))
        ws.on('framereceived', lambda frame: self._capture_ws_frame('received', frame))
        ws.on('close', lambda: self.logger.info("WebSocket closed"))
        
    def _capture_ws_frame(self, direction: str, frame) -> None:
        """Capture WebSocket frame data."""
        # Implementation for WebSocket frame capture
        pass
        
    def _should_capture_body(self, response) -> bool:
        """Determine if response body should be captured."""
        # Capture JSON/XML API responses
        content_type = response.headers.get('content-type', '')
        return any(ct in content_type.lower() for ct in ['json', 'xml', 'text'])
        
    def _get_timing_info(self, response) -> Dict[str, float]:
        """Extract timing information from response."""
        # Note: Playwright doesn't provide detailed timing like Chrome DevTools
        # This is a simplified version
        request_time = getattr(response.request, '_capture_timestamp', self.start_time)
        response_time = datetime.now()
        
        return {
            'duration': (response_time - request_time).total_seconds() * 1000,
            'start_time': request_time.isoformat(),
            'end_time': response_time.isoformat()
        }
        
    def _create_har_entry(self, response) -> None:
        """Create HAR format entry for request/response pair."""
        request = response.request
        request_time = getattr(request, '_capture_timestamp', self.start_time)
        
        entry = {
            'startedDateTime': request_time.isoformat(),
            'time': self._get_timing_info(response)['duration'],
            'request': {
                'method': request.method,
                'url': request.url,
                'httpVersion': 'HTTP/1.1',
                'cookies': [],
                'headers': [{'name': k, 'value': v} for k, v in request.headers.items()],
                'queryString': self._parse_query_string(request.url),
                'postData': {
                    'mimeType': request.headers.get('content-type', ''),
                    'text': request.post_data or ''
                } if request.post_data else None,
                'headersSize': -1,
                'bodySize': len(request.post_data) if request.post_data else 0
            },
            'response': {
                'status': response.status,
                'statusText': response.status_text,
                'httpVersion': 'HTTP/1.1',
                'cookies': [],
                'headers': [{'name': k, 'value': v} for k, v in response.headers.items()],
                'content': {
                    'size': int(response.headers.get('content-length', -1)),
                    'mimeType': response.headers.get('content-type', ''),
                    'compression': int(response.headers.get('content-length', 0)) - len(response.body()) if hasattr(response, 'body') else 0
                },
                'redirectURL': response.headers.get('location', ''),
                'headersSize': -1,
                'bodySize': int(response.headers.get('content-length', -1))
            },
            'cache': {},
            'timings': {
                'send': 0,
                'wait': self._get_timing_info(response)['duration'],
                'receive': 0,
                'ssl': -1,
                'connect': -1,
                'blocked': -1,
                'dns': -1
            }
        }
        
        self.har_entries.append(entry)
        
    def _parse_query_string(self, url: str) -> List[Dict[str, str]]:
        """Parse query string from URL."""
        from urllib.parse import urlparse, parse_qs
        
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        
        return [{'name': k, 'value': v[0]} for k, v in params.items()]
        
    def generate_har(self) -> Dict[str, Any]:
        """Generate complete HAR file."""
        return {
            'log': {
                'version': '1.2',
                'creator': {
                    'name': 'WinTestLab',
                    'version': '6.2.1'
                },
                'pages': [{
                    'startedDateTime': self.start_time.isoformat(),
                    'id': 'page_1',
                    'title': 'Test Page',
                    'pageTimings': {}
                }],
                'entries': self.har_entries
            }
        }
        
    def get_failure_summary(self) -> Dict[str, Any]:
        """Get summary of network failures."""
        return {
            'total_requests': len(self.requests),
            'total_responses': len(self.responses),
            'failed_requests': len(self.failures),
            'failure_rate': len(self.failures) / max(len(self.requests), 1),
            'failures_by_type': self._group_failures_by_type(),
            'slowest_requests': self._get_slowest_requests(5)
        }
        
    def _group_failures_by_type(self) -> Dict[str, int]:
        """Group failures by resource type."""
        failures_by_type = {}
        for failure in self.failures:
            resource_type = failure.get('resource_type', 'unknown')
            failures_by_type[resource_type] = failures_by_type.get(resource_type, 0) + 1
        return failures_by_type
        
    def _get_slowest_requests(self, count: int) -> List[Dict[str, Any]]:
        """Get the slowest requests by response time."""
        # Sort HAR entries by time and return top N
        sorted_entries = sorted(self.har_entries, key=lambda x: x['time'], reverse=True)
        return [
            {
                'url': entry['request']['url'],
                'method': entry['request']['method'],
                'time': entry['time'],
                'status': entry['response']['status']
            }
            for entry in sorted_entries[:count]
        ]
        
    def save_to_samba(self, test_id: str, samba_base: Path, local_fallback: Path) -> Dict[str, str]:
        """
        Save network data to Samba share with local fallback.
        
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
            network_dir = samba_base / test_dir / "network"
            network_dir.mkdir(parents=True, exist_ok=True)
            base_path = network_dir
            using_samba = True
        except Exception as e:
            self.logger.warning(f"Samba unavailable: {e}, using local storage")
            network_dir = local_fallback / test_dir / "network"
            network_dir.mkdir(parents=True, exist_ok=True)
            base_path = network_dir
            using_samba = False
            
        # Save HAR file
        har_file = base_path / "capture.har"
        with open(har_file, 'w') as f:
            json.dump(self.generate_har(), f, indent=2)
        saved_files['har'] = str(har_file)
        
        # Save failures separately
        if self.failures:
            failures_file = base_path / "failed_requests.json"
            with open(failures_file, 'w') as f:
                json.dump({
                    'failures': self.failures,
                    'summary': self.get_failure_summary()
                }, f, indent=2)
            saved_files['failures'] = str(failures_file)
            
        # Save API responses
        api_dir = base_path / "api_responses"
        api_dir.mkdir(exist_ok=True)
        
        for i, response in enumerate(self.responses):
            if 'body' in response and response.get('body'):
                # Save JSON/XML responses
                content_type = 'json' if 'json' in str(response.get('headers', {})) else 'txt'
                filename = f"response_{i}_{response['status']}.{content_type}"
                
                with open(api_dir / filename, 'w') as f:
                    f.write(response['body'])
                    
        # Create network summary
        summary_file = base_path / "network_summary.txt"
        with open(summary_file, 'w') as f:
            f.write(f"Network Capture Summary for Test: {test_id}\n")
            f.write(f"{'=' * 60}\n")
            f.write(f"Total Requests: {len(self.requests)}\n")
            f.write(f"Total Responses: {len(self.responses)}\n")
            f.write(f"Failed Requests: {len(self.failures)}\n")
            f.write(f"Failure Rate: {len(self.failures) / max(len(self.requests), 1):.1%}\n")
            f.write(f"\nStorage: {'Samba Share' if using_samba else 'Local Fallback'}\n")
            
            if self.failures:
                f.write(f"\nFirst Failure:\n{'-' * 40}\n")
                first_failure = self.failures[0]
                f.write(f"URL: {first_failure['url']}\n")
                f.write(f"Method: {first_failure['method']}\n")
                f.write(f"Error: {first_failure['error_text']}\n")
                
        saved_files['summary'] = str(summary_file)
        
        self.logger.info(f"Network data saved to: {base_path}")
        return saved_files
        
    def clear(self) -> None:
        """Clear all captured network data."""
        self.requests = []
        self.responses = []
        self.failures = []
        self.har_entries = []