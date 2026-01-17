"""
Visual assertion capabilities for screenshot comparison and element validation
"""
import logging
import tempfile
import os
from typing import Optional, Tuple, Union
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageChops
import cv2


class VisualAssertion:
    """Handles visual assertions and screenshot comparisons"""
    
    def __init__(self, page):
        self.page = page
        self.logger = logging.getLogger(__name__)
    
    def assert_element_visible(self, selector: str, timeout: int = 10000) -> bool:
        """
        Assert that an element is visible on the page
        
        Args:
            selector: CSS selector for the element
            timeout: Timeout in milliseconds
            
        Returns:
            True if element is visible, False otherwise
        """
        if not selector:
            raise ValueError("Selector cannot be empty")
        
        self.logger.info(f"Checking visibility of element: {selector}")
        
        try:
            locator = self.page.locator(selector)
            locator.wait_for(state="visible", timeout=timeout)
            is_visible = locator.is_visible()
            
            self.logger.info(f"Element {selector} visibility: {is_visible}")
            return is_visible
            
        except Exception as e:
            self.logger.warning(f"Element {selector} visibility check failed: {e}")
            return False
    
    def assert_element_hidden(self, selector: str, timeout: int = 10000) -> bool:
        """
        Assert that an element is hidden on the page
        
        Args:
            selector: CSS selector for the element
            timeout: Timeout in milliseconds
            
        Returns:
            True if element is hidden, False otherwise
        """
        if not selector:
            raise ValueError("Selector cannot be empty")
        
        self.logger.info(f"Checking if element is hidden: {selector}")
        
        try:
            locator = self.page.locator(selector)
            is_hidden = locator.is_hidden()
            
            self.logger.info(f"Element {selector} hidden: {is_hidden}")
            return is_hidden
            
        except Exception as e:
            self.logger.warning(f"Element {selector} hidden check failed: {e}")
            return False
    
    def take_screenshot(self, selector: Optional[str] = None, 
                       path: Optional[str] = None) -> bytes:
        """
        Take a screenshot of the page or specific element
        
        Args:
            selector: Optional CSS selector for specific element
            path: Optional path to save screenshot
            
        Returns:
            Screenshot data as bytes
        """
        self.logger.info(f"Taking screenshot{f' of element {selector}' if selector else ''}")
        
        try:
            if selector:
                locator = self.page.locator(selector)
                locator.wait_for(state="visible", timeout=10000)
                screenshot_data = locator.screenshot(path=path)
            else:
                screenshot_data = self.page.screenshot(path=path, full_page=True)
            
            self.logger.info("Screenshot captured successfully")
            return screenshot_data
            
        except Exception as e:
            self.logger.error(f"Screenshot capture failed: {e}")
            raise
    
    def compare_images(self, image1_path: Union[str, Path], 
                      image2_path: Union[str, Path], 
                      threshold: float = 0.95) -> float:
        """
        Compare two images and return similarity score
        
        Args:
            image1_path: Path to first image
            image2_path: Path to second image
            threshold: Similarity threshold (0.0 to 1.0)
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        image1_path = Path(image1_path)
        image2_path = Path(image2_path)
        
        if not image1_path.exists():
            raise FileNotFoundError(f"Image not found: {image1_path}")
        if not image2_path.exists():
            raise FileNotFoundError(f"Image not found: {image2_path}")
        
        self.logger.info(f"Comparing images: {image1_path.name} vs {image2_path.name}")
        
        try:
            # Open images
            img1 = Image.open(image1_path)
            img2 = Image.open(image2_path)
            
            # Ensure images have same size
            if img1.size != img2.size:
                raise ValueError(f"Image sizes do not match: {img1.size} vs {img2.size}")
            
            # Convert to RGB if necessary
            if img1.mode != 'RGB':
                img1 = img1.convert('RGB')
            if img2.mode != 'RGB':
                img2 = img2.convert('RGB')
            
            # Convert to numpy arrays
            arr1 = np.array(img1)
            arr2 = np.array(img2)
            
            # Calculate structural similarity (SSIM)
            similarity = self._calculate_ssim(arr1, arr2)
            
            self.logger.info(f"Image similarity: {similarity:.4f}")
            return similarity
            
        except Exception as e:
            self.logger.error(f"Image comparison failed: {e}")
            raise
    
    def _calculate_ssim(self, img1: np.ndarray, img2: np.ndarray) -> float:
        """
        Calculate Structural Similarity Index (SSIM) between two images
        
        Args:
            img1: First image as numpy array
            img2: Second image as numpy array
            
        Returns:
            SSIM score (0.0 to 1.0)
        """
        try:
            # Convert to grayscale for SSIM calculation
            gray1 = cv2.cvtColor(img1, cv2.COLOR_RGB2GRAY)
            gray2 = cv2.cvtColor(img2, cv2.COLOR_RGB2GRAY)
            
            # Calculate SSIM
            from skimage.metrics import structural_similarity
            ssim_score = structural_similarity(gray1, gray2, data_range=255)
            
            return max(0.0, min(1.0, ssim_score))
            
        except ImportError:
            # Fallback to simple pixel comparison if scikit-image not available
            self.logger.warning("scikit-image not available, using basic pixel comparison")
            return self._basic_pixel_comparison(img1, img2)
    
    def _basic_pixel_comparison(self, img1: np.ndarray, img2: np.ndarray) -> float:
        """
        Basic pixel-by-pixel comparison fallback
        
        Args:
            img1: First image as numpy array
            img2: Second image as numpy array
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        # Calculate mean squared error
        mse = np.mean((img1.astype(float) - img2.astype(float)) ** 2)
        
        # Convert MSE to similarity score (0-1, where 1 is identical)
        max_possible_mse = 255.0 ** 2
        similarity = 1.0 - (mse / max_possible_mse)
        
        return max(0.0, min(1.0, similarity))
    
    def assert_visual_match(self, selector: str, baseline_path: Union[str, Path], 
                           threshold: float = 0.95, 
                           save_diff: bool = True) -> bool:
        """
        Assert that element screenshot matches baseline image
        
        Args:
            selector: CSS selector for element
            baseline_path: Path to baseline image
            threshold: Minimum similarity threshold
            save_diff: Whether to save difference image on mismatch
            
        Returns:
            True if images match within threshold, False otherwise
        """
        baseline_path = Path(baseline_path)
        
        if not baseline_path.exists():
            raise FileNotFoundError(f"Baseline image not found: {baseline_path}")
        
        self.logger.info(f"Visual assertion: {selector} vs {baseline_path.name} (threshold: {threshold})")
        
        try:
            # Take screenshot of element
            screenshot_data = self.take_screenshot(selector)
            
            # Save screenshot to temporary file
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
                tmp_file.write(screenshot_data)
                screenshot_path = tmp_file.name
            
            try:
                # Compare images
                similarity = self.compare_images(screenshot_path, baseline_path)
                matches = similarity >= threshold
                
                self.logger.info(f"Visual match result: {matches} (similarity: {similarity:.4f})")
                
                if not matches and save_diff:
                    self._save_diff_image(screenshot_path, baseline_path, selector)
                
                return matches
                
            finally:
                # Clean up temporary screenshot
                os.unlink(screenshot_path)
                
        except Exception as e:
            self.logger.error(f"Visual assertion failed: {e}")
            raise
    
    def _save_diff_image(self, actual_path: str, baseline_path: str, selector: str) -> None:
        """
        Save difference image highlighting changes
        
        Args:
            actual_path: Path to actual screenshot
            baseline_path: Path to baseline image
            selector: Element selector for naming
        """
        try:
            img1 = Image.open(actual_path)
            img2 = Image.open(baseline_path)
            
            # Create difference image
            diff = ImageChops.difference(img1, img2)
            
            # Save difference image
            diff_filename = f"diff_{selector.replace('#', '').replace('.', '').replace(' ', '_')}.png"
            diff_path = Path("screenshots") / diff_filename
            diff_path.parent.mkdir(exist_ok=True)
            
            diff.save(diff_path)
            self.logger.info(f"Difference image saved: {diff_path}")
            
        except Exception as e:
            self.logger.warning(f"Failed to save difference image: {e}")
    
    def wait_for_visual_change(self, selector: str, timeout: int = 10000, 
                              poll_interval: int = 500) -> bool:
        """
        Wait for visual change in an element
        
        Args:
            selector: CSS selector for element
            timeout: Maximum time to wait in milliseconds
            poll_interval: How often to check in milliseconds
            
        Returns:
            True if change detected, False if timeout
        """
        self.logger.info(f"Waiting for visual change in element: {selector}")
        
        try:
            # Take initial screenshot
            initial_screenshot = self.take_screenshot(selector)
            
            # Poll for changes
            elapsed = 0
            while elapsed < timeout:
                self.page.wait_for_timeout(poll_interval)
                elapsed += poll_interval
                
                # Take new screenshot
                current_screenshot = self.take_screenshot(selector)
                
                # Compare screenshots
                if current_screenshot != initial_screenshot:
                    self.logger.info("Visual change detected")
                    return True
            
            self.logger.info("No visual change detected within timeout")
            return False
            
        except Exception as e:
            self.logger.error(f"Visual change detection failed: {e}")
            return False
    
    def create_baseline(self, selector: str, baseline_path: Union[str, Path]) -> None:
        """
        Create a baseline image for future comparisons
        
        Args:
            selector: CSS selector for element
            baseline_path: Path to save baseline image
        """
        baseline_path = Path(baseline_path)
        baseline_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"Creating baseline image: {baseline_path}")
        
        try:
            screenshot_data = self.take_screenshot(selector)
            
            with open(baseline_path, 'wb') as f:
                f.write(screenshot_data)
            
            self.logger.info("Baseline image created successfully")
            
        except Exception as e:
            self.logger.error(f"Baseline creation failed: {e}")
            raise