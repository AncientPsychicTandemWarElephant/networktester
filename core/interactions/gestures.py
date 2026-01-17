"""
Gesture and drag & drop handlers for advanced test interactions
"""
import logging
from typing import Dict, Any, Optional, Tuple


class GestureHandler:
    """Handles drag & drop operations and touch gestures"""
    
    def __init__(self, page):
        self.page = page
        self.logger = logging.getLogger(__name__)
    
    def drag_and_drop(self, source_selector: str, target_selector: str, 
                     options: Optional[Dict[str, Any]] = None) -> None:
        """
        Perform drag and drop operation between two elements
        
        Args:
            source_selector: CSS selector for the source element
            target_selector: CSS selector for the target element
            options: Additional options for the drag operation
            
        Raises:
            ValueError: If selectors are empty
        """
        if not source_selector or not target_selector:
            raise ValueError("Source and target selectors cannot be empty")
        
        self.logger.info(f"Dragging from '{source_selector}' to '{target_selector}'")
        
        try:
            # Ensure both elements are visible and ready
            self.page.wait_for_selector(source_selector, state="visible")
            self.page.wait_for_selector(target_selector, state="visible")
            
            # Perform drag and drop
            self.page.drag_and_drop(source_selector, target_selector, **(options or {}))
            
            self.logger.info("Drag and drop operation completed successfully")
            
        except Exception as e:
            self.logger.error(f"Drag and drop operation failed: {e}")
            raise
    
    def drag_to_coordinates(self, source_selector: str, target_x: int, target_y: int,
                           options: Optional[Dict[str, Any]] = None) -> None:
        """
        Drag an element to specific coordinates
        
        Args:
            source_selector: CSS selector for the source element
            target_x: Target X coordinate
            target_y: Target Y coordinate
            options: Additional options for the drag operation
        """
        if not source_selector:
            raise ValueError("Source selector cannot be empty")
        
        if target_x < 0 or target_y < 0:
            raise ValueError("Target coordinates must be non-negative")
        
        self.logger.info(f"Dragging '{source_selector}' to coordinates ({target_x}, {target_y})")
        
        try:
            source_element = self.page.locator(source_selector)
            source_element.wait_for(state="visible")
            
            # Get source element position
            source_box = source_element.bounding_box()
            if not source_box:
                raise RuntimeError(f"Could not get bounding box for {source_selector}")
            
            # Calculate center of source element
            source_x = source_box["x"] + source_box["width"] / 2
            source_y = source_box["y"] + source_box["height"] / 2
            
            # Perform drag operation
            self.page.mouse.move(source_x, source_y)
            self.page.mouse.down()
            self.page.mouse.move(target_x, target_y, steps=10)
            self.page.mouse.up()
            
            self.logger.info("Drag to coordinates operation completed successfully")
            
        except Exception as e:
            self.logger.error(f"Drag to coordinates operation failed: {e}")
            raise
    
    def swipe(self, start_x: int, start_y: int, end_x: int, end_y: int, 
              steps: int = 10) -> None:
        """
        Perform a swipe gesture (useful for mobile responsive testing)
        
        Args:
            start_x: Starting X coordinate
            start_y: Starting Y coordinate
            end_x: Ending X coordinate
            end_y: Ending Y coordinate
            steps: Number of steps to break the swipe into (smoother motion)
        """
        if start_x < 0 or start_y < 0 or end_x < 0 or end_y < 0:
            raise ValueError("All coordinates must be non-negative")
        
        if steps < 1:
            raise ValueError("Steps must be at least 1")
        
        self.logger.info(f"Swiping from ({start_x}, {start_y}) to ({end_x}, {end_y}) in {steps} steps")
        
        try:
            # Use touchscreen for mobile-like swipe
            if hasattr(self.page, 'touchscreen'):
                self.page.touchscreen.tap(start_x, start_y)
                self.page.mouse.move(end_x, end_y, steps=steps)
            else:
                # Fallback to mouse drag
                self.page.mouse.move(start_x, start_y)
                self.page.mouse.down()
                self.page.mouse.move(end_x, end_y, steps=steps)
                self.page.mouse.up()
            
            self.logger.info("Swipe gesture completed successfully")
            
        except Exception as e:
            self.logger.error(f"Swipe gesture failed: {e}")
            raise
    
    def scroll_element_into_view(self, selector: str) -> None:
        """
        Scroll an element into view before interacting with it
        
        Args:
            selector: CSS selector for the element
        """
        if not selector:
            raise ValueError("Selector cannot be empty")
        
        self.logger.info(f"Scrolling element '{selector}' into view")
        
        try:
            element = self.page.locator(selector)
            element.scroll_into_view_if_needed()
            self.logger.info("Element scrolled into view successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to scroll element into view: {e}")
            raise
    
    def hover_and_drag(self, source_selector: str, target_selector: str, 
                      hover_duration: int = 1000) -> None:
        """
        Hover over source element before dragging (useful for complex UI interactions)
        
        Args:
            source_selector: CSS selector for the source element
            target_selector: CSS selector for the target element
            hover_duration: Time to hover in milliseconds
        """
        if not source_selector or not target_selector:
            raise ValueError("Source and target selectors cannot be empty")
        
        self.logger.info(f"Hovering over '{source_selector}' for {hover_duration}ms before dragging to '{target_selector}'")
        
        try:
            # Hover over source element first
            self.page.hover(source_selector)
            self.page.wait_for_timeout(hover_duration)
            
            # Then perform drag and drop
            self.drag_and_drop(source_selector, target_selector)
            
            self.logger.info("Hover and drag operation completed successfully")
            
        except Exception as e:
            self.logger.error(f"Hover and drag operation failed: {e}")
            raise
    
    def get_element_position(self, selector: str) -> Tuple[float, float]:
        """
        Get the center position of an element
        
        Args:
            selector: CSS selector for the element
            
        Returns:
            Tuple of (x, y) coordinates
        """
        if not selector:
            raise ValueError("Selector cannot be empty")
        
        try:
            element = self.page.locator(selector)
            bounding_box = element.bounding_box()
            
            if not bounding_box:
                raise RuntimeError(f"Could not get bounding box for {selector}")
            
            center_x = bounding_box["x"] + bounding_box["width"] / 2
            center_y = bounding_box["y"] + bounding_box["height"] / 2
            
            return (center_x, center_y)
            
        except Exception as e:
            self.logger.error(f"Failed to get element position: {e}")
            raise
    
    def is_draggable(self, selector: str) -> bool:
        """
        Check if an element is draggable
        
        Args:
            selector: CSS selector for the element
            
        Returns:
            True if element is draggable, False otherwise
        """
        try:
            is_draggable = self.page.evaluate(f"""
                () => {{
                    const element = document.querySelector('{selector}');
                    if (!element) return false;
                    return element.draggable === true || 
                           element.getAttribute('draggable') === 'true' ||
                           element.style.cursor === 'move' ||
                           element.style.cursor === 'grab';
                }}
            """)
            return bool(is_draggable)
            
        except Exception as e:
            self.logger.error(f"Failed to check if element is draggable: {e}")
            return False