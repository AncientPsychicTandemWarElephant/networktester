#!/usr/bin/env python3
"""
Detailed HTML/CSS analysis of CLAUDEMASTER WebUI
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
import json
import time

def analyze_agent_list():
    """Detailed analysis of agent list HTML structure and CSS"""
    
    # Setup browser
    options = webdriver.ChromeOptions()
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--headless')
    options.binary_location = '/usr/bin/chromium-browser'
    
    driver = webdriver.Chrome(options=options)
    
    try:
        # Navigate to page
        driver.get("http://10.0.0.24:3002/")
        time.sleep(3)
        
        # Get page source
        page_source = driver.page_source
        
        # Save full HTML
        with open('/home/nicktrevean/claudemaster_page.html', 'w') as f:
            f.write(page_source)
        print("Saved full page HTML")
        
        # Analyze agent containers
        agent_elements = driver.find_elements(By.CSS_SELECTOR, "[class*='agent']")
        
        analysis = {
            "agent_count": len(agent_elements),
            "agent_details": []
        }
        
        for i, elem in enumerate(agent_elements[:5]):
            elem_info = {
                "index": i,
                "tag": elem.tag_name,
                "class": elem.get_attribute('class'),
                "id": elem.get_attribute('id'),
                "text": elem.text[:100],
                "css": {
                    "display": elem.value_of_css_property('display'),
                    "flex-direction": elem.value_of_css_property('flex-direction'),
                    "flex-wrap": elem.value_of_css_property('flex-wrap'),
                    "position": elem.value_of_css_property('position'),
                    "width": elem.size['width'],
                    "height": elem.size['height']
                }
            }
            analysis["agent_details"].append(elem_info)
        
        # Look for list structures
        lists = driver.find_elements(By.CSS_SELECTOR, "ul, ol, [role='list']")
        analysis["list_structures"] = len(lists)
        
        # Check for card layouts
        cards = driver.find_elements(By.CSS_SELECTOR, "[class*='card']")
        analysis["card_elements"] = len(cards)
        
        # Check for grid layouts
        grids = driver.find_elements(By.CSS_SELECTOR, "[class*='grid']")
        analysis["grid_elements"] = len(grids)
        
        # Get console logs
        logs = driver.get_log('browser')
        analysis["console_errors"] = [log for log in logs if log['level'] == 'SEVERE'][:5]
        
        # Save analysis
        with open('/home/nicktrevean/claudemaster_analysis.json', 'w') as f:
            json.dump(analysis, f, indent=2)
        
        print("Analysis complete!")
        print(json.dumps(analysis, indent=2))
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    analyze_agent_list()