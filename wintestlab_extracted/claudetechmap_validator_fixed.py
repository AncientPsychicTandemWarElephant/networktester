#!/usr/bin/env python3
"""
CLAUDETECHMAP Validator Module for WinTestLab v4.2
Provides comprehensive validation for CLAUDETECHMAP-specific features and behaviors
"""

import asyncio
import logging
import json
import time
from typing import Dict, List, Optional, Tuple, Any
from playwright.async_api import Page, TimeoutError as PlaywrightTimeout

from security_validator_v4_3 import SecureValidator, SecurityError, create_safe_script_context
from interactions_d3 import D3InteractionHandler, D3InteractionError

logger = logging.getLogger(__name__)

class ClaudetechmapValidationError(Exception):
    """Custom exception for CLAUDETECHMAP validation failures"""
    pass

class ClaudetechmapValidator:
    """
    Comprehensive validator for CLAUDETECHMAP tech tree visualization
    Validates rendering, functionality, and user interactions
    """
    
    def __init__(self):
        """Initialize CLAUDETECHMAP validator"""
        self.validator = SecureValidator()
        self.d3_handler = D3InteractionHandler()
        
        # CLAUDETECHMAP-specific configuration
        self.expected_min_nodes = 10  # Minimum nodes expected in tech tree
        self.expected_min_connections = 5  # Minimum connections expected
        self.position_tolerance = 15.0  # Position tolerance for validation
        self.animation_timeout = 5  # Seconds to wait for animations
    
    async def validate_position_fix(self, page: Page) -> Dict[str, Any]:
        """
        Validate the critical position fix - ensure no nodes are stuck at (0,0)
        This is the primary issue affecting CLAUDETECHMAP
        
        Args:
            page: Playwright page instance
            
        Returns:
            Dict containing validation results
        """
        try:
            await self.d3_handler.wait_for_d3_ready(page)
            await self.d3_handler.inject_d3_utils(page)
            
            # Wait for layout to settle
            await page.wait_for_timeout(3000)
            
            script = """
            const validation = D3TestUtils.validateNodeNotStuckAtOrigin();
            const stats = D3TestUtils.getTechTreeStats();
            
            return {
                origin_validation: validation,
                tech_tree_stats: stats,
                timestamp: Date.now()
            };
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            origin_validation = result['origin_validation']
            stats = result['tech_tree_stats']
            
            # Check for the dreaded (0,0) bug
            nodes_at_origin = stats.get('layout', {}).get('nodes_at_origin', 0)
            total_nodes = stats.get('node_count', 0)
            
            # Calculate position distribution
            bounds = stats.get('layout', {}).get('bounds', {})
            layout_spread = {
                'width': bounds.get('max_x', 0) - bounds.get('min_x', 0),
                'height': bounds.get('max_y', 0) - bounds.get('min_y', 0)
            }
            
            # Determine if layout is healthy
            position_fix_working = (
                nodes_at_origin == 0 and
                total_nodes > 0 and
                layout_spread['width'] > 100 and  # Layout should be spread out
                layout_spread['height'] > 100
            )
            
            return {
                'type': 'position_fix_validation',
                'success': position_fix_working,
                'nodes_at_origin': nodes_at_origin,
                'total_nodes': total_nodes,
                'layout_spread': layout_spread,
                'position_fix_working': position_fix_working,
                'origin_validation': origin_validation,
                'stats': stats,
                'error': None if position_fix_working else f"{nodes_at_origin} nodes stuck at origin"
            }
            
        except Exception as e:
            logger.error(f"Position fix validation failed: {e}")
            return {
                'type': 'position_fix_validation',
                'success': False,
                'error': str(e)
            }
    
    async def validate_tech_tree_rendering(self, page: Page) -> Dict[str, Any]:
        """
        Validate that the tech tree is properly rendered with cards and content
        
        Args:
            page: Playwright page instance
            
        Returns:
            Dict containing rendering validation results
        """
        try:
            await self.d3_handler.wait_for_d3_ready(page)
            
            script = """
            // Check for basic D3 tech tree structure
            const svg = document.querySelector('svg');
            const nodes = document.querySelectorAll('svg .node');
            const cards = document.querySelectorAll('.card, .tech-card, .node-card');
            const textElements = document.querySelectorAll('svg text');
            
            // Check for specific CLAUDETECHMAP elements
            const techCards = document.querySelectorAll('[class*="tech"], [class*="card"]');
            const links = document.querySelectorAll('svg .link, svg line, svg path');
            
            // Check for interactive elements
            const clickableElements = document.querySelectorAll('[onclick], [data-click], .clickable');
            
            // Check viewport and sizing
            const svgRect = svg ? svg.getBoundingClientRect() : null;
            
            return {
                svg_present: !!svg,
                svg_dimensions: svgRect ? {
                    width: svgRect.width,
                    height: svgRect.height
                } : null,
                node_count: nodes.length,
                card_count: cards.length,
                tech_card_count: techCards.length,
                text_element_count: textElements.length,
                link_count: links.length,
                clickable_count: clickableElements.length,
                has_content: textElements.length > 0 && (cards.length > 0 || techCards.length > 0)
            };
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            # Validate rendering quality
            rendering_valid = (
                result['svg_present'] and
                result['node_count'] >= self.expected_min_nodes and
                result['has_content'] and
                result['svg_dimensions'] and
                result['svg_dimensions']['width'] > 100 and
                result['svg_dimensions']['height'] > 100
            )
            
            return {
                'type': 'tech_tree_rendering',
                'success': rendering_valid,
                'details': result,
                'issues': self._identify_rendering_issues(result),
                'error': None if rendering_valid else "Tech tree rendering validation failed"
            }
            
        except Exception as e:
            logger.error(f"Tech tree rendering validation failed: {e}")
            return {
                'type': 'tech_tree_rendering',
                'success': False,
                'error': str(e)
            }
    
    async def validate_connections(self, page: Page) -> Dict[str, Any]:
        """
        Validate that connections/links between nodes are properly rendered
        
        Args:
            page: Playwright page instance
            
        Returns:
            Dict containing connection validation results
        """
        try:
            await self.d3_handler.wait_for_d3_ready(page)
            
            script = """
            // Find all types of connection elements
            const links = document.querySelectorAll('svg .link');
            const lines = document.querySelectorAll('svg line');
            const paths = document.querySelectorAll('svg path');
            const allConnections = [...links, ...lines, ...paths];
            
            // Analyze connection properties
            const connectionAnalysis = {
                link_elements: links.length,
                line_elements: lines.length,
                path_elements: paths.length,
                total_connections: allConnections.length,
                visible_connections: 0,
                connection_details: []
            };
            
            // Check visibility and styling of connections
            allConnections.forEach((conn, index) => {
                const style = window.getComputedStyle(conn);
                const rect = conn.getBoundingClientRect();
                
                const isVisible = (
                    style.visibility !== 'hidden' &&
                    style.display !== 'none' &&
                    style.opacity !== '0' &&
                    (rect.width > 0 || rect.height > 0)
                );
                
                if (isVisible) {
                    connectionAnalysis.visible_connections++;
                }
                
                if (index < 5) {  // Sample first 5 connections
                    connectionAnalysis.connection_details.push({
                        tag: conn.tagName.toLowerCase(),
                        visible: isVisible,
                        stroke: style.stroke,
                        stroke_width: style.strokeWidth,
                        opacity: style.opacity
                    });
                }
            });
            
            // Check for D3 force simulation links
            let simulationLinks = 0;
            if (window.simulation && window.simulation.force && window.simulation.force('link')) {
                const linkForce = window.simulation.force('link');
                if (linkForce.links) {
                    simulationLinks = linkForce.links().length;
                }
            }
            
            connectionAnalysis.simulation_links = simulationLinks;
            
            return connectionAnalysis;
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            # Validate connections
            has_adequate_connections = (
                result['visible_connections'] >= self.expected_min_connections or
                result['simulation_links'] >= self.expected_min_connections
            )
            
            return {
                'type': 'connection_validation',
                'success': has_adequate_connections,
                'visible_connections': result['visible_connections'],
                'simulation_links': result['simulation_links'],
                'details': result,
                'error': None if has_adequate_connections else "Insufficient connections found"
            }
            
        except Exception as e:
            logger.error(f"Connection validation failed: {e}")
            return {
                'type': 'connection_validation',
                'success': False,
                'error': str(e)
            }
    
    async def validate_clustering(self, page: Page) -> Dict[str, Any]:
        """
        Validate that nodes are properly clustered and not randomly scattered
        
        Args:
            page: Playwright page instance
            
        Returns:
            Dict containing clustering validation results
        """
        try:
            await self.d3_handler.wait_for_d3_ready(page)
            await self.d3_handler.inject_d3_utils(page)
            
            script = """
            // Get all node positions
            const nodes = document.querySelectorAll('svg .node');
            const positions = [];
            
            nodes.forEach(el => {
                if (el.__data__) {
                    const node = el.__data__;
                    positions.push({
                        x: node.x || 0,
                        y: node.y || 0,
                        id: node.id || 'unknown'
                    });
                }
            });
            
            // Calculate clustering metrics
            function calculateClustering(positions) {
                if (positions.length < 3) return {valid: false, reason: 'Not enough nodes'};
                
                // Calculate centroid
                const centroid = {
                    x: positions.reduce((sum, p) => sum + p.x, 0) / positions.length,
                    y: positions.reduce((sum, p) => sum + p.y, 0) / positions.length
                };
                
                // Calculate distances from centroid
                const distances = positions.map(p => 
                    Math.sqrt(Math.pow(p.x - centroid.x, 2) + Math.pow(p.y - centroid.y, 2))
                );
                
                const avgDistance = distances.reduce((sum, d) => sum + d, 0) / distances.length;
                const maxDistance = Math.max(...distances);
                const minDistance = Math.min(...distances);
                
                // Calculate spread metrics
                const xSpread = Math.max(...positions.map(p => p.x)) - Math.min(...positions.map(p => p.x));
                const ySpread = Math.max(...positions.map(p => p.y)) - Math.min(...positions.map(p => p.y));
                
                return {
                    valid: true,
                    centroid: centroid,
                    avg_distance: avgDistance,
                    max_distance: maxDistance,
                    min_distance: minDistance,
                    x_spread: xSpread,
                    y_spread: ySpread,
                    node_count: positions.length
                };
            }
            
            return calculateClustering(positions);
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            if not result.get('valid'):
                return {
                    'type': 'clustering_validation',
                    'success': False,
                    'error': result.get('reason', 'Clustering analysis failed')
                }
            
            # Validate clustering quality
            good_clustering = (
                result['x_spread'] > 200 and  # Nodes should be spread out
                result['y_spread'] > 200 and
                result['avg_distance'] > 50 and  # Not too tightly packed
                result['max_distance'] > 100  # Some nodes should be far apart
            )
            
            return {
                'type': 'clustering_validation',
                'success': good_clustering,
                'clustering_metrics': result,
                'error': None if good_clustering else "Poor node clustering detected"
            }
            
        except Exception as e:
            logger.error(f"Clustering validation failed: {e}")
            return {
                'type': 'clustering_validation',
                'success': False,
                'error': str(e)
            }
    
    async def validate_search_filter(self, page: Page, search_term: str = "Fortescue") -> Dict[str, Any]:
        """
        Validate search and filter functionality
        
        Args:
            page: Playwright page instance
            search_term: Term to search for
            
        Returns:
            Dict containing search validation results
        """
        try:
            # Look for search input elements
            search_inputs = [
                'input[type="search"]',
                'input[placeholder*="search" i]',
                'input[placeholder*="filter" i]',
                '#search',
                '.search-input',
                '.filter-input'
            ]
            
            search_element = None
            for selector in search_inputs:
                try:
                    search_element = await page.wait_for_selector(selector, timeout=2000)
                    if search_element:
                        break
                except PlaywrightTimeout:
                    continue
            
            if not search_element:
                # Search functionality might not be available
                return {
                    'type': 'search_validation',
                    'success': True,  # Not failing if search isn't available
                    'search_available': False,
                    'error': None
                }
            
            # Test search functionality
            await search_element.fill(search_term)
            await page.keyboard.press('Enter')
            
            # Wait for potential filtering animation
            await page.wait_for_timeout(1000)
            
            # Check if nodes are filtered/highlighted
            script = f"""
            const nodes = document.querySelectorAll('svg .node');
            let visibleNodes = 0;
            let highlightedNodes = 0;
            let matchingNodes = 0;
            
            nodes.forEach(el => {{
                const style = window.getComputedStyle(el);
                const isVisible = style.display !== 'none' && style.visibility !== 'hidden';
                
                if (isVisible) visibleNodes++;
                
                // Check for highlighting
                if (el.classList.contains('highlighted') || el.classList.contains('selected')) {{
                    highlightedNodes++;
                }}
                
                // Check for text match
                const textEl = el.querySelector('text');
                if (textEl && textEl.textContent.toLowerCase().includes('{search_term.lower()}')) {{
                    matchingNodes++;
                }}
            }});
            
            return {{
                total_nodes: nodes.length,
                visible_nodes: visibleNodes,
                highlighted_nodes: highlightedNodes,
                matching_nodes: matchingNodes,
                search_term: '{search_term}'
            }};
            """
            
            safe_script = create_safe_script_context(script)
            result = await page.evaluate(safe_script)
            
            # Clear search
            await search_element.fill('')
            await page.keyboard.press('Enter')
            
            search_working = (
                result['matching_nodes'] > 0 or
                result['highlighted_nodes'] > 0 or
                result['visible_nodes'] < result['total_nodes']  # Some filtering occurred
            )
            
            return {
                'type': 'search_validation',
                'success': search_working,
                'search_available': True,
                'search_term': search_term,
                'results': result,
                'error': None if search_working else f"Search for '{search_term}' produced no results"
            }
            
        except Exception as e:
            logger.error(f"Search validation failed: {e}")
            return {
                'type': 'search_validation',
                'success': False,
                'search_available': False,
                'error': str(e)
            }
    
    async def validate_interactivity(self, page: Page) -> Dict[str, Any]:
        """
        Validate interactive features like hover, click, selection
        
        Args:
            page: Playwright page instance
            
        Returns:
            Dict containing interactivity validation results
        """
        try:
            await self.d3_handler.wait_for_d3_ready(page)
            
            # Find a node to test with
            node_selector = await page.evaluate("""
            const nodes = document.querySelectorAll('svg .node');
            return nodes.length > 0 ? 'svg .node' : null;
            """)
            
            if not node_selector:
                return {
                    'type': 'interactivity_validation',
                    'success': False,
                    'error': 'No nodes found for interaction testing'
                }
            
            # Test hover interaction
            hover_result = await self._test_hover_interaction(page, node_selector)
            
            # Test click interaction  
            click_result = await self._test_click_interaction(page, node_selector)
            
            # Test selection
            selection_result = await self.d3_handler.select_node(page, node_selector)
            
            interactivity_score = sum([
                hover_result.get('success', False),
                click_result.get('success', False),
                selection_result.get('success', False)
            ])
            
            return {
                'type': 'interactivity_validation',
                'success': interactivity_score >= 2,  # At least 2/3 interactions should work
                'hover_test': hover_result,
                'click_test': click_result,
                'selection_test': selection_result,
                'interactivity_score': f"{interactivity_score}/3",
                'error': None if interactivity_score >= 2 else "Insufficient interactivity"
            }
            
        except Exception as e:
            logger.error(f"Interactivity validation failed: {e}")
            return {
                'type': 'interactivity_validation',
                'success': False,
                'error': str(e)
            }
    
    async def _test_hover_interaction(self, page: Page, node_selector: str) -> Dict[str, Any]:
        """Test hover interaction on a node"""
        try:
            # Get initial state
            initial_state = await page.evaluate(f"""
            const node = document.querySelector('{node_selector}');
            const style = node ? window.getComputedStyle(node) : null;
            return style ? {{
                opacity: style.opacity,
                transform: style.transform,
                cursor: style.cursor
            }} : null;
            """)
            
            # Hover over node
            await page.hover(node_selector)
            await page.wait_for_timeout(500)  # Wait for hover effects
            
            # Check for changes
            hover_state = await page.evaluate(f"""
            const node = document.querySelector('{node_selector}');
            const style = node ? window.getComputedStyle(node) : null;
            return style ? {{
                opacity: style.opacity,
                transform: style.transform,
                cursor: style.cursor
            }} : null;
            """)
            
            # Detect changes
            changes_detected = (
                initial_state and hover_state and (
                    initial_state['opacity'] != hover_state['opacity'] or
                    initial_state['transform'] != hover_state['transform'] or
                    initial_state['cursor'] != hover_state['cursor']
                )
            )
            
            return {
                'success': changes_detected,
                'initial_state': initial_state,
                'hover_state': hover_state,
                'changes_detected': changes_detected
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def _test_click_interaction(self, page: Page, node_selector: str) -> Dict[str, Any]:
        """Test click interaction on a node"""
        try:
            # Set up console listener for click events
            console_logs = []
            page.on('console', lambda msg: console_logs.append(msg.text))
            
            # Click on node
            await page.click(node_selector)
            await page.wait_for_timeout(500)  # Wait for click effects
            
            # Check for visual changes or console events
            click_effects = await page.evaluate(f"""
            const node = document.querySelector('{node_selector}');
            return {{
                has_selected_class: node ? node.classList.contains('selected') : false,
                has_active_class: node ? node.classList.contains('active') : false,
                has_clicked_class: node ? node.classList.contains('clicked') : false
            }};
            """)
            
            click_detected = (
                any('click' in log.lower() for log in console_logs[-5:]) or  # Recent console activity
                any(click_effects.values())  # Visual state changes
            )
            
            return {
                'success': click_detected,
                'click_effects': click_effects,
                'console_activity': len(console_logs) > 0
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _identify_rendering_issues(self, render_data: Dict) -> List[str]:
        """Identify specific rendering issues"""
        issues = []
        
        if not render_data['svg_present']:
            issues.append("SVG element not found")
        
        if render_data['node_count'] < self.expected_min_nodes:
            issues.append(f"Too few nodes ({render_data['node_count']} < {self.expected_min_nodes})")
        
        if not render_data['has_content']:
            issues.append("No text content or cards found")
        
        if render_data['svg_dimensions']:
            dims = render_data['svg_dimensions']
            if dims['width'] < 100 or dims['height'] < 100:
                issues.append("SVG dimensions too small")
        
        if render_data['link_count'] < self.expected_min_connections:
            issues.append(f"Too few connections ({render_data['link_count']} < {self.expected_min_connections})")
        
        return issues
    
    async def comprehensive_validation(self, page: Page) -> Dict[str, Any]:
        """
        Run all validation tests and provide comprehensive results
        
        Args:
            page: Playwright page instance
            
        Returns:
            Dict containing all validation results
        """
        logger.info("Starting comprehensive CLAUDETECHMAP validation")
        
        validation_results = {
            'timestamp': time.time(),
            'url': page.url,
            'tests': {},
            'overall_success': False,
            'coverage_percentage': 0,
            'critical_issues': [],
            'recommendations': []
        }
        
        # Run all validation tests
        tests = [
            ('position_fix', self.validate_position_fix),
            ('tech_tree_rendering', self.validate_tech_tree_rendering),
            ('connections', self.validate_connections),
            ('clustering', self.validate_clustering),
            ('search_filter', self.validate_search_filter),
            ('interactivity', self.validate_interactivity)
        ]
        
        successful_tests = 0
        
        for test_name, test_func in tests:
            try:
                logger.info(f"Running {test_name} validation")
                result = await test_func(page)
                validation_results['tests'][test_name] = result
                
                if result.get('success', False):
                    successful_tests += 1
                else:
                    validation_results['critical_issues'].append(
                        f"{test_name}: {result.get('error', 'Unknown error')}"
                    )
                    
            except Exception as e:
                logger.error(f"Validation test {test_name} failed: {e}")
                validation_results['tests'][test_name] = {
                    'success': False,
                    'error': str(e)
                }
                validation_results['critical_issues'].append(f"{test_name}: {str(e)}")
        
        # Calculate overall success and coverage
        total_tests = len(tests)
        validation_results['coverage_percentage'] = (successful_tests / total_tests) * 100
        validation_results['overall_success'] = successful_tests >= (total_tests * 0.8)  # 80% pass rate
        
        # Generate recommendations
        validation_results['recommendations'] = self._generate_recommendations(validation_results)
        
        logger.info(f"CLAUDETECHMAP validation completed: {successful_tests}/{total_tests} tests passed")
        
        return validation_results
    
    def _generate_recommendations(self, results: Dict) -> List[str]:
        """Generate recommendations based on validation results"""
        recommendations = []
        
        for test_name, result in results['tests'].items():
            if not result.get('success', False):
                if test_name == 'position_fix':
                    recommendations.append("Critical: Fix node positioning - nodes are stuck at origin (0,0)")
                elif test_name == 'tech_tree_rendering':
                    recommendations.append("Improve tech tree rendering - ensure SVG and content are properly displayed")
                elif test_name == 'connections':
                    recommendations.append("Add or fix connection lines between related tech nodes")
                elif test_name == 'clustering':
                    recommendations.append("Improve node layout algorithm for better visual clustering")
                elif test_name == 'search_filter':
                    recommendations.append("Implement or fix search/filter functionality")
                elif test_name == 'interactivity':
                    recommendations.append("Enhance interactive features (hover, click, selection)")
        
        if results['coverage_percentage'] < 80:
            recommendations.append(f"Overall feature coverage is low ({results['coverage_percentage']:.1f}%) - focus on critical fixes")
        
        return recommendations