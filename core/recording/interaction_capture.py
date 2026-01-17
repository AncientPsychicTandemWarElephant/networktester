"""
WINTESTLAB Interaction Capture System
Captures and processes user interactions for test recording
"""

import json
import time
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path
import asyncio

class InteractionProcessor:
    """
    Processes raw interaction data from the JavaScript recorder
    and converts it into actionable test steps
    """
    
    def __init__(self):
        self.interaction_patterns = {
            'drag_card': {
                'sequence': ['mousedown', 'drag', 'mouseup'],
                'conditions': lambda interactions: self._is_card_drag(interactions),
                'action_type': 'drag_element'
            },
            'pin_toggle': {
                'sequence': ['keydown:Space', 'click'],
                'conditions': lambda interactions: self._is_pin_toggle(interactions),
                'action_type': 'pin_card'
            },
            'multi_select': {
                'sequence': ['keydown:Control', 'click', 'click'],
                'conditions': lambda interactions: self._is_multi_select(interactions),
                'action_type': 'multi_select'
            },
            'form_input': {
                'sequence': ['click', 'input'],
                'conditions': lambda interactions: self._is_form_input(interactions),
                'action_type': 'fill_form'
            }
        }
    
    def process_recording(self, recording_data: Dict) -> Dict:
        """
        Process raw recording data into structured test steps
        """
        interactions = recording_data.get('interactions', [])
        assertions = recording_data.get('assertions', [])
        
        # Group interactions into logical actions
        logical_actions = self._group_interactions(interactions)
        
        # Convert to test steps
        test_steps = self._convert_to_test_steps(logical_actions)
        
        # Add assertions
        test_steps.extend(self._process_assertions(assertions))
        
        # Generate test metadata
        metadata = self._generate_metadata(recording_data)
        
        return {
            'metadata': metadata,
            'test_steps': test_steps,
            'original_interactions': interactions,
            'processing_info': {
                'total_interactions': len(interactions),
                'logical_actions': len(logical_actions),
                'test_steps': len(test_steps),
                'processed_at': datetime.now().isoformat()
            }
        }
    
    def _group_interactions(self, interactions: List[Dict]) -> List[Dict]:
        """
        Group related interactions into logical actions
        """
        logical_actions = []
        i = 0
        
        while i < len(interactions):
            interaction = interactions[i]
            
            # Try to match against known patterns
            matched_pattern = None
            pattern_length = 1
            
            for pattern_name, pattern in self.interaction_patterns.items():
                if self._matches_pattern(interactions[i:], pattern):
                    matched_pattern = pattern_name
                    pattern_length = len(pattern['sequence'])
                    break
            
            if matched_pattern:
                # Group the matching interactions
                grouped_interactions = interactions[i:i+pattern_length]
                action = {
                    'type': 'compound_action',
                    'pattern': matched_pattern,
                    'action_type': self.interaction_patterns[matched_pattern]['action_type'],
                    'interactions': grouped_interactions,
                    'timestamp': interaction['timestamp']
                }
                logical_actions.append(action)
                i += pattern_length
            else:
                # Single interaction
                action = {
                    'type': 'single_action',
                    'action_type': self._infer_action_type(interaction),
                    'interactions': [interaction],
                    'timestamp': interaction['timestamp']
                }
                logical_actions.append(action)
                i += 1
        
        return logical_actions
    
    def _matches_pattern(self, interactions: List[Dict], pattern: Dict) -> bool:
        """
        Check if a sequence of interactions matches a known pattern
        """
        sequence = pattern['sequence']
        
        if len(interactions) < len(sequence):
            return False
        
        # Check if the interaction types match the pattern
        for i, expected in enumerate(sequence):
            if i >= len(interactions):
                return False
            
            interaction = interactions[i]
            
            if ':' in expected:
                # Specific key or modifier
                event_type, detail = expected.split(':')
                if interaction['type'] != event_type:
                    return False
                if event_type == 'keydown' and interaction.get('key') != detail:
                    return False
            else:
                # Just event type
                if interaction['type'] != expected:
                    return False
        
        # Check custom conditions if any
        if 'conditions' in pattern:
            return pattern['conditions'](interactions[:len(sequence)])
        
        return True
    
    def _is_card_drag(self, interactions: List[Dict]) -> bool:
        """Check if interactions represent a card drag operation"""
        if len(interactions) < 3:
            return False
        
        # Look for drag with meaningful distance
        drag_interaction = next((i for i in interactions if i['type'] == 'drag'), None)
        if not drag_interaction:
            return False
        
        return drag_interaction.get('distance', 0) > 20
    
    def _is_pin_toggle(self, interactions: List[Dict]) -> bool:
        """Check if interactions represent a pin toggle (Space + click pattern)"""
        if len(interactions) < 2:
            return False
        
        # Look for Space key followed by click on same element
        space_interaction = next((i for i in interactions if i['type'] == 'keydown' and i.get('key') == ' '), None)
        click_interaction = next((i for i in interactions if i['type'] == 'click'), None)
        
        if not (space_interaction and click_interaction):
            return False
        
        # Check if they target the same or related elements
        space_element = space_interaction.get('element', {})
        click_element = click_interaction.get('element', {})
        
        return self._elements_match(space_element, click_element)
    
    def _is_multi_select(self, interactions: List[Dict]) -> bool:
        """Check if interactions represent multi-selection"""
        ctrl_clicks = [i for i in interactions if i['type'] == 'click' and i.get('modifiers', {}).get('ctrl')]
        return len(ctrl_clicks) >= 2
    
    def _is_form_input(self, interactions: List[Dict]) -> bool:
        """Check if interactions represent form input"""
        has_input = any(i['type'] == 'input' for i in interactions)
        has_click = any(i['type'] == 'click' for i in interactions)
        return has_input and has_click
    
    def _elements_match(self, element1: Dict, element2: Dict) -> bool:
        """Check if two element selectors refer to the same element"""
        if not element1 or not element2:
            return False
        
        # Check primary selectors first
        if element1.get('primary') and element1.get('primary') == element2.get('primary'):
            return True
        
        # Check fallback selectors
        for fallback in ['fallback1', 'fallback2', 'fallback3']:
            if (element1.get(fallback) and element2.get(fallback) and 
                element1[fallback] == element2[fallback]):
                return True
        
        return False
    
    def _infer_action_type(self, interaction: Dict) -> str:
        """Infer the action type for a single interaction"""
        interaction_type = interaction['type']
        
        if interaction_type == 'click':
            return 'click_element'
        elif interaction_type == 'keydown':
            key = interaction.get('key', '')
            if key == 'Enter':
                return 'press_enter'
            elif key == 'Tab':
                return 'press_tab'
            elif key == ' ':
                return 'press_space'
            else:
                return 'press_key'
        elif interaction_type == 'input':
            return 'type_text'
        elif interaction_type == 'drag':
            return 'drag_element'
        elif interaction_type == 'scroll':
            return 'scroll_page'
        else:
            return 'unknown_action'
    
    def _convert_to_test_steps(self, logical_actions: List[Dict]) -> List[Dict]:
        """Convert logical actions to test steps"""
        test_steps = []
        
        for action in logical_actions:
            step = self._action_to_test_step(action)
            if step:
                test_steps.append(step)
        
        return test_steps
    
    def _action_to_test_step(self, action: Dict) -> Optional[Dict]:
        """Convert a single logical action to a test step"""
        action_type = action['action_type']
        interactions = action['interactions']
        
        if action_type == 'drag_element':
            return self._create_drag_step(interactions)
        elif action_type == 'pin_card':
            return self._create_pin_step(interactions)
        elif action_type == 'multi_select':
            return self._create_multi_select_step(interactions)
        elif action_type == 'fill_form':
            return self._create_form_fill_step(interactions)
        elif action_type == 'click_element':
            return self._create_click_step(interactions[0])
        elif action_type == 'type_text':
            return self._create_type_step(interactions[0])
        elif action_type == 'scroll_page':
            return self._create_scroll_step(interactions[0])
        else:
            return None
    
    def _create_drag_step(self, interactions: List[Dict]) -> Dict:
        """Create a drag test step"""
        drag_interaction = next(i for i in interactions if i['type'] == 'drag')
        
        return {
            'type': 'drag',
            'timestamp': drag_interaction['timestamp'],
            'element': drag_interaction['element'],
            'from_position': drag_interaction['from'],
            'to_position': drag_interaction['to'],
            'distance': drag_interaction['distance'],
            'duration': drag_interaction.get('duration', 1000),
            'validation': {
                'expect': 'element_moved',
                'min_distance': max(20, drag_interaction['distance'] * 0.8)
            }
        }
    
    def _create_pin_step(self, interactions: List[Dict]) -> Dict:
        """Create a pin toggle test step"""
        click_interaction = next(i for i in interactions if i['type'] == 'click')
        
        return {
            'type': 'pin_toggle',
            'timestamp': click_interaction['timestamp'],
            'element': click_interaction['element'],
            'method': 'space_click',
            'validation': {
                'expect': 'pin_state_changed',
                'visual_indicator': True
            }
        }
    
    def _create_multi_select_step(self, interactions: List[Dict]) -> Dict:
        """Create a multi-select test step"""
        ctrl_clicks = [i for i in interactions if i['type'] == 'click' and i.get('modifiers', {}).get('ctrl')]
        
        return {
            'type': 'multi_select',
            'timestamp': ctrl_clicks[0]['timestamp'],
            'elements': [click['element'] for click in ctrl_clicks],
            'count': len(ctrl_clicks),
            'validation': {
                'expect': 'multiple_elements_selected',
                'count': len(ctrl_clicks)
            }
        }
    
    def _create_form_fill_step(self, interactions: List[Dict]) -> Dict:
        """Create a form fill test step"""
        input_interaction = next(i for i in interactions if i['type'] == 'input')
        
        return {
            'type': 'fill_input',
            'timestamp': input_interaction['timestamp'],
            'element': input_interaction['element'],
            'value': input_interaction['value'],
            'input_type': input_interaction.get('inputType', 'insertText'),
            'validation': {
                'expect': 'input_value_set',
                'value': input_interaction['value']
            }
        }
    
    def _create_click_step(self, interaction: Dict) -> Dict:
        """Create a click test step"""
        return {
            'type': 'click',
            'timestamp': interaction['timestamp'],
            'element': interaction['element'],
            'position': interaction['position'],
            'modifiers': interaction.get('modifiers', {}),
            'validation': {
                'expect': 'click_registered',
                'element': interaction['element']
            }
        }
    
    def _create_type_step(self, interaction: Dict) -> Dict:
        """Create a text input test step"""
        return {
            'type': 'type',
            'timestamp': interaction['timestamp'],
            'element': interaction['element'],
            'text': interaction['value'],
            'validation': {
                'expect': 'text_entered',
                'value': interaction['value']
            }
        }
    
    def _create_scroll_step(self, interaction: Dict) -> Dict:
        """Create a scroll test step"""
        return {
            'type': 'scroll',
            'timestamp': interaction['timestamp'],
            'element': interaction['element'],
            'position': {
                'x': interaction['scrollX'],
                'y': interaction['scrollY']
            },
            'validation': {
                'expect': 'page_scrolled',
                'position': {'x': interaction['scrollX'], 'y': interaction['scrollY']}
            }
        }
    
    def _process_assertions(self, assertions: List[Dict]) -> List[Dict]:
        """Convert assertions to test steps"""
        assertion_steps = []
        
        for assertion in assertions:
            step = {
                'type': 'assertion',
                'timestamp': assertion['timestamp'],
                'check': assertion['check'],
                'description': assertion['description'],
                'element': assertion.get('element'),
                'validation': {
                    'expect': assertion['check'],
                    'description': assertion['description']
                }
            }
            assertion_steps.append(step)
        
        return assertion_steps
    
    def _generate_metadata(self, recording_data: Dict) -> Dict:
        """Generate metadata for the test"""
        metadata = recording_data.get('metadata', {})
        
        return {
            'name': metadata.get('name', 'Recorded Test'),
            'description': f"Test recorded from {metadata.get('url', 'unknown page')}",
            'url': metadata.get('url'),
            'recorded_at': metadata.get('recorded'),
            'duration': metadata.get('duration'),
            'viewport': metadata.get('viewport'),
            'user_agent': metadata.get('userAgent'),
            'test_type': 'recorded_user_interaction',
            'replay_settings': {
                'speed': 1.0,
                'wait_for_elements': True,
                'take_screenshots': True,
                'validate_steps': True
            }
        }


