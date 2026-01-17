"""
WinTestLab v7 - Evidence Analysis Engine
Advanced analysis engine for visual regression detection, performance analysis,
log analysis, and AI-powered insights for test evidence.
"""

import os
import json
import asyncio
import hashlib
import time
import statistics
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Union
import structlog
from dataclasses import dataclass, asdict
from enum import Enum

import numpy as np
from PIL import Image, ImageChops, ImageFilter, ImageStat
import cv2

from ..core.database import get_db_session
from .network_storage_service import get_network_storage_service

logger = structlog.get_logger(__name__)


class AnalysisType(str, Enum):
    """Analysis types supported by the engine"""
    VISUAL_REGRESSION = "visual_regression"
    PERFORMANCE_ANALYSIS = "performance_analysis"  
    LOG_ANALYSIS = "log_analysis"
    SECURITY_SCAN = "security_scan"
    ACCESSIBILITY_CHECK = "accessibility_check"
    CONTENT_VALIDATION = "content_validation"
    NETWORK_ANALYSIS = "network_analysis"
    ERROR_DETECTION = "error_detection"
    PATTERN_RECOGNITION = "pattern_recognition"
    ANOMALY_DETECTION = "anomaly_detection"
    AI_INTERPRETATION = "ai_interpretation"


class AnalysisStatus(str, Enum):
    """Analysis execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class RiskLevel(str, Enum):
    """Risk levels for analysis results"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class AnalysisResult:
    """Comprehensive analysis result"""
    analysis_id: int
    evidence_id: int
    analysis_type: AnalysisType
    status: AnalysisStatus
    confidence_score: float
    severity_score: float
    quality_score: float
    risk_level: RiskLevel
    findings_count: int
    issues_found: int
    results_data: Dict[str, Any]
    summary: str
    recommendations: List[str]
    processing_time_ms: int
    created_at: datetime
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None


@dataclass
class VisualRegressionResult:
    """Visual regression analysis result"""
    similarity_score: float
    difference_percentage: float
    pixel_differences: int
    structural_similarity: float
    color_histogram_similarity: float
    layout_changes_detected: bool
    text_changes_detected: bool
    ui_element_changes: List[Dict[str, Any]]
    difference_image_path: Optional[str] = None
    heatmap_image_path: Optional[str] = None


@dataclass
class PerformanceAnalysisResult:
    """Performance analysis result"""
    total_requests: int
    failed_requests: int
    average_response_time_ms: float
    slowest_request_time_ms: float
    fastest_request_time_ms: float
    error_rate_percentage: float
    bandwidth_usage_kb: float
    cache_hit_rate: float
    performance_score: float
    bottlenecks: List[Dict[str, Any]]
    recommendations: List[str]


@dataclass
class LogAnalysisResult:
    """Log analysis result"""
    total_entries: int
    error_count: int
    warning_count: int
    info_count: int
    severity_distribution: Dict[str, int]
    error_patterns: Dict[str, int]
    time_range: Dict[str, datetime]
    most_frequent_errors: List[Dict[str, Any]]
    anomalies_detected: List[Dict[str, Any]]
    log_analysis_score: float


