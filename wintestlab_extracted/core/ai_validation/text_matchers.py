"""
Text Matching Algorithms for OCR Validation
Provides various text matching strategies for fuzzy and exact matching
"""

import re
import difflib
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
from enum import Enum
import logging

# Optional imports for advanced matching
try:
    from fuzzywuzzy import fuzz
    FUZZYWUZZY_AVAILABLE = True
except ImportError:
    FUZZYWUZZY_AVAILABLE = False
    fuzz = None

try:
    import Levenshtein
    LEVENSHTEIN_AVAILABLE = True
except ImportError:
    LEVENSHTEIN_AVAILABLE = False
    Levenshtein = None

logger = logging.getLogger(__name__)


class MatchStrategy(Enum):
    """Available text matching strategies"""
    EXACT = "exact"
    CONTAINS = "contains"
    FUZZY = "fuzzy"
    REGEX = "regex"
    SIMILARITY = "similarity"
    PHONETIC = "phonetic"


@dataclass
class MatchResult:
    """Container for match results"""
    matched: bool
    score: float
    strategy: str
    matched_text: Optional[str] = None
    position: Optional[Tuple[int, int]] = None  # start, end
    details: Optional[Dict] = None


class TextMatcher:
    """
    Advanced text matching for OCR validation
    Supports multiple matching strategies and algorithms
    """
    
    def __init__(
        self,
        default_strategy: MatchStrategy = MatchStrategy.FUZZY,
        similarity_threshold: float = 0.8,
        case_sensitive: bool = False
    ):
        """
        Initialize TextMatcher
        
        Args:
            default_strategy: Default matching strategy
            similarity_threshold: Threshold for similarity-based matching
            case_sensitive: Whether matches should be case sensitive
        """
        self.default_strategy = default_strategy
        self.similarity_threshold = similarity_threshold
        self.case_sensitive = case_sensitive
        
        # Check available libraries
        if not FUZZYWUZZY_AVAILABLE and default_strategy == MatchStrategy.FUZZY:
            logger.warning("fuzzywuzzy not available, falling back to similarity matching")
            self.default_strategy = MatchStrategy.SIMILARITY
    
    def match(
        self,
        text: str,
        pattern: str,
        strategy: Optional[MatchStrategy] = None,
        threshold: Optional[float] = None
    ) -> MatchResult:
        """
        Match text against pattern using specified strategy
        
        Args:
            text: Text to search in
            pattern: Pattern to search for
            strategy: Matching strategy (overrides default)
            threshold: Similarity threshold (overrides default)
            
        Returns:
            MatchResult with match details
        """
        strategy = strategy or self.default_strategy
        threshold = threshold or self.similarity_threshold
        
        # Prepare text based on case sensitivity
        if not self.case_sensitive and strategy != MatchStrategy.REGEX:
            text = text.lower()
            pattern = pattern.lower()
        
        # Apply matching strategy
        if strategy == MatchStrategy.EXACT:
            return self._exact_match(text, pattern)
        elif strategy == MatchStrategy.CONTAINS:
            return self._contains_match(text, pattern)
        elif strategy == MatchStrategy.FUZZY:
            return self._fuzzy_match(text, pattern, threshold)
        elif strategy == MatchStrategy.REGEX:
            return self._regex_match(text, pattern)
        elif strategy == MatchStrategy.SIMILARITY:
            return self._similarity_match(text, pattern, threshold)
        elif strategy == MatchStrategy.PHONETIC:
            return self._phonetic_match(text, pattern)
        else:
            raise ValueError(f"Unknown matching strategy: {strategy}")
    
    def _exact_match(self, text: str, pattern: str) -> MatchResult:
        """Exact string matching"""
        matched = text == pattern
        return MatchResult(
            matched=matched,
            score=1.0 if matched else 0.0,
            strategy="exact",
            matched_text=text if matched else None
        )
    
    def _contains_match(self, text: str, pattern: str) -> MatchResult:
        """Check if text contains pattern"""
        if pattern in text:
            position = text.find(pattern)
            return MatchResult(
                matched=True,
                score=len(pattern) / len(text),  # Score based on coverage
                strategy="contains",
                matched_text=pattern,
                position=(position, position + len(pattern))
            )
        return MatchResult(matched=False, score=0.0, strategy="contains")
    
    def _fuzzy_match(self, text: str, pattern: str, threshold: float) -> MatchResult:
        """Fuzzy string matching using fuzzywuzzy"""
        if not FUZZYWUZZY_AVAILABLE:
            # Fallback to similarity matching
            return self._similarity_match(text, pattern, threshold)
        
        # Try different fuzzy matching ratios
        scores = {
            'ratio': fuzz.ratio(text, pattern) / 100.0,
            'partial_ratio': fuzz.partial_ratio(text, pattern) / 100.0,
            'token_sort_ratio': fuzz.token_sort_ratio(text, pattern) / 100.0,
            'token_set_ratio': fuzz.token_set_ratio(text, pattern) / 100.0
        }
        
        # Use the highest score
        best_method = max(scores, key=scores.get)
        best_score = scores[best_method]
        
        return MatchResult(
            matched=best_score >= threshold,
            score=best_score,
            strategy="fuzzy",
            matched_text=pattern if best_score >= threshold else None,
            details={'method': best_method, 'all_scores': scores}
        )
    
    def _regex_match(self, text: str, pattern: str) -> MatchResult:
        """Regular expression matching"""
        try:
            flags = 0 if self.case_sensitive else re.IGNORECASE
            match = re.search(pattern, text, flags)
            
            if match:
                return MatchResult(
                    matched=True,
                    score=1.0,
                    strategy="regex",
                    matched_text=match.group(0),
                    position=(match.start(), match.end()),
                    details={'groups': match.groups()}
                )
            
            return MatchResult(matched=False, score=0.0, strategy="regex")
        
        except re.error as e:
            logger.error(f"Invalid regex pattern: {e}")
            return MatchResult(matched=False, score=0.0, strategy="regex", 
                             details={'error': str(e)})
    
    def _similarity_match(self, text: str, pattern: str, threshold: float) -> MatchResult:
        """Similarity matching using difflib"""
        # Try to find the best matching substring
        matcher = difflib.SequenceMatcher(None, text, pattern)
        ratio = matcher.ratio()
        
        # Also check for partial matches
        words = text.split()
        best_word_score = 0.0
        best_word = None
        
        for word in words:
            word_matcher = difflib.SequenceMatcher(None, word, pattern)
            word_score = word_matcher.ratio()
            if word_score > best_word_score:
                best_word_score = word_score
                best_word = word
        
        # Use the better score
        final_score = max(ratio, best_word_score)
        
        return MatchResult(
            matched=final_score >= threshold,
            score=final_score,
            strategy="similarity",
            matched_text=best_word if final_score >= threshold else None,
            details={'full_ratio': ratio, 'word_ratio': best_word_score}
        )
    
    def _phonetic_match(self, text: str, pattern: str) -> MatchResult:
        """Phonetic matching (basic implementation)"""
        # Simple phonetic matching by removing vowels and comparing
        def remove_vowels(s):
            return ''.join(c for c in s if c.lower() not in 'aeiou')
        
        text_consonants = remove_vowels(text)
        pattern_consonants = remove_vowels(pattern)
        
        # Check if consonant patterns match
        if pattern_consonants in text_consonants:
            score = len(pattern_consonants) / len(text_consonants) if text_consonants else 0
            return MatchResult(
                matched=True,
                score=score,
                strategy="phonetic",
                matched_text=pattern
            )
        
        return MatchResult(matched=False, score=0.0, strategy="phonetic")
    
    def find_all_matches(
        self,
        text: str,
        pattern: str,
        strategy: Optional[MatchStrategy] = None
    ) -> List[MatchResult]:
        """
        Find all occurrences of pattern in text
        
        Args:
            text: Text to search in
            pattern: Pattern to search for
            strategy: Matching strategy
            
        Returns:
            List of all matches found
        """
        strategy = strategy or self.default_strategy
        matches = []
        
        if strategy == MatchStrategy.CONTAINS:
            # Find all occurrences
            start = 0
            while True:
                pos = text.find(pattern, start)
                if pos == -1:
                    break
                    
                matches.append(MatchResult(
                    matched=True,
                    score=1.0,
                    strategy="contains",
                    matched_text=pattern,
                    position=(pos, pos + len(pattern))
                ))
                start = pos + 1
                
        elif strategy == MatchStrategy.REGEX:
            # Find all regex matches
            try:
                flags = 0 if self.case_sensitive else re.IGNORECASE
                for match in re.finditer(pattern, text, flags):
                    matches.append(MatchResult(
                        matched=True,
                        score=1.0,
                        strategy="regex",
                        matched_text=match.group(0),
                        position=(match.start(), match.end())
                    ))
            except re.error:
                pass
        
        else:
            # For other strategies, just check once
            result = self.match(text, pattern, strategy)
            if result.matched:
                matches.append(result)
        
        return matches
    
    def calculate_similarity_matrix(
        self,
        texts: List[str],
        patterns: List[str]
    ) -> List[List[float]]:
        """
        Calculate similarity scores between multiple texts and patterns
        
        Args:
            texts: List of texts to compare
            patterns: List of patterns to match against
            
        Returns:
            2D matrix of similarity scores
        """
        matrix = []
        
        for text in texts:
            row = []
            for pattern in patterns:
                result = self.match(text, pattern, MatchStrategy.SIMILARITY)
                row.append(result.score)
            matrix.append(row)
        
        return matrix
    
    def find_best_match(
        self,
        text: str,
        candidates: List[str],
        strategy: Optional[MatchStrategy] = None
    ) -> Tuple[Optional[str], float]:
        """
        Find the best matching candidate for given text
        
        Args:
            text: Text to match
            candidates: List of candidate patterns
            strategy: Matching strategy
            
        Returns:
            Tuple of (best_match, score)
        """
        best_match = None
        best_score = 0.0
        
        for candidate in candidates:
            result = self.match(text, candidate, strategy)
            if result.score > best_score:
                best_score = result.score
                best_match = candidate
        
        return best_match, best_score


