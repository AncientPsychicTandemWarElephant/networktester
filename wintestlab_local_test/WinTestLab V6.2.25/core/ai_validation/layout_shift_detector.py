"""
Layout Shift Detection System for WINTESTLAB
Detects and measures layout shifts between screenshots using computer vision
and performance metrics adapted from web CLS (Cumulative Layout Shift).
"""

import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from enum import Enum
import logging
from pathlib import Path
from skimage.metrics import structural_similarity as ssim
from scipy.ndimage import label, find_objects
import json


class ShiftSeverity(Enum):
    """Severity levels for layout shifts"""
    NONE = "none"
    MINOR = "minor"
    MODERATE = "moderate"
    SEVERE = "severe"
    CRITICAL = "critical"


@dataclass
class ShiftRegion:
    """Represents a region where layout shift was detected"""
    x: int
    y: int
    width: int
    height: int
    shift_distance: float
    shift_direction: Tuple[float, float]  # (dx, dy)
    confidence: float
    element_id: Optional[str] = None
    
    @property
    def area(self) -> int:
        return self.width * self.height
    
    @property
    def impact_fraction(self) -> float:
        """Calculate the impact fraction for CLS scoring"""
        # This will be set relative to viewport size
        return 0.0


@dataclass
class LayoutShiftResult:
    """Complete result of layout shift detection"""
    cls_score: float
    total_shift_area: int
    shift_regions: List[ShiftRegion]
    severity: ShiftSeverity
    visual_diff: Optional[np.ndarray] = None
    ssim_score: float = 1.0
    pixel_diff_percentage: float = 0.0
    metadata: Dict[str, Any] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary for serialization"""
        return {
            "cls_score": self.cls_score,
            "total_shift_area": self.total_shift_area,
            "severity": self.severity.value,
            "ssim_score": self.ssim_score,
            "pixel_diff_percentage": self.pixel_diff_percentage,
            "shift_regions": [
                {
                    "x": r.x, "y": r.y,
                    "width": r.width, "height": r.height,
                    "shift_distance": r.shift_distance,
                    "shift_direction": r.shift_direction,
                    "confidence": r.confidence
                }
                for r in self.shift_regions
            ],
            "metadata": self.metadata or {}
        }


class LayoutShiftDetector:
    """
    Detects and analyzes layout shifts between screenshots.
    Implements CLS-like scoring adapted for desktop applications.
    """
    
    def __init__(self, 
                 pixel_tolerance: int = 5,
                 shift_threshold: float = 0.05,
                 min_region_size: int = 100,
                 enable_logging: bool = True):
        """
        Initialize the layout shift detector.
        
        Args:
            pixel_tolerance: Tolerance for pixel comparison (0-255)
            shift_threshold: Minimum shift fraction to consider significant (0-1)
            min_region_size: Minimum area of shift region to report
            enable_logging: Enable detailed logging
        """
        self.pixel_tolerance = pixel_tolerance
        self.shift_threshold = shift_threshold
        self.min_region_size = min_region_size
        
        if enable_logging:
            logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
    def detect_shifts(self,
                     reference_image: np.ndarray,
                     test_image: np.ndarray,
                     mask: Optional[np.ndarray] = None,
                     dynamic_regions: Optional[List[Tuple[int, int, int, int]]] = None) -> LayoutShiftResult:
        """
        Detect layout shifts between reference and test images.
        
        Args:
            reference_image: Reference screenshot (numpy array)
            test_image: Test screenshot to compare
            mask: Optional mask to ignore certain regions
            dynamic_regions: List of (x, y, w, h) tuples for regions with dynamic content
            
        Returns:
            LayoutShiftResult with detected shifts and CLS score
        """
        # Ensure images are same size
        if reference_image.shape != test_image.shape:
            raise ValueError("Images must have the same dimensions")
            
        # Convert to grayscale for analysis
        ref_gray = cv2.cvtColor(reference_image, cv2.COLOR_BGR2GRAY)
        test_gray = cv2.cvtColor(test_image, cv2.COLOR_BGR2GRAY)
        
        # Apply mask if provided
        if mask is not None:
            ref_gray = cv2.bitwise_and(ref_gray, ref_gray, mask=mask)
            test_gray = cv2.bitwise_and(test_gray, test_gray, mask=mask)
            
        # Mask out dynamic regions
        if dynamic_regions:
            for x, y, w, h in dynamic_regions:
                ref_gray[y:y+h, x:x+w] = 0
                test_gray[y:y+h, x:x+w] = 0
        
        # Perform multiple detection methods
        pixel_diff = self._pixel_difference(ref_gray, test_gray)
        ssim_score, ssim_diff = self._structural_similarity(ref_gray, test_gray)
        shift_regions = self._detect_shift_regions(reference_image, test_image, pixel_diff)
        
        # Calculate optical flow for motion detection
        flow_shifts = self._optical_flow_analysis(ref_gray, test_gray)
        
        # Merge shift regions from different methods
        all_shifts = self._merge_shift_regions(shift_regions, flow_shifts)
        
        # Calculate CLS score
        cls_score = self._calculate_cls_score(all_shifts, reference_image.shape)
        
        # Determine severity
        severity = self._classify_severity(cls_score)
        
        # Generate visual diff
        visual_diff = self._generate_visual_diff(reference_image, test_image, all_shifts)
        
        # Calculate pixel diff percentage
        total_pixels = reference_image.shape[0] * reference_image.shape[1]
        diff_pixels = np.sum(pixel_diff > self.pixel_tolerance)
        pixel_diff_percentage = (diff_pixels / total_pixels) * 100
        
        return LayoutShiftResult(
            cls_score=cls_score,
            total_shift_area=sum(r.area for r in all_shifts),
            shift_regions=all_shifts,
            severity=severity,
            visual_diff=visual_diff,
            ssim_score=ssim_score,
            pixel_diff_percentage=pixel_diff_percentage,
            metadata={
                "image_dimensions": reference_image.shape,
                "total_regions": len(all_shifts),
                "detection_methods": ["pixel_diff", "ssim", "optical_flow"]
            }
        )
    
    def _pixel_difference(self, ref_gray: np.ndarray, test_gray: np.ndarray) -> np.ndarray:
        """Calculate absolute pixel differences"""
        return cv2.absdiff(ref_gray, test_gray)
    
    def _structural_similarity(self, ref_gray: np.ndarray, test_gray: np.ndarray) -> Tuple[float, np.ndarray]:
        """Calculate SSIM and return score with diff image"""
        score, diff = ssim(ref_gray, test_gray, full=True)
        diff = (diff * 255).astype("uint8")
        return score, diff
    
    def _detect_shift_regions(self, 
                            ref_image: np.ndarray, 
                            test_image: np.ndarray,
                            diff_mask: np.ndarray) -> List[ShiftRegion]:
        """Detect regions where shifts occurred using connected components"""
        # Threshold the difference mask
        _, thresh = cv2.threshold(diff_mask, self.pixel_tolerance, 255, cv2.THRESH_BINARY)
        
        # Find connected components
        labeled_array, num_features = label(thresh)
        regions = find_objects(labeled_array)
        
        shift_regions = []
        for i, region in enumerate(regions):
            if region is None:
                continue
                
            y_slice, x_slice = region
            height = y_slice.stop - y_slice.start
            width = x_slice.stop - x_slice.start
            area = height * width
            
            # Skip small regions
            if area < self.min_region_size:
                continue
            
            # Extract region from both images
            ref_region = ref_image[y_slice, x_slice]
            test_region = test_image[y_slice, x_slice]
            
            # Estimate shift using template matching
            shift_x, shift_y, confidence = self._estimate_region_shift(ref_region, test_region)
            shift_distance = np.sqrt(shift_x**2 + shift_y**2)
            
            shift_regions.append(ShiftRegion(
                x=x_slice.start,
                y=y_slice.start,
                width=width,
                height=height,
                shift_distance=shift_distance,
                shift_direction=(shift_x, shift_y),
                confidence=confidence
            ))
        
        return shift_regions
    
    def _estimate_region_shift(self, ref_region: np.ndarray, test_region: np.ndarray) -> Tuple[float, float, float]:
        """Estimate how much a region has shifted using template matching"""
        if ref_region.size == 0 or test_region.size == 0:
            return 0.0, 0.0, 0.0
            
        # Convert to grayscale if needed
        if len(ref_region.shape) == 3:
            ref_gray = cv2.cvtColor(ref_region, cv2.COLOR_BGR2GRAY)
            test_gray = cv2.cvtColor(test_region, cv2.COLOR_BGR2GRAY)
        else:
            ref_gray = ref_region
            test_gray = test_region
        
        # Use phase correlation for sub-pixel accuracy
        try:
            shift, confidence = cv2.phaseCorrelate(
                ref_gray.astype(np.float32),
                test_gray.astype(np.float32)
            )
            return shift[0], shift[1], confidence
        except:
            return 0.0, 0.0, 0.0
    
    def _optical_flow_analysis(self, ref_gray: np.ndarray, test_gray: np.ndarray) -> List[ShiftRegion]:
        """Use optical flow to detect motion/shifts between frames"""
        # Calculate optical flow using Farneback method
        flow = cv2.calcOpticalFlowFarneback(
            ref_gray, test_gray, None, 
            0.5, 3, 15, 3, 5, 1.2, 0
        )
        
        # Calculate magnitude and angle of flow
        magnitude, angle = cv2.cartToPolar(flow[..., 0], flow[..., 1])
        
        # Threshold significant motion
        motion_threshold = 2.0  # pixels
        significant_motion = magnitude > motion_threshold
        
        # Find connected regions of motion
        labeled_motion, num_regions = label(significant_motion)
        motion_regions = find_objects(labeled_motion)
        
        shift_regions = []
        for region in motion_regions:
            if region is None:
                continue
                
            y_slice, x_slice = region
            height = y_slice.stop - y_slice.start
            width = x_slice.stop - x_slice.start
            area = height * width
            
            if area < self.min_region_size:
                continue
            
            # Calculate average flow in region
            region_flow = flow[y_slice, x_slice]
            avg_flow_x = np.mean(region_flow[..., 0])
            avg_flow_y = np.mean(region_flow[..., 1])
            shift_distance = np.sqrt(avg_flow_x**2 + avg_flow_y**2)
            
            shift_regions.append(ShiftRegion(
                x=x_slice.start,
                y=y_slice.start,
                width=width,
                height=height,
                shift_distance=shift_distance,
                shift_direction=(avg_flow_x, avg_flow_y),
                confidence=0.8  # Optical flow confidence
            ))
        
        return shift_regions
    
    def _merge_shift_regions(self, 
                           regions1: List[ShiftRegion], 
                           regions2: List[ShiftRegion]) -> List[ShiftRegion]:
        """Merge overlapping shift regions from different detection methods"""
        all_regions = regions1 + regions2
        if not all_regions:
            return []
        
        # Sort by area (largest first)
        all_regions.sort(key=lambda r: r.area, reverse=True)
        
        merged = []
        for region in all_regions:
            # Check if this region overlaps with any already merged
            overlap_found = False
            for i, merged_region in enumerate(merged):
                if self._regions_overlap(region, merged_region):
                    # Merge the regions
                    merged[i] = self._merge_two_regions(merged_region, region)
                    overlap_found = True
                    break
            
            if not overlap_found:
                merged.append(region)
        
        return merged
    
    def _regions_overlap(self, r1: ShiftRegion, r2: ShiftRegion) -> bool:
        """Check if two regions overlap"""
        return not (r1.x + r1.width < r2.x or 
                   r2.x + r2.width < r1.x or 
                   r1.y + r1.height < r2.y or 
                   r2.y + r2.height < r1.y)
    
    def _merge_two_regions(self, r1: ShiftRegion, r2: ShiftRegion) -> ShiftRegion:
        """Merge two overlapping regions"""
        x = min(r1.x, r2.x)
        y = min(r1.y, r2.y)
        x2 = max(r1.x + r1.width, r2.x + r2.width)
        y2 = max(r1.y + r1.height, r2.y + r2.height)
        
        # Average the shift metrics weighted by confidence
        total_conf = r1.confidence + r2.confidence
        if total_conf > 0:
            weight1 = r1.confidence / total_conf
            weight2 = r2.confidence / total_conf
        else:
            weight1 = weight2 = 0.5
            
        shift_distance = weight1 * r1.shift_distance + weight2 * r2.shift_distance
        shift_x = weight1 * r1.shift_direction[0] + weight2 * r2.shift_direction[0]
        shift_y = weight1 * r1.shift_direction[1] + weight2 * r2.shift_direction[1]
        
        return ShiftRegion(
            x=x, y=y,
            width=x2 - x,
            height=y2 - y,
            shift_distance=shift_distance,
            shift_direction=(shift_x, shift_y),
            confidence=max(r1.confidence, r2.confidence)
        )
    
    def _calculate_cls_score(self, shift_regions: List[ShiftRegion], image_shape: Tuple) -> float:
        """
        Calculate Cumulative Layout Shift score.
        CLS = sum(impact fraction * distance fraction) for all shifts
        """
        if not shift_regions:
            return 0.0
        
        viewport_area = image_shape[0] * image_shape[1]
        cls_score = 0.0
        
        for region in shift_regions:
            # Impact fraction: fraction of viewport affected
            impact_fraction = region.area / viewport_area
            
            # Distance fraction: how far elements moved relative to viewport
            viewport_diagonal = np.sqrt(image_shape[0]**2 + image_shape[1]**2)
            distance_fraction = min(region.shift_distance / viewport_diagonal, 1.0)
            
            # Add to CLS score
            cls_score += impact_fraction * distance_fraction
        
        return cls_score
    
    def _classify_severity(self, cls_score: float) -> ShiftSeverity:
        """Classify the severity of layout shift based on CLS score"""
        if cls_score < 0.001:
            return ShiftSeverity.NONE
        elif cls_score < 0.1:
            return ShiftSeverity.MINOR
        elif cls_score < 0.25:
            return ShiftSeverity.MODERATE
        elif cls_score < 0.5:
            return ShiftSeverity.SEVERE
        else:
            return ShiftSeverity.CRITICAL
    
    def _generate_visual_diff(self, 
                            ref_image: np.ndarray, 
                            test_image: np.ndarray,
                            shift_regions: List[ShiftRegion]) -> np.ndarray:
        """Generate a visual diff highlighting shifted regions"""
        # Create a copy of the test image
        visual_diff = test_image.copy()
        
        # Create an overlay for highlighting
        overlay = np.zeros_like(visual_diff)
        
        for region in shift_regions:
            # Color based on shift distance
            if region.shift_distance < 5:
                color = (0, 255, 0)  # Green for minor shifts
            elif region.shift_distance < 20:
                color = (0, 165, 255)  # Orange for moderate shifts
            else:
                color = (0, 0, 255)  # Red for major shifts
            
            # Draw rectangle around shifted region
            cv2.rectangle(overlay,
                         (region.x, region.y),
                         (region.x + region.width, region.y + region.height),
                         color, 2)
            
            # Draw arrow showing shift direction
            if region.shift_distance > 1:
                start_x = region.x + region.width // 2
                start_y = region.y + region.height // 2
                end_x = int(start_x + region.shift_direction[0] * 3)
                end_y = int(start_y + region.shift_direction[1] * 3)
                cv2.arrowedLine(overlay,
                              (start_x, start_y),
                              (end_x, end_y),
                              color, 2)
        
        # Blend overlay with original
        visual_diff = cv2.addWeighted(visual_diff, 0.7, overlay, 0.3, 0)
        
        return visual_diff
    
    def save_visual_diff(self, visual_diff: np.ndarray, output_path: str):
        """Save the visual diff image to file"""
        cv2.imwrite(output_path, visual_diff)
        self.logger.info(f"Visual diff saved to {output_path}")
    
    def generate_report(self, result: LayoutShiftResult, output_path: str):
        """Generate a detailed report of the layout shift analysis"""
        report = {
            "summary": {
                "cls_score": result.cls_score,
                "severity": result.severity.value,
                "total_shift_area": result.total_shift_area,
                "num_shift_regions": len(result.shift_regions),
                "ssim_score": result.ssim_score,
                "pixel_diff_percentage": result.pixel_diff_percentage
            },
            "shift_regions": [
                {
                    "index": i,
                    "bounds": {"x": r.x, "y": r.y, "width": r.width, "height": r.height},
                    "shift_distance": r.shift_distance,
                    "shift_direction": {"x": r.shift_direction[0], "y": r.shift_direction[1]},
                    "area": r.area,
                    "confidence": r.confidence
                }
                for i, r in enumerate(result.shift_regions)
            ],
            "metadata": result.metadata
        }
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        self.logger.info(f"Layout shift report saved to {output_path}")