"""
OCR Text Validation System for WINTESTLAB
Provides text extraction and validation capabilities for UI testing
"""

import os
import cv2
import numpy as np
import pytesseract
from typing import Optional, List, Dict, Tuple, Union
from dataclasses import dataclass
from enum import Enum
import logging
from concurrent.futures import ThreadPoolExecutor, TimeoutError
import time

# Optional imports for additional OCR engines
try:
    import easyocr
    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False
    easyocr = None

logger = logging.getLogger(__name__)


class OCREngine(Enum):
    """Available OCR engines"""
    TESSERACT = "tesseract"
    EASYOCR = "easyocr"
    AUTO = "auto"  # Automatically select best engine


class TextPosition(Enum):
    """Text position validation options"""
    TOP_LEFT = "top_left"
    TOP_CENTER = "top_center"
    TOP_RIGHT = "top_right"
    CENTER_LEFT = "center_left"
    CENTER = "center"
    CENTER_RIGHT = "center_right"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_CENTER = "bottom_center"
    BOTTOM_RIGHT = "bottom_right"
    ANYWHERE = "anywhere"


@dataclass
class OCRResult:
    """Container for OCR results"""
    text: str
    confidence: float
    bbox: Optional[Tuple[int, int, int, int]] = None  # x, y, width, height
    engine: Optional[str] = None
    processing_time: Optional[float] = None
    metadata: Optional[Dict] = None


@dataclass
class TextMatch:
    """Container for text matching results"""
    found: bool
    text: str
    confidence: float
    location: Optional[Tuple[int, int, int, int]] = None
    similarity_score: Optional[float] = None


