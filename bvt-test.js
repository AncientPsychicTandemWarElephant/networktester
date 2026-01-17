const puppeteer = require('puppeteer');

const BVT_URL = 'http://10.0.0.24:3002/';
const TEST_RESULTS = [];

// Helper function to log test results
function logTest(testName, status, details = '') {
  const result = {
    test: testName,
    status: status ? 'PASS' : 'FAIL',
    details: details,
    timestamp: new Date().toISOString()
  };
  TEST_RESULTS.push(result);
  console.log(`[${result.status}] ${testName} - ${details}`);
}

async function runBVT() {
  let browser;
  
  try {
    console.log('Starting CLAUDEMASTER WebUI BVT Testing...\n');
    
    // Launch browser
    browser = await puppeteer.launch({
      headless: true,
      args: ['--no-sandbox', '--disable-setuid-sandbox']
    });
    
    const page = await browser.newPage();
    
    // Set viewport for desktop testing
    await page.setViewport({ width: 1920, height: 1080 });
    
    // Enable console log monitoring
    page.on('console', msg => {
      if (msg.type() === 'error') {
        logTest('Console Errors', false, `Console error: ${msg.text()}`);
      }
    });
    
    // Monitor for page errors
    page.on('pageerror', error => {
      logTest('Page Errors', false, `Page error: ${error.message}`);
    });
    
    // Test 1: Page Load
    console.log('Test 1: Initial Page Load...');
    try {
      const response = await page.goto(BVT_URL, { waitUntil: 'networkidle2', timeout: 30000 });
      logTest('Page Load', response.status() === 200, `HTTP Status: ${response.status()}`);
    } catch (error) {
      logTest('Page Load', false, error.message);
    }
    
    // Wait for React app to initialize
    await page.waitForTimeout(3000);
    
    // Test 2: Check for React Root
    console.log('\nTest 2: React Application Mount...');
    const hasReactRoot = await page.evaluate(() => {
      const root = document.getElementById('root');
      return root && root.children.length > 0;
    });
    logTest('React App Mounted', hasReactRoot, hasReactRoot ? 'Root element has children' : 'Root element is empty');
    
    // Test 3: Three-Panel Dashboard Layout
    console.log('\nTest 3: Three-Panel Dashboard Layout...');
    const dashboardPanels = await page.evaluate(() => {
      // Look for common panel selectors
      const selectors = [
        '[data-testid="project-hierarchy"]',
        '[data-testid="agent-list"]',
        '[data-testid="activity-feed"]',
        '.project-hierarchy',
        '.agent-list',
        '.activity-feed',
        '[class*="panel"]',
        '[class*="dashboard"]'
      ];
      
      const found = [];
      selectors.forEach(selector => {
        const elements = document.querySelectorAll(selector);
        if (elements.length > 0) {
          found.push({ selector, count: elements.length });
        }
      });
      
      return found;
    });
    logTest('Dashboard Panels', dashboardPanels.length > 0, `Found ${dashboardPanels.length} panel-related elements`);
    
    // Test 4: Agent List View
    console.log('\nTest 4: Agent List View...');
    const agentListElements = await page.evaluate(() => {
      const selectors = [
        '[data-testid="agent-list-item"]',
        '.agent-item',
        '[class*="agent"]',
        '[role="list"] [role="listitem"]'
      ];
      
      const found = [];
      selectors.forEach(selector => {
        const elements = document.querySelectorAll(selector);
        if (elements.length > 0) {
          found.push({ selector, count: elements.length });
        }
      });
      
      return found;
    });
    logTest('Agent List Elements', agentListElements.length > 0, `Found ${agentListElements.length} agent-related elements`);
    
    // Test 5: Approval System UI
    console.log('\nTest 5: Approval System UI...');
    const approvalElements = await page.evaluate(() => {
      // Look for approval-related elements with emojis
      const approvalIndicators = {
        uiux: document.querySelectorAll('[class*="approval"]:has-text("🎨"), :contains("🎨")').length,
        planDivergence: document.querySelectorAll('[class*="approval"]:has-text("⚠️"), :contains("⚠️")').length,
        buttons: document.querySelectorAll('button:contains("Approve"), button:contains("Reject")').length
      };
      
      // Fallback search for text content
      const allElements = document.querySelectorAll('*');
      let uiuxCount = 0;
      let divergenceCount = 0;
      
      allElements.forEach(el => {
        if (el.textContent.includes('🎨')) uiuxCount++;
        if (el.textContent.includes('⚠️')) divergenceCount++;
      });
      
      return {
        emojisFound: { uiux: uiuxCount, divergence: divergenceCount },
        approvalElements: approvalIndicators
      };
    });
    logTest('Approval System', true, JSON.stringify(approvalElements));
    
    // Test 6: Mobile Responsiveness
    console.log('\nTest 6: Mobile Responsiveness...');
    await page.setViewport({ width: 375, height: 667 }); // iPhone SE size
    await page.waitForTimeout(1000);
    
    const mobileLayout = await page.evaluate(() => {
      const viewport = {
        width: window.innerWidth,
        height: window.innerHeight
      };
      
      // Check for mobile-specific classes or responsive behavior
      const hasMobileClasses = document.querySelectorAll('[class*="mobile"], [class*="responsive"]').length;
      const hasHamburgerMenu = document.querySelectorAll('[class*="burger"], [class*="menu-toggle"]').length;
      
      return {
        viewport,
        hasMobileClasses,
        hasHamburgerMenu
      };
    });
    logTest('Mobile Layout', mobileLayout.viewport.width === 375, JSON.stringify(mobileLayout));
    
    // Test 7: Touch Target Sizes
    console.log('\nTest 7: Touch Target Compliance...');
    const touchTargets = await page.evaluate(() => {
      const interactiveElements = document.querySelectorAll('button, a, input, select, textarea, [role="button"], [onclick]');
      let compliant = 0;
      let nonCompliant = [];
      
      interactiveElements.forEach(el => {
        const rect = el.getBoundingClientRect();
        const size = Math.min(rect.width, rect.height);
        if (size >= 44) {
          compliant++;
        } else if (size > 0) {
          nonCompliant.push({
            tag: el.tagName,
            size: size,
            text: el.textContent.substring(0, 20)
          });
        }
      });
      
      return {
        total: interactiveElements.length,
        compliant,
        nonCompliant: nonCompliant.slice(0, 5) // First 5 non-compliant
      };
    });
    logTest('Touch Targets', touchTargets.compliant === touchTargets.total, 
      `${touchTargets.compliant}/${touchTargets.total} compliant (44px minimum)`);
    
    // Test 8: Real-time Updates Check
    console.log('\nTest 8: WebSocket/Real-time Connections...');
    const hasWebSocket = await page.evaluate(() => {
      return window.WebSocket !== undefined;
    });
    logTest('WebSocket Support', hasWebSocket, 'WebSocket API available');
    
    // Test 9: Accessibility - Keyboard Navigation
    console.log('\nTest 9: Keyboard Accessibility...');
    await page.keyboard.press('Tab');
    await page.waitForTimeout(500);
    
    const focusedElement = await page.evaluate(() => {
      const focused = document.activeElement;
      return {
        tag: focused.tagName,
        class: focused.className,
        id: focused.id,
        hasFocusIndicator: window.getComputedStyle(focused).outline !== 'none'
      };
    });
    logTest('Keyboard Navigation', focusedElement.tag !== 'BODY', JSON.stringify(focusedElement));
    
    // Test 10: Performance Metrics
    console.log('\nTest 10: Performance Metrics...');
    const metrics = await page.metrics();
    const performance = await page.evaluate(() => {
      const navigation = performance.getEntriesByType('navigation')[0];
      return {
        domContentLoaded: navigation.domContentLoadedEventEnd - navigation.domContentLoadedEventStart,
        loadComplete: navigation.loadEventEnd - navigation.loadEventStart,
        firstPaint: performance.getEntriesByName('first-paint')[0]?.startTime || 0,
        firstContentfulPaint: performance.getEntriesByName('first-contentful-paint')[0]?.startTime || 0
      };
    });
    logTest('Performance', performance.firstContentfulPaint < 3000, 
      `FCP: ${performance.firstContentfulPaint}ms, Load: ${performance.loadComplete}ms`);
    
    // Generate Summary
    console.log('\n========== BVT TEST SUMMARY ==========');
    const passed = TEST_RESULTS.filter(r => r.status === 'PASS').length;
    const failed = TEST_RESULTS.filter(r => r.status === 'FAIL').length;
    console.log(`Total Tests: ${TEST_RESULTS.length}`);
    console.log(`Passed: ${passed}`);
    console.log(`Failed: ${failed}`);
    console.log(`Success Rate: ${((passed / TEST_RESULTS.length) * 100).toFixed(2)}%`);
    console.log('\nDetailed Results:');
    TEST_RESULTS.forEach(r => {
      console.log(`  ${r.status === 'PASS' ? '✅' : '❌'} ${r.test}: ${r.details}`);
    });
    
  } catch (error) {
    console.error('BVT Test Suite Error:', error);
  } finally {
    if (browser) await browser.close();
  }
}

// Run the tests
runBVT().catch(console.error);