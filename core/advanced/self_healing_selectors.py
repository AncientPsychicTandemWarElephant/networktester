"""
WINTESTLAB Self-Healing Selectors
Automatically repairs broken selectors by finding similar elements
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import json
import difflib
from dataclasses import dataclass
from datetime import datetime
import re

@dataclass
class SelectorCandidate:
    """Represents a potential replacement selector"""
    selector: str
    selector_type: str  # 'id', 'class', 'text', 'xpath', etc.
    confidence: float
    similarity_score: float
    element_attributes: Dict[str, str]
    reason: str

class ElementFingerprint:
    """
    Creates a unique fingerprint for an element based on multiple attributes
    Used for finding similar elements when selectors break
    """
    
    def __init__(self):
        self.weight_map = {
            'text_content': 0.30,
            'tag_name': 0.15,
            'class_names': 0.20,
            'attributes': 0.15,
            'position': 0.10,
            'parent_structure': 0.10
        }
    
    def create_fingerprint(self, element_data: Dict) -> Dict:
        """Create a fingerprint from element data"""
        return {
            'text_content': self._normalize_text(element_data.get('text', '')),
            'tag_name': element_data.get('tag_name', '').lower(),
            'class_names': self._normalize_classes(element_data.get('class_name', '')),
            'attributes': self._extract_key_attributes(element_data.get('attributes', {})),
            'position': element_data.get('position', {}),
            'parent_structure': element_data.get('parent_structure', []),
            'original_selector': element_data.get('original_selector', '')
        }
    
    def _normalize_text(self, text: str) -> str:
        """Normalize text content for comparison"""
        # Remove extra whitespace and normalize
        text = ' '.join(text.split())
        # Remove numbers that might change (like counts, dates)
        text = re.sub(r'\b\d+\b', 'NUM', text)
        return text.lower().strip()
    
    def _normalize_classes(self, class_string: str) -> List[str]:
        """Extract and normalize class names"""
        if not class_string:
            return []
        
        classes = class_string.split()
        # Filter out dynamic classes (like those with numbers or states)
        stable_classes = []
        for cls in classes:
            if not re.search(r'\d|active|selected|hover|focus', cls, re.I):
                stable_classes.append(cls)
        
        return sorted(stable_classes)
    
    def _extract_key_attributes(self, attributes: Dict) -> Dict:
        """Extract stable attributes for comparison"""
        key_attrs = ['type', 'name', 'role', 'aria-label', 'data-testid', 'data-test']
        extracted = {}
        
        for attr in key_attrs:
            if attr in attributes and attributes[attr]:
                extracted[attr] = attributes[attr]
        
        return extracted
    
    def calculate_similarity(self, fingerprint1: Dict, fingerprint2: Dict) -> float:
        """Calculate similarity score between two fingerprints"""
        total_score = 0.0
        
        # Text similarity
        text_sim = self._text_similarity(
            fingerprint1.get('text_content', ''),
            fingerprint2.get('text_content', '')
        )
        total_score += text_sim * self.weight_map['text_content']
        
        # Tag name match
        if fingerprint1.get('tag_name') == fingerprint2.get('tag_name'):
            total_score += self.weight_map['tag_name']
        
        # Class similarity
        class_sim = self._list_similarity(
            fingerprint1.get('class_names', []),
            fingerprint2.get('class_names', [])
        )
        total_score += class_sim * self.weight_map['class_names']
        
        # Attribute similarity
        attr_sim = self._dict_similarity(
            fingerprint1.get('attributes', {}),
            fingerprint2.get('attributes', {})
        )
        total_score += attr_sim * self.weight_map['attributes']
        
        # Position similarity (if available)
        pos_sim = self._position_similarity(
            fingerprint1.get('position', {}),
            fingerprint2.get('position', {})
        )
        total_score += pos_sim * self.weight_map['position']
        
        # Parent structure similarity
        parent_sim = self._parent_similarity(
            fingerprint1.get('parent_structure', []),
            fingerprint2.get('parent_structure', [])
        )
        total_score += parent_sim * self.weight_map['parent_structure']
        
        return min(total_score, 1.0)
    
    def _text_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using sequence matching"""
        if not text1 and not text2:
            return 1.0
        if not text1 or not text2:
            return 0.0
        
        return difflib.SequenceMatcher(None, text1, text2).ratio()
    
    def _list_similarity(self, list1: List[str], list2: List[str]) -> float:
        """Calculate similarity between two lists"""
        if not list1 and not list2:
            return 1.0
        if not list1 or not list2:
            return 0.0
        
        intersection = set(list1) & set(list2)
        union = set(list1) | set(list2)
        
        return len(intersection) / len(union) if union else 0.0
    
    def _dict_similarity(self, dict1: Dict, dict2: Dict) -> float:
        """Calculate similarity between two dictionaries"""
        if not dict1 and not dict2:
            return 1.0
        if not dict1 or not dict2:
            return 0.0
        
        all_keys = set(dict1.keys()) | set(dict2.keys())
        if not all_keys:
            return 1.0
        
        matches = sum(1 for key in all_keys if dict1.get(key) == dict2.get(key))
        return matches / len(all_keys)
    
    def _position_similarity(self, pos1: Dict, pos2: Dict) -> float:
        """Calculate position similarity (for elements in similar locations)"""
        if not pos1 or not pos2:
            return 0.5  # Unknown position = neutral score
        
        # Calculate relative distance
        try:
            x_diff = abs(pos1.get('x', 0) - pos2.get('x', 0))
            y_diff = abs(pos1.get('y', 0) - pos2.get('y', 0))
            
            # Normalize by viewport size (assume 1920x1080 as default)
            x_norm = x_diff / 1920
            y_norm = y_diff / 1080
            
            # Convert to similarity (closer = higher score)
            distance_factor = (x_norm + y_norm) / 2
            return max(0, 1 - distance_factor)
            
        except:
            return 0.5
    
    def _parent_similarity(self, parents1: List[Dict], parents2: List[Dict]) -> float:
        """Calculate parent structure similarity"""
        if not parents1 and not parents2:
            return 1.0
        if not parents1 or not parents2:
            return 0.0
        
        # Compare tag names of parents (up to 3 levels)
        max_depth = min(3, len(parents1), len(parents2))
        matches = 0
        
        for i in range(max_depth):
            if (i < len(parents1) and i < len(parents2) and
                parents1[i].get('tagName', '').lower() == parents2[i].get('tagName', '').lower()):
                matches += 1
        
        return matches / max_depth if max_depth > 0 else 0.0


