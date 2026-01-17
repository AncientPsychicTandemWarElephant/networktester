"""
Visual Comparison Algorithms for WINTESTLAB
Provides various image comparison and analysis algorithms for detecting visual differences.
"""

import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional, Callable
from enum import Enum
from skimage.metrics import structural_similarity as ssim
from skimage.metrics import mean_squared_error, peak_signal_noise_ratio
import hashlib
from scipy.signal import convolve2d
from scipy.ndimage import gaussian_filter
import warnings


class ComparisonMethod(Enum):
    """Available comparison methods"""
    PIXEL_DIFF = "pixel_diff"
    SSIM = "ssim"
    MSE = "mse"
    PSNR = "psnr"
    HISTOGRAM = "histogram"
    PERCEPTUAL_HASH = "perceptual_hash"
    EDGE_DIFF = "edge_diff"
    COLOR_HISTOGRAM = "color_histogram"
    FEATURE_MATCHING = "feature_matching"


class VisualComparison:
    """
    Advanced visual comparison algorithms for detecting differences between images.
    Supports multiple comparison methods and intelligent difference detection.
    """
    
    def __init__(self):
        """Initialize the visual comparison system"""
        self.methods: Dict[ComparisonMethod, Callable] = {
            ComparisonMethod.PIXEL_DIFF: self._pixel_difference,
            ComparisonMethod.SSIM: self._structural_similarity,
            ComparisonMethod.MSE: self._mean_squared_error,
            ComparisonMethod.PSNR: self._peak_signal_noise_ratio,
            ComparisonMethod.HISTOGRAM: self._histogram_comparison,
            ComparisonMethod.PERCEPTUAL_HASH: self._perceptual_hash,
            ComparisonMethod.EDGE_DIFF: self._edge_difference,
            ComparisonMethod.COLOR_HISTOGRAM: self._color_histogram,
            ComparisonMethod.FEATURE_MATCHING: self._feature_matching
        }
    
    def compare(self,
                image1: np.ndarray,
                image2: np.ndarray,
                method: ComparisonMethod = ComparisonMethod.SSIM,
                **kwargs) -> Dict[str, any]:
        """
        Compare two images using the specified method.
        
        Args:
            image1: First image (numpy array)
            image2: Second image (numpy array)
            method: Comparison method to use
            **kwargs: Additional parameters for specific methods
            
        Returns:
            Dictionary containing comparison results
        """
        if image1.shape != image2.shape:
            raise ValueError("Images must have the same dimensions")
        
        if method not in self.methods:
            raise ValueError(f"Unknown comparison method: {method}")
        
        return self.methods[method](image1, image2, **kwargs)
    
    def multi_method_compare(self,
                           image1: np.ndarray,
                           image2: np.ndarray,
                           methods: Optional[List[ComparisonMethod]] = None) -> Dict[str, Dict]:
        """
        Compare images using multiple methods for comprehensive analysis.
        
        Args:
            image1: First image
            image2: Second image
            methods: List of methods to use (None = all methods)
            
        Returns:
            Dictionary with results from each method
        """
        if methods is None:
            methods = list(ComparisonMethod)
        
        results = {}
        for method in methods:
            try:
                results[method.value] = self.compare(image1, image2, method)
            except Exception as e:
                results[method.value] = {"error": str(e)}
        
        return results
    
    def _pixel_difference(self, img1: np.ndarray, img2: np.ndarray, 
                         tolerance: int = 5, **kwargs) -> Dict[str, any]:
        """
        Pixel-by-pixel comparison with tolerance.
        
        Args:
            img1: First image
            img2: Second image
            tolerance: Pixel value tolerance (0-255)
            
        Returns:
            Comparison results including diff mask and statistics
        """
        # Convert to grayscale if needed
        if len(img1.shape) == 3:
            gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        else:
            gray1 = img1
            gray2 = img2
        
        # Calculate absolute difference
        diff = cv2.absdiff(gray1, gray2)
        
        # Create binary mask of differences above tolerance
        _, diff_mask = cv2.threshold(diff, tolerance, 255, cv2.THRESH_BINARY)
        
        # Calculate statistics
        total_pixels = gray1.shape[0] * gray1.shape[1]
        diff_pixels = np.sum(diff_mask > 0)
        diff_percentage = (diff_pixels / total_pixels) * 100
        
        # Find contours of different regions
        contours, _ = cv2.findContours(diff_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        return {
            "method": "pixel_diff",
            "diff_mask": diff_mask,
            "diff_image": diff,
            "total_pixels": total_pixels,
            "different_pixels": diff_pixels,
            "difference_percentage": diff_percentage,
            "num_diff_regions": len(contours),
            "max_pixel_difference": np.max(diff),
            "mean_pixel_difference": np.mean(diff),
            "tolerance_used": tolerance
        }
    
    def _structural_similarity(self, img1: np.ndarray, img2: np.ndarray, 
                             win_size: int = 7, **kwargs) -> Dict[str, any]:
        """
        Structural Similarity Index (SSIM) comparison.
        
        Args:
            img1: First image
            img2: Second image
            win_size: Window size for SSIM calculation
            
        Returns:
            SSIM score and difference map
        """
        # Convert to grayscale if needed
        if len(img1.shape) == 3:
            gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        else:
            gray1 = img1
            gray2 = img2
        
        # Calculate SSIM
        score, diff_map = ssim(gray1, gray2, full=True, win_size=win_size)
        
        # Convert diff_map to uint8
        diff_map = (diff_map * 255).astype("uint8")
        
        # Threshold the difference map to highlight regions
        thresh = cv2.threshold(diff_map, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
        
        return {
            "method": "ssim",
            "score": score,
            "diff_map": diff_map,
            "binary_diff": thresh,
            "interpretation": self._interpret_ssim_score(score)
        }
    
    def _mean_squared_error(self, img1: np.ndarray, img2: np.ndarray, **kwargs) -> Dict[str, any]:
        """Calculate Mean Squared Error between images"""
        # Convert to grayscale if needed
        if len(img1.shape) == 3:
            gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        else:
            gray1 = img1
            gray2 = img2
        
        mse = mean_squared_error(gray1, gray2)
        
        # Normalized MSE (0-1 range)
        normalized_mse = mse / (255.0 ** 2)
        
        return {
            "method": "mse",
            "mse": mse,
            "normalized_mse": normalized_mse,
            "rmse": np.sqrt(mse),
            "interpretation": self._interpret_mse_score(normalized_mse)
        }
    
    def _peak_signal_noise_ratio(self, img1: np.ndarray, img2: np.ndarray, **kwargs) -> Dict[str, any]:
        """Calculate Peak Signal-to-Noise Ratio"""
        # Convert to grayscale if needed
        if len(img1.shape) == 3:
            gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        else:
            gray1 = img1
            gray2 = img2
        
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            psnr = peak_signal_noise_ratio(gray1, gray2)
        
        return {
            "method": "psnr",
            "psnr": psnr,
            "interpretation": self._interpret_psnr_score(psnr)
        }
    
    def _histogram_comparison(self, img1: np.ndarray, img2: np.ndarray, 
                            method: int = cv2.HISTCMP_CORREL, **kwargs) -> Dict[str, any]:
        """Compare image histograms"""
        # Convert to grayscale
        if len(img1.shape) == 3:
            gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        else:
            gray1 = img1
            gray2 = img2
        
        # Calculate histograms
        hist1 = cv2.calcHist([gray1], [0], None, [256], [0, 256])
        hist2 = cv2.calcHist([gray2], [0], None, [256], [0, 256])
        
        # Normalize histograms
        hist1 = cv2.normalize(hist1, hist1).flatten()
        hist2 = cv2.normalize(hist2, hist2).flatten()
        
        # Compare using multiple methods
        methods = {
            "correlation": cv2.HISTCMP_CORREL,
            "chi_square": cv2.HISTCMP_CHISQR,
            "intersection": cv2.HISTCMP_INTERSECT,
            "bhattacharyya": cv2.HISTCMP_BHATTACHARYYA
        }
        
        scores = {}
        for name, method_const in methods.items():
            scores[name] = cv2.compareHist(hist1, hist2, method_const)
        
        return {
            "method": "histogram",
            "scores": scores,
            "primary_score": scores["correlation"],
            "histogram1": hist1,
            "histogram2": hist2
        }
    
    def _perceptual_hash(self, img1: np.ndarray, img2: np.ndarray, 
                        hash_size: int = 8, **kwargs) -> Dict[str, any]:
        """
        Calculate perceptual hash (pHash) for images.
        Good for detecting similar images despite minor changes.
        """
        def calculate_phash(image, size=8):
            # Resize to small size
            small = cv2.resize(image, (size + 1, size))
            
            # Convert to grayscale if needed
            if len(small.shape) == 3:
                small = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            
            # Calculate DCT
            dct = cv2.dct(np.float32(small))
            
            # Use top-left corner
            dct_low = dct[:size, :size]
            
            # Calculate median
            median = np.median(dct_low)
            
            # Create hash
            hash_val = 0
            for i in range(size):
                for j in range(size):
                    if dct_low[i, j] > median:
                        hash_val |= 1 << (i * size + j)
            
            return hash_val
        
        # Calculate hashes
        hash1 = calculate_phash(img1, hash_size)
        hash2 = calculate_phash(img2, hash_size)
        
        # Calculate Hamming distance
        hamming_distance = bin(hash1 ^ hash2).count('1')
        max_distance = hash_size * hash_size
        similarity = 1 - (hamming_distance / max_distance)
        
        return {
            "method": "perceptual_hash",
            "hash1": hex(hash1),
            "hash2": hex(hash2),
            "hamming_distance": hamming_distance,
            "similarity": similarity,
            "max_possible_distance": max_distance,
            "identical": hash1 == hash2
        }
    
    def _edge_difference(self, img1: np.ndarray, img2: np.ndarray, 
                        low_threshold: int = 50, high_threshold: int = 150, **kwargs) -> Dict[str, any]:
        """Compare edge detection results"""
        # Convert to grayscale
        if len(img1.shape) == 3:
            gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        else:
            gray1 = img1
            gray2 = img2
        
        # Apply Gaussian blur to reduce noise
        blur1 = cv2.GaussianBlur(gray1, (5, 5), 0)
        blur2 = cv2.GaussianBlur(gray2, (5, 5), 0)
        
        # Detect edges using Canny
        edges1 = cv2.Canny(blur1, low_threshold, high_threshold)
        edges2 = cv2.Canny(blur2, low_threshold, high_threshold)
        
        # Calculate edge difference
        edge_diff = cv2.absdiff(edges1, edges2)
        
        # Count edge pixels
        edge_pixels1 = np.sum(edges1 > 0)
        edge_pixels2 = np.sum(edges2 > 0)
        diff_pixels = np.sum(edge_diff > 0)
        
        total_pixels = gray1.shape[0] * gray1.shape[1]
        
        return {
            "method": "edge_diff",
            "edges1": edges1,
            "edges2": edges2,
            "edge_diff": edge_diff,
            "edge_pixels_img1": edge_pixels1,
            "edge_pixels_img2": edge_pixels2,
            "different_edge_pixels": diff_pixels,
            "edge_difference_percentage": (diff_pixels / total_pixels) * 100,
            "edge_similarity": 1 - (diff_pixels / max(edge_pixels1, edge_pixels2, 1))
        }
    
    def _color_histogram(self, img1: np.ndarray, img2: np.ndarray, 
                        bins_per_channel: int = 64, **kwargs) -> Dict[str, any]:
        """Compare color histograms (for color images)"""
        if len(img1.shape) != 3 or len(img2.shape) != 3:
            # Fallback to grayscale histogram if not color
            return self._histogram_comparison(img1, img2)
        
        # Calculate histograms for each channel
        channels = ['blue', 'green', 'red']
        histograms1 = {}
        histograms2 = {}
        channel_scores = {}
        
        for i, channel in enumerate(channels):
            hist1 = cv2.calcHist([img1], [i], None, [bins_per_channel], [0, 256])
            hist2 = cv2.calcHist([img2], [i], None, [bins_per_channel], [0, 256])
            
            # Normalize
            hist1 = cv2.normalize(hist1, hist1).flatten()
            hist2 = cv2.normalize(hist2, hist2).flatten()
            
            histograms1[channel] = hist1
            histograms2[channel] = hist2
            
            # Compare
            channel_scores[channel] = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
        
        # Calculate 3D color histogram
        hist_3d_1 = cv2.calcHist([img1], [0, 1, 2], None, 
                                [bins_per_channel//4, bins_per_channel//4, bins_per_channel//4],
                                [0, 256, 0, 256, 0, 256])
        hist_3d_2 = cv2.calcHist([img2], [0, 1, 2], None,
                                [bins_per_channel//4, bins_per_channel//4, bins_per_channel//4],
                                [0, 256, 0, 256, 0, 256])
        
        # Normalize and compare 3D histograms
        hist_3d_1 = cv2.normalize(hist_3d_1, hist_3d_1).flatten()
        hist_3d_2 = cv2.normalize(hist_3d_2, hist_3d_2).flatten()
        color_score = cv2.compareHist(hist_3d_1, hist_3d_2, cv2.HISTCMP_CORREL)
        
        return {
            "method": "color_histogram",
            "channel_scores": channel_scores,
            "overall_color_score": color_score,
            "average_channel_score": np.mean(list(channel_scores.values())),
            "bins_per_channel": bins_per_channel
        }
    
    def _feature_matching(self, img1: np.ndarray, img2: np.ndarray, 
                         max_features: int = 500, **kwargs) -> Dict[str, any]:
        """
        Feature-based matching using ORB (Oriented FAST and Rotated BRIEF).
        Good for detecting if the same content exists but may be transformed.
        """
        # Convert to grayscale
        if len(img1.shape) == 3:
            gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        else:
            gray1 = img1
            gray2 = img2
        
        # Initialize ORB detector
        orb = cv2.ORB_create(nfeatures=max_features)
        
        # Find keypoints and descriptors
        kp1, des1 = orb.detectAndCompute(gray1, None)
        kp2, des2 = orb.detectAndCompute(gray2, None)
        
        if des1 is None or des2 is None or len(des1) == 0 or len(des2) == 0:
            return {
                "method": "feature_matching",
                "num_features_img1": 0 if des1 is None else len(des1),
                "num_features_img2": 0 if des2 is None else len(des2),
                "num_matches": 0,
                "match_percentage": 0,
                "similarity_score": 0
            }
        
        # Create BFMatcher
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        
        # Match descriptors
        matches = bf.match(des1, des2)
        
        # Sort matches by distance
        matches = sorted(matches, key=lambda x: x.distance)
        
        # Calculate match statistics
        num_matches = len(matches)
        match_percentage = (num_matches / min(len(des1), len(des2))) * 100
        
        # Calculate similarity score based on match quality
        if num_matches > 0:
            avg_distance = np.mean([m.distance for m in matches])
            # Normalize distance (ORB uses Hamming distance, max is 256)
            similarity_score = 1 - (avg_distance / 256)
        else:
            similarity_score = 0
        
        return {
            "method": "feature_matching",
            "num_features_img1": len(kp1),
            "num_features_img2": len(kp2),
            "num_matches": num_matches,
            "match_percentage": match_percentage,
            "similarity_score": similarity_score,
            "top_match_distances": [m.distance for m in matches[:10]] if matches else []
        }
    
    def _interpret_ssim_score(self, score: float) -> str:
        """Interpret SSIM score"""
        if score >= 0.98:
            return "Identical or nearly identical"
        elif score >= 0.95:
            return "Very similar, minor differences"
        elif score >= 0.85:
            return "Similar with noticeable differences"
        elif score >= 0.70:
            return "Moderately different"
        else:
            return "Very different"
    
    def _interpret_mse_score(self, normalized_mse: float) -> str:
        """Interpret normalized MSE score"""
        if normalized_mse < 0.001:
            return "Identical or nearly identical"
        elif normalized_mse < 0.01:
            return "Very similar"
        elif normalized_mse < 0.05:
            return "Moderately similar"
        elif normalized_mse < 0.1:
            return "Somewhat different"
        else:
            return "Very different"
    
    def _interpret_psnr_score(self, psnr: float) -> str:
        """Interpret PSNR score"""
        if psnr > 40:
            return "Excellent quality, nearly identical"
        elif psnr > 30:
            return "Good quality, minor differences"
        elif psnr > 20:
            return "Fair quality, noticeable differences"
        else:
            return "Poor quality, significant differences"
    
    def create_diff_visualization(self,
                                img1: np.ndarray,
                                img2: np.ndarray,
                                diff_mask: Optional[np.ndarray] = None) -> np.ndarray:
        """
        Create a visualization showing differences between two images.
        
        Args:
            img1: First image
            img2: Second image
            diff_mask: Optional pre-computed difference mask
            
        Returns:
            Visualization image showing differences
        """
        if diff_mask is None:
            # Create default diff mask
            diff_result = self._pixel_difference(img1, img2)
            diff_mask = diff_result["diff_mask"]
        
        # Ensure diff_mask is binary
        if diff_mask.dtype != np.uint8:
            diff_mask = diff_mask.astype(np.uint8)
        
        # Create colored overlay
        overlay = np.zeros_like(img2)
        overlay[:, :, 2] = diff_mask  # Red channel for differences
        
        # Blend with original image
        result = cv2.addWeighted(img2, 0.7, overlay, 0.3, 0)
        
        # Add side-by-side comparison
        comparison = np.hstack([img1, result])
        
        return comparison
    
    def adaptive_threshold_diff(self,
                              img1: np.ndarray,
                              img2: np.ndarray,
                              local_window: int = 21) -> np.ndarray:
        """
        Use adaptive thresholding to find differences.
        Better for images with varying lighting.
        """
        # Convert to grayscale
        if len(img1.shape) == 3:
            gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        else:
            gray1 = img1
            gray2 = img2
        
        # Calculate absolute difference
        diff = cv2.absdiff(gray1, gray2)
        
        # Apply adaptive threshold
        adaptive_mask = cv2.adaptiveThreshold(
            diff, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, local_window, 2
        )
        
        return adaptive_mask