"""
CLAUDETECHMAP Test Automation Framework Analysis and Enhancement
================================================================

This module provides comprehensive analysis and recommendations for testing
CLAUDETECHMAP D3.js-based tech tree visualization.

Author: Test Automation Engineer
Version: 4.2 Enhanced for D3.js
"""

import asyncio
import json
import time
from typing import Dict, List, Any, Optional, Tuple
from playwright.async_api import Page, Browser, ElementHandle
import math


class ClaudeTechMapTestAnalyzer:
    """Enhanced test automation framework for CLAUDETECHMAP D3.js testing"""
    
    def __init__(self):
        self.test_results = []
        self.performance_metrics = {}
        self.d3_state_cache = {}
        
    # =================================================================
    # ANALYSIS: Missing Interaction Types for CLAUDETECHMAP
    # =================================================================
    
    MISSING_INTERACTION_TYPES = {
        "d3_node_drag": "Space+drag functionality for node movement",
        "d3_node_pin": "Node pinning and unpinning operations", 
        "d3_zoom": "Zoom controls with wheel/gesture support",
        "d3_pan": "Pan operations with smooth transitions",
        "d3_multi_select": "Multi-node selection with Ctrl+click",
        "d3_force_simulation": "Force-directed layout testing",
        "d3_node_cluster": "Node clustering behavior validation",
        "visual_element_check": "Visual validation of D3 elements",
        "animation_wait": "Wait for D3 animations to complete",
        "svg_coordinate_validation": "SVG coordinate system testing",
        "performance_benchmark": "D3.js performance metrics",
        "websocket_state_sync": "WebSocket state synchronization"
    }
    
    # =================================================================
    # ENHANCED INTERACTION METHODS
    # =================================================================
    
    async def execute_d3_interaction(self, page: Page, interaction: Dict, index: int) -> Dict:
        """Enhanced interaction executor with D3.js-specific support"""
        interaction_type = interaction.get('type', 'unknown')
        result = {
            'index': index,
            'type': interaction_type,
            'timestamp': time.time(),
            'passed': None,
            'details': {},
            'd3_state': {}
        }
        
        try:
            # Enhanced interaction routing
            if interaction_type == 'd3_node_drag':
                result = await self._execute_d3_node_drag(page, interaction, result)
            elif interaction_type == 'd3_node_pin':
                result = await self._execute_d3_node_pin(page, interaction, result)
            elif interaction_type == 'd3_zoom':
                result = await self._execute_d3_zoom(page, interaction, result)
            elif interaction_type == 'd3_pan':
                result = await self._execute_d3_pan(page, interaction, result)
            elif interaction_type == 'd3_multi_select':
                result = await self._execute_d3_multi_select(page, interaction, result)
            elif interaction_type == 'visual_element_check':
                result = await self._execute_visual_validation(page, interaction, result)
            elif interaction_type == 'animation_wait':
                result = await self._execute_animation_wait(page, interaction, result)
            elif interaction_type == 'performance_benchmark':
                result = await self._execute_performance_benchmark(page, interaction, result)
            elif interaction_type == 'execute':
                result = await self._execute_enhanced_script(page, interaction, result)
            else:
                # Fallback to original implementation
                result = await self._execute_basic_interaction(page, interaction, result)
                
        except Exception as e:
            result['passed'] = False
            result['error'] = str(e)
            result['details']['exception'] = type(e).__name__
            
        return result
    
    # =================================================================
    # D3.JS-SPECIFIC INTERACTION IMPLEMENTATIONS
    # =================================================================
    
    async def _execute_d3_node_drag(self, page: Page, interaction: Dict, result: Dict) -> Dict:
        """Execute Space+drag functionality for D3.js node movement"""
        node_selector = interaction.get('node_selector', '.node')
        start_pos = interaction.get('start_position', {'x': 0, 'y': 0})
        end_pos = interaction.get('end_position', {'x': 100, 'y': 100})
        
        # Pre-drag state capture
        pre_state = await page.evaluate("""
            () => {
                const nodes = d3.selectAll('.node').data();
                return nodes.map(d => ({
                    id: d.id,
                    x: d.x,
                    y: d.y,
                    fx: d.fx,
                    fy: d.fy
                }));
            }
        """)
        
        # Execute drag sequence
        await page.keyboard.down(' ')  # Space key down
        
        # Find and drag the target node
        drag_script = f"""
            () => {{
                const targetNode = d3.select('{node_selector}');
                if (targetNode.empty()) return false;
                
                const nodeData = targetNode.datum();
                const startX = {start_pos['x']};
                const startY = {start_pos['y']};
                const endX = {end_pos['x']};
                const endY = {end_pos['y']};
                
                // Simulate drag behavior
                targetNode.call(d3.drag()
                    .on("start", function(event, d) {{
                        d.fx = d.x;
                        d.fy = d.y;
                    }})
                    .on("drag", function(event, d) {{
                        d.fx = endX;
                        d.fy = endY;
                    }})
                    .on("end", function(event, d) {{
                        // Pin the node at new position
                        d.fx = endX;
                        d.fy = endY;
                    }})
                );
                
                return true;
            }}
        """
        
        drag_result = await page.evaluate(drag_script)
        await page.keyboard.up(' ')  # Space key up
        
        # Post-drag state validation
        await asyncio.sleep(0.5)  # Allow for animation
        post_state = await page.evaluate("""
            () => {
                const nodes = d3.selectAll('.node').data();
                return nodes.map(d => ({
                    id: d.id,
                    x: d.x,
                    y: d.y,
                    fx: d.fx,
                    fy: d.fy
                }));
            }
        """)
        
        # Validate movement
        position_changed = self._validate_position_change(pre_state, post_state, end_pos)
        
        result['passed'] = drag_result and position_changed
        result['details'] = {
            'pre_state': pre_state,
            'post_state': post_state,
            'position_changed': position_changed,
            'target_position': end_pos
        }
        
        return result
    
    async def _execute_d3_node_pin(self, page: Page, interaction: Dict, result: Dict) -> Dict:
        """Execute node pinning and unpinning operations"""
        node_id = interaction.get('node_id', '')
        pin_action = interaction.get('action', 'pin')  # 'pin' or 'unpin'
        
        pin_script = f"""
            () => {{
                const node = d3.selectAll('.node').filter(d => d.id === '{node_id}');
                if (node.empty()) return false;
                
                const nodeData = node.datum();
                if ('{pin_action}' === 'pin') {{
                    nodeData.fx = nodeData.x;
                    nodeData.fy = nodeData.y;
                    node.classed('pinned', true);
                }} else {{
                    nodeData.fx = null;
                    nodeData.fy = null;
                    node.classed('pinned', false);
                }}
                
                // Restart simulation to apply changes
                if (window.simulation) {{
                    window.simulation.alpha(0.3).restart();
                }}
                
                return {{
                    pinned: nodeData.fx !== null,
                    position: {{ x: nodeData.x, y: nodeData.y }}
                }};
            }}
        """
        
        pin_result = await page.evaluate(pin_script)
        
        # Validate pinning state
        expected_pinned = pin_action === 'pin'
        actual_pinned = pin_result.get('pinned', False) if pin_result else False
        
        result['passed'] = pin_result and (actual_pinned == expected_pinned)
        result['details'] = {
            'node_id': node_id,
            'action': pin_action,
            'expected_pinned': expected_pinned,
            'actual_pinned': actual_pinned,
            'position': pin_result.get('position') if pin_result else None
        }
        
        return result
    
    async def _execute_d3_zoom(self, page: Page, interaction: Dict, result: Dict) -> Dict:
        """Execute zoom controls with validation"""
        zoom_factor = interaction.get('zoom_factor', 1.5)
        zoom_center = interaction.get('center', {'x': 400, 'y': 300})
        
        # Capture initial zoom state
        initial_transform = await page.evaluate("""
            () => {
                const svg = d3.select('svg');
                const transform = d3.zoomTransform(svg.node());
                return { k: transform.k, x: transform.x, y: transform.y };
            }
        """)
        
        # Execute zoom operation
        zoom_script = f"""
            () => {{
                const svg = d3.select('svg');
                const zoom = d3.zoom();
                
                // Apply zoom transformation
                svg.transition()
                   .duration(300)
                   .call(zoom.scaleTo, {zoom_factor});
                   
                return true;
            }}
        """
        
        zoom_result = await page.evaluate(zoom_script)
        
        # Wait for zoom animation
        await asyncio.sleep(0.4)
        
        # Validate zoom state
        final_transform = await page.evaluate("""
            () => {
                const svg = d3.select('svg');
                const transform = d3.zoomTransform(svg.node());
                return { k: transform.k, x: transform.x, y: transform.y };
            }
        """)
        
        zoom_applied = abs(final_transform['k'] - zoom_factor) < 0.1
        
        result['passed'] = zoom_result and zoom_applied
        result['details'] = {
            'initial_transform': initial_transform,
            'final_transform': final_transform,
            'target_zoom': zoom_factor,
            'zoom_applied': zoom_applied
        }
        
        return result
    
    async def _execute_visual_validation(self, page: Page, interaction: Dict, result: Dict) -> Dict:
        """Execute visual validation of D3 elements"""
        validation_checks = interaction.get('checks', [])
        
        validation_results = {}
        
        for check in validation_checks:
            check_type = check.get('type')
            
            if check_type == 'node_positions':
                # Validate nodes are not stuck at 0,0
                positions_valid = await page.evaluate("""
                    () => {
                        const nodes = d3.selectAll('.node').data();
                        const zeroNodes = nodes.filter(d => d.x === 0 && d.y === 0);
                        return {
                            total_nodes: nodes.length,
                            zero_position_nodes: zeroNodes.length,
                            valid: zeroNodes.length === 0
                        };
                    }
                """)
                validation_results['node_positions'] = positions_valid
                
            elif check_type == 'connection_lines':
                # Validate connection lines between nodes
                connections_valid = await page.evaluate("""
                    () => {
                        const links = d3.selectAll('.link');
                        const visibleLinks = links.filter(function() {
                            return this.style.display !== 'none';
                        });
                        return {
                            total_links: links.size(),
                            visible_links: visibleLinks.size(),
                            valid: visibleLinks.size() > 0
                        };
                    }
                """)
                validation_results['connection_lines'] = connections_valid
                
            elif check_type == 'tech_tree_cards':
                # Validate tech tree card rendering
                cards_valid = await page.evaluate("""
                    () => {
                        const cards = d3.selectAll('.tech-card');
                        const renderedCards = cards.filter(function() {
                            const rect = this.getBoundingClientRect();
                            return rect.width > 0 && rect.height > 0;
                        });
                        return {
                            total_cards: cards.size(),
                            rendered_cards: renderedCards.size(),
                            valid: renderedCards.size() === cards.size()
                        };
                    }
                """)
                validation_results['tech_tree_cards'] = cards_valid
        
        # Determine overall validation result
        all_valid = all(check.get('valid', False) for check in validation_results.values())
        
        result['passed'] = all_valid
        result['details'] = validation_results
        
        return result
    
    async def _execute_animation_wait(self, page: Page, interaction: Dict, result: Dict) -> Dict:
        """Wait for D3 animations to complete"""
        max_wait = interaction.get('max_wait_ms', 5000)
        animation_selector = interaction.get('selector', 'svg')
        
        wait_script = f"""
            () => {{
                return new Promise((resolve) => {{
                    let checkCount = 0;
                    const maxChecks = {max_wait // 100};
                    
                    function checkAnimations() {{
                        const elements = d3.selectAll('{animation_selector}').selectAll('*');
                        let animating = false;
                        
                        elements.each(function() {{
                            const transitions = d3.active(this);
                            if (transitions) {{
                                animating = true;
                            }}
                        }});
                        
                        if (!animating || checkCount >= maxChecks) {{
                            resolve({{
                                completed: !animating,
                                wait_time: checkCount * 100,
                                timeout: checkCount >= maxChecks
                            }});
                        }} else {{
                            checkCount++;
                            setTimeout(checkAnimations, 100);
                        }}
                    }}
                    
                    checkAnimations();
                }});
            }}
        """
        
        animation_result = await page.evaluate(wait_script)
        
        result['passed'] = animation_result.get('completed', False)
        result['details'] = animation_result
        
        return result
    
    async def _execute_performance_benchmark(self, page: Page, interaction: Dict, result: Dict) -> Dict:
        """Execute performance benchmarking for D3.js operations"""
        benchmark_type = interaction.get('benchmark_type', 'render_time')
        
        if benchmark_type == 'render_time':
            # Measure initial render time
            render_metrics = await page.evaluate("""
                () => {
                    const startTime = performance.now();
                    
                    // Force re-render
                    const svg = d3.select('svg');
                    const nodes = svg.selectAll('.node');
                    const links = svg.selectAll('.link');
                    
                    // Simulate layout calculation
                    if (window.simulation) {
                        window.simulation.alpha(1).restart();
                    }
                    
                    const endTime = performance.now();
                    
                    return {
                        render_time: endTime - startTime,
                        node_count: nodes.size(),
                        link_count: links.size(),
                        fps: Math.round(1000 / (endTime - startTime))
                    };
                }
            """)
            
            # Performance thresholds
            render_time_threshold = interaction.get('max_render_time', 100)  # ms
            fps_threshold = interaction.get('min_fps', 30)
            
            performance_passed = (
                render_metrics.get('render_time', 999) < render_time_threshold and
                render_metrics.get('fps', 0) >= fps_threshold
            )
            
            result['passed'] = performance_passed
            result['details'] = render_metrics
            
        return result
    
    # =================================================================
    # ENHANCED SCRIPT EXECUTION WITH D3.JS VALIDATION
    # =================================================================
    
    async def _execute_enhanced_script(self, page: Page, interaction: Dict, result: Dict) -> Dict:
        """Enhanced script execution with improved D3.js validation"""
        script = interaction.get('script', '')
        validation_type = interaction.get('validation', 'boolean')
        
        # Enhanced script execution with D3 context
        enhanced_script = f"""
            () => {{
                // Provide D3.js helper functions
                window.d3TestHelpers = {{
                    findNode: (id) => d3.selectAll('.node').filter(d => d.id === id),
                    getNodePosition: (id) => {{
                        const node = d3.selectAll('.node').filter(d => d.id === id);
                        return node.empty() ? null : node.datum();
                    }},
                    isSimulationRunning: () => {{
                        return window.simulation && window.simulation.alpha() > 0;
                    }},
                    waitForSimulation: () => {{
                        return new Promise(resolve => {{
                            if (!window.simulation) resolve(true);
                            const check = () => {{
                                if (window.simulation.alpha() <= 0.005) {{
                                    resolve(true);
                                }} else {{
                                    setTimeout(check, 50);
                                }}
                            }};
                            check();
                        }});
                    }}
                }};
                
                // Execute the actual script
                try {{
                    const scriptResult = (() => {{ {script} }})();
                    return {{
                        success: true,
                        result: scriptResult,
                        type: typeof scriptResult
                    }};
                }} catch (error) {{
                    return {{
                        success: false,
                        error: error.message,
                        stack: error.stack
                    }};
                }}
            }}
        """
        
        script_result = await page.evaluate(enhanced_script)
        
        # Enhanced validation logic
        if validation_type == 'boolean':
            if script_result.get('success'):
                script_value = script_result.get('result')
                if script_value is False:
                    result['passed'] = False
                elif script_value is True:
                    result['passed'] = True
                else:
                    # For non-boolean results, consider truthy/falsy
                    result['passed'] = bool(script_value)
            else:
                result['passed'] = False
                
        elif validation_type == 'position_check':
            # Validate node position changes
            if script_result.get('success'):
                position_data = script_result.get('result')
                if isinstance(position_data, dict) and 'x' in position_data and 'y' in position_data:
                    # Check if position is not at origin (0,0)
                    result['passed'] = position_data['x'] != 0 or position_data['y'] != 0
                else:
                    result['passed'] = False
            else:
                result['passed'] = False
                
        elif validation_type == 'count_check':
            # Validate element counts
            if script_result.get('success'):
                count = script_result.get('result', 0)
                expected_count = interaction.get('expected_count', 1)
                result['passed'] = count >= expected_count
            else:
                result['passed'] = False
        
        result['details'] = script_result
        return result
    
    # =================================================================
    # VALIDATION HELPERS
    # =================================================================
    
    def _validate_position_change(self, pre_state: List, post_state: List, target_pos: Dict) -> bool:
        """Validate that node positions changed as expected"""
        if not pre_state or not post_state:
            return False
            
        # Find the moved node (assumes first node for simplicity)
        if len(post_state) > 0:
            post_node = post_state[0]
            tolerance = 10  # pixels
            
            x_diff = abs(post_node.get('x', 0) - target_pos['x'])
            y_diff = abs(post_node.get('y', 0) - target_pos['y'])
            
            return x_diff <= tolerance and y_diff <= tolerance
            
        return False
    
    # =================================================================
    # TEST SCENARIO DEFINITIONS
    # =================================================================
    
    def get_claudetechmap_test_scenarios(self) -> List[Dict]:
        """Comprehensive test scenarios for CLAUDETECHMAP"""
        return [
            {
                "name": "Node Drag and Drop",
                "url": "http://10.0.0.24:4004/tech-tree-from-working-latest.html",
                "type": "full_interaction",
                "interactions": [
                    {"type": "animation_wait", "max_wait_ms": 3000},
                    {"type": "execute", "script": "return d3TestHelpers.findNode('Fortescue').size() > 0", "validation": "boolean"},
                    {"type": "d3_node_drag", "node_selector": ".node", "start_position": {"x": 200, "y": 200}, "end_position": {"x": 400, "y": 300}},
                    {"type": "execute", "script": "return d3TestHelpers.getNodePosition('Fortescue')", "validation": "position_check"},
                    {"type": "visual_element_check", "checks": [{"type": "node_positions"}]}
                ]
            },
            {
                "name": "Node Pinning Operations",
                "url": "http://10.0.0.24:4004/tech-tree-from-working-latest.html",
                "type": "full_interaction",
                "interactions": [
                    {"type": "animation_wait", "max_wait_ms": 3000},
                    {"type": "d3_node_pin", "node_id": "Fortescue", "action": "pin"},
                    {"type": "execute", "script": "return d3.selectAll('.node.pinned').size()", "validation": "count_check", "expected_count": 1},
                    {"type": "d3_node_pin", "node_id": "Fortescue", "action": "unpin"},
                    {"type": "execute", "script": "return d3.selectAll('.node.pinned').size()", "validation": "count_check", "expected_count": 0}
                ]
            },
            {
                "name": "Zoom and Pan Controls",
                "url": "http://10.0.0.24:4004/tech-tree-from-working-latest.html",
                "type": "full_interaction",
                "interactions": [
                    {"type": "animation_wait", "max_wait_ms": 3000},
                    {"type": "d3_zoom", "zoom_factor": 2.0},
                    {"type": "execute", "script": "return d3.zoomTransform(d3.select('svg').node()).k", "validation": "boolean"},
                    {"type": "d3_pan", "delta": {"x": 100, "y": 50}},
                    {"type": "performance_benchmark", "benchmark_type": "render_time", "max_render_time": 100}
                ]
            },
            {
                "name": "Visual Element Validation",
                "url": "http://10.0.0.24:4004/tech-tree-from-working-latest.html",
                "type": "full_interaction",
                "interactions": [
                    {"type": "animation_wait", "max_wait_ms": 3000},
                    {"type": "visual_element_check", "checks": [
                        {"type": "node_positions"},
                        {"type": "connection_lines"},
                        {"type": "tech_tree_cards"}
                    ]},
                    {"type": "execute", "script": "return d3.selectAll('.node').size() > 0", "validation": "boolean"}
                ]
            }
        ]


