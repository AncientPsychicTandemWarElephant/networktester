const puppeteer = require('puppeteer');

async function debugPinIndicators() {
  const browser = await puppeteer.launch({
    headless: "new", // Use new headless mode
    args: ['--no-sandbox', '--disable-setuid-sandbox'] // Add these for Linux
  });

  try {
    const page = await browser.newPage();
    
    // Set viewport to ensure consistent rendering
    await page.setViewport({ width: 1920, height: 1080 });

    // Collect console messages
    const consoleLogs = [];
    page.on('console', msg => {
      consoleLogs.push({
        type: msg.type(),
        text: msg.text(),
        location: msg.location()
      });
    });

    // Collect any page errors
    const pageErrors = [];
    page.on('pageerror', error => {
      pageErrors.push(error.toString());
    });

    console.log('Navigating to page...');
    await page.goto('http://10.0.0.24:4004/tech-tree-from-working.html', {
      waitUntil: 'networkidle2'
    });

    // Wait a bit for any dynamic content to load
    await page.waitForTimeout(2000);

    // Check if the test button exists
    console.log('Looking for test button...');
    // First find all buttons and check their text content
    const buttons = await page.$$eval('button', buttons => 
      buttons.map(b => ({ text: b.textContent, id: b.id, class: b.className }))
    );
    console.log('Found buttons:', buttons);
    
    // Find button with test emoji
    const testButton = await page.evaluateHandle(() => {
      const buttons = document.querySelectorAll('button');
      for (const button of buttons) {
        if (button.textContent.includes('🧪')) {
          return button;
        }
      }
      return null;
    });
    
    const hasTestButton = await page.evaluate(handle => handle !== null, testButton);

    // Take initial screenshot
    await page.screenshot({ path: 'before-click.png', fullPage: true });
    console.log('Initial screenshot saved as before-click.png');

    // Check initial SVG structure
    const svgInfo = await page.evaluate(() => {
      const svg = document.querySelector('svg');
      const mainGroup = document.querySelector('.main-group');
      return {
        svgExists: !!svg,
        svgViewBox: svg?.getAttribute('viewBox'),
        svgWidth: svg?.getAttribute('width'),
        svgHeight: svg?.getAttribute('height'),
        mainGroupExists: !!mainGroup,
        mainGroupTransform: mainGroup?.getAttribute('transform'),
        mainGroupBBox: mainGroup ? mainGroup.getBBox() : null
      };
    });
    console.log('Initial SVG info:', svgInfo);

    // Click the test button
    if (hasTestButton) {
      console.log('Clicking test button...');
      await testButton.click();
    } else {
      // Try to find and click any element that might trigger testPinIndicator
      console.log('Trying to trigger testPinIndicator function directly...');
      await page.evaluate(() => {
        if (typeof testPinIndicator === 'function') {
          testPinIndicator();
        } else {
          console.error('testPinIndicator function not found!');
        }
      });
    }

    // Wait for potential elements to be created
    await page.waitForTimeout(1000);

    // Check for pin indicators
    const pinIndicatorInfo = await page.evaluate(() => {
      const indicators = document.querySelectorAll('.test-pin-indicator');
      const tooltips = document.querySelectorAll('.test-date-tooltip');
      
      const getElementInfo = (elem) => {
        const rect = elem.getBoundingClientRect();
        const computed = window.getComputedStyle(elem);
        const parent = elem.parentElement;
        
        return {
          tagName: elem.tagName,
          className: elem.className.baseVal || elem.className,
          id: elem.id,
          parentTag: parent?.tagName,
          parentClass: parent?.className?.baseVal || parent?.className,
          parentId: parent?.id,
          // Position info
          boundingRect: {
            x: rect.x,
            y: rect.y,
            width: rect.width,
            height: rect.height,
            top: rect.top,
            left: rect.left
          },
          // Style info
          display: computed.display,
          visibility: computed.visibility,
          opacity: computed.opacity,
          position: computed.position,
          transform: computed.transform,
          fill: computed.fill,
          stroke: computed.stroke,
          // For SVG elements
          cx: elem.getAttribute('cx'),
          cy: elem.getAttribute('cy'),
          x: elem.getAttribute('x'),
          y: elem.getAttribute('y'),
          r: elem.getAttribute('r'),
          width: elem.getAttribute('width'),
          height: elem.getAttribute('height'),
          // Raw attributes
          attributes: Array.from(elem.attributes).map(attr => ({
            name: attr.name,
            value: attr.value
          }))
        };
      };

      return {
        indicatorCount: indicators.length,
        tooltipCount: tooltips.length,
        indicators: Array.from(indicators).map(getElementInfo),
        tooltips: Array.from(tooltips).map(getElementInfo),
        // Also check the SVG structure after click
        svgStructure: (() => {
          const svg = document.querySelector('svg');
          const mainGroup = document.querySelector('.main-group');
          if (!svg) return null;
          
          return {
            svgViewBox: svg.getAttribute('viewBox'),
            mainGroupTransform: mainGroup?.getAttribute('transform'),
            // Get all direct children of main-group
            mainGroupChildren: mainGroup ? Array.from(mainGroup.children).map(child => ({
              tagName: child.tagName,
              className: child.className.baseVal || child.className,
              id: child.id
            })) : []
          };
        })()
      };
    });

    console.log('\n=== PIN INDICATOR DEBUG INFO ===');
    console.log('Found indicators:', pinIndicatorInfo.indicatorCount);
    console.log('Found tooltips:', pinIndicatorInfo.tooltipCount);
    
    if (pinIndicatorInfo.indicatorCount > 0) {
      console.log('\nIndicator details:');
      pinIndicatorInfo.indicators.forEach((ind, i) => {
        console.log(`\nIndicator ${i + 1}:`);
        console.log('  Position:', ind.cx || ind.x, ',', ind.cy || ind.y);
        console.log('  Bounding rect:', ind.boundingRect);
        console.log('  Display:', ind.display, 'Visibility:', ind.visibility, 'Opacity:', ind.opacity);
        console.log('  Parent:', ind.parentTag, ind.parentClass);
        console.log('  Transform:', ind.transform);
      });
    }

    // Try to manually create a test element to see where it appears
    const testElementInfo = await page.evaluate(() => {
      const svg = document.querySelector('svg');
      const mainGroup = document.querySelector('.main-group');
      
      if (!svg || !mainGroup) return { error: 'SVG or main-group not found' };

      // Create a test circle in the main group
      const testCircle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
      testCircle.setAttribute('cx', '500');
      testCircle.setAttribute('cy', '300');
      testCircle.setAttribute('r', '50');
      testCircle.setAttribute('fill', 'red');
      testCircle.setAttribute('opacity', '0.8');
      testCircle.classList.add('debug-test-circle');
      mainGroup.appendChild(testCircle);

      // Create another circle at 0,0 for reference
      const originCircle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
      originCircle.setAttribute('cx', '0');
      originCircle.setAttribute('cy', '0');
      originCircle.setAttribute('r', '30');
      originCircle.setAttribute('fill', 'blue');
      originCircle.setAttribute('opacity', '0.8');
      originCircle.classList.add('debug-origin-circle');
      mainGroup.appendChild(originCircle);

      // Get their actual positions
      const testRect = testCircle.getBoundingClientRect();
      const originRect = originCircle.getBoundingClientRect();

      return {
        testCircleCreated: true,
        testCircleRect: {
          x: testRect.x,
          y: testRect.y,
          width: testRect.width,
          height: testRect.height
        },
        originCircleRect: {
          x: originRect.x,
          y: originRect.y,
          width: originRect.width,
          height: originRect.height
        },
        mainGroupTransform: mainGroup.getAttribute('transform'),
        svgViewBox: svg.getAttribute('viewBox')
      };
    });

    console.log('\nTest element creation:', testElementInfo);

    // Take final screenshot
    await page.screenshot({ path: 'after-click.png', fullPage: true });
    console.log('\nFinal screenshot saved as after-click.png');

    // Get the current zoom/pan state
    const zoomPanInfo = await page.evaluate(() => {
      // Try to find any zoom/pan related info
      const svg = document.querySelector('svg');
      const mainGroup = document.querySelector('.main-group');
      
      // Check for any zoom/pan related variables or functions
      const d3Info = typeof d3 !== 'undefined' ? {
        zoomBehavior: typeof d3.zoom === 'function',
        currentTransform: mainGroup ? d3.zoomTransform(mainGroup) : null
      } : null;

      return {
        mainGroupTransform: mainGroup?.getAttribute('transform'),
        svgStyle: svg ? {
          width: svg.style.width,
          height: svg.style.height,
          transform: svg.style.transform
        } : null,
        d3Info
      };
    });

    console.log('\nZoom/Pan info:', zoomPanInfo);

    // Print console logs
    if (consoleLogs.length > 0) {
      console.log('\n=== CONSOLE LOGS ===');
      consoleLogs.forEach(log => {
        console.log(`[${log.type}] ${log.text}`);
      });
    }

    // Print page errors
    if (pageErrors.length > 0) {
      console.log('\n=== PAGE ERRORS ===');
      pageErrors.forEach(error => console.error(error));
    }

    // Try to find elements by searching the entire DOM
    const domSearch = await page.evaluate(() => {
      const searchResults = {
        pinIndicatorsInDOM: [],
        tooltipsInDOM: [],
        svgElements: []
      };

      // Search entire DOM for elements with pin-related classes
      const allElements = document.querySelectorAll('*');
      allElements.forEach(elem => {
        if (elem.classList.contains('test-pin-indicator')) {
          searchResults.pinIndicatorsInDOM.push({
            tag: elem.tagName,
            parent: elem.parentElement?.tagName,
            isInSVG: elem instanceof SVGElement
          });
        }
        if (elem.classList.contains('test-date-tooltip')) {
          searchResults.tooltipsInDOM.push({
            tag: elem.tagName,
            parent: elem.parentElement?.tagName,
            isInSVG: elem instanceof SVGElement
          });
        }
      });

      // Get all SVG elements
      const svgElems = document.querySelectorAll('svg *');
      searchResults.svgElementCount = svgElems.length;
      
      return searchResults;
    });

    console.log('\nDOM Search Results:', domSearch);

  } catch (error) {
    console.error('Error during debugging:', error);
  } finally {
    // Close the browser
    await browser.close();
  }
}

// Run the debug script
debugPinIndicators().catch(console.error);