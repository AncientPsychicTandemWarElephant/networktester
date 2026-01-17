#!/usr/bin/env python3
"""
Test to analyze the agent list layout issue
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
import time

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
    
    print("=== AGENT LIST LAYOUT ANALYSIS ===\n")
    
    # Find the agent list container
    agent_list = driver.find_element(By.CSS_SELECTOR, "[role='list']")
    
    # Get computed styles
    list_styles = {
        "display": agent_list.value_of_css_property('display'),
        "flex-direction": agent_list.value_of_css_property('flex-direction'),
        "flex-wrap": agent_list.value_of_css_property('flex-wrap'),
    }
    
    print(f"Agent List Container Styles:")
    for k, v in list_styles.items():
        print(f"  {k}: {v}")
    
    # Find individual agent items
    agents = driver.find_elements(By.CSS_SELECTOR, ".agent-list-item")
    
    print(f"\nFound {len(agents)} agents")
    print("\nAgent Items Analysis:")
    
    for i, agent in enumerate(agents):
        print(f"\nAgent {i+1}:")
        print(f"  Class: {agent.get_attribute('class')}")
        print(f"  Display: {agent.value_of_css_property('display')}")
        print(f"  Flex-direction: {agent.value_of_css_property('flex-direction')}")
        print(f"  Width: {agent.size['width']}px")
        print(f"  Height: {agent.size['height']}px")
        print(f"  Position: x={agent.location['x']}, y={agent.location['y']}")
        
    # Check if agents are stacked vertically
    if len(agents) >= 2:
        y_positions = [agent.location['y'] for agent in agents]
        if len(set(y_positions)) == len(y_positions):
            print("\n✅ CORRECT: Agents are stacked vertically (different Y positions)")
        else:
            print("\n❌ BUG: Agents are NOT stacked vertically (same Y positions)")
            
    # Check parent container
    parent = driver.find_element(By.CSS_SELECTOR, ".divide-y")
    print(f"\nParent Container Classes: {parent.get_attribute('class')}")
    
    # The divide-y class should create horizontal dividers between items
    # This is a Tailwind CSS class that adds border-bottom to all children except last
    
except Exception as e:
    print(f"Error: {e}")
finally:
    driver.quit()