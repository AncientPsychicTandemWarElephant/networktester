"""
Visual AI Validator for WINTESTLAB
Integrates Claude API for visual analysis with fallback to local CV analysis
"""

import asyncio
import base64
import hashlib
import json
import logging
import os
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, List, Union, Tuple
from io import BytesIO

import aiohttp
import cv2
import numpy as np
from PIL import Image

from .config import AIValidationConfig, default_config


logger = logging.getLogger(__name__)


@dataclass
class VisualElement:
    """Represents a detected visual element"""
    name: str
    type: str
    bounds: Tuple[int, int, int, int]  # x, y, width, height
    confidence: float
    attributes: Dict[str, Any] = None


@dataclass
class VisualValidationResult:
    """Result of visual validation analysis"""
    passed: bool
    confidence: float
    message: str
    elements_found: List[VisualElement]
    layout_issues: List[str]
    visual_bugs: List[str]
    processing_time: float
    method: str  # 'claude' or 'cv'
    raw_response: Optional[Dict[str, Any]] = None
    cached: bool = False


@dataclass
class CombinedVisualResult:
    """Combined result from both Claude and CV analysis"""
    claude: Optional[VisualValidationResult] = None
    cv: Optional[VisualValidationResult] = None
    final_verdict: bool = False
    combined_confidence: float = 0.0
    
    def __post_init__(self):
        """Calculate final verdict based on available results"""
        if self.claude and self.cv:
            # Both available - weighted average
            self.combined_confidence = (self.claude.confidence * 0.7 + 
                                      self.cv.confidence * 0.3)
            self.final_verdict = self.claude.passed and self.cv.passed
        elif self.claude:
            self.combined_confidence = self.claude.confidence
            self.final_verdict = self.claude.passed
        elif self.cv:
            self.combined_confidence = self.cv.confidence
            self.final_verdict = self.cv.passed


class RateLimiter:
    """Simple rate limiter for API calls"""
    
    def __init__(self, requests_per_minute: int, burst_size: int = 10):
        self.requests_per_minute = requests_per_minute
        self.burst_size = burst_size
        self.tokens = burst_size
        self.last_update = time.time()
        self.lock = asyncio.Lock()
    
    async def acquire(self):
        """Acquire permission to make a request"""
        async with self.lock:
            now = time.time()
            elapsed = now - self.last_update
            
            # Refill tokens based on elapsed time
            refill_rate = self.requests_per_minute / 60.0
            self.tokens = min(self.burst_size, 
                            self.tokens + elapsed * refill_rate)
            self.last_update = now
            
            if self.tokens < 1:
                # Need to wait
                wait_time = (1 - self.tokens) / refill_rate
                await asyncio.sleep(wait_time)
                self.tokens = 1
            
            self.tokens -= 1


class ResultCache:
    """Simple in-memory cache for validation results"""
    
    def __init__(self, max_size: int = 1000, ttl_seconds: int = 3600):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self.cache: Dict[str, Tuple[VisualValidationResult, datetime]] = {}
        self.lock = asyncio.Lock()
    
    def _generate_key(self, image_data: bytes, context: Dict[str, Any]) -> str:
        """Generate cache key from image and context"""
        hasher = hashlib.sha256()
        hasher.update(image_data)
        hasher.update(json.dumps(context, sort_keys=True).encode())
        return hasher.hexdigest()
    
    async def get(self, image_data: bytes, context: Dict[str, Any]) -> Optional[VisualValidationResult]:
        """Get cached result if available and not expired"""
        key = self._generate_key(image_data, context)
        
        async with self.lock:
            if key in self.cache:
                result, timestamp = self.cache[key]
                if datetime.now() - timestamp < timedelta(seconds=self.ttl_seconds):
                    cached_result = VisualValidationResult(**asdict(result))
                    cached_result.cached = True
                    return cached_result
                else:
                    del self.cache[key]
        
        return None
    
    async def set(self, image_data: bytes, context: Dict[str, Any], 
                  result: VisualValidationResult):
        """Cache a validation result"""
        key = self._generate_key(image_data, context)
        
        async with self.lock:
            # Implement simple LRU by removing oldest if at capacity
            if len(self.cache) >= self.max_size:
                oldest_key = min(self.cache.keys(), 
                               key=lambda k: self.cache[k][1])
                del self.cache[oldest_key]
            
            self.cache[key] = (result, datetime.now())