class OCRValidator:
    """
    OCR-based text validation for UI testing
    Supports multiple OCR engines and validation strategies
    """
    
    def __init__(
        self,
        default_engine: OCREngine = OCREngine.AUTO,
        tesseract_config: str = "--oem 3 --psm 11",
        languages: List[str] = None,
        enable_preprocessing: bool = True,
        timeout: int = 30
    ):
        """
        Initialize OCR Validator
        
        Args:
            default_engine: Default OCR engine to use
            tesseract_config: Tesseract configuration string
            languages: List of languages to support (e.g., ['en', 'es'])
            enable_preprocessing: Enable image preprocessing
            timeout: Maximum time for OCR operations
        """
        self.default_engine = default_engine
        self.tesseract_config = tesseract_config
        self.languages = languages or ['en']
        self.enable_preprocessing = enable_preprocessing
        self.timeout = timeout
        
        # Initialize EasyOCR if available
        self.easyocr_reader = None
        if EASYOCR_AVAILABLE and default_engine in [OCREngine.EASYOCR, OCREngine.AUTO]:
            try:
                self.easyocr_reader = easyocr.Reader(self.languages, gpu=True)
            except Exception as e:
                logger.warning(f"Failed to initialize EasyOCR with GPU: {e}")
                try:
                    self.easyocr_reader = easyocr.Reader(self.languages, gpu=False)
                except Exception as e:
                    logger.error(f"Failed to initialize EasyOCR: {e}")
        
        # Thread pool for parallel processing
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    def extract_text(
        self,
        image: Union[str, np.ndarray],
        region: Optional[Tuple[int, int, int, int]] = None,
        engine: Optional[OCREngine] = None,
        preprocess: Optional[bool] = None
    ) -> OCRResult:
        """
        Extract text from image or screenshot
        
        Args:
            image: Image path or numpy array
            region: Optional region (x, y, width, height) to extract from
            engine: OCR engine to use (overrides default)
            preprocess: Whether to preprocess image (overrides default)
            
        Returns:
            OCRResult with extracted text and metadata
        """
        start_time = time.time()
        
        # Load image if path provided
        if isinstance(image, str):
            image = cv2.imread(image)
            if image is None:
                raise ValueError(f"Failed to load image: {image}")
        
        # Extract region if specified
        if region:
            x, y, w, h = region
            image = image[y:y+h, x:x+w]
        
        # Preprocess image if enabled
        if preprocess is None:
            preprocess = self.enable_preprocessing
        
        if preprocess:
            image = self._preprocess_image(image)
        
        # Select OCR engine
        engine = engine or self.default_engine
        
        try:
            if engine == OCREngine.AUTO:
                # Try EasyOCR first if available, fallback to Tesseract
                if self.easyocr_reader:
                    result = self._extract_with_easyocr(image)
                    if result.confidence > 0.7:
                        result.processing_time = time.time() - start_time
                        return result
                
                result = self._extract_with_tesseract(image)
            elif engine == OCREngine.EASYOCR:
                if not self.easyocr_reader:
                    raise ValueError("EasyOCR not available")
                result = self._extract_with_easyocr(image)
            else:  # TESSERACT
                result = self._extract_with_tesseract(image)
            
            result.processing_time = time.time() - start_time
            return result
            
        except TimeoutError:
            logger.error(f"OCR operation timed out after {self.timeout} seconds")
            return OCRResult(text="", confidence=0.0, engine=str(engine))
    
    def _extract_with_tesseract(self, image: np.ndarray) -> OCRResult:
        """Extract text using Tesseract OCR"""
        try:
            # Get detailed data including confidence
            data = pytesseract.image_to_data(
                image, 
                config=self.tesseract_config,
                output_type=pytesseract.Output.DICT
            )
            
            # Extract text and calculate average confidence
            text_parts = []
            confidences = []
            
            for i, conf in enumerate(data['conf']):
                if int(conf) > 0:  # Filter out empty detections
                    text_parts.append(data['text'][i])
                    confidences.append(int(conf))
            
            text = ' '.join(text_parts).strip()
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
            
            return OCRResult(
                text=text,
                confidence=avg_confidence / 100.0,
                engine="tesseract",
                metadata={'raw_data': data}
            )
            
        except Exception as e:
            logger.error(f"Tesseract OCR failed: {e}")
            return OCRResult(text="", confidence=0.0, engine="tesseract")
    
    def _extract_with_easyocr(self, image: np.ndarray) -> OCRResult:
        """Extract text using EasyOCR"""
        try:
            results = self.easyocr_reader.readtext(image)
            
            if not results:
                return OCRResult(text="", confidence=0.0, engine="easyocr")
            
            # Combine results
            text_parts = []
            confidences = []
            
            for (bbox, text, confidence) in results:
                text_parts.append(text)
                confidences.append(confidence)
            
            text = ' '.join(text_parts)
            avg_confidence = sum(confidences) / len(confidences)
            
            return OCRResult(
                text=text,
                confidence=avg_confidence,
                engine="easyocr",
                metadata={'raw_results': results}
            )
            
        except Exception as e:
            logger.error(f"EasyOCR failed: {e}")
            return OCRResult(text="", confidence=0.0, engine="easyocr")
    
    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        Preprocess image for better OCR accuracy
        """
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 11, 2
        )
        
        # Denoise
        denoised = cv2.fastNlMeansDenoising(thresh, None, 10, 7, 21)
        
        # Optional: Scale up small images
        height, width = denoised.shape
        if height < 50 or width < 50:
            scale_factor = max(50 / height, 50 / width)
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            denoised = cv2.resize(denoised, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
        
        return denoised
    
    def validate_text_presence(
        self,
        image: Union[str, np.ndarray],
        expected_text: str,
        case_sensitive: bool = False,
        exact_match: bool = False,
        confidence_threshold: float = 0.7
    ) -> TextMatch:
        """
        Validate if text is present in the image
        
        Args:
            image: Image to search in
            expected_text: Text to look for
            case_sensitive: Whether to match case
            exact_match: Require exact match vs contains
            confidence_threshold: Minimum OCR confidence
            
        Returns:
            TextMatch result
        """
        result = self.extract_text(image)
        
        if result.confidence < confidence_threshold:
            return TextMatch(
                found=False,
                text=result.text,
                confidence=result.confidence,
                similarity_score=0.0
            )
        
        # Prepare text for comparison
        extracted = result.text if case_sensitive else result.text.lower()
        expected = expected_text if case_sensitive else expected_text.lower()
        
        if exact_match:
            found = extracted == expected
            similarity = 1.0 if found else 0.0
        else:
            found = expected in extracted
            # Calculate simple similarity for partial matches
            if found:
                similarity = len(expected) / len(extracted)
            else:
                similarity = 0.0
        
        return TextMatch(
            found=found,
            text=result.text,
            confidence=result.confidence,
            similarity_score=similarity
        )
    
    def validate_text_in_region(
        self,
        image: Union[str, np.ndarray],
        expected_text: str,
        region: Tuple[int, int, int, int],
        **kwargs
    ) -> TextMatch:
        """
        Validate text presence in a specific region
        
        Args:
            image: Image to search in
            expected_text: Text to look for
            region: Region to search (x, y, width, height)
            **kwargs: Additional arguments for validate_text_presence
            
        Returns:
            TextMatch result with location
        """
        result = self.validate_text_presence(image, expected_text, **kwargs)
        
        if result.found:
            result.location = region
        
        return result
    
    def find_text_location(
        self,
        image: Union[str, np.ndarray],
        search_text: str,
        return_all: bool = False
    ) -> Union[List[Tuple[int, int, int, int]], Optional[Tuple[int, int, int, int]]]:
        """
        Find the location(s) of text in the image
        
        Args:
            image: Image to search in
            search_text: Text to find
            return_all: Return all occurrences or just first
            
        Returns:
            Bounding box(es) of found text
        """
        if isinstance(image, str):
            image = cv2.imread(image)
        
        # Use Tesseract for detailed position data
        data = pytesseract.image_to_data(
            image, 
            config=self.tesseract_config,
            output_type=pytesseract.Output.DICT
        )
        
        locations = []
        search_lower = search_text.lower()
        
        # Build text blocks and find matches
        n_boxes = len(data['text'])
        for i in range(n_boxes):
            if int(data['conf'][i]) > 0:
                text = data['text'][i].strip()
                if text.lower() == search_lower:
                    x = data['left'][i]
                    y = data['top'][i]
                    w = data['width'][i]
                    h = data['height'][i]
                    locations.append((x, y, w, h))
                    
                    if not return_all:
                        return (x, y, w, h)
        
        return locations if return_all else None
    
    def validate_text_position(
        self,
        image: Union[str, np.ndarray],
        expected_text: str,
        expected_position: TextPosition,
        tolerance: float = 0.1
    ) -> Dict[str, Union[bool, str, float]]:
        """
        Validate if text appears in expected position
        
        Args:
            image: Image to analyze
            expected_text: Text to find
            expected_position: Expected position
            tolerance: Position tolerance (0.0-1.0)
            
        Returns:
            Validation results dictionary
        """
        if isinstance(image, str):
            img = cv2.imread(image)
        else:
            img = image
            
        height, width = img.shape[:2]
        
        # Find text location
        location = self.find_text_location(img, expected_text)
        
        if not location:
            return {
                'valid': False,
                'reason': 'Text not found',
                'confidence': 0.0
            }
        
        x, y, w, h = location
        center_x = x + w // 2
        center_y = y + h // 2
        
        # Define position regions with tolerance
        regions = {
            TextPosition.TOP_LEFT: (0, 0, width * (0.33 + tolerance), height * (0.33 + tolerance)),
            TextPosition.TOP_CENTER: (width * (0.33 - tolerance), 0, width * (0.67 + tolerance), height * (0.33 + tolerance)),
            TextPosition.TOP_RIGHT: (width * (0.67 - tolerance), 0, width, height * (0.33 + tolerance)),
            TextPosition.CENTER_LEFT: (0, height * (0.33 - tolerance), width * (0.33 + tolerance), height * (0.67 + tolerance)),
            TextPosition.CENTER: (width * (0.33 - tolerance), height * (0.33 - tolerance), width * (0.67 + tolerance), height * (0.67 + tolerance)),
            TextPosition.CENTER_RIGHT: (width * (0.67 - tolerance), height * (0.33 - tolerance), width, height * (0.67 + tolerance)),
            TextPosition.BOTTOM_LEFT: (0, height * (0.67 - tolerance), width * (0.33 + tolerance), height),
            TextPosition.BOTTOM_CENTER: (width * (0.33 - tolerance), height * (0.67 - tolerance), width * (0.67 + tolerance), height),
            TextPosition.BOTTOM_RIGHT: (width * (0.67 - tolerance), height * (0.67 - tolerance), width, height),
            TextPosition.ANYWHERE: (0, 0, width, height)
        }
        
        # Check if text center is in expected region
        if expected_position in regions:
            rx1, ry1, rx2, ry2 = regions[expected_position]
            in_region = rx1 <= center_x <= rx2 and ry1 <= center_y <= ry2
            
            return {
                'valid': in_region,
                'actual_position': (center_x, center_y),
                'expected_region': regions[expected_position],
                'confidence': 1.0 if in_region else 0.0
            }
        
        return {
            'valid': False,
            'reason': 'Invalid position specified',
            'confidence': 0.0
        }
    
    def extract_text_from_elements(
        self,
        image: Union[str, np.ndarray],
        elements: List[Tuple[int, int, int, int]],
        parallel: bool = True
    ) -> List[OCRResult]:
        """
        Extract text from multiple UI elements/regions
        
        Args:
            image: Source image
            elements: List of regions (x, y, width, height)
            parallel: Process regions in parallel
            
        Returns:
            List of OCR results for each element
        """
        if isinstance(image, str):
            image = cv2.imread(image)
        
        if parallel and len(elements) > 1:
            # Process regions in parallel
            futures = []
            for region in elements:
                future = self.executor.submit(
                    self.extract_text, image, region
                )
                futures.append(future)
            
            results = []
            for future in futures:
                try:
                    result = future.result(timeout=self.timeout)
                    results.append(result)
                except TimeoutError:
                    results.append(OCRResult(text="", confidence=0.0))
            
            return results
        else:
            # Process sequentially
            return [self.extract_text(image, region) for region in elements]
    
    def get_text_formatting(
        self,
        image: Union[str, np.ndarray],
        text_location: Tuple[int, int, int, int]
    ) -> Dict[str, any]:
        """
        Analyze text formatting (experimental)
        
        Args:
            image: Source image
            text_location: Text bounding box
            
        Returns:
            Dictionary with formatting information
        """
        if isinstance(image, str):
            image = cv2.imread(image)
        
        x, y, w, h = text_location
        text_region = image[y:y+h, x:x+w]
        
        # Analyze dominant colors
        avg_color = cv2.mean(text_region)[:3]
        
        # Estimate text size based on bounding box
        estimated_font_size = h * 0.75  # Rough estimation
        
        # Check if text is bold (higher contrast)
        gray = cv2.cvtColor(text_region, cv2.COLOR_BGR2GRAY)
        contrast = gray.std()
        is_bold = contrast > 50  # Threshold for bold detection
        
        return {
            'color_rgb': tuple(int(c) for c in reversed(avg_color)),  # BGR to RGB
            'estimated_font_size': estimated_font_size,
            'is_bold': is_bold,
            'contrast': float(contrast)
        }
    
    def cleanup(self):
        """Cleanup resources"""
        self.executor.shutdown(wait=True)


# Convenience functions
def create_validator(
    engine: str = "auto",
    languages: List[str] = None,
    enable_preprocessing: bool = True
) -> OCRValidator:
    """
    Create an OCR validator instance
    
    Args:
        engine: OCR engine to use ("tesseract", "easyocr", "auto")
        languages: List of language codes
        enable_preprocessing: Enable image preprocessing
        
    Returns:
        Configured OCRValidator instance
    """
    engine_map = {
        "tesseract": OCREngine.TESSERACT,
        "easyocr": OCREngine.EASYOCR,
        "auto": OCREngine.AUTO
    }
    
    return OCRValidator(
        default_engine=engine_map.get(engine, OCREngine.AUTO),
        languages=languages,
        enable_preprocessing=enable_preprocessing
    )