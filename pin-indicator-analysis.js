const puppeteer = require('puppeteer');

async function analyzeIndicatorIssue() {
  const browser = await puppeteer.launch({
    headless: "new",
    args: ['--no-sandbox', '--disable-setuid-sandbox']
  });

  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1920, height: 1080 });

    console.log('Navigating to page...');
    await page.goto('http://10.0.0.24:4004/tech-tree-from-working.html', {
      waitUntil: 'networkidle2'
    });

    await page.waitForTimeout(2000);

    // Click test button
    await page.evaluate(() => {
      const buttons = document.querySelectorAll('button');
      for (const button of buttons) {
        if (button.textContent.includes('🧪')) {
          button.click();
          break;
        }
      }
    });

    await page.waitForTimeout(1000);

    // Analyze the indicator in detail
    const analysis = await page.evaluate(() => {
      const indicator = document.querySelector('.test-pin-indicator');
      const tooltip = document.querySelector('.test-date-tooltip');
      const svg = document.querySelector('svg');
      const mainGroup = document.querySelector('.main-group');

      if (!indicator) return { error: 'No indicator found' };

      // Get the actual attributes
      const indicatorAttrs = {};
      for (const attr of indicator.attributes) {
        indicatorAttrs[attr.name] = attr.value;
      }

      // Get computed styles
      const indicatorStyles = window.getComputedStyle(indicator);
      const svgRect = svg.getBoundingClientRect();
      const indicatorRect = indicator.getBoundingClientRect();

      // Check if it's a line element
      const isLine = indicator.tagName.toLowerCase() === 'line';
      
      // For line elements, check the coordinates
      let lineCoords = null;
      if (isLine) {
        lineCoords = {
          x1: indicator.getAttribute('x1'),
          y1: indicator.getAttribute('y1'),
          x2: indicator.getAttribute('x2'),
          y2: indicator.getAttribute('y2'),
          // Calculate actual length
          length: Math.sqrt(
            Math.pow(parseFloat(indicator.getAttribute('x2')) - parseFloat(indicator.getAttribute('x1')), 2) +
            Math.pow(parseFloat(indicator.getAttribute('y2')) - parseFloat(indicator.getAttribute('y1')), 2)
          )
        };
      }

      // Get tooltip info
      const tooltipInfo = tooltip ? {
        text: tooltip.textContent,
        x: tooltip.getAttribute('x'),
        y: tooltip.getAttribute('y'),
        attributes: Array.from(tooltip.attributes).map(a => ({ name: a.name, value: a.value }))
      } : null;

      return {
        indicator: {
          tagName: indicator.tagName,
          attributes: indicatorAttrs,
          boundingRect: {
            x: indicatorRect.x,
            y: indicatorRect.y,
            width: indicatorRect.width,
            height: indicatorRect.height,
            top: indicatorRect.top,
            left: indicatorRect.left
          },
          computedStyles: {
            stroke: indicatorStyles.stroke,
            strokeWidth: indicatorStyles.strokeWidth,
            strokeDasharray: indicatorStyles.strokeDasharray,
            opacity: indicatorStyles.opacity,
            display: indicatorStyles.display,
            visibility: indicatorStyles.visibility
          },
          lineCoords,
          parent: {
            tagName: indicator.parentElement.tagName,
            className: indicator.parentElement.className.baseVal || indicator.parentElement.className
          }
        },
        tooltip: tooltipInfo,
        svg: {
          viewBox: svg.getAttribute('viewBox'),
          width: svg.getAttribute('width'),
          height: svg.getAttribute('height'),
          boundingRect: {
            x: svgRect.x,
            y: svgRect.y,
            width: svgRect.width,
            height: svgRect.height
          }
        },
        mainGroupTransform: mainGroup?.getAttribute('transform')
      };
    });

    console.log('\n=== DETAILED ANALYSIS ===');
    console.log(JSON.stringify(analysis, null, 2));

    // Now let's check what happens when we modify the line coordinates
    const modificationTest = await page.evaluate(() => {
      const indicator = document.querySelector('.test-pin-indicator');
      if (!indicator || indicator.tagName.toLowerCase() !== 'line') {
        return { error: 'Not a line element' };
      }

      // Store original values
      const original = {
        x1: indicator.getAttribute('x1'),
        y1: indicator.getAttribute('y1'),
        x2: indicator.getAttribute('x2'),
        y2: indicator.getAttribute('y2')
      };

      // Try different coordinates
      const tests = [];

      // Test 1: Horizontal line at a visible position
      indicator.setAttribute('x1', '100');
      indicator.setAttribute('y1', '300');
      indicator.setAttribute('x2', '200');
      indicator.setAttribute('y2', '300');
      tests.push({
        test: 'Horizontal line at 300px',
        rect: indicator.getBoundingClientRect(),
        visible: indicator.getBoundingClientRect().width > 0
      });

      // Test 2: Vertical line with proper height
      indicator.setAttribute('x1', '500');
      indicator.setAttribute('y1', '200');
      indicator.setAttribute('x2', '500');
      indicator.setAttribute('y2', '600');
      tests.push({
        test: 'Vertical line 200-600px',
        rect: indicator.getBoundingClientRect(),
        visible: indicator.getBoundingClientRect().height > 0
      });

      return { original, tests };
    });

    console.log('\n=== COORDINATE MODIFICATION TEST ===');
    console.log(JSON.stringify(modificationTest, null, 2));

    // Take screenshot with modified indicator
    await page.screenshot({ path: 'modified-indicator.png', fullPage: true });

  } catch (error) {
    console.error('Error:', error);
  } finally {
    await browser.close();
  }
}

analyzeIndicatorIssue().catch(console.error);