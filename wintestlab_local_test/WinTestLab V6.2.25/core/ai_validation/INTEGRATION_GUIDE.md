# WINTESTLAB AI Validation Integration Guide

## Table of Contents
1. [Quick Start](#quick-start)
2. [Integration Overview](#integration-overview)
3. [Configuration Setup](#configuration-setup)
4. [API Key Management](#api-key-management)
5. [Integration with Test Runners](#integration-with-test-runners)
6. [Usage Examples](#usage-examples)
7. [Performance Considerations](#performance-considerations)
8. [Troubleshooting](#troubleshooting)
9. [Best Practices](#best-practices)

## Quick Start

### Installation

```bash
# From WINTESTLAB root directory
cd core/ai_validation
pip install -r requirements.txt

# For visual AI features (optional)
pip install anthropic  # For Claude Vision API
```

### Basic Usage

```python
from core.ai_validation import SmartValidator

# Initialize with all AI capabilities
validator = SmartValidator(
    enable_visual=True,
    enable_ocr=True,
    enable_layout=True,
    enable_failure_analysis=True
)

# Validate a screenshot
result = await validator.validate_screenshot(
    screenshot_path="test_screenshot.png",
    test_name="login_page_test",
    baseline_path="baseline_login.png",
    expected_text=["Username", "Password", "Login"]
)

print(f"Validation {'passed' if result.passed else 'failed'}: {result.summary}")
```

## Integration Overview

The AI Validation system provides four main validation capabilities:

1. **Visual Validation** - Compare screenshots using AI and computer vision
2. **OCR Validation** - Extract and validate text content from UI
3. **Layout Shift Detection** - Detect UI element movement and instability
4. **Failure Analysis** - Intelligent categorization of test failures

### Architecture

```
WINTESTLAB
├── core/
│   ├── ai_validation/
│   │   ├── smart_validator.py      # Unified interface
│   │   ├── visual_ai_validator.py  # Claude Vision + CV fallback
│   │   ├── ocr_validator.py        # Text extraction/validation
│   │   ├── layout_shift_detector.py # Layout stability analysis
│   │   └── failure_categorizer.py  # Intelligent failure analysis
│   └── browser_manager.py          # Browser automation
└── tests/
    └── your_test.py               # Your test implementation
```

## Configuration Setup

### Environment Variables

Create a `.env` file in your project root:

```bash
# Claude API Configuration (for Visual AI)
CLAUDE_API_KEY=your_api_key_here
CLAUDE_MODEL=claude-3-sonnet-20240229

# AI Validation Settings
AI_RATE_LIMIT_RPM=50              # Requests per minute
AI_CACHE_ENABLED=true             # Enable result caching
AI_CACHE_TTL=3600                 # Cache TTL in seconds
AI_CV_FALLBACK=true               # Use CV if Claude unavailable
AI_REQUEST_TIMEOUT=30             # API timeout in seconds
AI_VISUAL_TOLERANCE=0.95          # Visual similarity threshold (0-1)
```

### Programmatic Configuration

```python
from core.ai_validation.config import AIValidationConfig

# Custom configuration
config = AIValidationConfig(
    claude_api_key="your_key",
    rate_limit_requests_per_minute=100,
    enable_cache=True,
    cache_ttl_seconds=7200,
    enable_cv_fallback=True,
    default_visual_tolerance=0.98
)

# Initialize validator with custom config
from core.ai_validation.visual_ai_validator import VisualAIValidator
visual_validator = VisualAIValidator(config=config)
```

## API Key Management

### Secure Storage Options

1. **Environment Variables** (Recommended for development)
   ```bash
   export CLAUDE_API_KEY="sk-ant-..."
   ```

2. **Secrets File** (For production)
   ```python
   # config/secrets.json (add to .gitignore)
   {
       "claude_api_key": "sk-ant-...",
       "other_secrets": "..."
   }
   ```

3. **Key Management Service** (Enterprise)
   ```python
   from your_kms import get_secret
   
   config = AIValidationConfig(
       claude_api_key=get_secret("claude-api-key")
   )
   ```

### API Key Security Best Practices

- Never commit API keys to version control
- Use environment-specific keys (dev/staging/prod)
- Rotate keys regularly
- Monitor API usage for anomalies
- Use rate limiting to prevent abuse

## Integration with Test Runners

### Playwright Integration

```python
from playwright.async_api import async_playwright
from core.ai_validation import SmartValidator

class PlaywrightAITest:
    def __init__(self):
        self.validator = SmartValidator()
    
    async def test_with_ai_validation(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page()
            
            # Navigate and interact
            await page.goto("https://example.com/login")
            await page.fill("#username", "testuser")
            await page.fill("#password", "testpass")
            
            # Capture screenshot for validation
            screenshot_path = "login_filled.png"
            await page.screenshot(path=screenshot_path)
            
            # AI Validation
            result = await self.validator.validate_screenshot(
                screenshot_path=screenshot_path,
                test_name="login_form_filled",
                expected_text=["testuser", "Login"],
                baseline_path="baselines/login_form.png"
            )
            
            assert result.passed, f"Validation failed: {result.summary}"
            
            await browser.close()
```

### Puppeteer Integration

```python
from pyppeteer import launch
from core.ai_validation import SmartValidator

class PuppeteerAITest:
    def __init__(self):
        self.validator = SmartValidator()
    
    async def test_with_ai_validation(self):
        browser = await launch()
        page = await browser.newPage()
        
        # Test actions
        await page.goto("https://example.com")
        await page.screenshot({'path': 'homepage.png'})
        
        # Validate with AI
        result = await self.validator.validate_screenshot(
            screenshot_path="homepage.png",
            test_name="homepage_test",
            expected_text=["Welcome", "Products", "Contact"]
        )
        
        if not result.passed:
            print(f"Failed: {result.summary}")
            for rec in result.recommendations:
                print(f"  - {rec}")
        
        await browser.close()
```

### WINTESTLAB Test Runner Integration

```python
# wintestlab_test.py
from core.browser_manager import BrowserManager
from core.ai_validation import SmartValidator

class WinTestLabAITest:
    def __init__(self):
        self.browser_manager = BrowserManager()
        self.validator = SmartValidator()
    
    async def run_test(self):
        # Launch browser through WINTESTLAB
        browser = await self.browser_manager.launch_browser('chrome')
        page = await browser.new_page()
        
        try:
            # Execute test steps
            await page.goto("https://example.com/dashboard")
            
            # Capture for validation
            screenshot = await page.screenshot()
            
            # Multiple validation types
            result = await self.validator.validate_screenshot(
                screenshot_path=screenshot,
                test_name="dashboard_validation",
                baseline_path="baselines/dashboard.png",
                expected_text=["Dashboard", "Analytics", "Reports"],
                layout_baseline="baselines/dashboard_layout.png",
                regions_of_interest=[
                    (0, 0, 1920, 100),      # Header
                    (0, 100, 300, 800),     # Sidebar
                    (300, 100, 1620, 800)   # Main content
                ]
            )
            
            # Detailed validation results
            if result.visual_result:
                print(f"Visual similarity: {result.visual_result.similarity:.2%}")
            
            if result.ocr_result:
                print(f"Text found: {result.ocr_result.extracted_text}")
            
            if result.layout_result:
                print(f"Layout stable: {result.layout_result.is_stable}")
            
            return result.passed
            
        finally:
            await browser.close()
```

## Usage Examples

### 1. Visual Validation Only

```python
from core.ai_validation import SmartValidator

validator = SmartValidator(
    enable_visual=True,
    enable_ocr=False,
    enable_layout=False,
    visual_threshold=0.95
)

result = await validator.validate_screenshot(
    screenshot_path="current.png",
    test_name="visual_only_test",
    baseline_path="baseline.png"
)
```

### 2. OCR Text Validation

```python
from core.ai_validation import OCRValidator

ocr = OCRValidator()

# Extract all text
result = ocr.extract_text("screenshot.png")
print(f"Found text: {result.text}")

# Validate specific text
match = ocr.validate_text_presence(
    "screenshot.png",
    "Submit Order",
    use_fuzzy_matching=True
)
```

### 3. Layout Shift Detection

```python
from core.ai_validation.layout_shift_detector import LayoutShiftDetector

detector = LayoutShiftDetector(
    pixel_tolerance=5,
    shift_threshold=0.05
)

result = detector.analyze_layout_shift(
    "baseline.png",
    "current.png"
)

print(f"CLS Score: {result.cls_score}")
print(f"Severity: {result.severity.value}")
```

### 4. Smart Failure Analysis

```python
from core.ai_validation import SmartValidator

validator = SmartValidator(enable_failure_analysis=True)

# When a test fails
try:
    # ... test code ...
    raise Exception("Element not found: #submit-button")
except Exception as e:
    analysis = validator.analyze_failure(
        error_message=str(e),
        test_name="submit_form_test"
    )
    
    print(f"Failure category: {analysis.category.value}")
    print(f"Root cause: {analysis.root_cause}")
    print("Suggested fixes:")
    for fix in analysis.suggested_fixes:
        print(f"  - {fix}")
```

### 5. Batch Validation

```python
async def validate_multiple_pages():
    validator = SmartValidator()
    
    pages = [
        {"name": "home", "url": "/", "text": ["Welcome"]},
        {"name": "about", "url": "/about", "text": ["About Us"]},
        {"name": "contact", "url": "/contact", "text": ["Contact"]}
    ]
    
    results = []
    for page_info in pages:
        # Navigate and capture screenshot
        screenshot_path = f"{page_info['name']}.png"
        
        result = await validator.validate_screenshot(
            screenshot_path=screenshot_path,
            test_name=f"test_{page_info['name']}_page",
            expected_text=page_info['text']
        )
        results.append(result)
    
    # Generate batch report
    report = validator.generate_validation_report()
    print(report)
```

### 6. Region-Based Validation

```python
# Define regions for focused validation
header_region = (0, 0, 1920, 100)
sidebar_region = (0, 100, 300, 800)
content_region = (300, 100, 1620, 800)

result = await validator.validate_screenshot(
    screenshot_path="page.png",
    test_name="region_validation",
    baseline_path="baseline.png",
    regions_of_interest=[header_region, sidebar_region, content_region]
)
```

### 7. Custom Matching Strategies

```python
from core.ai_validation import create_matcher, MatchStrategy

# Fuzzy matching for dynamic content
fuzzy_matcher = create_matcher(
    strategy=MatchStrategy.FUZZY,
    use_ocr_corrections=True
)

result = fuzzy_matcher.match_with_ocr_correction(
    "5ubmit 0rder",  # OCR errors
    "Submit Order"
)

# Regex matching
regex_matcher = create_matcher(strategy=MatchStrategy.REGEX)
result = regex_matcher.match(
    "Order #12345 confirmed",
    r"Order #\d+ confirmed"
)
```

## Performance Considerations

### 1. Caching Strategy

```python
# Enable caching for repeated validations
validator = SmartValidator(
    enable_cache=True,
    cache_ttl_seconds=3600  # 1 hour
)

# First call - hits API/processes image
result1 = await validator.validate_screenshot("test.png", "test1")

# Second call - returns cached result
result2 = await validator.validate_screenshot("test.png", "test1")
```

### 2. Parallel Processing

```python
import asyncio

async def parallel_validation():
    validator = SmartValidator()
    
    # Run multiple validations concurrently
    tasks = [
        validator.validate_screenshot(f"page{i}.png", f"test{i}")
        for i in range(5)
    ]
    
    results = await asyncio.gather(*tasks)
    return results
```

### 3. Resource Optimization

```python
# Optimize for speed over accuracy
fast_validator = SmartValidator(
    enable_visual=True,
    enable_ocr=False,  # Skip OCR if not needed
    enable_layout=False,  # Skip layout analysis
    visual_threshold=0.90  # Lower threshold
)

# Optimize for specific regions
result = await fast_validator.validate_screenshot(
    screenshot_path="page.png",
    test_name="quick_check",
    regions_of_interest=[(100, 100, 200, 200)]  # Small region only
)
```

### 4. Rate Limiting

```python
from core.ai_validation.config import AIValidationConfig

# Configure rate limiting
config = AIValidationConfig(
    rate_limit_requests_per_minute=30,  # Conservative limit
    rate_limit_burst_size=5,  # Allow small bursts
    rate_limit_cooldown_seconds=2.0  # Wait between requests
)
```

## Troubleshooting

### Common Issues and Solutions

#### 1. API Key Not Found
```
Error: CLAUDE_API_KEY not set
```
**Solution:**
```bash
export CLAUDE_API_KEY="your-api-key"
# Or use CV fallback
export AI_CV_FALLBACK=true
```

#### 2. Low OCR Confidence
```
Warning: OCR confidence below threshold (0.7)
```
**Solution:**
```python
# Enable preprocessing
validator = OCRValidator(preprocess=True)

# Use specific OCR engine
result = validator.extract_text(
    "screenshot.png",
    engine="tesseract",  # or "easyocr"
    config="--psm 6"  # Page segmentation mode
)
```

#### 3. Visual Validation Too Strict
```
Failed: Visual similarity 94.5% (threshold: 95%)
```
**Solution:**
```python
# Adjust threshold
validator = SmartValidator(visual_threshold=0.90)

# Or ignore specific regions
result = await validator.validate_screenshot(
    screenshot_path="page.png",
    test_name="test",
    baseline_path="baseline.png",
    ignore_regions=[(0, 0, 200, 50)]  # Ignore timestamp area
)
```

#### 4. Layout Shifts from Animations
```
Layout validation failed: 5 elements shifted
```
**Solution:**
```python
# Wait for animations to complete
await page.wait_for_timeout(1000)

# Or increase tolerance
detector = LayoutShiftDetector(
    pixel_tolerance=10,  # Allow 10px movement
    shift_threshold=0.1  # 10% threshold
)
```

#### 5. Rate Limit Exceeded
```
Error: Rate limit exceeded (429)
```
**Solution:**
```python
# Reduce request rate
config.rate_limit_requests_per_minute = 20

# Enable caching
config.enable_cache = True
config.cache_ttl_seconds = 7200  # 2 hours
```

### Debug Mode

Enable detailed logging for troubleshooting:

```python
import logging

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

# Or for specific module
logger = logging.getLogger('core.ai_validation')
logger.setLevel(logging.DEBUG)
```

## Best Practices

### 1. Baseline Management

```python
# Store baselines with version control
baselines/
├── v1.0/
│   ├── login_page.png
│   └── dashboard.png
└── v2.0/
    ├── login_page.png
    └── dashboard.png

# Reference versioned baselines
baseline_path = f"baselines/v{VERSION}/login_page.png"
```

### 2. Test Organization

```python
class LoginPageValidator:
    """Encapsulate validation logic for login page"""
    
    def __init__(self):
        self.validator = SmartValidator()
        self.baseline = "baselines/login_page.png"
        self.expected_elements = ["Username", "Password", "Login"]
    
    async def validate(self, screenshot_path):
        return await self.validator.validate_screenshot(
            screenshot_path=screenshot_path,
            test_name="login_page_validation",
            baseline_path=self.baseline,
            expected_text=self.expected_elements
        )
```

### 3. Error Handling

```python
async def safe_validation(screenshot_path, test_name):
    try:
        result = await validator.validate_screenshot(
            screenshot_path=screenshot_path,
            test_name=test_name
        )
        return result
    except FileNotFoundError:
        logger.error(f"Screenshot not found: {screenshot_path}")
        return None
    except Exception as e:
        logger.error(f"Validation error: {e}")
        # Analyze the failure
        analysis = validator.analyze_failure(str(e))
        logger.info(f"Failure category: {analysis.category.value}")
        return None
```

### 4. CI/CD Integration

```yaml
# .github/workflows/visual-tests.yml
name: Visual Regression Tests

on: [push, pull_request]

jobs:
  visual-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Setup Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install -r core/ai_validation/requirements.txt
      
      - name: Run visual tests
        env:
          CLAUDE_API_KEY: ${{ secrets.CLAUDE_API_KEY }}
          AI_CV_FALLBACK: true
        run: |
          python -m pytest tests/visual_tests.py
      
      - name: Upload validation reports
        if: failure()
        uses: actions/upload-artifact@v2
        with:
          name: validation-reports
          path: validation_results/
```

### 5. Monitoring and Metrics

```python
# Track validation metrics over time
async def run_with_metrics():
    validator = SmartValidator()
    
    # Run validation
    result = await validator.validate_screenshot(...)
    
    # Get metrics
    metrics = validator.get_validation_metrics()
    
    # Log to monitoring system
    statsd.gauge('validation.pass_rate', metrics['pass_rate'])
    statsd.gauge('validation.visual_similarity', metrics['average_visual_similarity'])
    statsd.increment('validation.total', 1)
    
    if not result.passed:
        statsd.increment('validation.failures', 1)
```

## Advanced Features

### Custom Validators

```python
from core.ai_validation.base import BaseValidator

class CustomValidator(BaseValidator):
    """Custom validation logic"""
    
    async def validate(self, screenshot_path, **kwargs):
        # Your custom validation logic
        passed = await self.check_custom_criteria(screenshot_path)
        
        return ValidationResult(
            passed=passed,
            confidence=0.95,
            message="Custom validation completed"
        )

# Register with SmartValidator
validator = SmartValidator()
validator.register_custom_validator('custom', CustomValidator())
```

### Webhook Integration

```python
async def validation_with_webhook(screenshot_path, test_name):
    result = await validator.validate_screenshot(
        screenshot_path=screenshot_path,
        test_name=test_name
    )
    
    # Send results to webhook
    if not result.passed:
        await send_webhook({
            'test': test_name,
            'status': 'failed',
            'summary': result.summary,
            'recommendations': result.recommendations
        })
```

### Historical Analysis

```python
# Analyze validation trends
trends = validator.failure_categorizer.get_failure_trends(days=30)

print(f"Total failures: {trends['total_failures']}")
print(f"Most common category: {trends['top_category']}")
print(f"Average resolution time: {trends['avg_resolution_time']}s")

# Export for analysis
validator.export_validation_history(
    "validation_history.json",
    format='json'
)
```

## Conclusion

The WINTESTLAB AI Validation system provides comprehensive test validation capabilities through:

- **Visual AI** - Intelligent screenshot comparison
- **OCR** - Text extraction and validation
- **Layout Analysis** - Stability and shift detection
- **Failure Intelligence** - Smart categorization and recommendations

By following this guide, you can integrate AI-powered validation into your existing test infrastructure, improving test reliability and reducing false positives.

For additional support:
- Check the [examples/](../../examples/) directory for more code samples
- Review the [API documentation](./API_REFERENCE.md)
- Submit issues on the project repository