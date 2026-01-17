#!/usr/bin/env python3
"""
CLAUDEMASTER WebUI Comprehensive Browser Testing
Tests all functionality including the critical agent list display format
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import os
from datetime import datetime

class ClaudemasterTester:
    def __init__(self):
        self.base_url = "http://10.0.0.24:3002/"
        self.driver = None
        self.test_results = []
        self.screenshot_dir = "/home/nicktrevean/claudemaster_screenshots"
        
    def setup(self):
        """Setup browser and create screenshot directory"""
        os.makedirs(self.screenshot_dir, exist_ok=True)
        
        # Chrome options for headless mode
        options = webdriver.ChromeOptions()
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--headless')
        options.binary_location = '/usr/bin/chromium-browser'
        
        try:
            self.driver = webdriver.Chrome(options=options)
            self.log("SUCCESS", "Browser initialized")
        except Exception as e:
            self.log("ERROR", f"Failed to initialize browser: {e}")
            raise
    
    def log(self, level, message):
        """Log test results"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {level}: {message}"
        print(log_entry)
        self.test_results.append(log_entry)
    
    def take_screenshot(self, name):
        """Take screenshot with descriptive name"""
        filename = f"{self.screenshot_dir}/{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        self.driver.save_screenshot(filename)
        self.log("INFO", f"Screenshot saved: {filename}")
        return filename
    
    def test_initial_page_load(self):
        """Test 1: Initial Page Load"""
        self.log("TEST", "Starting Initial Page Load Test")
        
        try:
            self.driver.get(self.base_url)
            time.sleep(3)  # Wait for page to fully load
            
            self.take_screenshot("01_initial_page_load")
            
            # Check page title
            title = self.driver.title
            self.log("INFO", f"Page title: {title}")
            
            # Check if page loaded completely
            page_state = self.driver.execute_script("return document.readyState")
            if page_state == "complete":
                self.log("SUCCESS", "Page loaded completely")
            else:
                self.log("WARNING", f"Page state: {page_state}")
            
            # Identify all visible elements
            visible_elements = self.driver.find_elements(By.XPATH, "//*[not(self::script) and not(self::style)]")
            self.log("INFO", f"Found {len(visible_elements)} visible elements")
            
        except Exception as e:
            self.log("ERROR", f"Initial page load failed: {e}")
            self.take_screenshot("01_error_initial_load")
    
    def test_three_panel_dashboard(self):
        """Test 2: Three-Panel Dashboard Verification"""
        self.log("TEST", "Starting Three-Panel Dashboard Test")
        
        try:
            # Look for panel containers
            panels = self.driver.find_elements(By.CSS_SELECTOR, "[class*='panel'], [class*='column'], [class*='container']")
            self.log("INFO", f"Found {len(panels)} potential panel containers")
            
            # Take full page screenshot
            self.take_screenshot("02_full_dashboard")
            
            # Try to identify specific panels
            # Left panel - Project Hierarchy
            try:
                left_panel = self.driver.find_element(By.XPATH, "//*[contains(text(), 'Project') or contains(text(), 'Hierarchy')]/..")
                self.log("SUCCESS", "Found Project Hierarchy panel")
                self.driver.execute_script("arguments[0].scrollIntoView(true);", left_panel)
                self.take_screenshot("02_left_panel_project_hierarchy")
            except:
                self.log("WARNING", "Could not locate Project Hierarchy panel")
            
            # Center panel - Agent List
            try:
                agent_panel = self.driver.find_element(By.XPATH, "//*[contains(text(), 'Agent') or contains(text(), 'Agents')]/..")
                self.log("SUCCESS", "Found Agent List panel")
                self.driver.execute_script("arguments[0].scrollIntoView(true);", agent_panel)
                self.take_screenshot("02_center_panel_agent_list")
            except:
                self.log("WARNING", "Could not locate Agent List panel")
            
            # Right panel - Live Activity Feed
            try:
                activity_panel = self.driver.find_element(By.XPATH, "//*[contains(text(), 'Activity') or contains(text(), 'Feed') or contains(text(), 'Live')]/..")
                self.log("SUCCESS", "Found Live Activity Feed panel")
                self.driver.execute_script("arguments[0].scrollIntoView(true);", activity_panel)
                self.take_screenshot("02_right_panel_activity_feed")
            except:
                self.log("WARNING", "Could not locate Live Activity Feed panel")
                
        except Exception as e:
            self.log("ERROR", f"Three-panel dashboard test failed: {e}")
    
    def test_agent_list_critical(self):
        """Test 3: Agent List Testing (CRITICAL - Must be vertical list, not cards)"""
        self.log("TEST", "Starting CRITICAL Agent List Test")
        
        try:
            # Look for agent list container
            agent_containers = self.driver.find_elements(By.CSS_SELECTOR, "[class*='agent'], [class*='list'], [class*='agents']")
            self.log("INFO", f"Found {len(agent_containers)} potential agent containers")
            
            # Check for vertical list layout (not cards)
            # Cards typically have specific CSS like 'card', 'grid', or use flexbox with wrap
            card_elements = self.driver.find_elements(By.CSS_SELECTOR, "[class*='card']")
            grid_elements = self.driver.find_elements(By.CSS_SELECTOR, "[class*='grid']")
            
            if card_elements:
                self.log("CRITICAL", f"FOUND CARD ELEMENTS - This is a BUG! Agents should be in vertical list, not cards. Found {len(card_elements)} card elements")
                self.take_screenshot("03_BUG_agents_displayed_as_cards")
            else:
                self.log("SUCCESS", "No card elements found - agents may be in correct vertical list format")
            
            if grid_elements:
                self.log("WARNING", f"Found grid layout elements - verify if agents are in grid (bug) or vertical list (correct)")
            
            # Look for list items
            list_items = self.driver.find_elements(By.CSS_SELECTOR, "li, [role='listitem'], .list-item, .agent-item")
            self.log("INFO", f"Found {len(list_items)} list items")
            
            # Check for agent information
            for i, item in enumerate(list_items[:5]):  # Check first 5 items
                try:
                    text = item.text
                    if any(keyword in text.lower() for keyword in ['agent', 'status', 'active', 'inactive']):
                        self.log("INFO", f"Agent item {i+1}: {text[:100]}...")
                        
                        # Check if it's a vertical list by examining CSS
                        display = item.value_of_css_property('display')
                        flex_direction = item.value_of_css_property('flex-direction')
                        
                        if display == 'inline-block' or display == 'inline-flex':
                            self.log("CRITICAL", "Agents displayed inline - This is a BUG! Should be vertical list")
                        elif flex_direction == 'row' and 'wrap' in item.value_of_css_property('flex-wrap'):
                            self.log("CRITICAL", "Agents in flex row with wrap - This is a BUG! Should be vertical list")
                        
                except Exception as e:
                    self.log("DEBUG", f"Could not analyze item {i+1}: {e}")
            
            # Test clicking on an agent
            try:
                clickable_agents = self.driver.find_elements(By.CSS_SELECTOR, "[onclick], [href], button, a")
                for agent in clickable_agents[:3]:
                    if 'agent' in agent.text.lower():
                        self.log("INFO", f"Clicking on agent: {agent.text}")
                        agent.click()
                        time.sleep(1)
                        self.take_screenshot("03_agent_clicked")
                        break
            except:
                self.log("WARNING", "Could not test agent clicking")
                
        except Exception as e:
            self.log("ERROR", f"Agent list test failed: {e}")
    
    def test_approval_workflows(self):
        """Test 4: Approval Workflows"""
        self.log("TEST", "Starting Approval Workflows Test")
        
        try:
            # Search for UI/UX approval elements with emoji
            ui_approvals = self.driver.find_elements(By.XPATH, "//*[contains(text(), '🎨')]")
            self.log("INFO", f"Found {len(ui_approvals)} UI/UX approval elements with 🎨 emoji")
            
            if ui_approvals:
                self.driver.execute_script("arguments[0].scrollIntoView(true);", ui_approvals[0])
                self.take_screenshot("04_ui_approval_element")
            
            # Search for Plan Divergence approval elements with emoji
            plan_approvals = self.driver.find_elements(By.XPATH, "//*[contains(text(), '⚠️')]")
            self.log("INFO", f"Found {len(plan_approvals)} Plan Divergence approval elements with ⚠️ emoji")
            
            if plan_approvals:
                self.driver.execute_script("arguments[0].scrollIntoView(true);", plan_approvals[0])
                self.take_screenshot("04_plan_divergence_element")
            
            # Look for Approve/Reject buttons
            approve_buttons = self.driver.find_elements(By.XPATH, "//button[contains(text(), 'Approve')]")
            reject_buttons = self.driver.find_elements(By.XPATH, "//button[contains(text(), 'Reject')]")
            
            self.log("INFO", f"Found {len(approve_buttons)} Approve buttons and {len(reject_buttons)} Reject buttons")
            
            if approve_buttons:
                self.take_screenshot("04_approval_buttons")
                
        except Exception as e:
            self.log("ERROR", f"Approval workflows test failed: {e}")
    
    def test_interactive_features(self):
        """Test 5: Interactive Testing"""
        self.log("TEST", "Starting Interactive Features Test")
        
        try:
            # Find all clickable elements
            buttons = self.driver.find_elements(By.TAG_NAME, "button")
            links = self.driver.find_elements(By.TAG_NAME, "a")
            
            self.log("INFO", f"Found {len(buttons)} buttons and {len(links)} links")
            
            # Test hover states
            if buttons:
                action = ActionChains(self.driver)
                action.move_to_element(buttons[0]).perform()
                time.sleep(0.5)
                self.take_screenshot("05_button_hover_state")
            
            # Check for dropdowns
            dropdowns = self.driver.find_elements(By.TAG_NAME, "select")
            self.log("INFO", f"Found {len(dropdowns)} dropdown menus")
            
            # Check for modals
            modals = self.driver.find_elements(By.CSS_SELECTOR, "[class*='modal'], [role='dialog']")
            self.log("INFO", f"Found {len(modals)} modal elements")
            
        except Exception as e:
            self.log("ERROR", f"Interactive features test failed: {e}")
    
    def test_realtime_features(self):
        """Test 6: Real-time Features"""
        self.log("TEST", "Starting Real-time Features Test")
        
        try:
            # Check for WebSocket connections
            ws_check = self.driver.execute_script("""
                var sockets = [];
                if (window.WebSocket) {
                    // This is a simplified check
                    return "WebSocket API available";
                }
                return "No WebSocket support";
            """)
            self.log("INFO", f"WebSocket check: {ws_check}")
            
            # Monitor activity feed for 5 seconds
            initial_feed = self.driver.find_elements(By.CSS_SELECTOR, "[class*='activity'], [class*='feed']")
            initial_count = len(initial_feed)
            
            time.sleep(5)
            
            updated_feed = self.driver.find_elements(By.CSS_SELECTOR, "[class*='activity'], [class*='feed']")
            updated_count = len(updated_feed)
            
            if updated_count > initial_count:
                self.log("SUCCESS", f"Activity feed updated: {initial_count} -> {updated_count} items")
            else:
                self.log("INFO", "No activity feed updates detected in 5 seconds")
                
        except Exception as e:
            self.log("ERROR", f"Real-time features test failed: {e}")
    
    def test_mobile_responsiveness(self):
        """Test 7: Mobile Responsiveness"""
        self.log("TEST", "Starting Mobile Responsiveness Test")
        
        try:
            # Resize to mobile width
            self.driver.set_window_size(375, 812)  # iPhone X size
            time.sleep(2)
            
            self.take_screenshot("07_mobile_view")
            
            # Check if panels stack vertically
            panels = self.driver.find_elements(By.CSS_SELECTOR, "[class*='panel'], [class*='column']")
            if panels:
                positions = []
                for panel in panels[:3]:
                    location = panel.location
                    positions.append(location['y'])
                
                if len(set(positions)) > 1:
                    self.log("SUCCESS", "Panels appear to stack vertically on mobile")
                else:
                    self.log("WARNING", "Panels may not be stacking properly on mobile")
            
            # Check for hamburger menu
            hamburger = self.driver.find_elements(By.CSS_SELECTOR, "[class*='hamburger'], [class*='menu-toggle'], [class*='mobile-menu']")
            if hamburger:
                self.log("SUCCESS", f"Found mobile menu element")
            else:
                self.log("WARNING", "No hamburger menu found for mobile view")
            
            # Check touch target sizes
            buttons = self.driver.find_elements(By.TAG_NAME, "button")
            small_targets = []
            for button in buttons[:5]:
                size = button.size
                if size['height'] < 44 or size['width'] < 44:
                    small_targets.append(f"{button.text}: {size['width']}x{size['height']}")
            
            if small_targets:
                self.log("WARNING", f"Found {len(small_targets)} touch targets smaller than 44px")
            else:
                self.log("SUCCESS", "All tested touch targets meet 44px minimum")
            
            # Restore window size
            self.driver.set_window_size(1920, 1080)
            
        except Exception as e:
            self.log("ERROR", f"Mobile responsiveness test failed: {e}")
    
    def test_accessibility(self):
        """Test 8: Accessibility"""
        self.log("TEST", "Starting Accessibility Test")
        
        try:
            # Test keyboard navigation
            body = self.driver.find_element(By.TAG_NAME, "body")
            body.send_keys(Keys.TAB)
            time.sleep(0.5)
            
            # Check for focus indicator
            focused = self.driver.switch_to.active_element
            if focused:
                outline = focused.value_of_css_property('outline')
                border = focused.value_of_css_property('border')
                if outline != 'none' or 'focus' in border:
                    self.log("SUCCESS", "Focus indicators present")
                else:
                    self.log("WARNING", "Focus indicators may not be visible")
            
            # Check for ARIA labels
            aria_elements = self.driver.find_elements(By.CSS_SELECTOR, "[aria-label], [role]")
            self.log("INFO", f"Found {len(aria_elements)} elements with ARIA attributes")
            
            # Sample some ARIA usage
            for elem in aria_elements[:5]:
                role = elem.get_attribute('role')
                label = elem.get_attribute('aria-label')
                if role:
                    self.log("INFO", f"Found role: {role}")
                if label:
                    self.log("INFO", f"Found aria-label: {label}")
                    
        except Exception as e:
            self.log("ERROR", f"Accessibility test failed: {e}")
    
    def test_performance(self):
        """Test 9: Performance"""
        self.log("TEST", "Starting Performance Test")
        
        try:
            # Measure page load time
            navigation_start = self.driver.execute_script("return window.performance.timing.navigationStart")
            load_complete = self.driver.execute_script("return window.performance.timing.loadEventEnd")
            load_time = (load_complete - navigation_start) / 1000
            
            self.log("INFO", f"Page load time: {load_time:.2f} seconds")
            
            # Check for console errors
            logs = self.driver.get_log('browser')
            errors = [log for log in logs if log['level'] == 'SEVERE']
            
            if errors:
                self.log("WARNING", f"Found {len(errors)} console errors")
                for error in errors[:3]:
                    self.log("ERROR", f"Console error: {error['message']}")
            else:
                self.log("SUCCESS", "No console errors found")
            
            # Test smooth scrolling
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(1)
            self.driver.execute_script("window.scrollTo(0, 0)")
            
            self.log("INFO", "Scroll test completed")
            
        except Exception as e:
            self.log("ERROR", f"Performance test failed: {e}")
    
    def run_all_tests(self):
        """Run all tests in sequence"""
        self.setup()
        
        tests = [
            self.test_initial_page_load,
            self.test_three_panel_dashboard,
            self.test_agent_list_critical,
            self.test_approval_workflows,
            self.test_interactive_features,
            self.test_realtime_features,
            self.test_mobile_responsiveness,
            self.test_accessibility,
            self.test_performance
        ]
        
        for test in tests:
            try:
                test()
                time.sleep(1)  # Brief pause between tests
            except Exception as e:
                self.log("ERROR", f"Test {test.__name__} crashed: {e}")
        
        self.generate_report()
        self.cleanup()
    
    def generate_report(self):
        """Generate final test report"""
        report_file = f"{self.screenshot_dir}/test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        
        with open(report_file, 'w') as f:
            f.write("CLAUDEMASTER WebUI Test Report\n")
            f.write("=" * 50 + "\n\n")
            
            # Summary
            errors = [r for r in self.test_results if "ERROR" in r or "CRITICAL" in r]
            warnings = [r for r in self.test_results if "WARNING" in r]
            successes = [r for r in self.test_results if "SUCCESS" in r]
            
            f.write(f"Total Errors/Critical: {len(errors)}\n")
            f.write(f"Total Warnings: {len(warnings)}\n")
            f.write(f"Total Successes: {len(successes)}\n\n")
            
            # Critical issues
            if any("CRITICAL" in r for r in self.test_results):
                f.write("CRITICAL ISSUES FOUND:\n")
                f.write("-" * 30 + "\n")
                for r in self.test_results:
                    if "CRITICAL" in r:
                        f.write(r + "\n")
                f.write("\n")
            
            # Full log
            f.write("Full Test Log:\n")
            f.write("-" * 30 + "\n")
            for result in self.test_results:
                f.write(result + "\n")
        
        self.log("INFO", f"Test report saved: {report_file}")
    
    def cleanup(self):
        """Cleanup browser resources"""
        if self.driver:
            self.driver.quit()
            self.log("INFO", "Browser closed")

if __name__ == "__main__":
    tester = ClaudemasterTester()
    tester.run_all_tests()