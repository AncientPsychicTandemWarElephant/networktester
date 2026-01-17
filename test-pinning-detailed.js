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

    // Inject error tracking
    await page.evaluateOnNewDocument(() => {
      window.__errors = [];
      window.addEventListener('error', (e) => {
        window.__errors.push(e.message);
      });
    });

    console.log('Navigating to page...');
    await page.goto('http://10.0.0.24:4004/tech-tree-from-working.html', {
      waitUntil: 'networkidle2',
      timeout: 30000
    });

    // Wait for tech cards
    await page.waitForSelector('.tech-card', { timeout: 10000 });

    // Get detailed DOM structure before drag
    console.log('\n=== DOM BEFORE DRAG ===');
    const domBefore = await page.evaluate(() => {
      const svg = document.querySelector('svg');
      const body = document.body;
      return {
        svgChildren: svg ? Array.from(svg.children).map(el => ({
          tag: el.tagName,
          class: el.getAttribute('class'),
          id: el.id,
          display: window.getComputedStyle(el).display
        })) : [],
        bodyChildren: Array.from(body.children).map(el => ({
          tag: el.tagName,
          class: el.getAttribute('class'),
          id: el.id,
          display: window.getComputedStyle(el).display
        }))
      };
    });
    console.log('SVG children:', domBefore.svgChildren);
    console.log('Body children:', domBefore.bodyChildren);

    // Start the drag operation
    const card = await page.$('.tech-card');
    const box = await card.boundingBox();

    console.log('\n=== STARTING DRAG WITH SPACEBAR ===');
    await page.keyboard.down(' ');
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    await page.mouse.down();
    await page.mouse.move(box.x + 100, box.y + 50, { steps: 5 });

    // Wait for any dynamic elements to appear
    await page.waitForTimeout(1000);

    // Get detailed DOM structure during drag
    console.log('\n=== DOM DURING DRAG ===');
    const domDuring = await page.evaluate(() => {
      const svg = document.querySelector('svg');
      const body = document.body;
      
      // Look for any new elements
      const allElements = document.querySelectorAll('*');
      const indicators = [];
      
      allElements.forEach(el => {
        const classes = el.className?.toString() || '';
        const id = el.id || '';
        
        if (classes.includes('indicator') || classes.includes('pin') || 
            classes.includes('tooltip') || classes.includes('line') ||
            id.includes('indicator') || id.includes('pin')) {
          
          const rect = el.getBoundingClientRect();
          const style = window.getComputedStyle(el);
          
          indicators.push({
            tag: el.tagName,
            class: classes,
            id: id,
            visible: style.display !== 'none' && style.visibility !== 'hidden',
            opacity: style.opacity,
            position: `${rect.left},${rect.top}`,
            size: `${rect.width}x${rect.height}`,
            zIndex: style.zIndex,
            backgroundColor: style.backgroundColor,
            borderColor: style.borderColor,
            stroke: style.stroke
          });
        }
      });
      
      return {
        svgChildren: svg ? Array.from(svg.children).map(el => ({
          tag: el.tagName,
          class: el.getAttribute('class'),
          id: el.id,
          display: window.getComputedStyle(el).display,
          stroke: el.getAttribute('stroke')
        })) : [],
        bodyChildren: Array.from(body.children).map(el => ({
          tag: el.tagName,
          class: el.getAttribute('class'),
          id: el.id,
          display: window.getComputedStyle(el).display
        })),
        indicators: indicators,
        totalElements: allElements.length
      };
    });
    
    console.log('Total elements:', domDuring.totalElements);
    console.log('SVG children:', domDuring.svgChildren);
    console.log('Body children:', domDuring.bodyChildren);
    console.log('Potential indicators:', domDuring.indicators);

    // Take screenshot
    await page.screenshot({ path: 'drag-in-progress.png' });

    // Check specific selectors
    console.log('\n=== CHECKING SPECIFIC SELECTORS ===');
    const selectors = [
      '.pin-indicator',
      '.date-tooltip',
      '.vertical-line',
      '.pinning-indicator',
      '.snap-indicator',
      '#pin-indicator',
      '[class*="pin"]',
      '[class*="indicator"]',
      'line.indicator',
      'div.tooltip'
    ];

    for (const selector of selectors) {
      const element = await page.$(selector);
      if (element) {
        const info = await page.evaluate(el => {
          const rect = el.getBoundingClientRect();
          const style = window.getComputedStyle(el);
          return {
            found: true,
            visible: style.display !== 'none' && style.visibility !== 'hidden',
            opacity: style.opacity,
            position: `${rect.left},${rect.top}`,
            size: `${rect.width}x${rect.height}`,
            content: el.textContent?.trim()
          };
        }, element);
        console.log(`${selector}: FOUND -`, info);
      } else {
        console.log(`${selector}: NOT FOUND`);
      }
    }

    // Release drag
    await page.mouse.up();
    await page.keyboard.up(' ');

    console.log('\nTest complete. Check the screenshots and console output.');

  } catch (error) {
    console.error('Error:', error);
  } finally {
    if (browser) {
      await browser.close();
    }
  }
})();