class VisualAIValidator:
    """Main class for AI-powered visual validation"""
    
    def __init__(self, config: Optional[AIValidationConfig] = None):
        self.config = config or default_config
        self.rate_limiter = RateLimiter(
            self.config.rate_limit_requests_per_minute,
            self.config.rate_limit_burst_size
        )
        self.cache = ResultCache(
            self.config.cache_max_size,
            self.config.cache_ttl_seconds
        ) if self.config.enable_cache else None
        
        # Initialize session for API calls
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self):
        """Async context manager entry"""
        self._session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self._session:
            await self._session.close()
    
    async def validate_visual_state(self, 
                                  screenshot: Union[str, bytes, np.ndarray],
                                  test_context: Dict[str, Any]) -> CombinedVisualResult:
        """
        Validate visual state of a screenshot
        
        Args:
            screenshot: Path to image, bytes, or numpy array
            test_context: Dictionary containing:
                - expected_state: Description of expected visual state
                - expected_elements: List of expected UI elements
                - visual_tolerance: Similarity threshold (0-1)
                - look_for: List of specific issues to check
        
        Returns:
            CombinedVisualResult with analysis from available methods
        """
        # Convert screenshot to bytes if needed
        image_data = await self._prepare_image(screenshot)
        
        # Check cache first
        if self.cache:
            cached_result = await self.cache.get(image_data, test_context)
            if cached_result:
                logger.info("Using cached validation result")
                return CombinedVisualResult(claude=cached_result)
        
        # Try Claude API first if available
        claude_result = None
        if self.config.claude_api_key:
            try:
                claude_result = await self.claude_analyze(image_data, test_context)
                if self.cache and claude_result:
                    await self.cache.set(image_data, test_context, claude_result)
            except Exception as e:
                logger.error(f"Claude API analysis failed: {e}")
        
        # Use CV fallback if enabled
        cv_result = None
        if self.config.enable_cv_fallback:
            try:
                cv_result = await self.opencv_analyze(image_data, test_context)
            except Exception as e:
                logger.error(f"OpenCV analysis failed: {e}")
        
        # Return combined result
        return CombinedVisualResult(claude=claude_result, cv=cv_result)
    
    async def _prepare_image(self, screenshot: Union[str, bytes, np.ndarray]) -> bytes:
        """Convert various image formats to bytes"""
        if isinstance(screenshot, bytes):
            return screenshot
        
        if isinstance(screenshot, str):
            # File path
            with open(screenshot, 'rb') as f:
                image_data = f.read()
        elif isinstance(screenshot, np.ndarray):
            # OpenCV image
            success, buffer = cv2.imencode('.jpg', screenshot, 
                                         [cv2.IMWRITE_JPEG_QUALITY, 
                                          self.config.jpeg_quality])
            if not success:
                raise ValueError("Failed to encode image")
            image_data = buffer.tobytes()
        else:
            raise ValueError(f"Unsupported screenshot type: {type(screenshot)}")
        
        # Check size and compress if needed
        if len(image_data) > self.config.max_image_size_mb * 1024 * 1024:
            image_data = await self._compress_image(image_data)
        
        return image_data
    
    async def _compress_image(self, image_data: bytes) -> bytes:
        """Compress image to meet size requirements"""
        img = Image.open(BytesIO(image_data))
        
        # Reduce size progressively
        quality = self.config.jpeg_quality
        while True:
            buffer = BytesIO()
            img.save(buffer, format='JPEG', quality=quality, optimize=True)
            compressed = buffer.getvalue()
            
            if len(compressed) <= self.config.max_image_size_mb * 1024 * 1024:
                return compressed
            
            quality -= 10
            if quality < 30:
                # Also reduce resolution
                width, height = img.size
                img = img.resize((width // 2, height // 2), Image.Resampling.LANCZOS)
                quality = self.config.jpeg_quality
    
    async def claude_analyze(self, image_data: bytes, 
                           context: Dict[str, Any]) -> VisualValidationResult:
        """Analyze screenshot using Claude API"""
        start_time = time.time()
        
        # Rate limiting
        await self.rate_limiter.acquire()
        
        # Prepare prompt
        prompt = self._build_claude_prompt(context)
        
        # Encode image
        base64_image = base64.b64encode(image_data).decode('utf-8')
        
        # Build request
        headers = {
            'x-api-key': self.config.claude_api_key,
            'anthropic-version': '2023-06-01',
            'content-type': 'application/json'
        }
        
        payload = {
            'model': self.config.claude_model,
            'max_tokens': self.config.claude_max_tokens,
            'temperature': self.config.claude_temperature,
            'messages': [{
                'role': 'user',
                'content': [
                    {
                        'type': 'image',
                        'source': {
                            'type': 'base64',
                            'media_type': 'image/jpeg',
                            'data': base64_image
                        }
                    },
                    {
                        'type': 'text',
                        'text': prompt
                    }
                ]
            }]
        }
        
        # Make request with retries
        response_data = await self._make_claude_request(headers, payload)
        
        # Parse response
        result = self._parse_claude_response(response_data, time.time() - start_time)
        
        return result
    
    def _build_claude_prompt(self, context: Dict[str, Any]) -> str:
        """Build prompt for Claude visual analysis"""
        expected_state = context.get('expected_state', 'Application should be functional')
        expected_elements = context.get('expected_elements', [])
        look_for = context.get('look_for', ['layout issues', 'missing elements', 'visual bugs'])
        tolerance = context.get('visual_tolerance', self.config.default_visual_tolerance)
        
        prompt = f"""Analyze this screenshot for visual testing validation.

Expected State: {expected_state}

Expected Elements:
{chr(10).join(f'- {elem}' for elem in expected_elements) if expected_elements else '- Standard UI elements'}

Please check for:
{chr(10).join(f'- {issue}' for issue in look_for)}

Tolerance Level: {tolerance * 100}% (be {'strict' if tolerance > 0.95 else 'moderate' if tolerance > 0.9 else 'lenient'} about minor differences)

Provide your analysis in the following JSON format:
{{
    "passed": true/false,
    "confidence": 0.0-1.0,
    "message": "Brief summary of findings",
    "elements_found": [
        {{"name": "element_name", "type": "button/link/text/etc", "bounds": [x, y, width, height], "confidence": 0.0-1.0}}
    ],
    "layout_issues": ["issue1", "issue2"],
    "visual_bugs": ["bug1", "bug2"]
}}

Be specific about element locations and any issues found."""
        
        return prompt
    
    async def _make_claude_request(self, headers: Dict[str, str], 
                                 payload: Dict[str, Any]) -> Dict[str, Any]:
        """Make request to Claude API with retries"""
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        last_error = None
        for attempt in range(self.config.max_retries):
            try:
                timeout = aiohttp.ClientTimeout(total=self.config.request_timeout_seconds)
                
                async with self._session.post(
                    self.config.claude_api_url,
                    headers=headers,
                    json=payload,
                    timeout=timeout
                ) as response:
                    response_data = await response.json()
                    
                    if response.status == 200:
                        return response_data
                    else:
                        error_msg = response_data.get('error', {}).get('message', 
                                                                      'Unknown error')
                        raise Exception(f"API error: {error_msg}")
                        
            except asyncio.TimeoutError:
                last_error = "Request timeout"
            except Exception as e:
                last_error = str(e)
            
            # Exponential backoff
            if attempt < self.config.max_retries - 1:
                await asyncio.sleep(self.config.retry_backoff_factor ** attempt)
        
        raise Exception(f"Failed after {self.config.max_retries} attempts: {last_error}")
    
    def _parse_claude_response(self, response_data: Dict[str, Any], 
                             processing_time: float) -> VisualValidationResult:
        """Parse Claude API response into VisualValidationResult"""
        try:
            # Extract the text content from Claude's response
            content = response_data['content'][0]['text']
            
            # Try to parse as JSON
            if '```json' in content:
                # Extract JSON from markdown code block
                json_start = content.find('```json') + 7
                json_end = content.find('```', json_start)
                json_str = content[json_start:json_end].strip()
            else:
                # Try to find JSON directly
                json_str = content
            
            analysis = json.loads(json_str)
            
            # Convert elements to VisualElement objects
            elements = []
            for elem_data in analysis.get('elements_found', []):
                elements.append(VisualElement(
                    name=elem_data['name'],
                    type=elem_data['type'],
                    bounds=tuple(elem_data['bounds']),
                    confidence=elem_data['confidence'],
                    attributes=elem_data.get('attributes', {})
                ))
            
            return VisualValidationResult(
                passed=analysis['passed'],
                confidence=analysis['confidence'],
                message=analysis['message'],
                elements_found=elements,
                layout_issues=analysis.get('layout_issues', []),
                visual_bugs=analysis.get('visual_bugs', []),
                processing_time=processing_time,
                method='claude',
                raw_response=response_data
            )
            
        except Exception as e:
            logger.error(f"Failed to parse Claude response: {e}")
            # Return a failed result
            return VisualValidationResult(
                passed=False,
                confidence=0.0,
                message=f"Failed to parse API response: {str(e)}",
                elements_found=[],
                layout_issues=["Failed to analyze"],
                visual_bugs=["Analysis error"],
                processing_time=processing_time,
                method='claude',
                raw_response=response_data
            )
    
    async def opencv_analyze(self, image_data: bytes, 
                           context: Dict[str, Any]) -> VisualValidationResult:
        """Analyze screenshot using OpenCV (local fallback)"""
        start_time = time.time()
        
        # Convert bytes to OpenCV image
        nparr = np.frombuffer(image_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Perform various CV checks
        elements_found = []
        layout_issues = []
        visual_bugs = []
        
        # 1. Check for expected elements using template matching or contour detection
        expected_elements = context.get('expected_elements', [])
        if expected_elements:
            # Simplified element detection using contours
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            contours, _ = cv2.findContours(
                cv2.Canny(gray, 50, 150), 
                cv2.RETR_EXTERNAL, 
                cv2.CHAIN_APPROX_SIMPLE
            )
            
            # Find potential UI elements
            for i, contour in enumerate(contours[:20]):  # Limit to top 20
                x, y, w, h = cv2.boundingRect(contour)
                if w > 20 and h > 20:  # Filter small contours
                    elements_found.append(VisualElement(
                        name=f"element_{i}",
                        type="unknown",
                        bounds=(x, y, w, h),
                        confidence=0.7,
                        attributes={"area": cv2.contourArea(contour)}
                    ))
        
        # 2. Check for alignment issues
        if context.get('check_alignment', True):
            # Simple alignment check using edge detection
            edges = cv2.Canny(gray, 50, 150)
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, 100, 
                                   minLineLength=100, maxLineGap=10)
            
            if lines is not None:
                # Check for misaligned elements (non-horizontal/vertical lines)
                for line in lines:
                    x1, y1, x2, y2 = line[0]
                    angle = np.abs(np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi)
                    if angle > 5 and angle < 85:  # Not horizontal or vertical
                        layout_issues.append(f"Misaligned element at ({x1}, {y1})")
        
        # 3. Check for visual anomalies
        if context.get('check_colors', True):
            # Simple color analysis
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            
            # Check for unusual colors (e.g., error indicators)
            red_mask = cv2.inRange(hsv, 
                                 np.array([0, 120, 70]), 
                                 np.array([10, 255, 255]))
            red_pixels = cv2.countNonZero(red_mask)
            
            if red_pixels > img.shape[0] * img.shape[1] * 0.01:  # More than 1% red
                visual_bugs.append("Potential error indicator detected (red areas)")
        
        # Calculate overall confidence based on findings
        confidence = self.config.cv_confidence_threshold
        if layout_issues:
            confidence -= 0.1 * len(layout_issues)
        if visual_bugs:
            confidence -= 0.15 * len(visual_bugs)
        if len(elements_found) < len(expected_elements) * 0.8:
            confidence -= 0.2
        
        confidence = max(0.0, confidence)
        passed = confidence >= context.get('visual_tolerance', 
                                         self.config.default_visual_tolerance)
        
        return VisualValidationResult(
            passed=passed,
            confidence=confidence,
            message=f"CV analysis found {len(elements_found)} elements, "
                   f"{len(layout_issues)} layout issues, {len(visual_bugs)} visual bugs",
            elements_found=elements_found,
            layout_issues=layout_issues,
            visual_bugs=visual_bugs,
            processing_time=time.time() - start_time,
            method='cv',
            raw_response=None
        )
    
    async def batch_validate(self, 
                           screenshots: List[Union[str, bytes, np.ndarray]],
                           contexts: List[Dict[str, Any]]) -> List[CombinedVisualResult]:
        """Validate multiple screenshots in parallel"""
        if len(screenshots) != len(contexts):
            raise ValueError("Screenshots and contexts must have the same length")
        
        tasks = [
            self.validate_visual_state(screenshot, context)
            for screenshot, context in zip(screenshots, contexts)
        ]
        
        return await asyncio.gather(*tasks)