class VisualRegressionAnalyzer:
    """Advanced visual regression analysis using computer vision"""
    
    def __init__(self):
        self.temp_path = Path("./temp_analysis")
        self.temp_path.mkdir(exist_ok=True)
    
    async def analyze_visual_regression(
        self, 
        current_image_path: str, 
        baseline_image_path: str,
        analysis_options: Dict[str, Any] = None
    ) -> VisualRegressionResult:
        """Perform comprehensive visual regression analysis"""
        
        try:
            options = analysis_options or {}
            sensitivity = options.get("sensitivity", 0.95)
            ignore_regions = options.get("ignore_regions", [])
            color_tolerance = options.get("color_tolerance", 10)
            
            # Load images
            current_img = Image.open(current_image_path)
            baseline_img = Image.open(baseline_image_path)
            
            # Ensure same dimensions
            if current_img.size != baseline_img.size:
                # Resize to match baseline
                current_img = current_img.resize(baseline_img.size, Image.Resampling.LANCZOS)
            
            # Convert to numpy arrays for analysis
            current_array = np.array(current_img)
            baseline_array = np.array(baseline_img)
            
            # Calculate pixel-level differences
            pixel_differences = self._calculate_pixel_differences(current_array, baseline_array, color_tolerance)
            
            # Calculate similarity metrics
            similarity_score = self._calculate_similarity_score(current_array, baseline_array)
            structural_similarity = self._calculate_structural_similarity(current_array, baseline_array)
            color_histogram_similarity = self._calculate_color_histogram_similarity(current_img, baseline_img)
            
            # Detect layout and text changes
            layout_changes = await self._detect_layout_changes(current_img, baseline_img)
            text_changes = await self._detect_text_changes(current_img, baseline_img)
            ui_element_changes = await self._detect_ui_element_changes(current_img, baseline_img)
            
            # Generate difference visualization
            difference_image_path = await self._generate_difference_image(
                current_array, baseline_array, pixel_differences
            )
            
            # Generate heatmap
            heatmap_image_path = await self._generate_difference_heatmap(
                current_array, baseline_array
            )
            
            # Calculate overall difference percentage
            total_pixels = current_array.shape[0] * current_array.shape[1]
            difference_percentage = (pixel_differences / total_pixels) * 100
            
            result = VisualRegressionResult(
                similarity_score=similarity_score,
                difference_percentage=difference_percentage,
                pixel_differences=pixel_differences,
                structural_similarity=structural_similarity,
                color_histogram_similarity=color_histogram_similarity,
                layout_changes_detected=layout_changes,
                text_changes_detected=text_changes,
                ui_element_changes=ui_element_changes,
                difference_image_path=difference_image_path,
                heatmap_image_path=heatmap_image_path
            )
            
            logger.info("Visual regression analysis completed",
                       similarity_score=similarity_score,
                       difference_percentage=difference_percentage,
                       pixel_differences=pixel_differences)
            
            return result
            
        except Exception as e:
            logger.error("Visual regression analysis failed", error=str(e))
            raise
    
    def _calculate_pixel_differences(self, current: np.ndarray, baseline: np.ndarray, tolerance: int) -> int:
        """Calculate number of significantly different pixels"""
        
        # Calculate absolute difference
        diff = np.abs(current.astype(np.int16) - baseline.astype(np.int16))
        
        # Apply tolerance threshold
        if len(diff.shape) == 3:  # Color image
            # Calculate per-pixel euclidean distance
            pixel_distances = np.sqrt(np.sum(diff ** 2, axis=2))
            significant_differences = pixel_distances > tolerance
        else:  # Grayscale
            significant_differences = diff > tolerance
        
        return int(np.sum(significant_differences))
    
    def _calculate_similarity_score(self, current: np.ndarray, baseline: np.ndarray) -> float:
        """Calculate overall similarity score using multiple metrics"""
        
        # Normalize images
        current_norm = current.astype(np.float64) / 255.0
        baseline_norm = baseline.astype(np.float64) / 255.0
        
        # Calculate Mean Squared Error
        mse = np.mean((current_norm - baseline_norm) ** 2)
        
        # Convert MSE to similarity score (0-1, where 1 is identical)
        similarity_score = 1.0 / (1.0 + mse * 100)
        
        return float(similarity_score)
    
    def _calculate_structural_similarity(self, current: np.ndarray, baseline: np.ndarray) -> float:
        """Calculate structural similarity using SSIM-like approach"""
        
        try:
            # Convert to grayscale if needed
            if len(current.shape) == 3:
                current_gray = cv2.cvtColor(current, cv2.COLOR_RGB2GRAY)
                baseline_gray = cv2.cvtColor(baseline, cv2.COLOR_RGB2GRAY)
            else:
                current_gray = current
                baseline_gray = baseline
            
            # Calculate local means
            mu1 = cv2.GaussianBlur(current_gray.astype(np.float64), (11, 11), 1.5)
            mu2 = cv2.GaussianBlur(baseline_gray.astype(np.float64), (11, 11), 1.5)
            
            # Calculate local variances and covariance
            mu1_sq = mu1 ** 2
            mu2_sq = mu2 ** 2
            mu1_mu2 = mu1 * mu2
            
            sigma1_sq = cv2.GaussianBlur(current_gray.astype(np.float64) ** 2, (11, 11), 1.5) - mu1_sq
            sigma2_sq = cv2.GaussianBlur(baseline_gray.astype(np.float64) ** 2, (11, 11), 1.5) - mu2_sq
            sigma12 = cv2.GaussianBlur((current_gray.astype(np.float64) * baseline_gray.astype(np.float64)), (11, 11), 1.5) - mu1_mu2
            
            # SSIM constants
            C1 = (0.01 * 255) ** 2
            C2 = (0.03 * 255) ** 2
            
            # Calculate SSIM map
            ssim_map = ((2 * mu1_mu2 + C1) * (2 * sigma12 + C2)) / ((mu1_sq + mu2_sq + C1) * (sigma1_sq + sigma2_sq + C2))
            
            return float(np.mean(ssim_map))
            
        except Exception as e:
            logger.warning("SSIM calculation failed", error=str(e))
            return 0.5  # Default similarity
    
    def _calculate_color_histogram_similarity(self, current: Image.Image, baseline: Image.Image) -> float:
        """Calculate color histogram similarity"""
        
        try:
            # Calculate histograms
            current_hist = current.histogram()
            baseline_hist = baseline.histogram()
            
            # Calculate correlation coefficient
            correlation = np.corrcoef(current_hist, baseline_hist)[0, 1]
            
            # Handle NaN values
            if np.isnan(correlation):
                return 1.0
            
            return float(abs(correlation))
            
        except Exception as e:
            logger.warning("Color histogram similarity calculation failed", error=str(e))
            return 1.0
    
    async def _detect_layout_changes(self, current: Image.Image, baseline: Image.Image) -> bool:
        """Detect significant layout changes using edge detection"""
        
        try:
            # Convert to grayscale and numpy arrays
            current_gray = np.array(current.convert('L'))
            baseline_gray = np.array(baseline.convert('L'))
            
            # Apply edge detection
            current_edges = cv2.Canny(current_gray, 50, 150)
            baseline_edges = cv2.Canny(baseline_gray, 50, 150)
            
            # Calculate edge difference
            edge_diff = np.sum(current_edges != baseline_edges)
            edge_threshold = 0.05 * current_edges.size  # 5% threshold
            
            return edge_diff > edge_threshold
            
        except Exception as e:
            logger.warning("Layout change detection failed", error=str(e))
            return False
    
    async def _detect_text_changes(self, current: Image.Image, baseline: Image.Image) -> bool:
        """Detect text changes using OCR simulation"""
        
        try:
            # Simple text change detection using statistical analysis
            current_stat = ImageStat.Stat(current.convert('L'))
            baseline_stat = ImageStat.Stat(baseline.convert('L'))
            
            # Compare statistical properties
            mean_diff = abs(current_stat.mean[0] - baseline_stat.mean[0])
            stddev_diff = abs(current_stat.stddev[0] - baseline_stat.stddev[0])
            
            # Threshold for detecting significant changes
            text_change_threshold = 5.0
            
            return (mean_diff + stddev_diff) > text_change_threshold
            
        except Exception as e:
            logger.warning("Text change detection failed", error=str(e))
            return False
    
    async def _detect_ui_element_changes(self, current: Image.Image, baseline: Image.Image) -> List[Dict[str, Any]]:
        """Detect UI element changes using contour analysis"""
        
        try:
            changes = []
            
            # Convert to grayscale and numpy arrays
            current_gray = np.array(current.convert('L'))
            baseline_gray = np.array(baseline.convert('L'))
            
            # Find contours in both images
            current_contours, _ = cv2.findContours(
                cv2.threshold(current_gray, 127, 255, cv2.THRESH_BINARY)[1],
                cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            baseline_contours, _ = cv2.findContours(
                cv2.threshold(baseline_gray, 127, 255, cv2.THRESH_BINARY)[1],
                cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            # Compare contour counts as a simple indicator
            if len(current_contours) != len(baseline_contours):
                changes.append({
                    "type": "element_count_change",
                    "current_count": len(current_contours),
                    "baseline_count": len(baseline_contours),
                    "difference": abs(len(current_contours) - len(baseline_contours))
                })
            
            return changes
            
        except Exception as e:
            logger.warning("UI element change detection failed", error=str(e))
            return []
    
    async def _generate_difference_image(
        self, 
        current: np.ndarray, 
        baseline: np.ndarray, 
        pixel_differences: int
    ) -> Optional[str]:
        """Generate visual difference image"""
        
        try:
            # Calculate absolute difference
            diff = np.abs(current.astype(np.int16) - baseline.astype(np.int16))
            
            # Create difference image (highlight differences in red)
            diff_image = current.copy()
            
            if len(diff.shape) == 3:  # Color image
                # Highlight differences in red
                pixel_distances = np.sqrt(np.sum(diff ** 2, axis=2))
                significant_mask = pixel_distances > 10
                diff_image[significant_mask] = [255, 0, 0]  # Red
            
            # Save difference image
            timestamp = int(time.time() * 1000)
            diff_path = self.temp_path / f"diff_image_{timestamp}.png"
            
            Image.fromarray(diff_image.astype(np.uint8)).save(diff_path)
            
            return str(diff_path)
            
        except Exception as e:
            logger.warning("Failed to generate difference image", error=str(e))
            return None
    
    async def _generate_difference_heatmap(
        self, 
        current: np.ndarray, 
        baseline: np.ndarray
    ) -> Optional[str]:
        """Generate difference heatmap"""
        
        try:
            # Calculate difference intensity
            if len(current.shape) == 3:
                current_gray = cv2.cvtColor(current, cv2.COLOR_RGB2GRAY)
                baseline_gray = cv2.cvtColor(baseline, cv2.COLOR_RGB2GRAY)
            else:
                current_gray = current
                baseline_gray = baseline
            
            # Calculate absolute difference
            diff = np.abs(current_gray.astype(np.int16) - baseline_gray.astype(np.int16))
            
            # Apply colormap to create heatmap
            heatmap = cv2.applyColorMap(diff.astype(np.uint8), cv2.COLORMAP_JET)
            
            # Save heatmap
            timestamp = int(time.time() * 1000)
            heatmap_path = self.temp_path / f"heatmap_{timestamp}.png"
            
            cv2.imwrite(str(heatmap_path), heatmap)
            
            return str(heatmap_path)
            
        except Exception as e:
            logger.warning("Failed to generate heatmap", error=str(e))
            return None


class PerformanceAnalyzer:
    """Performance analysis for HAR files and network data"""
    
    async def analyze_performance_data(
        self, 
        har_file_path: str, 
        analysis_options: Dict[str, Any] = None
    ) -> PerformanceAnalysisResult:
        """Analyze performance data from HAR file"""
        
        try:
            options = analysis_options or {}
            threshold_ms = options.get("slow_request_threshold", 2000)
            
            # Load HAR data
            with open(har_file_path, 'r') as f:
                har_data = json.load(f)
            
            entries = har_data.get("log", {}).get("entries", [])
            
            if not entries:
                raise ValueError("No network entries found in HAR file")
            
            # Extract timing data
            response_times = []
            failed_requests = 0
            total_size_kb = 0
            status_codes = {}
            
            for entry in entries:
                # Response time analysis
                timings = entry.get("timings", {})
                total_time = sum([
                    timings.get("send", 0),
                    timings.get("wait", 0),
                    timings.get("receive", 0)
                ])
                
                if total_time > 0:
                    response_times.append(total_time)
                
                # Status code analysis
                response = entry.get("response", {})
                status = response.get("status", 0)
                
                if status >= 400:
                    failed_requests += 1
                
                status_codes[str(status)] = status_codes.get(str(status), 0) + 1
                
                # Size analysis
                content = response.get("content", {})
                size = content.get("size", 0)
                total_size_kb += size / 1024
            
            # Calculate metrics
            total_requests = len(entries)
            average_response_time = statistics.mean(response_times) if response_times else 0
            slowest_request_time = max(response_times) if response_times else 0
            fastest_request_time = min(response_times) if response_times else 0
            error_rate = (failed_requests / total_requests * 100) if total_requests > 0 else 0
            
            # Identify bottlenecks
            bottlenecks = await self._identify_bottlenecks(entries, threshold_ms)
            
            # Generate recommendations
            recommendations = await self._generate_performance_recommendations(
                average_response_time, error_rate, bottlenecks
            )
            
            # Calculate overall performance score
            performance_score = await self._calculate_performance_score(
                average_response_time, error_rate, slowest_request_time
            )
            
            result = PerformanceAnalysisResult(
                total_requests=total_requests,
                failed_requests=failed_requests,
                average_response_time_ms=average_response_time,
                slowest_request_time_ms=slowest_request_time,
                fastest_request_time_ms=fastest_request_time,
                error_rate_percentage=error_rate,
                bandwidth_usage_kb=total_size_kb,
                cache_hit_rate=0.0,  # Would need cache analysis
                performance_score=performance_score,
                bottlenecks=bottlenecks,
                recommendations=recommendations
            )
            
            logger.info("Performance analysis completed",
                       total_requests=total_requests,
                       average_response_time_ms=average_response_time,
                       error_rate_percentage=error_rate,
                       performance_score=performance_score)
            
            return result
            
        except Exception as e:
            logger.error("Performance analysis failed", error=str(e))
            raise
    
    async def _identify_bottlenecks(self, entries: List[Dict], threshold_ms: float) -> List[Dict[str, Any]]:
        """Identify performance bottlenecks"""
        
        bottlenecks = []
        
        for entry in entries:
            timings = entry.get("timings", {})
            total_time = sum([
                timings.get("send", 0),
                timings.get("wait", 0),
                timings.get("receive", 0)
            ])
            
            if total_time > threshold_ms:
                request = entry.get("request", {})
                response = entry.get("response", {})
                
                bottlenecks.append({
                    "url": request.get("url", ""),
                    "method": request.get("method", ""),
                    "response_time_ms": total_time,
                    "status_code": response.get("status", 0),
                    "content_size": response.get("content", {}).get("size", 0),
                    "type": "slow_request"
                })
        
        # Sort by response time
        bottlenecks.sort(key=lambda x: x["response_time_ms"], reverse=True)
        
        return bottlenecks[:10]  # Return top 10 bottlenecks
    
    async def _generate_performance_recommendations(
        self, 
        avg_response_time: float, 
        error_rate: float, 
        bottlenecks: List[Dict]
    ) -> List[str]:
        """Generate performance improvement recommendations"""
        
        recommendations = []
        
        if avg_response_time > 1000:
            recommendations.append("Consider optimizing server response times - average response time is above 1 second")
        
        if error_rate > 5:
            recommendations.append(f"High error rate detected ({error_rate:.1f}%) - investigate failing requests")
        
        if len(bottlenecks) > 0:
            recommendations.append(f"Found {len(bottlenecks)} slow requests - optimize the slowest endpoints")
        
        if avg_response_time > 500:
            recommendations.append("Consider implementing caching mechanisms to reduce response times")
        
        if error_rate > 0:
            recommendations.append("Implement retry mechanisms for failed requests")
        
        return recommendations
    
    async def _calculate_performance_score(
        self, 
        avg_response_time: float, 
        error_rate: float, 
        slowest_request: float
    ) -> float:
        """Calculate overall performance score (0-100)"""
        
        # Response time score (lower is better)
        if avg_response_time <= 200:
            time_score = 100
        elif avg_response_time <= 500:
            time_score = 80
        elif avg_response_time <= 1000:
            time_score = 60
        elif avg_response_time <= 2000:
            time_score = 40
        else:
            time_score = 20
        
        # Error rate score (lower is better)
        if error_rate <= 1:
            error_score = 100
        elif error_rate <= 5:
            error_score = 80
        elif error_rate <= 10:
            error_score = 60
        else:
            error_score = 40
        
        # Slowest request penalty
        if slowest_request > 5000:
            slowest_penalty = 20
        elif slowest_request > 3000:
            slowest_penalty = 10
        else:
            slowest_penalty = 0
        
        # Calculate weighted score
        performance_score = (time_score * 0.5 + error_score * 0.4) - (slowest_penalty * 0.1)
        return max(0, min(100, performance_score))


class LogAnalyzer:
    """Advanced log analysis for error detection and pattern recognition"""
    
    async def analyze_log_data(
        self, 
        log_file_path: str, 
        analysis_options: Dict[str, Any] = None
    ) -> LogAnalysisResult:
        """Analyze log data for errors, patterns, and anomalies"""
        
        try:
            options = analysis_options or {}
            anomaly_threshold = options.get("anomaly_threshold", 3.0)  # Standard deviations
            
            # Load log data
            with open(log_file_path, 'r') as f:
                log_data = json.load(f)
            
            log_entries = log_data.get("log_entries", [])
            
            if not log_entries:
                raise ValueError("No log entries found in log file")
            
            # Count entries by level
            level_counts = {}
            error_patterns = {}
            timestamps = []
            most_frequent_errors = {}
            
            for entry in log_entries:
                level = entry.get("type", "info").lower()
                level_counts[level] = level_counts.get(level, 0) + 1
                
                # Extract timestamp if available
                timestamp = entry.get("timestamp")
                if timestamp:
                    try:
                        timestamps.append(datetime.fromisoformat(timestamp))
                    except:
                        pass
                
                # Analyze error patterns
                if level == "error":
                    message = entry.get("text", "")
                    
                    # Extract error patterns
                    if "TypeError" in message:
                        error_patterns["TypeError"] = error_patterns.get("TypeError", 0) + 1
                    elif "ReferenceError" in message:
                        error_patterns["ReferenceError"] = error_patterns.get("ReferenceError", 0) + 1
                    elif "SyntaxError" in message:
                        error_patterns["SyntaxError"] = error_patterns.get("SyntaxError", 0) + 1
                    elif "NetworkError" in message:
                        error_patterns["NetworkError"] = error_patterns.get("NetworkError", 0) + 1
                    else:
                        error_patterns["Other"] = error_patterns.get("Other", 0) + 1
                    
                    # Track specific error messages
                    error_key = message[:100]  # First 100 chars
                    most_frequent_errors[error_key] = most_frequent_errors.get(error_key, 0) + 1
            
            # Calculate time range
            time_range = {}
            if timestamps:
                timestamps.sort()
                time_range = {
                    "start": timestamps[0],
                    "end": timestamps[-1],
                    "duration_minutes": (timestamps[-1] - timestamps[0]).total_seconds() / 60
                }
            
            # Detect anomalies (spike in error rate)
            anomalies = await self._detect_log_anomalies(log_entries, anomaly_threshold)
            
            # Get most frequent errors
            frequent_errors = [
                {"message": msg, "count": count}
                for msg, count in sorted(most_frequent_errors.items(), key=lambda x: x[1], reverse=True)[:5]
            ]
            
            # Calculate log analysis score
            total_entries = len(log_entries)
            error_count = level_counts.get("error", 0)
            warning_count = level_counts.get("warning", 0)
            
            log_analysis_score = await self._calculate_log_analysis_score(
                total_entries, error_count, warning_count, len(anomalies)
            )
            
            result = LogAnalysisResult(
                total_entries=total_entries,
                error_count=error_count,
                warning_count=warning_count,
                info_count=level_counts.get("info", 0),
                severity_distribution=level_counts,
                error_patterns=error_patterns,
                time_range=time_range,
                most_frequent_errors=frequent_errors,
                anomalies_detected=anomalies,
                log_analysis_score=log_analysis_score
            )
            
            logger.info("Log analysis completed",
                       total_entries=total_entries,
                       error_count=error_count,
                       warning_count=warning_count,
                       anomalies_count=len(anomalies),
                       log_analysis_score=log_analysis_score)
            
            return result
            
        except Exception as e:
            logger.error("Log analysis failed", error=str(e))
            raise
    
    async def _detect_log_anomalies(
        self, 
        log_entries: List[Dict], 
        threshold: float
    ) -> List[Dict[str, Any]]:
        """Detect anomalies in log patterns"""
        
        anomalies = []
        
        try:
            # Group entries by time windows (e.g., per minute)
            time_windows = {}
            
            for entry in log_entries:
                timestamp_str = entry.get("timestamp")
                if timestamp_str:
                    try:
                        timestamp = datetime.fromisoformat(timestamp_str)
                        window_key = timestamp.strftime("%Y-%m-%d %H:%M")  # Per minute
                        
                        if window_key not in time_windows:
                            time_windows[window_key] = {"total": 0, "errors": 0}
                        
                        time_windows[window_key]["total"] += 1
                        
                        if entry.get("type", "").lower() == "error":
                            time_windows[window_key]["errors"] += 1
                    except:
                        continue
            
            # Calculate error rates per time window
            error_rates = [
                window_data["errors"] / window_data["total"]
                for window_data in time_windows.values()
                if window_data["total"] > 0
            ]
            
            if len(error_rates) < 3:  # Need at least 3 data points
                return anomalies
            
            # Calculate mean and standard deviation
            mean_error_rate = statistics.mean(error_rates)
            stdev_error_rate = statistics.stdev(error_rates) if len(error_rates) > 1 else 0
            
            # Detect anomalous time windows
            for window_key, window_data in time_windows.items():
                if window_data["total"] > 0:
                    error_rate = window_data["errors"] / window_data["total"]
                    
                    if stdev_error_rate > 0:
                        z_score = (error_rate - mean_error_rate) / stdev_error_rate
                        
                        if abs(z_score) > threshold:
                            anomalies.append({
                                "timestamp": window_key,
                                "error_rate": error_rate,
                                "z_score": z_score,
                                "type": "error_rate_spike" if z_score > 0 else "error_rate_drop",
                                "total_entries": window_data["total"],
                                "error_entries": window_data["errors"]
                            })
        
        except Exception as e:
            logger.warning("Anomaly detection failed", error=str(e))
        
        return anomalies
    
    async def _calculate_log_analysis_score(
        self, 
        total_entries: int, 
        error_count: int, 
        warning_count: int, 
        anomaly_count: int
    ) -> float:
        """Calculate log analysis score (0-100, higher is better)"""
        
        if total_entries == 0:
            return 100.0
        
        error_rate = error_count / total_entries
        warning_rate = warning_count / total_entries
        
        # Base score starts at 100
        score = 100.0
        
        # Penalty for errors (high impact)
        score -= error_rate * 60
        
        # Penalty for warnings (moderate impact)
        score -= warning_rate * 30
        
        # Penalty for anomalies
        score -= anomaly_count * 5
        
        # Ensure score is between 0 and 100
        return max(0.0, min(100.0, score))


class EvidenceAnalysisService:
    """Main evidence analysis service coordinating all analysis engines"""
    
    def __init__(self):
        self.visual_analyzer = VisualRegressionAnalyzer()
        self.performance_analyzer = PerformanceAnalyzer()
        self.log_analyzer = LogAnalyzer()
        
        logger.info("EvidenceAnalysisService initialized")
    
    async def analyze_evidence(
        self, 
        evidence_id: int, 
        analysis_type: AnalysisType, 
        baseline_evidence_id: Optional[int] = None,
        analysis_options: Dict[str, Any] = None
    ) -> AnalysisResult:
        """Analyze evidence using specified analysis type"""
        
        start_time = time.time()
        
        try:
            # Get evidence details from database
            evidence_info = await self._get_evidence_info(evidence_id)
            
            if not evidence_info:
                raise ValueError(f"Evidence {evidence_id} not found")
            
            # Route to appropriate analyzer
            if analysis_type == AnalysisType.VISUAL_REGRESSION:
                result_data = await self._analyze_visual_regression(
                    evidence_info, baseline_evidence_id, analysis_options
                )
            elif analysis_type == AnalysisType.PERFORMANCE_ANALYSIS:
                result_data = await self._analyze_performance(
                    evidence_info, analysis_options
                )
            elif analysis_type == AnalysisType.LOG_ANALYSIS:
                result_data = await self._analyze_logs(
                    evidence_info, analysis_options
                )
            else:
                raise ValueError(f"Unsupported analysis type: {analysis_type}")
            
            # Calculate processing time
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            # Store analysis results in database
            analysis_id = await self._store_analysis_results(
                evidence_id, analysis_type, result_data, processing_time_ms
            )
            
            # Create analysis result object
            analysis_result = AnalysisResult(
                analysis_id=analysis_id,
                evidence_id=evidence_id,
                analysis_type=analysis_type,
                status=AnalysisStatus.COMPLETED,
                confidence_score=result_data.get("confidence_score", 0.8),
                severity_score=result_data.get("severity_score", 0.0),
                quality_score=result_data.get("quality_score", 80.0),
                risk_level=self._determine_risk_level(result_data),
                findings_count=result_data.get("findings_count", 0),
                issues_found=result_data.get("issues_found", 0),
                results_data=result_data,
                summary=result_data.get("summary", "Analysis completed"),
                recommendations=result_data.get("recommendations", []),
                processing_time_ms=processing_time_ms,
                created_at=datetime.utcnow(),
                completed_at=datetime.utcnow()
            )
            
            logger.info("Evidence analysis completed",
                       evidence_id=evidence_id,
                       analysis_type=analysis_type.value,
                       processing_time_ms=processing_time_ms,
                       confidence_score=analysis_result.confidence_score)
            
            return analysis_result
            
        except Exception as e:
            logger.error("Evidence analysis failed", 
                        evidence_id=evidence_id, 
                        analysis_type=analysis_type.value,
                        error=str(e))
            
            # Store failed analysis result
            processing_time_ms = int((time.time() - start_time) * 1000)
            analysis_id = await self._store_failed_analysis_results(
                evidence_id, analysis_type, str(e), processing_time_ms
            )
            
            # Return failed analysis result
            return AnalysisResult(
                analysis_id=analysis_id,
                evidence_id=evidence_id,
                analysis_type=analysis_type,
                status=AnalysisStatus.FAILED,
                confidence_score=0.0,
                severity_score=10.0,  # High severity for failed analysis
                quality_score=0.0,
                risk_level=RiskLevel.HIGH,
                findings_count=0,
                issues_found=1,  # The failure itself is an issue
                results_data={"error": str(e)},
                summary=f"Analysis failed: {str(e)}",
                recommendations=["Investigate analysis failure", "Check evidence file integrity"],
                processing_time_ms=processing_time_ms,
                created_at=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def _analyze_visual_regression(
        self, 
        evidence_info: Dict, 
        baseline_evidence_id: Optional[int],
        analysis_options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Perform visual regression analysis"""
        
        current_image_path = evidence_info.get("network_path") or evidence_info.get("local_path")
        
        if not baseline_evidence_id:
            raise ValueError("Baseline evidence ID required for visual regression analysis")
        
        baseline_info = await self._get_evidence_info(baseline_evidence_id)
        baseline_image_path = baseline_info.get("network_path") or baseline_info.get("local_path")
        
        # Perform visual regression analysis
        regression_result = await self.visual_analyzer.analyze_visual_regression(
            current_image_path, baseline_image_path, analysis_options
        )
        
        # Convert to result data
        result_data = asdict(regression_result)
        
        # Add analysis metadata
        result_data.update({
            "confidence_score": regression_result.similarity_score,
            "severity_score": regression_result.difference_percentage / 10,  # Scale to 0-10
            "quality_score": min(100, max(0, 100 - regression_result.difference_percentage)),
            "findings_count": len(regression_result.ui_element_changes),
            "issues_found": 1 if regression_result.difference_percentage > 5 else 0,
            "summary": f"Visual regression analysis found {regression_result.difference_percentage:.2f}% difference",
            "recommendations": [
                "Review UI changes if difference > 5%",
                "Update baseline if changes are intentional",
                "Investigate layout shifts if detected"
            ] if regression_result.difference_percentage > 5 else ["Visual regression within acceptable limits"]
        })
        
        return result_data
    
    async def _analyze_performance(
        self, 
        evidence_info: Dict, 
        analysis_options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Perform performance analysis"""
        
        har_file_path = evidence_info.get("network_path") or evidence_info.get("local_path")
        
        # Perform performance analysis
        performance_result = await self.performance_analyzer.analyze_performance_data(
            har_file_path, analysis_options
        )
        
        # Convert to result data
        result_data = asdict(performance_result)
        
        # Add analysis metadata
        result_data.update({
            "confidence_score": 0.9,  # Performance analysis is generally reliable
            "severity_score": min(10, performance_result.error_rate_percentage / 2),
            "quality_score": performance_result.performance_score,
            "findings_count": len(performance_result.bottlenecks),
            "issues_found": performance_result.failed_requests + len(performance_result.bottlenecks),
            "summary": f"Performance analysis found {performance_result.failed_requests} failed requests and {len(performance_result.bottlenecks)} bottlenecks"
        })
        
        return result_data
    
    async def _analyze_logs(
        self, 
        evidence_info: Dict, 
        analysis_options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Perform log analysis"""
        
        log_file_path = evidence_info.get("network_path") or evidence_info.get("local_path")
        
        # Perform log analysis
        log_result = await self.log_analyzer.analyze_log_data(
            log_file_path, analysis_options
        )
        
        # Convert to result data
        result_data = asdict(log_result)
        
        # Add analysis metadata
        result_data.update({
            "confidence_score": 0.85,  # Log analysis is generally reliable
            "severity_score": min(10, (log_result.error_count / max(1, log_result.total_entries)) * 10),
            "quality_score": log_result.log_analysis_score,
            "findings_count": len(log_result.most_frequent_errors) + len(log_result.anomalies_detected),
            "issues_found": log_result.error_count + len(log_result.anomalies_detected),
            "summary": f"Log analysis found {log_result.error_count} errors and {len(log_result.anomalies_detected)} anomalies"
        })
        
        return result_data
    
    def _determine_risk_level(self, result_data: Dict[str, Any]) -> RiskLevel:
        """Determine risk level based on analysis results"""
        
        severity_score = result_data.get("severity_score", 0)
        issues_found = result_data.get("issues_found", 0)
        
        if severity_score >= 8 or issues_found >= 10:
            return RiskLevel.CRITICAL
        elif severity_score >= 6 or issues_found >= 5:
            return RiskLevel.HIGH
        elif severity_score >= 3 or issues_found >= 1:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    async def _get_evidence_info(self, evidence_id: int) -> Optional[Dict[str, Any]]:
        """Get evidence information from database"""
        
        try:
            async with get_db_session() as db:
                query = """
                    SELECT id, test_execution_id, evidence_type, local_path, 
                           network_path, original_filename, file_size, created_at
                    FROM evidence_storage 
                    WHERE id = ?
                """
                
                result = await db.execute(query, (evidence_id,))
                record = result.fetchone()
                
                if record:
                    return {
                        "id": record.id,
                        "execution_id": record.test_execution_id,
                        "evidence_type": record.evidence_type,
                        "local_path": record.local_path,
                        "network_path": record.network_path,
                        "filename": record.original_filename,
                        "file_size": record.file_size,
                        "created_at": record.created_at
                    }
                
                return None
                
        except Exception as e:
            logger.error("Failed to get evidence info", evidence_id=evidence_id, error=str(e))
            return None
    
    async def _store_analysis_results(
        self, 
        evidence_id: int, 
        analysis_type: AnalysisType, 
        result_data: Dict[str, Any], 
        processing_time_ms: int
    ) -> int:
        """Store analysis results in database"""
        
        try:
            async with get_db_session() as db:
                insert_query = """
                    INSERT INTO evidence_analysis (
                        evidence_id, analysis_type, analyzer_name, analyzer_version,
                        results_json, summary, findings_count, issues_found,
                        confidence_score, severity_score, quality_score,
                        processing_time_ms, status, created_at, completed_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                
                result = await db.execute(insert_query, (
                    evidence_id,
                    analysis_type.value,
                    "WinTestLab Advanced Analysis Engine",
                    "7.0.0",
                    json.dumps(result_data),
                    result_data.get("summary", ""),
                    result_data.get("findings_count", 0),
                    result_data.get("issues_found", 0),
                    result_data.get("confidence_score", 0.8),
                    result_data.get("severity_score", 0.0),
                    result_data.get("quality_score", 80.0),
                    processing_time_ms,
                    AnalysisStatus.COMPLETED.value,
                    datetime.utcnow(),
                    datetime.utcnow()
                ))
                
                await db.commit()
                return result.lastrowid
                
        except Exception as e:
            logger.error("Failed to store analysis results", error=str(e))
            return 0
    
    async def _store_failed_analysis_results(
        self, 
        evidence_id: int, 
        analysis_type: AnalysisType, 
        error_message: str, 
        processing_time_ms: int
    ) -> int:
        """Store failed analysis results in database"""
        
        try:
            async with get_db_session() as db:
                insert_query = """
                    INSERT INTO evidence_analysis (
                        evidence_id, analysis_type, analyzer_name, analyzer_version,
                        results_json, summary, findings_count, issues_found,
                        confidence_score, severity_score, quality_score,
                        processing_time_ms, status, error_message, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                
                result = await db.execute(insert_query, (
                    evidence_id,
                    analysis_type.value,
                    "WinTestLab Advanced Analysis Engine",
                    "7.0.0",
                    json.dumps({"error": error_message}),
                    f"Analysis failed: {error_message}",
                    0,
                    1,  # The failure is an issue
                    0.0,
                    10.0,  # High severity for failure
                    0.0,
                    processing_time_ms,
                    AnalysisStatus.FAILED.value,
                    error_message,
                    datetime.utcnow()
                ))
                
                await db.commit()
                return result.lastrowid
                
        except Exception as e:
            logger.error("Failed to store failed analysis results", error=str(e))
            return 0
    
    async def get_analysis_results(
        self, 
        evidence_id: int, 
        analysis_type: Optional[AnalysisType] = None
    ) -> List[AnalysisResult]:
        """Get analysis results for evidence"""
        
        try:
            async with get_db_session() as db:
                base_query = """
                    SELECT id, evidence_id, analysis_type, results_json, summary,
                           confidence_score, severity_score, quality_score,
                           findings_count, issues_found, processing_time_ms,
                           status, error_message, created_at, completed_at
                    FROM evidence_analysis 
                    WHERE evidence_id = ?
                """
                
                params = [evidence_id]
                
                if analysis_type:
                    base_query += " AND analysis_type = ?"
                    params.append(analysis_type.value)
                
                base_query += " ORDER BY created_at DESC"
                
                result = await db.execute(base_query, params)
                records = result.fetchall()
                
                analysis_results = []
                for record in records:
                    try:
                        results_data = json.loads(record.results_json) if record.results_json else {}
                        recommendations = results_data.get("recommendations", [])
                        
                        analysis_results.append(AnalysisResult(
                            analysis_id=record.id,
                            evidence_id=record.evidence_id,
                            analysis_type=AnalysisType(record.analysis_type),
                            status=AnalysisStatus(record.status),
                            confidence_score=record.confidence_score,
                            severity_score=record.severity_score,
                            quality_score=record.quality_score,
                            risk_level=self._determine_risk_level({
                                "severity_score": record.severity_score,
                                "issues_found": record.issues_found
                            }),
                            findings_count=record.findings_count,
                            issues_found=record.issues_found,
                            results_data=results_data,
                            summary=record.summary,
                            recommendations=recommendations,
                            processing_time_ms=record.processing_time_ms,
                            created_at=record.created_at,
                            completed_at=record.completed_at,
                            error_message=record.error_message
                        ))
                    except Exception as e:
                        logger.warning("Failed to parse analysis record", record_id=record.id, error=str(e))
                
                return analysis_results
                
        except Exception as e:
            logger.error("Failed to get analysis results", evidence_id=evidence_id, error=str(e))
            return []


# Global instance
evidence_analysis_service = EvidenceAnalysisService()

async def get_evidence_analysis_service() -> EvidenceAnalysisService:
    """Dependency to get evidence analysis service"""
    return evidence_analysis_service