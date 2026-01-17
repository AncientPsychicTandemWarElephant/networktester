#!/usr/bin/env python3
"""
D3.js Interaction Handler for WinTestLab v4.3
Provides comprehensive D3.js-specific interaction support for CLAUDETECHMAP testing
Now with zero hardcoded paths - uses configuration system
"""

import asyncio
import logging
import json
import time
from typing import Dict, List, Optional, Tuple, Union, Any
from playwright.async_api import Page, TimeoutError as PlaywrightTimeout

from security_validator_v4_3 import SecureValidator, SecurityError, create_safe_script_context
from config_manager import get_config

logger = logging.getLogger(__name__)

class D3InteractionError(Exception):
    """Custom exception for D3.js interaction failures"""
    pass

class D3InteractionHandler:
    """
    Handles D3.js-specific interactions with comprehensive validation and error handling
    Designed specifically for CLAUDETECHMAP tech tree visualization testing
    """
    
    def __init__(self):
        """Initialize D3 interaction handler"""
        self.validator = SecureValidator()
        self._injected_utils = False
        self.config = get_config()
    
    async def inject_d3_utils(self, page: Page) -> bool:
        """
        Inject D3 testing utilities into the page
        
        Args:
            page: Playwright page instance
            
        Returns:
            bool: True if injection successful
            
        Raises:
            D3InteractionError: If injection fails
        """
        if self._injected_utils:
            return True
        
        try:
            # Get D3 utilities path from configuration
            d3_utils_path = self.config.config.d3_utilities_path
            if not d3_utils_path or not d3_utils_path.exists():
                raise D3InteractionError(f"D3 utilities file not found: {d3_utils_path}")
            
            # Read the utility script using configuration-based path
            with open(d3_utils_path, 'r', encoding='utf-8') as f:
                utils_script = f.read()
            
            logger.debug(f"Loaded D3 utilities from: {d3_utils_path}")
            
            # Inject utilities with security validation
            safe_script = create_safe_script_context(utils_script)
            await page.evaluate(safe_script)
            
            # Verify injection
            utils_available = await page.evaluate("typeof window.D3TestUtils !== 'undefined'")
            if not utils_available:
                raise D3InteractionError("D3 utilities injection failed")
            
            self._injected_utils = True
            logger.info("D3 test utilities injected successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to inject D3 utilities: {e}")
            raise D3InteractionError(f"D3 utilities injection failed: {e}")
    
    async def wait_for_d3_ready(self, page: Page, timeout: int = 30) -> bool:
        """
        Wait for D3.js and tech tree to be ready
        
        Args:
            page: Playwright page instance
            timeout: Timeout in seconds
            
        Returns:
            bool: True if D3 is ready
            
        Raises:
            D3InteractionError: If D3 is not ready within timeout
        """
        try:
            # Wait for D3 library
            await page.wait_for_function(
                "typeof d3 !== 'undefined' && d3.version",
                timeout=timeout * 1000
            )
            
            # Wait for SVG container
            await page.wait_for_selector('svg', timeout=timeout * 1000)
            
            # Wait for nodes to be rendered
            await page.wait_for_function(
                "document.querySelectorAll('svg .node').length > 0",
                timeout=timeout * 1000
            )
            
            # Wait for simulation to settle (important for position testing)
            await page.wait_for_timeout(3000)
            
            logger.info("D3.js tech tree is ready")
            return True
            
        except PlaywrightTimeout:
            logger.error(f"D3.js not ready within {timeout} seconds")
            raise D3InteractionError(f"D3.js not ready within {timeout} seconds")
    
    async def space_drag_node(self, page: Page, node_selector: str, 
                            delta_x: float, delta_y: float, 
                            tolerance: float = 10.0) -> Dict[str, Any]:
        """
        Perform Space+Drag node movement interaction
        
        Args:
            page: Playwright page instance
            node_selector: CSS selector or node identifier
            delta_x: X movement delta in pixels
            delta_y: Y movement delta in pixels
            tolerance: Position tolerance for validation
            
        Returns:
            Dict containing interaction result
            
        Raises:
            D3InteractionError: If interaction fails
        """
        try:
            await self.inject_d3_utils(page)
            
            # Find the node and get initial position
            script = f"""
            const node = D3TestUtils.findNode('{node_selector}');
            if (!node) throw new Error('Node not found: {node_selector}');
            
            const initialPos = D3TestUtils.getNodePosition(node);
            
            // Perform space+drag operation
            const result = await D3TestUtils.spaceDragNode(node, {delta_x}, {delta_y});
            
            // Get final position
            const finalPos = D3TestUtils.getNodePosition(node);
            
            return {{
                node_id: node.id || 'unknown',
                initial_position: initialPos,
                final_position: finalPos,
                delta_applied: {{x: {delta_x}, y: {delta_y}}},
                movement_actual: {{
                    x: finalPos.x - initialPos.x,
                    y: finalPos.y - initialPos.y
                }},
                success: result.success,
                error: result.error
            }};
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            # Validate movement
            actual_movement = result['movement_actual']
            expected_x = delta_x
            expected_y = delta_y
            
            position_valid = (
                abs(actual_movement['x'] - expected_x) <= tolerance and
                abs(actual_movement['y'] - expected_y) <= tolerance
            )
            
            # Check for stuck at origin bug
            final_pos = result['final_position']
            stuck_at_origin = (final_pos['x'] == 0 and final_pos['y'] == 0)
            
            return {
                'type': 'space_drag',
                'node_selector': node_selector,
                'success': result['success'] and position_valid and not stuck_at_origin,
                'position_valid': position_valid,
                'stuck_at_origin': stuck_at_origin,
                'tolerance': tolerance,
                'details': result,
                'error': result.get('error') if not result['success'] else None
            }
            
        except Exception as e:
            logger.error(f"Space+drag interaction failed: {e}")
            return {
                'type': 'space_drag',
                'node_selector': node_selector,
                'success': False,
                'error': str(e)
            }
    
    async def pin_node(self, page: Page, node_selector: str) -> Dict[str, Any]:
        """
        Pin a node to its current position
        
        Args:
            page: Playwright page instance
            node_selector: CSS selector or node identifier
            
        Returns:
            Dict containing pin operation result
        """
        try:
            await self.inject_d3_utils(page)
            
            script = f"""
            const node = D3TestUtils.findNode('{node_selector}');
            if (!node) throw new Error('Node not found: {node_selector}');
            
            const position = D3TestUtils.getNodePosition(node);
            const result = D3TestUtils.pinNode(node);
            
            return {{
                node_id: node.id || 'unknown',
                position: position,
                pinned: result.pinned,
                success: result.success,
                error: result.error
            }};
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            return {
                'type': 'pin_node',
                'node_selector': node_selector,
                'success': result['success'],
                'details': result,
                'error': result.get('error') if not result['success'] else None
            }
            
        except Exception as e:
            logger.error(f"Pin node interaction failed: {e}")
            return {
                'type': 'pin_node',
                'node_selector': node_selector,
                'success': False,
                'error': str(e)
            }
    
    async def unpin_node(self, page: Page, node_selector: str) -> Dict[str, Any]:
        """
        Unpin a node to resume physics simulation
        
        Args:
            page: Playwright page instance
            node_selector: CSS selector or node identifier
            
        Returns:
            Dict containing unpin operation result
        """
        try:
            await self.inject_d3_utils(page)
            
            script = f"""
            const node = D3TestUtils.findNode('{node_selector}');
            if (!node) throw new Error('Node not found: {node_selector}');
            
            const position = D3TestUtils.getNodePosition(node);
            const result = D3TestUtils.unpinNode(node);
            
            return {{
                node_id: node.id || 'unknown',
                position: position,
                unpinned: result.unpinned,
                success: result.success,
                error: result.error
            }};
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            return {
                'type': 'unpin_node',
                'node_selector': node_selector,
                'success': result['success'],
                'details': result,
                'error': result.get('error') if not result['success'] else None
            }
            
        except Exception as e:
            logger.error(f"Unpin node interaction failed: {e}")
            return {
                'type': 'unpin_node',
                'node_selector': node_selector,
                'success': False,
                'error': str(e)
            }
    
    async def zoom_view(self, page: Page, scale_factor: float, 
                       center_x: Optional[float] = None, 
                       center_y: Optional[float] = None) -> Dict[str, Any]:
        """
        Zoom the D3 visualization
        
        Args:
            page: Playwright page instance
            scale_factor: Zoom scale factor (1.0 = no zoom)
            center_x: X coordinate for zoom center (optional)
            center_y: Y coordinate for zoom center (optional)
            
        Returns:
            Dict containing zoom operation result
        """
        try:
            await self.inject_d3_utils(page)
            
            # Use viewport center if no center specified
            if center_x is None or center_y is None:
                viewport = page.viewport_size
                center_x = viewport['width'] / 2
                center_y = viewport['height'] / 2
            
            script = f"""
            const initialTransform = D3TestUtils.getZoomTransform();
            const result = D3TestUtils.setZoomTransform({scale_factor}, {center_x}, {center_y});
            const finalTransform = D3TestUtils.getZoomTransform();
            
            return {{
                initial_transform: initialTransform,
                final_transform: finalTransform,
                scale_factor: {scale_factor},
                center: {{x: {center_x}, y: {center_y}}},
                success: result.success,
                error: result.error
            }};
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            return {
                'type': 'zoom_view',
                'scale_factor': scale_factor,
                'success': result['success'],
                'details': result,
                'error': result.get('error') if not result['success'] else None
            }
            
        except Exception as e:
            logger.error(f"Zoom interaction failed: {e}")
            return {
                'type': 'zoom_view',
                'scale_factor': scale_factor,
                'success': False,
                'error': str(e)
            }
    
    async def pan_view(self, page: Page, delta_x: float, delta_y: float) -> Dict[str, Any]:
        """
        Pan the D3 visualization
        
        Args:
            page: Playwright page instance
            delta_x: X pan delta in pixels
            delta_y: Y pan delta in pixels
            
        Returns:
            Dict containing pan operation result
        """
        try:
            await self.inject_d3_utils(page)
            
            script = f"""
            const initialTransform = D3TestUtils.getZoomTransform();
            
            // Calculate new translation
            const newX = initialTransform.x + {delta_x};
            const newY = initialTransform.y + {delta_y};
            
            const result = D3TestUtils.setZoomTransform(initialTransform.k, newX, newY);
            const finalTransform = D3TestUtils.getZoomTransform();
            
            return {{
                initial_transform: initialTransform,
                final_transform: finalTransform,
                delta: {{x: {delta_x}, y: {delta_y}}},
                actual_movement: {{
                    x: finalTransform.x - initialTransform.x,
                    y: finalTransform.y - initialTransform.y
                }},
                success: result.success,
                error: result.error
            }};
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            return {
                'type': 'pan_view',
                'delta': {'x': delta_x, 'y': delta_y},
                'success': result['success'],
                'details': result,
                'error': result.get('error') if not result['success'] else None
            }
            
        except Exception as e:
            logger.error(f"Pan interaction failed: {e}")
            return {
                'type': 'pan_view',
                'delta': {'x': delta_x, 'y': delta_y},
                'success': False,
                'error': str(e)
            }
    
    async def select_node(self, page: Page, node_selector: str, 
                         multi_select: bool = False) -> Dict[str, Any]:
        """
        Select a node in the D3 visualization
        
        Args:
            page: Playwright page instance
            node_selector: CSS selector or node identifier
            multi_select: Whether to use multi-select (Ctrl+click)
            
        Returns:
            Dict containing selection operation result
        """
        try:
            await self.inject_d3_utils(page)
            
            script = f"""
            const node = D3TestUtils.findNode('{node_selector}');
            if (!node) throw new Error('Node not found: {node_selector}');
            
            const result = D3TestUtils.selectNode(node, {str(multi_select).lower()});
            
            return {{
                node_id: node.id || 'unknown',
                multi_select: {str(multi_select).lower()},
                selected: result.selected,
                selection_count: result.selection_count,
                success: result.success,
                error: result.error
            }};
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            return {
                'type': 'select_node',
                'node_selector': node_selector,
                'multi_select': multi_select,
                'success': result['success'],
                'details': result,
                'error': result.get('error') if not result['success'] else None
            }
            
        except Exception as e:
            logger.error(f"Select node interaction failed: {e}")
            return {
                'type': 'select_node',
                'node_selector': node_selector,
                'multi_select': multi_select,
                'success': False,
                'error': str(e)
            }
    
    async def control_simulation(self, page: Page, action: str = 'restart', 
                               alpha: float = 0.5) -> Dict[str, Any]:
        """
        Control the D3 force simulation
        
        Args:
            page: Playwright page instance
            action: Action to perform ('restart', 'stop', 'start', 'alpha')
            alpha: Alpha value for simulation (0.0 to 1.0)
            
        Returns:
            Dict containing simulation control result
        """
        try:
            await self.inject_d3_utils(page)
            
            script = f"""
            const initialState = D3TestUtils.getSimulationState();
            const result = D3TestUtils.controlSimulation('{action}', {alpha});
            const finalState = D3TestUtils.getSimulationState();
            
            return {{
                action: '{action}',
                alpha: {alpha},
                initial_state: initialState,
                final_state: finalState,
                success: result.success,
                error: result.error
            }};
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            return {
                'type': 'control_simulation',
                'action': action,
                'alpha': alpha,
                'success': result['success'],
                'details': result,
                'error': result.get('error') if not result['success'] else None
            }
            
        except Exception as e:
            logger.error(f"Simulation control failed: {e}")
            return {
                'type': 'control_simulation',
                'action': action,
                'alpha': alpha,
                'success': False,
                'error': str(e)
            }
    
    async def validate_node_position(self, page: Page, node_selector: str, 
                                   expected_x: float, expected_y: float, 
                                   tolerance: float = 10.0) -> Dict[str, Any]:
        """
        Validate a node's position
        
        Args:
            page: Playwright page instance
            node_selector: CSS selector or node identifier
            expected_x: Expected X coordinate
            expected_y: Expected Y coordinate
            tolerance: Position tolerance in pixels
            
        Returns:
            Dict containing validation result
        """
        try:
            await self.inject_d3_utils(page)
            
            script = f"""
            const node = D3TestUtils.findNode('{node_selector}');
            if (!node) throw new Error('Node not found: {node_selector}');
            
            const position = D3TestUtils.getNodePosition(node);
            const deltaX = Math.abs(position.x - {expected_x});
            const deltaY = Math.abs(position.y - {expected_y});
            
            const withinTolerance = deltaX <= {tolerance} && deltaY <= {tolerance};
            const stuckAtOrigin = position.x === 0 && position.y === 0;
            
            return {{
                node_id: node.id || 'unknown',
                actual_position: position,
                expected_position: {{x: {expected_x}, y: {expected_y}}},
                delta: {{x: deltaX, y: deltaY}},
                tolerance: {tolerance},
                within_tolerance: withinTolerance,
                stuck_at_origin: stuckAtOrigin,
                success: withinTolerance && !stuckAtOrigin
            }};
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            return {
                'type': 'validate_position',
                'node_selector': node_selector,
                'success': result['success'],
                'details': result,
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Position validation failed: {e}")
            return {
                'type': 'validate_position',
                'node_selector': node_selector,
                'success': False,
                'error': str(e)
            }
    
    async def validate_zoom_level(self, page: Page, expected_scale: float, 
                                tolerance: float = 0.1) -> Dict[str, Any]:
        """
        Validate the current zoom level
        
        Args:
            page: Playwright page instance
            expected_scale: Expected zoom scale
            tolerance: Scale tolerance
            
        Returns:
            Dict containing zoom validation result
        """
        try:
            await self.inject_d3_utils(page)
            
            script = f"""
            const transform = D3TestUtils.getZoomTransform();
            const deltaScale = Math.abs(transform.k - {expected_scale});
            const withinTolerance = deltaScale <= {tolerance};
            
            return {{
                actual_scale: transform.k,
                expected_scale: {expected_scale},
                delta: deltaScale,
                tolerance: {tolerance},
                within_tolerance: withinTolerance,
                success: withinTolerance,
                transform: transform
            }};
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            return {
                'type': 'validate_zoom',
                'expected_scale': expected_scale,
                'success': result['success'],
                'details': result,
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Zoom validation failed: {e}")
            return {
                'type': 'validate_zoom',
                'expected_scale': expected_scale,
                'success': False,
                'error': str(e)
            }
    
    async def get_tech_tree_stats(self, page: Page) -> Dict[str, Any]:
        """
        Get comprehensive tech tree statistics
        
        Args:
            page: Playwright page instance
            
        Returns:
            Dict containing tech tree statistics
        """
        try:
            await self.inject_d3_utils(page)
            
            script = """
            const stats = D3TestUtils.getTechTreeStats();
            return stats;
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            return {
                'type': 'tech_tree_stats',
                'success': True,
                'stats': result,
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Failed to get tech tree stats: {e}")
            return {
                'type': 'tech_tree_stats',
                'success': False,
                'error': str(e)
            }