const puppeteer = require('puppeteer');

(async () => {
  let browser;
  try {
    console.log('Launching browser...');
    browser = await puppeteer.launch({
      headless: 'new', // Use new headless mode
      args: ['--no-sandbox', '--disable-setuid-sandbox']
    });

    const page = await browser.newPage();
    
    // Set viewport size
    await page.setViewport({ width: 1200, height: 800 });

    // Listen for console messages
    page.on('console', msg => {
      console.log(`Browser console ${msg.type()}: ${msg.text()}`);
    });

    // Listen for page errors
    page.on('pageerror', error => {
      console.error(`Page error: ${error.message}`);
    });

    console.log('Navigating to tech tree visualization...');
    await page.goto('http://10.0.0.24:4004/tech-tree-from-working.html', {
      waitUntil: 'networkidle2',
      timeout: 30000
    });

    // Wait for the visualization to render
    console.log('Waiting for tech cards to render...');
    await page.waitForSelector('.tech-card', { timeout: 10000 });
    
    // Get all tech cards
    const cards = await page.$$('.tech-card');
    console.log(`Found ${cards.length} tech cards`);

    if (cards.length === 0) {
      throw new Error('No tech cards found on the page');
    }

    // Take initial screenshot
    await page.screenshot({ path: 'before-drag.png', fullPage: true });
    console.log('Saved screenshot: before-drag.png');

    // Get the first card's position
    const cardHandle = cards[0];
    const cardBox = await cardHandle.boundingBox();
    console.log('Card position:', cardBox);

    // Press and hold spacebar
    console.log('Pressing and holding spacebar...');
    await page.keyboard.down(' ');

    // Start dragging the card
    console.log('Starting drag operation...');
    await page.mouse.move(cardBox.x + cardBox.width / 2, cardBox.y + cardBox.height / 2);
    await page.mouse.down();

    // Move the mouse to simulate dragging
    await page.mouse.move(cardBox.x + 100, cardBox.y + 50, { steps: 10 });

    // Wait a bit to let any animations or indicators appear
    await page.waitForTimeout(500);

    // Take screenshot during drag
    await page.screenshot({ path: 'during-drag.png', fullPage: true });
    console.log('Saved screenshot: during-drag.png');

    // Check for visual indicators
    console.log('\nChecking for visual indicators...');
    
    // Check for pin indicator
    const pinIndicator = await page.$('.pin-indicator');
    if (pinIndicator) {
      console.log('✓ Pin indicator found!');
      const isVisible = await page.evaluate(el => {
        const style = window.getComputedStyle(el);
        return style.display !== 'none' && style.visibility !== 'hidden' && style.opacity !== '0';
      }, pinIndicator);
      console.log(`  - Visibility: ${isVisible ? 'VISIBLE' : 'NOT VISIBLE'}`);
    } else {
      console.log('✗ Pin indicator NOT found');
    }

    // Check for date tooltip
    const dateTooltip = await page.$('.date-tooltip');
    if (dateTooltip) {
      console.log('✓ Date tooltip found!');
      const isVisible = await page.evaluate(el => {
        const style = window.getComputedStyle(el);
        return style.display !== 'none' && style.visibility !== 'hidden' && style.opacity !== '0';
      }, dateTooltip);
      console.log(`  - Visibility: ${isVisible ? 'VISIBLE' : 'NOT VISIBLE'}`);
      
      // Get tooltip text
      const tooltipText = await page.evaluate(el => el.textContent, dateTooltip);
      console.log(`  - Text: ${tooltipText}`);
    } else {
      console.log('✗ Date tooltip NOT found');
    }

    // Check for cards with stroke styling
    const cardsWithStroke = await page.evaluate(() => {
      const cards = document.querySelectorAll('.tech-card');
      const cardsWithStroke = [];
      cards.forEach((card, index) => {
        const rect = card.querySelector('rect');
        if (rect) {
          const stroke = rect.getAttribute('stroke');
          const strokeWidth = rect.getAttribute('stroke-width');
          const computedStyle = window.getComputedStyle(rect);
          const computedStroke = computedStyle.stroke;
          
          if (stroke || strokeWidth || (computedStroke && computedStroke !== 'none')) {
            cardsWithStroke.push({
              index,
              stroke: stroke || computedStroke,
              strokeWidth: strokeWidth || computedStyle.strokeWidth,
              hasStroke: true
            });
          }
        }
      });
      return cardsWithStroke;
    });

    if (cardsWithStroke.length > 0) {
      console.log(`✓ Found ${cardsWithStroke.length} cards with stroke styling:`);
      cardsWithStroke.forEach(card => {
        console.log(`  - Card ${card.index}: stroke="${card.stroke}", stroke-width="${card.strokeWidth}"`);
      });
    } else {
      console.log('✗ No cards with stroke styling found');
    }

    // Check for any other potential indicator elements
    const potentialIndicators = await page.evaluate(() => {
      const elements = [];
      
      // Check for elements that might be indicators based on common patterns
      const selectors = [
        '[class*="indicator"]',
        '[class*="pin"]',
        '[class*="tooltip"]',
        '[class*="drag"]',
        '[class*="snap"]',
        '.vertical-line',
        '.orange-line',
        '.dashed-line'
      ];
      
      selectors.forEach(selector => {
        const found = document.querySelectorAll(selector);
        found.forEach(el => {
          if (el.offsetParent !== null) { // Check if element is visible
            elements.push({
              selector,
              className: el.className,
              id: el.id,
              tagName: el.tagName,
              visible: true
            });
          }
        });
      });
      
      return elements;
    });

    if (potentialIndicators.length > 0) {
      console.log('\nOther potential indicator elements found:');
      potentialIndicators.forEach(el => {
        console.log(`  - ${el.tagName}${el.id ? '#' + el.id : ''}.${el.className} (matched: ${el.selector})`);
      });
    }

    // Release mouse and spacebar
    await page.mouse.up();
    await page.keyboard.up(' ');

    // Take final screenshot
    await page.screenshot({ path: 'after-drag.png', fullPage: true });
    console.log('Saved screenshot: after-drag.png');

    // Check console for any errors
    console.log('\nChecking for JavaScript errors...');
    const jsErrors = await page.evaluate(() => {
      return window.__errors || [];
    });

    if (jsErrors.length > 0) {
      console.log('JavaScript errors found:');
      jsErrors.forEach(error => console.error(error));
    } else {
      console.log('No JavaScript errors detected');
    }

  } catch (error) {
    console.error('Error during test:', error);
  } finally {
    if (browser) {
      console.log('\nTest complete.');
      await browser.close();
    }
  }
})();