class RecordingManager:
    """
    Manages recorded test files and provides playback coordination
    """
    
    def __init__(self, storage_path: str = "recordings"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(exist_ok=True)
        self.processor = InteractionProcessor()
    
    def save_recording(self, recording_data: Dict, test_name: str = None) -> str:
        """Save a processed recording to disk"""
        processed_test = self.processor.process_recording(recording_data)
        
        # Generate filename
        if not test_name:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            test_name = f"recorded_test_{timestamp}"
        
        # Clean filename
        safe_name = "".join(c for c in test_name if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_name = safe_name.replace(' ', '_')
        
        test_file = self.storage_path / f"{safe_name}.json"
        
        # Save processed test
        with open(test_file, 'w', encoding='utf-8') as f:
            json.dump(processed_test, f, indent=2, ensure_ascii=False)
        
        # Also save raw recording for debugging
        raw_file = self.storage_path / f"{safe_name}_raw.json"
        with open(raw_file, 'w', encoding='utf-8') as f:
            json.dump(recording_data, f, indent=2, ensure_ascii=False)
        
        return str(test_file)
    
    def load_recording(self, test_name: str) -> Dict:
        """Load a processed recording"""
        test_file = self.storage_path / f"{test_name}.json"
        
        if not test_file.exists():
            raise FileNotFoundError(f"Test recording not found: {test_file}")
        
        with open(test_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def list_recordings(self) -> List[Dict]:
        """List all available recordings with metadata"""
        recordings = []
        
        for test_file in self.storage_path.glob("*.json"):
            if test_file.name.endswith("_raw.json"):
                continue
            
            try:
                with open(test_file, 'r', encoding='utf-8') as f:
                    test_data = json.load(f)
                
                metadata = test_data.get('metadata', {})
                info = test_data.get('processing_info', {})
                
                recordings.append({
                    'name': test_file.stem,
                    'file_path': str(test_file),
                    'title': metadata.get('name', test_file.stem),
                    'url': metadata.get('url'),
                    'recorded_at': metadata.get('recorded_at'),
                    'duration': metadata.get('duration'),
                    'step_count': len(test_data.get('test_steps', [])),
                    'interaction_count': info.get('total_interactions', 0)
                })
            
            except Exception as e:
                print(f"Error reading {test_file}: {e}")
        
        return sorted(recordings, key=lambda x: x.get('recorded_at', ''), reverse=True)
    
    def delete_recording(self, test_name: str) -> bool:
        """Delete a recording and its raw data"""
        test_file = self.storage_path / f"{test_name}.json"
        raw_file = self.storage_path / f"{test_name}_raw.json"
        
        deleted = False
        
        if test_file.exists():
            test_file.unlink()
            deleted = True
        
        if raw_file.exists():
            raw_file.unlink()
            deleted = True
        
        return deleted
    
    async def validate_recording(self, test_name: str) -> Dict:
        """Validate a recording can be played back"""
        try:
            test_data = self.load_recording(test_name)
            
            validation_result = {
                'valid': True,
                'issues': [],
                'warnings': [],
                'metadata': test_data.get('metadata', {}),
                'step_count': len(test_data.get('test_steps', []))
            }
            
            # Check for required fields
            if not test_data.get('metadata', {}).get('url'):
                validation_result['issues'].append('No target URL specified')
            
            # Check test steps
            steps = test_data.get('test_steps', [])
            if not steps:
                validation_result['issues'].append('No test steps found')
            
            # Validate each step
            for i, step in enumerate(steps):
                if not step.get('type'):
                    validation_result['issues'].append(f'Step {i+1}: Missing step type')
                
                if step.get('type') != 'assertion' and not step.get('element'):
                    validation_result['warnings'].append(f'Step {i+1}: Missing element selector')
            
            validation_result['valid'] = len(validation_result['issues']) == 0
            
            return validation_result
            
        except Exception as e:
            return {
                'valid': False,
                'issues': [f'Failed to load recording: {str(e)}'],
                'warnings': [],
                'metadata': {},
                'step_count': 0
            }


# Example usage and testing
if __name__ == "__main__":
    # Example recorded interaction data (would come from JavaScript)
    example_recording = {
        'metadata': {
            'name': 'Tech Tree Drag Test',
            'url': 'http://10.0.0.24:4004/tech-tree-from-working-latest.html',
            'recorded': '2025-01-15T10:30:00Z',
            'duration': 15000,
            'viewport': {'width': 1920, 'height': 1080}
        },
        'interactions': [
            {
                'type': 'click',
                'timestamp': 1642248600000,
                'element': {
                    'primary': '#node-client-fortescue-cable-safety',
                    'fallback1': '[data-testid="fortescue-card"]',
                    'xpath': '//div[@id="node-client-fortescue-cable-safety"]'
                },
                'position': {'x': 500, 'y': 300},
                'modifiers': {'ctrl': False, 'shift': False}
            },
            {
                'type': 'keydown',
                'timestamp': 1642248601000,
                'key': ' ',
                'element': {
                    'primary': '#node-client-fortescue-cable-safety'
                }
            },
            {
                'type': 'drag',
                'timestamp': 1642248602000,
                'element': {
                    'primary': '#node-client-fortescue-cable-safety'
                },
                'from': {'x': 500, 'y': 300},
                'to': {'x': 300, 'y': 300},
                'distance': 200,
                'duration': 2000
            }
        ],
        'assertions': [
            {
                'type': 'assertion',
                'timestamp': 1642248605000,
                'check': 'element_moved',
                'description': 'Card moved to new position',
                'element': {
                    'primary': '#node-client-fortescue-cable-safety'
                }
            }
        ]
    }
    
    # Test the processor
    processor = InteractionProcessor()
    processed = processor.process_recording(example_recording)
    
    print("Processed Recording:")
    print(json.dumps(processed, indent=2))
    
    # Test the manager
    manager = RecordingManager("test_recordings")
    saved_path = manager.save_recording(example_recording, "tech_tree_drag_test")
    print(f"\nSaved to: {saved_path}")
    
    # List recordings
    recordings = manager.list_recordings()
    print(f"\nAvailable recordings: {len(recordings)}")
    for recording in recordings:
        print(f"  - {recording['title']} ({recording['step_count']} steps)")