# =================================================================
# RECOMMENDATIONS SUMMARY
# =================================================================

class TestImprovementRecommendations:
    """Comprehensive recommendations for CLAUDETECHMAP testing"""
    
    @staticmethod
    def get_missing_interaction_types() -> Dict[str, str]:
        """List of missing interaction types needed for CLAUDETECHMAP"""
        return {
            "d3_node_drag": "Space+drag functionality with proper coordinate handling",
            "d3_node_pin": "Pin/unpin operations with state validation",
            "d3_zoom": "Zoom controls with smooth transitions",
            "d3_pan": "Pan operations with boundary checking", 
            "d3_multi_select": "Multi-node selection with modifier keys",
            "d3_force_simulation": "Force-directed layout control and validation",
            "visual_element_check": "Comprehensive visual validation framework",
            "animation_wait": "Smart waiting for D3 animations and transitions",
            "performance_benchmark": "D3.js-specific performance metrics",
            "svg_coordinate_validation": "SVG coordinate system testing",
            "websocket_state_sync": "WebSocket communication validation"
        }
    
    @staticmethod
    def get_pass_fail_improvements() -> List[str]:
        """Improvements needed for pass/fail detection"""
        return [
            "Position tolerance validation (±10 pixels)",
            "Animation completion detection",
            "Visual state comparison using screenshots",
            "SVG element attribute validation",
            "D3.js data binding verification",
            "Force simulation convergence checking",
            "Performance threshold validation",
            "Error state detection from console logs",
            "WebSocket message validation",
            "Node clustering algorithm validation"
        ]
    
    @staticmethod
    def get_validation_methods() -> List[str]:
        """Additional validation methods needed"""
        return [
            "D3.js data integrity checks",
            "SVG rendering validation",
            "Node relationship verification",
            "Tech tree structure validation",
            "Search functionality testing",
            "Filter operation validation",
            "State persistence checks",
            "Cross-browser compatibility",
            "Responsive design validation",
            "Accessibility compliance testing"
        ]
    
    @staticmethod
    def get_unsupported_scenarios() -> List[str]:
        """Test scenarios not currently supported"""
        return [
            "Complex multi-node drag operations",
            "Keyboard navigation through tech tree",
            "Touch gesture support for mobile",
            "Dynamic node addition/removal",
            "Real-time collaboration testing",
            "Large dataset performance testing",
            "Memory leak detection",
            "WebGL fallback testing",
            "Offline mode validation",
            "Progressive enhancement testing"
        ]
    
    @staticmethod
    def get_code_additions() -> Dict[str, List[str]]:
        """Specific code additions needed"""
        return {
            "interaction_handlers": [
                "D3.js-aware drag and drop implementation",
                "SVG coordinate system handling",
                "Animation state management",
                "Performance monitoring integration"
            ],
            "validation_framework": [
                "Visual diff comparison engine",
                "D3.js state inspection utilities",
                "Screenshot-based validation",
                "Performance metrics collection"
            ],
            "test_utilities": [
                "D3.js helper function library",
                "SVG element query methods",
                "Animation timing utilities",
                "State persistence validators"
            ],
            "integration_points": [
                "Enhanced WebSocket monitoring",
                "Improved Samba share integration",
                "Advanced screenshot capabilities",
                "Console log analysis for D3.js"
            ]
        }


