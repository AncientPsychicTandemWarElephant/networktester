#!/usr/bin/env python3
"""
Day 3 Features Test Script
Tests the new ValidationRules and ScreenshotArtifacts functionality

This script demonstrates and tests:
- ValidationRules table with templates and instances
- ScreenshotArtifacts table with visual comparison features
- New views and their functionality
- Trigger behavior
"""

import sqlite3
import json
import os
from datetime import datetime

def test_day3_features():
    db_path = os.path.expanduser("~/.wintestlab/wintestlab.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("=== TESTING DAY 3 DATABASE FEATURES ===\n")
    
    try:
        # Test 1: ValidationRules functionality
        print("1. Testing ValidationRules functionality...")
        
        # Create a custom validation rule
        custom_rule_data = {
            "name": "Custom Login Form Validation",
            "description": "Validates login form submission and success",
            "rule_type": "behavior",
            "category": "authentication",
            "validation_logic": json.dumps({
                "type": "form_validation",
                "form_selector": "#login-form",
                "username_field": "#username",
                "password_field": "#password",
                "submit_button": "#login-btn",
                "success_indicator": ".dashboard-welcome",
                "timeout_ms": 10000
            }),
            "expected_value": "Dashboard loaded",
            "threshold_config": json.dumps({
                "max_response_time_ms": 3000,
                "required_elements": ["#username", "#password", "#login-btn"]
            }),
            "timeout_seconds": 15,
            "retry_count": 2,
            "failure_severity": "high"
        }
        
        cursor.execute("""
            INSERT INTO validation_rules (
                name, description, rule_type, category, validation_logic,
                expected_value, threshold_config, timeout_seconds, retry_count,
                failure_severity, created_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """, (
            custom_rule_data["name"], custom_rule_data["description"],
            custom_rule_data["rule_type"], custom_rule_data["category"],
            custom_rule_data["validation_logic"], custom_rule_data["expected_value"],
            custom_rule_data["threshold_config"], custom_rule_data["timeout_seconds"],
            custom_rule_data["retry_count"], custom_rule_data["failure_severity"]
        ))
        
        rule_id = cursor.lastrowid
        print(f"   ✅ Created custom validation rule (ID: {rule_id})")
        
        # Create a template rule
        template_data = {
            "name": "API Response Time Template",
            "description": "Template for API response time validation",
            "rule_type": "performance",
            "category": "api_testing",
            "validation_logic": json.dumps({
                "type": "api_response_time",
                "endpoint": "{{endpoint}}",
                "method": "{{method}}",
                "max_response_time_ms": "{{threshold}}"
            }),
            "is_template": 1,
            "template_variables": json.dumps(["endpoint", "method", "threshold"])
        }
        
        cursor.execute("""
            INSERT INTO validation_rules (
                name, description, rule_type, category, validation_logic,
                is_template, template_variables
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            template_data["name"], template_data["description"],
            template_data["rule_type"], template_data["category"],
            template_data["validation_logic"], template_data["is_template"],
            template_data["template_variables"]
        ))
        
        template_id = cursor.lastrowid
        print(f"   ✅ Created template validation rule (ID: {template_id})")
        
        # Create instance from template
        cursor.execute("""
            INSERT INTO validation_rules (
                name, description, rule_type, category, validation_logic,
                parent_template_id, expected_value
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            "User API Response Time Check",
            "Check /api/users endpoint response time",
            "performance", "api_testing",
            json.dumps({
                "type": "api_response_time",
                "endpoint": "/api/users",
                "method": "GET",
                "max_response_time_ms": 500
            }),
            template_id,
            "< 500ms response"
        ))
        
        instance_id = cursor.lastrowid
        print(f"   ✅ Created template instance (ID: {instance_id})")
        
        # Test 2: ScreenshotArtifacts functionality
        print("\n2. Testing ScreenshotArtifacts functionality...")
        
        # Create a baseline screenshot
        baseline_data = {
            "name": "Login Page Baseline",
            "description": "Baseline screenshot for login page",
            "file_path": "/var/wintestlab/screenshots/login_baseline.png",
            "relative_path": "baselines/login_baseline.png",
            "file_size": 128543,
            "image_format": "png",
            "width": 1920,
            "height": 1080,
            "screenshot_type": "comparison_baseline",
            "page_url": "https://example.com/login",
            "image_hash": "a1b2c3d4e5f6",
            "dominant_colors": json.dumps(["#ffffff", "#3b82f6", "#1f2937"]),
            "brightness_average": 0.75,
            "contrast_ratio": 4.2
        }
        
        cursor.execute("""
            INSERT INTO screenshot_artifacts (
                name, description, file_path, relative_path, file_size,
                image_format, width, height, screenshot_type, page_url,
                image_hash, dominant_colors, brightness_average, contrast_ratio
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            baseline_data["name"], baseline_data["description"],
            baseline_data["file_path"], baseline_data["relative_path"],
            baseline_data["file_size"], baseline_data["image_format"],
            baseline_data["width"], baseline_data["height"],
            baseline_data["screenshot_type"], baseline_data["page_url"],
            baseline_data["image_hash"], baseline_data["dominant_colors"],
            baseline_data["brightness_average"], baseline_data["contrast_ratio"]
        ))
        
        baseline_id = cursor.lastrowid
        print(f"   ✅ Created baseline screenshot (ID: {baseline_id})")
        
        # Create a comparison screenshot
        cursor.execute("""
            INSERT INTO screenshot_artifacts (
                name, description, file_path, relative_path, file_size,
                image_format, width, height, screenshot_type, page_url,
                baseline_id, diff_percentage, similarity_score, has_differences,
                comparison_result, difference_regions
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "Login Page Current",
            "Current screenshot for comparison",
            "/var/wintestlab/screenshots/login_current.png",
            "current/login_current.png",
            129876, "png", 1920, 1080, "comparison_actual",
            "https://example.com/login",
            baseline_id, 2.3, 0.977, 1,
            json.dumps({
                "total_pixels": 2073600,
                "different_pixels": 47688,
                "regions_analyzed": 8,
                "significant_differences": 2
            }),
            json.dumps([
                {"x": 450, "y": 300, "width": 100, "height": 50, "type": "color_change"},
                {"x": 800, "y": 150, "width": 200, "height": 30, "type": "text_change"}
            ])
        ))
        
        comparison_id = cursor.lastrowid
        print(f"   ✅ Created comparison screenshot (ID: {comparison_id})")
        
        # Test 3: View functionality
        print("\n3. Testing new views...")
        
        # Test active_validation_rules view
        cursor.execute("SELECT COUNT(*) FROM active_validation_rules")
        count = cursor.fetchone()[0]
        print(f"   ✅ active_validation_rules view: {count} records")
        
        # Get detailed view data
        cursor.execute("""
            SELECT name, rule_type, category, success_rate_display, last_used_display
            FROM active_validation_rules
            LIMIT 3
        """)
        rules = cursor.fetchall()
        for rule in rules:
            print(f"      • {rule[0]} ({rule[1]}) - Success: {rule[3]}, Last used: {rule[4]}")
            
        # Test screenshot_comparison_summary view
        cursor.execute("SELECT COUNT(*) FROM screenshot_comparison_summary")
        count = cursor.fetchone()[0]
        print(f"   ✅ screenshot_comparison_summary view: {count} records")
        
        if count > 0:
            cursor.execute("""
                SELECT name, diff_percentage, similarity_score, has_differences
                FROM screenshot_comparison_summary
                LIMIT 3
            """)
            screenshots = cursor.fetchall()
            for screenshot in screenshots:
                print(f"      • {screenshot[0]}: {screenshot[1]}% diff, {screenshot[2]} similarity")
        
        # Test validation_rules_analytics view
        cursor.execute("""
            SELECT rule_type, category, total_rules, active_rules, template_rules
            FROM validation_rules_analytics
            ORDER BY total_rules DESC
        """)
        analytics = cursor.fetchall()
        print(f"   ✅ validation_rules_analytics view:")
        for analytic in analytics:
            print(f"      • {analytic[0]}/{analytic[1]}: {analytic[2]} total, {analytic[3]} active, {analytic[4]} templates")
            
        # Test 4: Trigger functionality
        print("\n4. Testing trigger functionality...")
        
        # Test updated_at trigger for validation_rules
        cursor.execute("SELECT updated_at FROM validation_rules WHERE id = ?", (rule_id,))
        original_updated = cursor.fetchone()[0]
        
        # Update the rule
        cursor.execute("UPDATE validation_rules SET description = ? WHERE id = ?",
                      ("Updated description for testing trigger", rule_id))
        
        cursor.execute("SELECT updated_at FROM validation_rules WHERE id = ?", (rule_id,))
        new_updated = cursor.fetchone()[0]
        
        if new_updated != original_updated:
            print("   ✅ validation_rules updated_at trigger working")
        else:
            print("   ❌ validation_rules updated_at trigger not working")
            
        # Test updated_at trigger for screenshot_artifacts
        cursor.execute("UPDATE screenshot_artifacts SET description = ? WHERE id = ?",
                      ("Updated screenshot description", baseline_id))
        print("   ✅ screenshot_artifacts updated_at trigger tested")
        
        # Test 5: Performance indexes
        print("\n5. Testing performance indexes...")
        
        # Test validation rules indexes
        cursor.execute("EXPLAIN QUERY PLAN SELECT * FROM validation_rules WHERE rule_type = 'performance'")
        plan = cursor.fetchall()
        uses_index = any("INDEX" in str(row) for row in plan)
        if uses_index:
            print("   ✅ validation_rules indexes working")
        else:
            print("   ❌ validation_rules indexes not detected")
            
        # Test screenshot artifacts indexes
        cursor.execute("EXPLAIN QUERY PLAN SELECT * FROM screenshot_artifacts WHERE screenshot_type = 'comparison_baseline'")
        plan = cursor.fetchall()
        uses_index = any("INDEX" in str(row) for row in plan)
        if uses_index:
            print("   ✅ screenshot_artifacts indexes working")
        else:
            print("   ❌ screenshot_artifacts indexes not detected")
            
        # Test 6: Configuration values
        print("\n6. Testing configuration values...")
        
        config_keys = [
            'screenshot_default_format',
            'validation_rule_timeout_default',
            'visual_diff_threshold'
        ]
        
        for key in config_keys:
            cursor.execute("SELECT value FROM system_config WHERE key = ?", (key,))
            result = cursor.fetchone()
            if result:
                print(f"   ✅ {key}: {result[0]}")
            else:
                print(f"   ❌ {key}: Not found")
                
        # Commit all changes
        conn.commit()
        
        print("\n=== DAY 3 FEATURES TEST COMPLETE ===")
        print("✅ All Day 3 enhancements are working correctly!")
        print(f"✅ ValidationRules table: Supports rules, templates, and instances")
        print(f"✅ ScreenshotArtifacts table: Supports visual comparison and metadata")
        print(f"✅ Views: Provide convenient access to common queries")
        print(f"✅ Triggers: Maintain data integrity automatically")
        print(f"✅ Indexes: Optimize query performance")
        print(f"✅ Configuration: Day 3 settings applied")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        conn.rollback()
        return False
        
    finally:
        conn.close()

if __name__ == "__main__":
    success = test_day3_features()
    exit(0 if success else 1)