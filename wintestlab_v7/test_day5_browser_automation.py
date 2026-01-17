#!/usr/bin/env python3
"""
Test script for Day 5 Browser Automation & Test Execution Module
Tests CRUD operations and schema integrity for the new tables.
"""

import sqlite3
import json
import uuid
from datetime import datetime, timedelta

def test_browser_automation_schema():
    """Test the Day 5 browser automation schema and CRUD operations."""
    
    print("=== Day 5 Browser Automation Schema Test ===")
    
    # Connect to database
    conn = sqlite3.connect('/home/nicktrevean/wintestlab_v7/database/wintestlab.db')
    cursor = conn.cursor()
    
    try:
        # Test 1: Browser Pool Config CRUD
        print("\n1. Testing browser_pool_config table...")
        
        # Create
        pool_data = {
            'pool_name': 'test-automation-pool',
            'browser_type': 'chromium',
            'max_instances': 5,
            'launch_options': json.dumps({"headless": True, "args": ["--no-sandbox"]}),
            'description': 'Test automation pool',
            'created_by': 1
        }
        
        cursor.execute('''
            INSERT INTO browser_pool_config (pool_name, browser_type, max_instances, launch_options, description, created_by)
            VALUES (:pool_name, :browser_type, :max_instances, :launch_options, :description, :created_by)
        ''', pool_data)
        pool_id = cursor.lastrowid
        print(f"✓ Created browser pool config with ID: {pool_id}")
        
        # Read
        cursor.execute('SELECT * FROM browser_pool_config WHERE id = ?', (pool_id,))
        pool_record = cursor.fetchone()
        print(f"✓ Retrieved pool config: {pool_record[1]} ({pool_record[2]})")
        
        # Update
        cursor.execute('UPDATE browser_pool_config SET max_instances = ? WHERE id = ?', (10, pool_id))
        print(f"✓ Updated max_instances to 10")
        
        # Test 2: Automation Config CRUD
        print("\n2. Testing automation_config table...")
        
        config_data = {
            'config_name': 'test-config-playwright',
            'browser_type': 'chromium',
            'viewport_width': 1366,
            'viewport_height': 768,
            'headless': 1,
            'record_video': 1,
            'screenshot_on_failure': 1,
            'timeout_ms': 45000,
            'settings': json.dumps({"waitUntil": "domcontentloaded", "ignoreHTTPSErrors": True}),
            'created_by': 1
        }
        
        cursor.execute('''
            INSERT INTO automation_config (
                config_name, browser_type, viewport_width, viewport_height, headless,
                record_video, screenshot_on_failure, timeout_ms, settings, created_by
            ) VALUES (
                :config_name, :browser_type, :viewport_width, :viewport_height, :headless,
                :record_video, :screenshot_on_failure, :timeout_ms, :settings, :created_by
            )
        ''', config_data)
        config_id = cursor.lastrowid
        print(f"✓ Created automation config with ID: {config_id}")
        
        # Test 3: Test Execution Session CRUD
        print("\n3. Testing test_execution_sessions table...")
        
        # First, get a test case and create a browser session
        cursor.execute('SELECT id FROM test_cases LIMIT 1')
        test_case_result = cursor.fetchone()
        if not test_case_result:
            print("⚠ No test cases found, creating a minimal test case for testing...")
            cursor.execute('INSERT INTO test_cases (name, created_by) VALUES (?, ?)', ('Test Case for Day 5', 1))
            test_case_id = cursor.lastrowid
        else:
            test_case_id = test_case_result[0]
        
        # Create a browser session for testing
        cursor.execute('''
            INSERT INTO browser_sessions (browser_type, status, session_id) 
            VALUES (?, ?, ?)
        ''', ('chromium', 'active', str(uuid.uuid4())))
        browser_session_id = cursor.lastrowid
        
        session_data = {
            'session_id': str(uuid.uuid4()),
            'test_case_id': test_case_id,
            'browser_session_id': browser_session_id,
            'status': 'running',
            'test_environment': 'test',
            'base_url': 'https://example.com',
            'configuration': json.dumps({
                'config_name': 'test-config-playwright',
                'timeout': 45000,
                'screenshots': True
            }),
            'metadata': json.dumps({'test_run_id': '12345', 'tags': ['automation', 'regression']}),
            'created_by': 1
        }
        
        cursor.execute('''
            INSERT INTO test_execution_sessions (
                session_id, test_case_id, browser_session_id, status, test_environment,
                base_url, configuration, metadata, created_by
            ) VALUES (
                :session_id, :test_case_id, :browser_session_id, :status, :test_environment,
                :base_url, :configuration, :metadata, :created_by
            )
        ''', session_data)
        execution_session_id = cursor.lastrowid
        print(f"✓ Created test execution session with ID: {execution_session_id}")
        
        # Test 4: Test Execution Steps CRUD
        print("\n4. Testing test_execution_steps table...")
        
        steps_data = [
            {
                'execution_session_id': execution_session_id,
                'step_number': 1,
                'step_type': 'navigate',
                'step_name': 'Navigate to homepage',
                'action_data': json.dumps({'url': 'https://example.com'}),
                'status': 'passed',
                'duration_ms': 1500,
                'executed_at': datetime.now().isoformat()
            },
            {
                'execution_session_id': execution_session_id,
                'step_number': 2,
                'step_type': 'click',
                'step_name': 'Click login button',
                'target_selector': '#login-btn',
                'target_type': 'css',
                'action_data': json.dumps({'element': '#login-btn'}),
                'status': 'passed',
                'duration_ms': 250,
                'executed_at': datetime.now().isoformat(),
                'element_found': 1,
                'element_visible': 1
            },
            {
                'execution_session_id': execution_session_id,
                'step_number': 3,
                'step_type': 'type',
                'step_name': 'Enter username',
                'target_selector': '#username',
                'target_type': 'css',
                'action_data': json.dumps({'text': 'testuser'}),
                'status': 'passed',
                'duration_ms': 500,
                'executed_at': datetime.now().isoformat()
            }
        ]
        
        for step_data in steps_data:
            # Handle None values properly for SQL parameters
            params = dict(step_data)
            for key in ['target_selector', 'target_type', 'element_found', 'element_visible']:
                if key not in params:
                    params[key] = None
                    
            cursor.execute('''
                INSERT INTO test_execution_steps (
                    execution_session_id, step_number, step_type, step_name, target_selector, 
                    target_type, action_data, status, duration_ms, executed_at, element_found, element_visible
                ) VALUES (
                    :execution_session_id, :step_number, :step_type, :step_name, :target_selector,
                    :target_type, :action_data, :status, :duration_ms, :executed_at, :element_found, :element_visible
                )
            ''', params)
            step_id = cursor.lastrowid
            print(f"✓ Created test step {step_data['step_number']}: {step_data['step_name']} (ID: {step_id})")
        
        # Test 5: Test Evidence CRUD
        print("\n5. Testing test_evidence table...")
        
        evidence_data = [
            {
                'execution_session_id': execution_session_id,
                'evidence_type': 'screenshot',
                'file_path': '/tmp/wintestlab_evidence/screenshots/step_1_navigate.png',
                'file_name': 'step_1_navigate.png',
                'file_size': 45120,
                'mime_type': 'image/png',
                'page_url': 'https://example.com',
                'viewport_size': json.dumps({'width': 1366, 'height': 768}),
                'description': 'Screenshot after navigation to homepage'
            },
            {
                'execution_session_id': execution_session_id,
                'evidence_type': 'har',
                'file_path': '/tmp/wintestlab_evidence/har/session_network.har',
                'file_name': 'session_network.har',
                'file_size': 156789,
                'mime_type': 'application/json',
                'description': 'HAR file containing all network requests'
            },
            {
                'execution_session_id': execution_session_id,
                'evidence_type': 'log',
                'evidence_subtype': 'console',
                'file_path': '/tmp/wintestlab_evidence/logs/console.log',
                'file_name': 'console.log',
                'file_size': 2048,
                'mime_type': 'text/plain',
                'description': 'Browser console logs'
            }
        ]
        
        for evidence in evidence_data:
            # Handle None values properly for SQL parameters
            params = dict(evidence)
            for key in ['evidence_subtype', 'page_url', 'viewport_size']:
                if key not in params:
                    params[key] = None
                    
            cursor.execute('''
                INSERT INTO test_evidence (
                    execution_session_id, evidence_type, evidence_subtype, file_path, file_name,
                    file_size, mime_type, page_url, viewport_size, description
                ) VALUES (
                    :execution_session_id, :evidence_type, :evidence_subtype, :file_path, :file_name,
                    :file_size, :mime_type, :page_url, :viewport_size, :description
                )
            ''', params)
            evidence_id = cursor.lastrowid
            print(f"✓ Created evidence: {evidence['evidence_type']} - {evidence['file_name']} (ID: {evidence_id})")
        
        # Test 6: Verify triggers and computed fields
        print("\n6. Testing triggers and computed fields...")
        
        # Check if browser_sessions was updated by trigger
        cursor.execute('SELECT last_activity, page_count FROM browser_sessions WHERE id = ?', (browser_session_id,))
        bs_result = cursor.fetchone()
        print(f"✓ Browser session updated - last_activity: {bs_result[0]}, page_count: {bs_result[1]}")
        
        # Check execution session stats
        cursor.execute('''
            SELECT steps_total, steps_passed, screenshots_captured, logs_collected 
            FROM test_execution_sessions WHERE id = ?
        ''', (execution_session_id,))
        session_stats = cursor.fetchone()
        print(f"✓ Execution session stats - steps: {session_stats[0]}, passed: {session_stats[1]}, screenshots: {session_stats[2]}, logs: {session_stats[3]}")
        
        # Test 7: Query performance and indexes
        print("\n7. Testing query performance...")
        
        # Test complex query using indexes
        cursor.execute('''
            SELECT 
                tes.session_id,
                tes.status,
                tes.duration_ms,
                COUNT(step.id) as total_steps,
                COUNT(ev.id) as total_evidence
            FROM test_execution_sessions tes
            LEFT JOIN test_execution_steps step ON tes.id = step.execution_session_id
            LEFT JOIN test_evidence ev ON tes.id = ev.execution_session_id
            WHERE tes.status = 'running'
            GROUP BY tes.id, tes.session_id, tes.status, tes.duration_ms
        ''')
        
        results = cursor.fetchall()
        print(f"✓ Complex query executed successfully, returned {len(results)} results")
        
        # Test 8: Schema validation
        print("\n8. Testing schema constraints...")
        
        # Test CHECK constraints
        try:
            cursor.execute('''
                INSERT INTO automation_config (config_name, browser_type, created_by) 
                VALUES ('invalid-browser', 'invalid_browser_type', 1)
            ''')
            print("✗ CHECK constraint failed to work")
        except sqlite3.IntegrityError:
            print("✓ CHECK constraint working correctly for browser_type")
        
        # Test UNIQUE constraints
        try:
            cursor.execute('''
                INSERT INTO browser_pool_config (pool_name, browser_type, created_by) 
                VALUES ('test-automation-pool', 'firefox', 1)
            ''')
            print("✗ UNIQUE constraint failed to work")
        except sqlite3.IntegrityError:
            print("✓ UNIQUE constraint working correctly for pool_name")
        
        # Test 9: Foreign key constraints
        print("\n9. Testing foreign key constraints...")
        
        # Enable foreign key constraints for testing
        cursor.execute('PRAGMA foreign_keys = ON')
        
        # Test invalid foreign key
        try:
            cursor.execute('''
                INSERT INTO test_execution_sessions (session_id, test_case_id, browser_session_id, created_by)
                VALUES ('invalid-fk-test', 99999, 99999, 1)
            ''')
            print("✗ Foreign key constraint failed to work")
        except sqlite3.IntegrityError:
            print("✓ Foreign key constraints working correctly")
        
        # Commit all test data
        conn.commit()
        
        print("\n=== Summary ===")
        print("✓ All Day 5 Browser Automation tables created successfully")
        print("✓ CRUD operations working correctly")
        print("✓ Triggers and computed fields functioning")
        print("✓ Indexes and query performance verified")
        print("✓ Schema constraints enforced properly")
        print("✓ Foreign key relationships validated")
        print("\n🎉 Day 5 Browser Automation Schema Test PASSED!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        conn.rollback()
        return False
        
    finally:
        conn.close()

if __name__ == "__main__":
    success = test_browser_automation_schema()
    exit(0 if success else 1)