if __name__ == "__main__":
    print("CLAUDETECHMAP Test Automation Analysis Complete")
    print("="*60)
    
    analyzer = ClaudeTechMapTestAnalyzer()
    recommendations = TestImprovementRecommendations()
    
    print("\n1. MISSING INTERACTION TYPES:")
    for interaction_type, description in recommendations.get_missing_interaction_types().items():
        print(f"   - {interaction_type}: {description}")
    
    print("\n2. PASS/FAIL DETECTION IMPROVEMENTS:")
    for improvement in recommendations.get_pass_fail_improvements():
        print(f"   - {improvement}")
    
    print("\n3. ADDITIONAL VALIDATION METHODS:")
    for method in recommendations.get_validation_methods():
        print(f"   - {method}")
    
    print("\n4. UNSUPPORTED TEST SCENARIOS:")
    for scenario in recommendations.get_unsupported_scenarios():
        print(f"   - {scenario}")
    
    print("\n5. CODE ADDITIONS NEEDED:")
    for category, additions in recommendations.get_code_additions().items():
        print(f"\n   {category.upper()}:")
        for addition in additions:
            print(f"     - {addition}")
    
    print(f"\n6. SAMPLE TEST SCENARIOS:")
    scenarios = analyzer.get_claudetechmap_test_scenarios()
    for i, scenario in enumerate(scenarios, 1):
        print(f"   {i}. {scenario['name']} ({len(scenario['interactions'])} interactions)")