class SelfHealingSelector:
    """
    Main self-healing selector system
    """
    
    def __init__(self, healing_threshold: float = 0.7):
        self.fingerprinter = ElementFingerprint()
        self.healing_threshold = healing_threshold
        self.healing_history = []
        self.selector_cache = {}
        
        # Selector generation strategies
        self.selector_strategies = [
            self._generate_id_selector,
            self._generate_testid_selector,
            self._generate_text_selector,
            self._generate_class_selector,
            self._generate_attribute_selector,
            self._generate_xpath_selector
        ]
    
    async def find_element_with_healing(self, page, original_selector: str, 
                                      original_fingerprint: Dict = None,
                                      all_elements: List[Dict] = None) -> Tuple[Optional[Any], Optional[str], float]:
        """
        Try to find element with original selector, heal if necessary
        Returns: (element, healed_selector, confidence)
        """
        # Try original selector first
        try:
            element = await page.locator(original_selector).first.element_handle(timeout=2000)
            if element:
                logging.info(f"Original selector worked: {original_selector}")
                return element, original_selector, 1.0
        except:
            logging.info(f"Original selector failed: {original_selector}")
        
        # Selector broken - attempt healing
        if not original_fingerprint:
            logging.warning("No fingerprint available for healing")
            return None, None, 0.0
        
        # Get all elements on page if not provided
        if not all_elements:
            all_elements = await self._get_all_page_elements(page)
        
        # Find similar elements
        candidates = self._find_similar_elements(original_fingerprint, all_elements)
        
        # Try candidates in order of similarity
        for candidate in candidates:
            if candidate.confidence >= self.healing_threshold:
                try:
                    element = await page.locator(candidate.selector).first.element_handle(timeout=1000)
                    if element:
                        # Verify it's the right element with additional checks
                        if await self._verify_healed_element(page, element, original_fingerprint):
                            self._record_healing(original_selector, candidate)
                            logging.info(f"Healed selector: {original_selector} -> {candidate.selector} (confidence: {candidate.confidence:.2f})")
                            return element, candidate.selector, candidate.confidence
                except:
                    continue
        
        logging.error(f"Failed to heal selector: {original_selector}")
        return None, None, 0.0
    
    def _find_similar_elements(self, original_fingerprint: Dict, all_elements: List[Dict]) -> List[SelectorCandidate]:
        """Find elements similar to the original based on fingerprint"""
        candidates = []
        
        for element_data in all_elements:
            # Create fingerprint for current element
            current_fingerprint = self.fingerprinter.create_fingerprint(element_data)
            
            # Calculate similarity
            similarity = self.fingerprinter.calculate_similarity(original_fingerprint, current_fingerprint)
            
            if similarity >= self.healing_threshold:
                # Generate selectors for this element
                for strategy in self.selector_strategies:
                    selector_info = strategy(element_data)
                    if selector_info:
                        selector, selector_type, confidence_boost = selector_info
                        
                        # Calculate final confidence
                        confidence = similarity * (1 + confidence_boost)
                        
                        candidates.append(SelectorCandidate(
                            selector=selector,
                            selector_type=selector_type,
                            confidence=min(confidence, 1.0),
                            similarity_score=similarity,
                            element_attributes=element_data.get('attributes', {}),
                            reason=f"Similar element found with {selector_type} selector"
                        ))
        
        # Sort by confidence
        candidates.sort(key=lambda x: x.confidence, reverse=True)
        
        # Remove duplicates
        seen_selectors = set()
        unique_candidates = []
        for candidate in candidates:
            if candidate.selector not in seen_selectors:
                seen_selectors.add(candidate.selector)
                unique_candidates.append(candidate)
        
        return unique_candidates[:5]  # Return top 5 candidates
    
    def _generate_id_selector(self, element_data: Dict) -> Optional[Tuple[str, str, float]]:
        """Generate ID-based selector"""
        element_id = element_data.get('attributes', {}).get('id')
        if element_id and not re.search(r'[0-9]{5,}|generated|dynamic', element_id):
            return f"#{element_id}", "id", 0.3  # High confidence boost
        return None
    
    def _generate_testid_selector(self, element_data: Dict) -> Optional[Tuple[str, str, float]]:
        """Generate data-testid selector"""
        attrs = element_data.get('attributes', {})
        for attr in ['data-testid', 'data-test', 'data-test-id']:
            if attr in attrs:
                return f"[{attr}='{attrs[attr]}']", "testid", 0.25
        return None
    
    def _generate_text_selector(self, element_data: Dict) -> Optional[Tuple[str, str, float]]:
        """Generate text-based selector"""
        text = element_data.get('text', '').strip()
        tag = element_data.get('tag_name', 'div').lower()
        
        if text and len(text) < 50 and not re.search(r'[0-9]{3,}', text):
            # Escape special characters
            escaped_text = text.replace("'", "\\'")
            return f"{tag}:has-text('{escaped_text}')", "text", 0.15
        return None
    
    def _generate_class_selector(self, element_data: Dict) -> Optional[Tuple[str, str, float]]:
        """Generate class-based selector"""
        class_names = element_data.get('class_name', '').split()
        tag = element_data.get('tag_name', 'div').lower()
        
        # Find stable classes
        stable_classes = [cls for cls in class_names 
                         if not re.search(r'[0-9]{3,}|active|hover|selected', cls)]
        
        if stable_classes:
            return f"{tag}.{stable_classes[0]}", "class", 0.1
        return None
    
    def _generate_attribute_selector(self, element_data: Dict) -> Optional[Tuple[str, str, float]]:
        """Generate attribute-based selector"""
        attrs = element_data.get('attributes', {})
        tag = element_data.get('tag_name', 'div').lower()
        
        # Priority attributes
        for attr in ['name', 'type', 'role', 'aria-label']:
            if attr in attrs and attrs[attr]:
                return f"{tag}[{attr}='{attrs[attr]}']", "attribute", 0.15
        return None
    
    def _generate_xpath_selector(self, element_data: Dict) -> Optional[Tuple[str, str, float]]:
        """Generate XPath selector as last resort"""
        # Use provided xpath if available
        if 'xpath' in element_data:
            return f"xpath={element_data['xpath']}", "xpath", 0.05
        return None
    
    async def _get_all_page_elements(self, page) -> List[Dict]:
        """Extract all elements from page with their properties"""
        elements_data = await page.evaluate("""
            () => {
                const elements = [];
                const allElements = document.querySelectorAll('*');
                
                allElements.forEach((el, index) => {
                    // Skip invisible or script/style elements
                    if (el.offsetWidth === 0 && el.offsetHeight === 0) return;
                    if (['SCRIPT', 'STYLE', 'META', 'LINK'].includes(el.tagName)) return;
                    
                    // Extract element data
                    const rect = el.getBoundingClientRect();
                    const attributes = {};
                    
                    // Get all attributes
                    for (const attr of el.attributes) {
                        attributes[attr.name] = attr.value;
                    }
                    
                    // Get parent structure
                    const parents = [];
                    let parent = el.parentElement;
                    let depth = 0;
                    while (parent && depth < 3) {
                        parents.push({
                            tagName: parent.tagName,
                            className: parent.className,
                            id: parent.id
                        });
                        parent = parent.parentElement;
                        depth++;
                    }
                    
                    elements.push({
                        index: index,
                        tag_name: el.tagName,
                        text: el.textContent.trim().substring(0, 100),
                        class_name: el.className,
                        attributes: attributes,
                        position: {
                            x: rect.left,
                            y: rect.top,
                            width: rect.width,
                            height: rect.height
                        },
                        parent_structure: parents,
                        xpath: getXPath(el)
                    });
                });
                
                function getXPath(element) {
                    if (element.id) return `id("${element.id}")`;
                    if (element === document.body) return '/html/body';
                    
                    let ix = 0;
                    const siblings = element.parentNode.childNodes;
                    for (let i = 0; i < siblings.length; i++) {
                        const sibling = siblings[i];
                        if (sibling === element) {
                            return getXPath(element.parentNode) + '/' + 
                                   element.tagName.toLowerCase() + '[' + (ix + 1) + ']';
                        }
                        if (sibling.nodeType === 1 && sibling.tagName === element.tagName) {
                            ix++;
                        }
                    }
                }
                
                return elements;
            }
        """)
        
        return elements_data
    
    async def _verify_healed_element(self, page, element, original_fingerprint: Dict) -> bool:
        """Additional verification that the healed element is correct"""
        try:
            # Get current element properties
            element_data = await page.evaluate("""
                (element) => {
                    const rect = element.getBoundingClientRect();
                    const attributes = {};
                    
                    for (const attr of element.attributes) {
                        attributes[attr.name] = attr.value;
                    }
                    
                    return {
                        tag_name: element.tagName,
                        text: element.textContent.trim(),
                        class_name: element.className,
                        attributes: attributes,
                        visible: element.offsetWidth > 0 && element.offsetHeight > 0,
                        position: {
                            x: rect.left,
                            y: rect.top
                        }
                    };
                }
            """, element)
            
            # Element must be visible
            if not element_data.get('visible', False):
                return False
            
            # Create fingerprint and verify similarity
            current_fingerprint = self.fingerprinter.create_fingerprint(element_data)
            similarity = self.fingerprinter.calculate_similarity(original_fingerprint, current_fingerprint)
            
            return similarity >= self.healing_threshold
            
        except:
            return False
    
    def _record_healing(self, original_selector: str, healed_candidate: SelectorCandidate):
        """Record successful healing for analysis"""
        healing_record = {
            'timestamp': datetime.now().isoformat(),
            'original_selector': original_selector,
            'healed_selector': healed_candidate.selector,
            'selector_type': healed_candidate.selector_type,
            'confidence': healed_candidate.confidence,
            'similarity_score': healed_candidate.similarity_score,
            'reason': healed_candidate.reason
        }
        
        self.healing_history.append(healing_record)
        
        # Update cache
        self.selector_cache[original_selector] = healed_candidate.selector
    
    def get_healing_report(self) -> Dict:
        """Get report of all healings performed"""
        if not self.healing_history:
            return {'total_healings': 0, 'healings': []}
        
        # Analyze healing patterns
        selector_type_counts = {}
        for record in self.healing_history:
            selector_type = record['selector_type']
            selector_type_counts[selector_type] = selector_type_counts.get(selector_type, 0) + 1
        
        avg_confidence = sum(r['confidence'] for r in self.healing_history) / len(self.healing_history)
        
        return {
            'total_healings': len(self.healing_history),
            'average_confidence': avg_confidence,
            'selector_type_distribution': selector_type_counts,
            'recent_healings': self.healing_history[-10:],  # Last 10
            'cached_selectors': len(self.selector_cache)
        }
    
    def suggest_selector_improvements(self) -> List[Dict]:
        """Analyze healing history and suggest selector improvements"""
        suggestions = []
        
        # Find frequently healed selectors
        selector_heal_count = {}
        for record in self.healing_history:
            original = record['original_selector']
            selector_heal_count[original] = selector_heal_count.get(original, 0) + 1
        
        # Suggest improvements for frequently healed selectors
        for selector, count in selector_heal_count.items():
            if count >= 3:  # Healed 3+ times
                # Find the most successful healed version
                successful_heals = [r for r in self.healing_history 
                                  if r['original_selector'] == selector]
                best_heal = max(successful_heals, key=lambda x: x['confidence'])
                
                suggestions.append({
                    'original_selector': selector,
                    'suggested_selector': best_heal['healed_selector'],
                    'reason': f"Selector failed {count} times, consistently healed to {best_heal['selector_type']} selector",
                    'confidence': best_heal['confidence'],
                    'priority': 'high' if count >= 5 else 'medium'
                })
        
        return suggestions


