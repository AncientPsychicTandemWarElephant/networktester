const puppeteer = require('puppeteer');

(async () => {
  let browser;
  try {
    console.log('Launching browser...');
    browser = await puppeteer.launch({
      headless: 'new',
      args: ['--no-sandbox', '--disable-setuid-sandbox']
    });

    const page = await browser.newPage();
    await page.setViewport({ width: 1200, height: 800 });

    // Enable detailed console logging
    page.on('console', msg => {
      console.log(`Browser: ${msg.type()} - ${msg.text()}`);
    });

    console.log('Navigating to page...');
    await page.goto('http://10.0.0.24:4004/tech-tree-from-working.html', {
      waitUntil: 'networkidle2'
    });

    // Wait for tech cards
    await page.waitForSelector('.tech-card', { timeout: 10000 });

    // Check what JavaScript variables and functions are available
    console.log('\n=== CHECKING JAVASCRIPT CONTEXT ===');
    const jsContext = await page.evaluate(() => {
      const context = {
        hasD3: typeof d3 !== 'undefined',
        d3Version: typeof d3 !== 'undefined' ? d3.version : null,
        globalVars: Object.keys(window).filter(key => 
          !key.startsWith('__') && 
          typeof window[key] !== 'function' &&
          ['simulation', 'nodes', 'links', 'svg', 'isPinning', 'pinnedPositions'].includes(key)
        ),
        eventListeners: {},
        pinningRelated: {}
      };

      // Check for pinning-related variables
      if (typeof window.isPinning !== 'undefined') {
        context.pinningRelated.isPinning = window.isPinning;
      }
      if (typeof window.pinnedPositions !== 'undefined') {
        context.pinningRelated.pinnedPositions = window.pinnedPositions;
      }
      if (typeof window.pinIndicator !== 'undefined') {
        context.pinningRelated.pinIndicator = true;
      }
      if (typeof window.dateTooltip !== 'undefined') {
        context.pinningRelated.dateTooltip = true;
      }

      // Check event listeners on document
      const events = ['keydown', 'keyup', 'mousedown', 'mouseup', 'mousemove'];
      events.forEach(event => {
        // This is a crude check - just seeing if we can trigger the event
        try {
          const hasListener = document.dispatchEvent(new Event(event));
          context.eventListeners[event] = hasListener;
        } catch (e) {
          context.eventListeners[event] = false;
        }
      });

      return context;
    });
    console.log('JavaScript context:', JSON.stringify(jsContext, null, 2));

    // Check the drag behavior implementation
    console.log('\n=== CHECKING DRAG BEHAVIOR ===');
    const dragInfo = await page.evaluate(() => {
      const info = {
        hasDragBehavior: false,
        dragFunctions: [],
        techCardEvents: []
      };

      // Check if d3 drag behavior exists
      if (typeof d3 !== 'undefined' && d3.drag) {
        info.hasDragBehavior = true;
        
        // Try to find drag-related functions
        const techCard = document.querySelector('.tech-card');
        if (techCard) {
          // Get the parent g element
          const gElement = techCard.closest('g');
          if (gElement && gElement.__on) {
            info.techCardEvents = gElement.__on.map(e => e.type);
          }
        }
      }

      // Check for drag functions in the global scope
      for (let key in window) {
        if (key.toLowerCase().includes('drag') && typeof window[key] === 'function') {
          info.dragFunctions.push(key);
        }
      }

      return info;
    });
    console.log('Drag behavior info:', JSON.stringify(dragInfo, null, 2));

    // Simulate spacebar press and check what happens
    console.log('\n=== SIMULATING SPACEBAR PRESS ===');
    await page.keyboard.down(' ');
    
    // Check if isPinning changed
    const pinningState = await page.evaluate(() => {
      return {
        isPinning: window.isPinning,
        bodyClasses: document.body.className,
        svgClasses: document.querySelector('svg')?.className?.baseVal || ''
      };
    });
    console.log('After spacebar press:', pinningState);

    // Try to manually trigger the pinning mode
    console.log('\n=== MANUALLY TRIGGERING PINNING MODE ===');
    const manualPinning = await page.evaluate(() => {
      // Try to set isPinning manually
      window.isPinning = true;
      
      // Try to find and call any pinning-related functions
      const results = {
        isPinningSet: window.isPinning,
        functionsFound: [],
        elementsCreated: []
      };

      // Look for functions that might create indicators
      for (let key in window) {
        if (key.toLowerCase().includes('pin') || key.toLowerCase().includes('indicator')) {
          if (typeof window[key] === 'function') {
            results.functionsFound.push(key);
          }
        }
      }

      // Try to create pin indicator manually
      const svg = d3.select('svg');
      if (svg && !svg.select('.pin-indicator').node()) {
        svg.append('line')
          .attr('class', 'pin-indicator')
          .style('stroke', 'orange')
          .style('stroke-width', '2px')
          .style('stroke-dasharray', '5,5')
          .attr('x1', 100)
          .attr('x2', 100)
          .attr('y1', 0)
          .attr('y2', 1000);
        results.elementsCreated.push('pin-indicator line');
      }

      // Try to create date tooltip manually
      if (!d3.select('.date-tooltip').node()) {
        d3.select('body').append('div')
          .attr('class', 'date-tooltip')
          .style('position', 'absolute')
          .style('background', 'rgba(0,0,0,0.8)')
          .style('color', 'white')
          .style('padding', '5px')
          .style('border-radius', '3px')
          .text('2025 Q1');
        results.elementsCreated.push('date-tooltip div');
      }

      return results;
    });
    console.log('Manual pinning results:', manualPinning);

    // Take screenshot to see if elements were created
    await page.screenshot({ path: 'manual-pinning-test.png' });

    // Check the actual source code for pinning implementation
    console.log('\n=== CHECKING SOURCE CODE ===');
    const sourceCheck = await page.evaluate(() => {
      const scriptTags = Array.from(document.querySelectorAll('script'));
      const results = {
        totalScripts: scriptTags.length,
        pinningReferences: [],
        indicatorReferences: []
      };

      scriptTags.forEach((script, index) => {
        const content = script.innerHTML;
        if (content.includes('isPinning')) {
          results.pinningReferences.push(`Script ${index}: found isPinning`);
        }
        if (content.includes('pin-indicator') || content.includes('pinIndicator')) {
          results.indicatorReferences.push(`Script ${index}: found pin indicator reference`);
        }
        if (content.includes('date-tooltip') || content.includes('dateTooltip')) {
          results.indicatorReferences.push(`Script ${index}: found date tooltip reference`);
        }
      });

      return results;
    });
    console.log('Source code check:', sourceCheck);

    await page.keyboard.up(' ');

  } catch (error) {
    console.error('Error:', error);
  } finally {
    if (browser) {
      await browser.close();
    }
  }
})();