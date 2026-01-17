# WINTESTLAB AI Validation Module

OCR-based text validation system for automated UI testing, part of WINTESTLAB Sprint 3: AI Integration.

## Features

### OCR Text Extraction
- **Multiple OCR Engines**: Supports Tesseract and EasyOCR with automatic fallback
- **Image Preprocessing**: Automatic image enhancement for better OCR accuracy
- **Region-based Extraction**: Extract text from specific UI regions
- **Multi-language Support**: Configure OCR for multiple languages
- **Performance Optimization**: Parallel processing for multiple regions

### Text Validation
- **Presence Validation**: Check if text appears on screen
- **Position Validation**: Verify text is in expected screen region
- **Formatting Detection**: Basic font size and color analysis
- **Confidence Scoring**: OCR result confidence metrics

### Text Matching
- **Multiple Strategies**: Exact, contains, fuzzy, regex, similarity, phonetic
- **OCR Error Correction**: Automatic correction of common OCR mistakes
- **Fuzzy Matching**: Tolerant matching for slight variations
- **Batch Processing**: Match multiple texts efficiently

## Installation

```bash
# Required dependencies
pip install opencv-python pytesseract numpy

# Optional dependencies for enhanced features
pip install easyocr                          # Additional OCR engine
pip install fuzzywuzzy python-Levenshtein   # Better fuzzy matching
```

## Quick Start

```python
from core.ai_validation import create_validator, create_matcher

# Create OCR validator
validator = create_validator(engine="auto")

# Extract text from screenshot
result = validator.extract_text("screenshot.png")
print(f"Text: {result.text}")
print(f"Confidence: {result.confidence}")

# Validate text presence
match = validator.validate_text_presence("screenshot.png", "Submit")
print(f"Found: {match.found}")

# Use fuzzy matching for OCR errors
matcher = create_matcher(strategy="fuzzy", use_ocr_corrections=True)
result = matcher.match_with_ocr_correction("Hell0 World", "Hello World")
print(f"Matched: {result.matched}")
```

## Usage Examples

### 1. Basic Text Extraction

```python
from core.ai_validation import OCRValidator

validator = OCRValidator()
result = validator.extract_text("app_screenshot.png")
print(result.text)
```

### 2. Region-Based Validation

```python
# Define button region (x, y, width, height)
button_region = (100, 200, 150, 50)

# Validate text in specific region
result = validator.validate_text_in_region(
    "screenshot.png", 
    "Submit", 
    button_region
)
```

### 3. Text Position Validation

```python
from core.ai_validation import TextPosition

# Check if logo appears in top-left
result = validator.validate_text_position(
    "screenshot.png",
    "MyApp",
    TextPosition.TOP_LEFT
)
```

### 4. Fuzzy Text Matching

```python
from core.ai_validation import create_matcher

matcher = create_matcher(use_ocr_corrections=True)

# Handle common OCR errors
result = matcher.match_with_ocr_correction(
    "5ubmit",  # OCR misread 'S' as '5'
    "Submit"
)
```

### 5. Multi-Element Processing

```python
# Define UI element regions
elements = [
    (50, 100, 200, 40),   # Username field
    (50, 150, 200, 40),   # Password field
    (50, 200, 100, 40),   # Submit button
]

# Extract text from all elements in parallel
results = validator.extract_text_from_elements(
    "form_screenshot.png", 
    elements,
    parallel=True
)
```

## API Reference

### OCRValidator

Main class for OCR text extraction and validation.

#### Methods

- `extract_text(image, region=None, engine=None)`: Extract text from image
- `validate_text_presence(image, expected_text, **kwargs)`: Check if text exists
- `validate_text_in_region(image, expected_text, region)`: Validate text in region
- `find_text_location(image, search_text)`: Find text coordinates
- `validate_text_position(image, text, position)`: Validate text position
- `extract_text_from_elements(image, elements)`: Extract from multiple regions

### TextMatcher

Advanced text matching with fuzzy logic and OCR corrections.

#### Methods

- `match(text, pattern, strategy=None)`: Match text with pattern
- `match_with_ocr_correction(text, pattern)`: Match with OCR error handling
- `find_all_matches(text, pattern)`: Find all occurrences
- `find_best_match(text, candidates)`: Find best matching candidate

## Best Practices

1. **Image Quality**: Ensure screenshots are high quality (min 720p)
2. **Preprocessing**: Enable preprocessing for low-quality images
3. **Region-Based**: Use regions to improve speed and accuracy
4. **Fuzzy Matching**: Use fuzzy matching for dynamic content
5. **Error Handling**: Always check confidence scores
6. **Performance**: Use parallel processing for multiple elements

## Performance Tips

- Use region-based extraction instead of full-page OCR
- Enable preprocessing only when needed
- Cache validators for repeated use
- Use appropriate matching strategies
- Process multiple elements in parallel

## Troubleshooting

### Low Confidence Scores
- Enable image preprocessing
- Increase image resolution
- Try different OCR engines
- Adjust Tesseract configuration

### Text Not Found
- Use fuzzy matching instead of exact
- Enable OCR error corrections
- Check region boundaries
- Verify text is visible

### Performance Issues
- Use smaller regions
- Disable preprocessing if not needed
- Reduce parallel workers
- Use simpler matching strategies

## License

Part of WINTESTLAB project.