# Example usage and testing
if __name__ == "__main__":
    # Test fingerprinting
    fingerprinter = ElementFingerprint()
    
    element1 = {
        'tag_name': 'BUTTON',
        'text': 'Click Me',
        'class_name': 'btn btn-primary submit-btn',
        'attributes': {'id': 'submit-button', 'type': 'submit'},
        'position': {'x': 100, 'y': 200}
    }
    
    element2 = {
        'tag_name': 'BUTTON',
        'text': 'Click Me',
        'class_name': 'btn btn-primary submit-btn active',
        'attributes': {'id': 'submit-button-12345', 'type': 'submit'},
        'position': {'x': 102, 'y': 198}
    }
    
    fp1 = fingerprinter.create_fingerprint(element1)
    fp2 = fingerprinter.create_fingerprint(element2)
    
    similarity = fingerprinter.calculate_similarity(fp1, fp2)
    print(f"Similarity between elements: {similarity:.2f}")
    
    # Test self-healing
    healer = SelfHealingSelector(healing_threshold=0.7)
    
    # Simulate healing
    original_selector = "#submit-button"
    candidates = healer._find_similar_elements(fp1, [element2])
    
    print(f"\nHealing candidates for '{original_selector}':")
    for candidate in candidates:
        print(f"  - {candidate.selector} (confidence: {candidate.confidence:.2f}, type: {candidate.selector_type})")