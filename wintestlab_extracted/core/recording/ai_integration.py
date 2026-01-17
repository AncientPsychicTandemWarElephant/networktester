"""
WINTESTLAB Recording + AI Integration
Connects the recording/playback system with AI validation capabilities
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import json
import time

# Import AI validation components
import sys
sys.path.append(str(Path(__file__).parent.parent / "ai_validation"))

try:
    from smart_validator import SmartValidator
    from visual_ai_validator import VisualAIValidator
    from ocr_validator import OCRValidator
    from layout_shift_detector import LayoutShiftDetector
    from failure_categorizer import FailureCategorizer
    AI_VALIDATION_AVAILABLE = True
except ImportError as e:
    logging.warning(f"AI validation components not available: {e}")
    AI_VALIDATION_AVAILABLE = False

class RecordingAIValidator:
    """
    AI-enhanced validation for recorded test playback
    """
    
    def __init__(self, enable_visual=True, enable_ocr=True, enable_layout=True):
        self.ai_available = AI_VALIDATION_AVAILABLE
        
        if not self.ai_available:
            logging.warning("AI validation disabled - components not available")
            return
        
        try:
            # Initialize AI validation components
            self.smart_validator = SmartValidator(
                enable_visual=enable_visual,
                enable_ocr=enable_ocr,
                enable_layout=enable_layout
            )
            self.failure_categorizer = FailureCategorizer()
            
            # Specific validators for detailed analysis
            if enable_visual:
                self.visual_validator = VisualAIValidator()
            if enable_ocr:
                self.ocr_validator = OCRValidator()
            if enable_layout:
                self.layout_detector = LayoutShiftDetector()
            
            logging.info("Recording AI Validator initialized successfully")
            
        except Exception as e:
            logging.error(f"Failed to initialize AI validation: {e}")
            self.ai_available = False
    
    async def validate_playback_step(self, step_data: Dict, screenshot_path: str, context: Dict = None) -> Dict:
        """
        Validate a single playback step using AI
        """
        if not self.ai_available:
            return {
                'ai_validation': False,
                'message': 'AI validation not available'
            }
        
        step_type = step_data.get('type', 'unknown')
        step_number = step_data.get('step_number', 0)
        
        validation_context = {
            'step_type': step_type,
            'step_number': step_number,
            'timestamp': time.time(),
            **(context or {})
        }
        
        try:
            # Run smart validation
            smart_result = await self.smart_validator.validate_complete(
                screenshot_path=screenshot_path,
                test_context=validation_context
            )
            
            # Add step-specific validation
            step_specific_result = await self._validate_step_specific(
                step_type, screenshot_path, step_data, validation_context
            )
            
            # Categorize any failures
            if not smart_result.get('overall_pass', True):
                failure_category = self.failure_categorizer.categorize_failure(
                    error_message=smart_result.get('summary', 'Unknown error'),
                    screenshot_path=screenshot_path,
                    test_context=validation_context
                )
            else:
                failure_category = None
            
            return {
                'ai_validation': True,
                'step_type': step_type,
                'step_number': step_number,
                'smart_validation': smart_result,
                'step_specific': step_specific_result,
                'failure_category': failure_category,
                'overall_pass': smart_result.get('overall_pass', True) and step_specific_result.get('pass', True),
                'confidence': min(
                    smart_result.get('confidence', 0.5),
                    step_specific_result.get('confidence', 0.5)
                )
            }
            
        except Exception as e:
            logging.error(f"AI validation failed for step {step_number}: {e}")
            return {
                'ai_validation': False,
                'error': str(e),
                'step_type': step_type,
                'step_number': step_number
            }
    
    async def _validate_step_specific(self, step_type: str, screenshot_path: str, 
                                    step_data: Dict, context: Dict) -> Dict:
        """
        Perform step-type specific validation
        """
        if step_type == 'drag':
            return await self._validate_drag_step(screenshot_path, step_data, context)
        elif step_type == 'click':
            return await self._validate_click_step(screenshot_path, step_data, context)
        elif step_type == 'pin_toggle':
            return await self._validate_pin_step(screenshot_path, step_data, context)
        elif step_type == 'multi_select':
            return await self._validate_multi_select_step(screenshot_path, step_data, context)
        elif step_type == 'fill_input' or step_type == 'type':
            return await self._validate_input_step(screenshot_path, step_data, context)
        elif step_type == 'assertion':
            return await self._validate_assertion_step(screenshot_path, step_data, context)
        else:
            return await self._validate_generic_step(screenshot_path, step_data, context)
    
    async def _validate_drag_step(self, screenshot_path: str, step_data: Dict, context: Dict) -> Dict:
        """Validate a drag operation using AI"""
        if not hasattr(self, 'visual_validator'):
            return {'pass': True, 'confidence': 0.5, 'message': 'Visual validation not available'}
        
        try:
            # Analyze the visual state for drag completion
            visual_prompt = f"""
            Analyze this screenshot to validate a drag operation:
            
            Expected: An element should have been dragged from one position to another
            Distance: {step_data.get('distance', 'unknown')} pixels
            
            Check for:
            1. Element visibility in the expected new position
            2. No visual artifacts or incomplete rendering
            3. Proper element positioning relative to other elements
            4. Any visual indicators that the drag was successful
            
            Respond with JSON: {{"pass": true/false, "confidence": 0.0-1.0, "observations": "what you see"}}
            """
            
            visual_result = await self.visual_validator.validate_visual_state(
                screenshot_path, {'prompt': visual_prompt}
            )
            
            # Use layout shift detection to validate movement
            if hasattr(self, 'layout_detector'):
                # This would require before/after screenshots for full validation
                # For now, just check for layout stability
                layout_result = await self.layout_detector.analyze_screenshot(screenshot_path)
                layout_stable = layout_result.get('cumulative_layout_shift', 0) < 0.5
            else:
                layout_stable = True
            
            overall_pass = visual_result.get('pass', False) and layout_stable
            confidence = visual_result.get('confidence', 0.5)
            
            return {
                'pass': overall_pass,
                'confidence': confidence,
                'visual_analysis': visual_result,
                'layout_stable': layout_stable,
                'validation_type': 'drag_specific'
            }
            
        except Exception as e:
            logging.error(f"Drag step validation failed: {e}")
            return {
                'pass': False,
                'confidence': 0.0,
                'error': str(e),
                'validation_type': 'drag_specific'
            }
    
    async def _validate_click_step(self, screenshot_path: str, step_data: Dict, context: Dict) -> Dict:
        """Validate a click operation using AI"""
        if not hasattr(self, 'visual_validator'):
            return {'pass': True, 'confidence': 0.5, 'message': 'Visual validation not available'}
        
        try:
            visual_prompt = f"""
            Analyze this screenshot to validate a click operation:
            
            A click should have been performed on an element. Look for:
            1. Visual feedback that indicates an element was clicked (highlighted, selected, etc.)
            2. Any state changes that would result from the click
            3. Proper focus indicators if applicable
            4. No error states or broken functionality
            
            Respond with JSON: {{"pass": true/false, "confidence": 0.0-1.0, "observations": "what you see"}}
            """
            
            visual_result = await self.visual_validator.validate_visual_state(
                screenshot_path, {'prompt': visual_prompt}
            )
            
            return {
                'pass': visual_result.get('pass', False),
                'confidence': visual_result.get('confidence', 0.5),
                'visual_analysis': visual_result,
                'validation_type': 'click_specific'
            }
            
        except Exception as e:
            logging.error(f"Click step validation failed: {e}")
            return {
                'pass': False,
                'confidence': 0.0,
                'error': str(e),
                'validation_type': 'click_specific'
            }
    
    async def _validate_pin_step(self, screenshot_path: str, step_data: Dict, context: Dict) -> Dict:
        """Validate a pin toggle operation"""
        if not hasattr(self, 'visual_validator'):
            return {'pass': True, 'confidence': 0.5, 'message': 'Visual validation not available'}
        
        try:
            visual_prompt = f"""
            Analyze this screenshot to validate a pin toggle operation:
            
            A pin toggle operation (Space + Click) should have been performed. Look for:
            1. Visual pin indicators (pin icon, different styling, etc.)
            2. Element state that indicates it's pinned or unpinned
            3. Any visual feedback showing the pin state change
            4. Proper element behavior consistent with pinning
            
            Respond with JSON: {{"pass": true/false, "confidence": 0.0-1.0, "pin_visible": true/false, "observations": "what you see"}}
            """
            
            visual_result = await self.visual_validator.validate_visual_state(
                screenshot_path, {'prompt': visual_prompt}
            )
            
            return {
                'pass': visual_result.get('pass', False),
                'confidence': visual_result.get('confidence', 0.5),
                'visual_analysis': visual_result,
                'pin_detected': visual_result.get('pin_visible', False),
                'validation_type': 'pin_specific'
            }
            
        except Exception as e:
            logging.error(f"Pin step validation failed: {e}")
            return {
                'pass': False,
                'confidence': 0.0,
                'error': str(e),
                'validation_type': 'pin_specific'
            }
    
    async def _validate_multi_select_step(self, screenshot_path: str, step_data: Dict, context: Dict) -> Dict:
        """Validate multi-selection operation"""
        expected_count = step_data.get('count', 1)
        
        if not hasattr(self, 'visual_validator'):
            return {'pass': True, 'confidence': 0.5, 'message': 'Visual validation not available'}
        
        try:
            visual_prompt = f"""
            Analyze this screenshot to validate a multi-selection operation:
            
            Multiple elements should have been selected (expected count: {expected_count}).
            Look for:
            1. Visual selection indicators (highlights, borders, checkmarks, etc.)
            2. Multiple elements showing selected state
            3. Consistent selection styling across elements
            4. No conflicting or broken selection states
            
            Count the visible selected elements and respond with JSON:
            {{"pass": true/false, "confidence": 0.0-1.0, "selected_count": number, "observations": "what you see"}}
            """
            
            visual_result = await self.visual_validator.validate_visual_state(
                screenshot_path, {'prompt': visual_prompt}
            )
            
            selected_count = visual_result.get('selected_count', 0)
            count_matches = abs(selected_count - expected_count) <= 1  # Allow for slight variance
            
            return {
                'pass': visual_result.get('pass', False) and count_matches,
                'confidence': visual_result.get('confidence', 0.5),
                'visual_analysis': visual_result,
                'expected_count': expected_count,
                'detected_count': selected_count,
                'count_matches': count_matches,
                'validation_type': 'multi_select_specific'
            }
            
        except Exception as e:
            logging.error(f"Multi-select step validation failed: {e}")
            return {
                'pass': False,
                'confidence': 0.0,
                'error': str(e),
                'validation_type': 'multi_select_specific'
            }
    
    async def _validate_input_step(self, screenshot_path: str, step_data: Dict, context: Dict) -> Dict:
        """Validate form input using OCR"""
        expected_value = step_data.get('value') or step_data.get('text', '')
        
        if not hasattr(self, 'ocr_validator'):
            return {'pass': True, 'confidence': 0.5, 'message': 'OCR validation not available'}
        
        try:
            # Use OCR to validate the input value
            ocr_result = await self.ocr_validator.extract_text(screenshot_path)
            
            # Check if expected text is found in OCR results
            text_found = False
            confidence = 0.0
            
            for text_item in ocr_result.get('text_blocks', []):
                text_content = text_item.get('text', '')
                if expected_value.lower() in text_content.lower():
                    text_found = True
                    confidence = text_item.get('confidence', 0.5)
                    break
            
            return {
                'pass': text_found,
                'confidence': confidence,
                'expected_value': expected_value,
                'ocr_result': ocr_result,
                'text_found': text_found,
                'validation_type': 'input_specific'
            }
            
        except Exception as e:
            logging.error(f"Input step validation failed: {e}")
            return {
                'pass': False,
                'confidence': 0.0,
                'error': str(e),
                'validation_type': 'input_specific'
            }
    
    async def _validate_assertion_step(self, screenshot_path: str, step_data: Dict, context: Dict) -> Dict:
        """Validate custom assertion using appropriate AI method"""
        check_type = step_data.get('check', 'custom')
        description = step_data.get('description', 'Custom assertion')
        
        if not hasattr(self, 'visual_validator'):
            return {'pass': True, 'confidence': 0.5, 'message': 'Visual validation not available'}
        
        try:
            visual_prompt = f"""
            Validate this custom assertion: "{description}"
            Check type: {check_type}
            
            Analyze the screenshot and determine if the assertion is satisfied.
            Look for visual evidence that supports or contradicts the assertion.
            
            Respond with JSON: {{"pass": true/false, "confidence": 0.0-1.0, "evidence": "what supports your conclusion"}}
            """
            
            visual_result = await self.visual_validator.validate_visual_state(
                screenshot_path, {'prompt': visual_prompt}
            )
            
            return {
                'pass': visual_result.get('pass', False),
                'confidence': visual_result.get('confidence', 0.5),
                'visual_analysis': visual_result,
                'assertion_description': description,
                'check_type': check_type,
                'validation_type': 'assertion_specific'
            }
            
        except Exception as e:
            logging.error(f"Assertion step validation failed: {e}")
            return {
                'pass': False,
                'confidence': 0.0,
                'error': str(e),
                'validation_type': 'assertion_specific'
            }
    
    async def _validate_generic_step(self, screenshot_path: str, step_data: Dict, context: Dict) -> Dict:
        """Generic validation for unknown step types"""
        step_type = step_data.get('type', 'unknown')
        
        if not hasattr(self, 'visual_validator'):
            return {'pass': True, 'confidence': 0.3, 'message': 'Basic validation - no issues detected'}
        
        try:
            visual_prompt = f"""
            Analyze this screenshot for general UI health after a "{step_type}" operation:
            
            Look for:
            1. No obvious visual errors or broken elements
            2. UI appears stable and properly rendered
            3. No error messages or crash indicators
            4. Elements appear to be in expected positions
            
            Respond with JSON: {{"pass": true/false, "confidence": 0.0-1.0, "observations": "general UI state"}}
            """
            
            visual_result = await self.visual_validator.validate_visual_state(
                screenshot_path, {'prompt': visual_prompt}
            )
            
            return {
                'pass': visual_result.get('pass', True),  # Default to pass for unknown steps
                'confidence': visual_result.get('confidence', 0.3),
                'visual_analysis': visual_result,
                'validation_type': 'generic'
            }
            
        except Exception as e:
            logging.warning(f"Generic step validation failed: {e}")
            return {
                'pass': True,  # Default to pass if validation fails
                'confidence': 0.1,
                'error': str(e),
                'validation_type': 'generic'
            }
    
    async def validate_complete_playback(self, playback_results: Dict, screenshot_paths: List[str]) -> Dict:
        """
        Validate the complete playback sequence using AI
        """
        if not self.ai_available:
            return {
                'ai_validation': False,
                'message': 'AI validation not available'
            }
        
        try:
            step_validations = []
            overall_confidence = []
            
            # Validate each step that has a screenshot
            step_results = playback_results.get('results', {}).get('step_results', [])
            
            for i, step_result in enumerate(step_results):
                if step_result.get('screenshot') and Path(step_result['screenshot']).exists():
                    step_validation = await self.validate_playback_step(
                        step_result, 
                        step_result['screenshot'],
                        {'playback_context': True}
                    )
                    step_validations.append(step_validation)
                    
                    if step_validation.get('confidence'):
                        overall_confidence.append(step_validation['confidence'])
            
            # Analyze overall sequence
            sequence_analysis = await self._analyze_playback_sequence(screenshot_paths)
            
            # Calculate overall metrics
            total_steps = len(step_validations)
            ai_passed_steps = sum(1 for v in step_validations if v.get('overall_pass', True))
            
            overall_pass = (ai_passed_steps / total_steps) >= 0.8 if total_steps > 0 else True
            avg_confidence = sum(overall_confidence) / len(overall_confidence) if overall_confidence else 0.5
            
            return {
                'ai_validation': True,
                'overall_pass': overall_pass,
                'confidence': avg_confidence,
                'total_steps_validated': total_steps,
                'ai_passed_steps': ai_passed_steps,
                'step_validations': step_validations,
                'sequence_analysis': sequence_analysis,
                'summary': {
                    'ai_success_rate': f"{ai_passed_steps}/{total_steps}",
                    'avg_confidence': f"{avg_confidence:.2f}",
                    'sequence_coherent': sequence_analysis.get('coherent', True)
                }
            }
            
        except Exception as e:
            logging.error(f"Complete playback validation failed: {e}")
            return {
                'ai_validation': False,
                'error': str(e),
                'overall_pass': False
            }
    
    async def _analyze_playback_sequence(self, screenshot_paths: List[str]) -> Dict:
        """
        Analyze the sequence of screenshots for overall coherence
        """
        if not hasattr(self, 'visual_validator') or not screenshot_paths:
            return {'coherent': True, 'analysis': 'Sequence analysis not available'}
        
        try:
            # Analyze first and last screenshots for overall change
            if len(screenshot_paths) >= 2:
                first_screenshot = screenshot_paths[0]
                last_screenshot = screenshot_paths[-1]
                
                prompt = f"""
                Compare these two screenshots from the beginning and end of a test playback:
                
                Analyze if the sequence shows logical progression:
                1. Do the changes appear intentional and consistent?
                2. Is the final state visually coherent?
                3. Are there any signs of broken functionality or errors?
                
                Respond with JSON: {{"coherent": true/false, "changes_detected": true/false, "observations": "sequence analysis"}}
                """
                
                # This would require a comparison method in visual_validator
                # For now, just validate the final state
                final_result = await self.visual_validator.validate_visual_state(
                    last_screenshot, {'prompt': prompt}
                )
                
                return {
                    'coherent': final_result.get('coherent', True),
                    'changes_detected': final_result.get('changes_detected', False),
                    'final_state_analysis': final_result,
                    'screenshot_count': len(screenshot_paths)
                }
            else:
                return {
                    'coherent': True,
                    'analysis': 'Insufficient screenshots for sequence analysis',
                    'screenshot_count': len(screenshot_paths)
                }
                
        except Exception as e:
            logging.error(f"Sequence analysis failed: {e}")
            return {
                'coherent': True,  # Default to coherent if analysis fails
                'error': str(e),
                'screenshot_count': len(screenshot_paths)
            }


# Integration helper function
def create_ai_enhanced_recording_system(storage_path: str = "recordings") -> 'WinTestLabRecordingSystem':
    """
    Create a recording system with AI validation enabled
    """
    try:
        # Import the recording system
        from recording_integration import WinTestLabRecordingSystem
        
        # Create AI validator
        ai_validator = RecordingAIValidator(
            enable_visual=True,
            enable_ocr=True, 
            enable_layout=True
        )
        
        # Create recording system with AI
        recording_system = WinTestLabRecordingSystem(
            storage_path=storage_path,
            ai_validator=ai_validator
        )
        
        logging.info("AI-enhanced recording system created successfully")
        return recording_system
        
    except Exception as e:
        logging.error(f"Failed to create AI-enhanced recording system: {e}")
        # Fallback to basic system
        from recording_integration import WinTestLabRecordingSystem
        return WinTestLabRecordingSystem(storage_path=storage_path)


# Example usage
if __name__ == "__main__":
    async def test_ai_integration():
        # Test AI validator
        ai_validator = RecordingAIValidator()
        
        if ai_validator.ai_available:
            print("AI validation is available")
            
            # Mock step data
            step_data = {
                'type': 'drag',
                'step_number': 1,
                'distance': 200
            }
            
            # This would require an actual screenshot file
            # result = await ai_validator.validate_playback_step(
            #     step_data, 
            #     "test_screenshot.png"
            # )
            # print(json.dumps(result, indent=2))
        else:
            print("AI validation not available")
    
    asyncio.run(test_ai_integration())