class SmartTextMatcher(TextMatcher):
    """
    Enhanced text matcher with OCR-specific optimizations
    """
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Common OCR errors
        self.ocr_corrections = {
            '0': ['O', 'o'],
            'O': ['0'],
            '1': ['l', 'I', '|'],
            'l': ['1', 'I', '|'],
            'I': ['1', 'l', '|'],
            '5': ['S', 's'],
            'S': ['5'],
            's': ['5'],
            '8': ['B'],
            'B': ['8'],
            'rn': ['m'],
            'm': ['rn']
        }
    
    def match_with_ocr_correction(
        self,
        text: str,
        pattern: str,
        strategy: Optional[MatchStrategy] = None
    ) -> MatchResult:
        """
        Match with common OCR error corrections
        
        Args:
            text: OCR extracted text
            pattern: Expected pattern
            strategy: Matching strategy
            
        Returns:
            MatchResult with OCR corrections applied
        """
        # First try normal match
        result = self.match(text, pattern, strategy)
        
        if result.matched or result.score >= self.similarity_threshold:
            return result
        
        # Try with OCR corrections
        corrected_text = self._apply_ocr_corrections(text)
        if corrected_text != text:
            corrected_result = self.match(corrected_text, pattern, strategy)
            if corrected_result.score > result.score:
                corrected_result.details = {'ocr_corrected': True, 'original': text}
                return corrected_result
        
        return result
    
    def _apply_ocr_corrections(self, text: str) -> str:
        """Apply common OCR corrections to text"""
        corrected = text
        
        for wrong, corrections in self.ocr_corrections.items():
            for correct in corrections:
                # Try replacing if it improves the text
                temp = corrected.replace(wrong, correct)
                # Simple heuristic: accept if it creates more dictionary words
                if self._count_dictionary_words(temp) > self._count_dictionary_words(corrected):
                    corrected = temp
                    break
        
        return corrected
    
    def _count_dictionary_words(self, text: str) -> int:
        """Count approximate dictionary words (simple heuristic)"""
        # This is a simplified version - in production, use a proper dictionary
        common_words = {'the', 'be', 'to', 'of', 'and', 'a', 'in', 'that', 'have',
                       'I', 'it', 'for', 'not', 'on', 'with', 'he', 'as', 'you',
                       'do', 'at', 'this', 'but', 'his', 'by', 'from'}
        
        words = text.lower().split()
        return sum(1 for word in words if word in common_words)


# Convenience functions
def create_matcher(
    strategy: str = "fuzzy",
    threshold: float = 0.8,
    case_sensitive: bool = False,
    use_ocr_corrections: bool = True
) -> TextMatcher:
    """
    Create a text matcher instance
    
    Args:
        strategy: Matching strategy name
        threshold: Similarity threshold
        case_sensitive: Whether to match case
        use_ocr_corrections: Enable OCR-specific corrections
        
    Returns:
        Configured TextMatcher instance
    """
    strategy_map = {
        "exact": MatchStrategy.EXACT,
        "contains": MatchStrategy.CONTAINS,
        "fuzzy": MatchStrategy.FUZZY,
        "regex": MatchStrategy.REGEX,
        "similarity": MatchStrategy.SIMILARITY,
        "phonetic": MatchStrategy.PHONETIC
    }
    
    matcher_class = SmartTextMatcher if use_ocr_corrections else TextMatcher
    
    return matcher_class(
        default_strategy=strategy_map.get(strategy, MatchStrategy.FUZZY),
        similarity_threshold=threshold,
        case_sensitive=case_sensitive
    )