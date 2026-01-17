#!/usr/bin/env python3
"""
WinTestLab v4.3 Fixed Modules Verification
Tests that the security-fixed modules work correctly in practice
"""

import asyncio
import logging
from unittest.mock import Mock, AsyncMock

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_d3_interactions_fixed():
    """Test the fixed D3 interactions module"""
    print("🔧 Testing interactions_d3_fixed module...")
    
    try:
        from interactions_d3_fixed import D3InteractionHandler, D3InteractionError
        
        # Create handler instance
        handler = D3InteractionHandler()
        
        # Verify secure validator
        assert handler.validator.__class__.__module__ == 'security_validator_v4_3'
        print("  ✅ Using secure validator: security_validator_v4_3")
        
        # Test utility injection (mock page)
        mock_page = Mock()
        mock_page.evaluate = AsyncMock(return_value=True)
        mock_page.wait_for_selector = AsyncMock()
        mock_page.wait_for_function = AsyncMock()
        mock_page.wait_for_timeout = AsyncMock()
        
        # Mock config
        handler.config = Mock()
        handler.config.config = Mock()
        handler.config.config.d3_utilities_path = Mock()
        handler.config.config.d3_utilities_path.exists.return_value = True
        
        # Mock file reading
        import builtins
        original_open = builtins.open
        
        def mock_open(filename, mode='r', *args, **kwargs):
            if 'd3_utilities' in str(filename):
                mock_file = Mock()
                mock_file.read.return_value = "window.D3TestUtils = {}"
                mock_file.__enter__ = Mock(return_value=mock_file)
                mock_file.__exit__ = Mock(return_value=None)
                return mock_file
            return original_open(filename, mode, *args, **kwargs)
        
        builtins.open = mock_open
        
        try:
            # Test injection
            result = await handler.inject_d3_utils(mock_page)
            assert result == True
            print("  ✅ D3 utilities injection test passed")
            
            # Test space drag (with mocked page)
            mock_page.evaluate.return_value = {
                'node_id': 'test-node',
                'initial_position': {'x': 100, 'y': 100},
                'final_position': {'x': 150, 'y': 120},
                'delta_applied': {'x': 50, 'y': 20},
                'movement_actual': {'x': 50, 'y': 20},
                'success': True,
                'error': None
            }
            
            drag_result = await handler.space_drag_node(mock_page, 'test-node', 50, 20)
            assert drag_result['success'] == True
            print("  ✅ Space drag interaction test passed")
            
        finally:
            builtins.open = original_open
        
        print("✅ interactions_d3_fixed module validation complete")
        return True
        
    except Exception as e:
        print(f"❌ interactions_d3_fixed test failed: {e}")
        return False

async def test_claudetechmap_validator_fixed():
    """Test the fixed CLAUDETECHMAP validator module"""
    print("🔧 Testing claudetechmap_validator_fixed module...")
    
    try:
        from claudetechmap_validator_fixed import ClaudetechmapValidator, ClaudetechmapValidationError
        
        # Create validator instance
        validator = ClaudetechmapValidator()
        
        # Verify secure validator
        assert validator.validator.__class__.__module__ == 'security_validator_v4_3'
        print("  ✅ Using secure validator: security_validator_v4_3")
        
        # Verify D3 handler uses secure validator too
        assert validator.d3_handler.validator.__class__.__module__ == 'security_validator_v4_3'
        print("  ✅ D3 handler also using secure validator")
        
        # Test validation configuration
        assert validator.expected_min_nodes == 10
        assert validator.expected_min_connections == 5
        assert validator.position_tolerance == 15.0
        print("  ✅ Validation configuration correct")
        
        # Mock page for testing
        mock_page = Mock()
        mock_page.url = "https://test-claudetechmap.com"
        mock_page.evaluate = AsyncMock()
        mock_page.wait_for_selector = AsyncMock()
        mock_page.wait_for_function = AsyncMock()
        mock_page.wait_for_timeout = AsyncMock()
        
        # Mock D3 handler methods
        validator.d3_handler.wait_for_d3_ready = AsyncMock(return_value=True)
        validator.d3_handler.inject_d3_utils = AsyncMock(return_value=True)
        
        # Test position fix validation (mocked)
        mock_page.evaluate.return_value = {
            'origin_validation': {'nodes_at_origin': 0, 'total_nodes': 15},
            'tech_tree_stats': {
                'node_count': 15,
                'layout': {
                    'nodes_at_origin': 0,
                    'bounds': {'min_x': 50, 'max_x': 500, 'min_y': 30, 'max_y': 400}
                }
            },
            'timestamp': 1234567890
        }
        
        position_result = await validator.validate_position_fix(mock_page)
        assert position_result['success'] == True
        print("  ✅ Position fix validation test passed")
        
        # Test tech tree rendering validation
        mock_page.evaluate.return_value = {
            'svg_present': True,
            'svg_dimensions': {'width': 800, 'height': 600},
            'node_count': 15,
            'card_count': 12,
            'tech_card_count': 15,
            'text_element_count': 20,
            'link_count': 10,
            'clickable_count': 15,
            'has_content': True
        }
        
        render_result = await validator.validate_tech_tree_rendering(mock_page)
        assert render_result['success'] == True
        print("  ✅ Tech tree rendering validation test passed")
        
        print("✅ claudetechmap_validator_fixed module validation complete")
        return True
        
    except Exception as e:
        print(f"❌ claudetechmap_validator_fixed test failed: {e}")
        return False

def test_secure_imports_integration():
    """Test that all modules are properly using the secure imports"""
    print("🔐 Testing secure imports integration...")
    
    try:
        # Test direct import of secure module
        from security_validator_v4_3 import SecureValidator, SecurityError, create_safe_script_context
        
        # Create validator
        validator = SecureValidator()
        
        # Test safe script creation
        test_script = "document.getElementById('test')"
        safe_script = create_safe_script_context(test_script)
        assert isinstance(safe_script, str)
        print("  ✅ Secure script context creation working")
        
        # Test SecurityError
        try:
            raise SecurityError("Test error")
        except SecurityError as e:
            assert "Test error" in str(e)
        print("  ✅ SecurityError exception working")
        
        # Test that fixed modules use secure imports
        from interactions_d3_fixed import D3InteractionHandler
        from claudetechmap_validator_fixed import ClaudetechmapValidator
        
        d3_handler = D3InteractionHandler()
        techmap_validator = ClaudetechmapValidator()
        
        # Verify both use the secure validator
        assert d3_handler.validator.__class__.__module__ == 'security_validator_v4_3'
        assert techmap_validator.validator.__class__.__module__ == 'security_validator_v4_3'
        
        print("  ✅ All fixed modules using security_validator_v4_3")
        print("✅ Secure imports integration test complete")
        return True
        
    except Exception as e:
        print(f"❌ Secure imports integration test failed: {e}")
        return False

async def main():
    """Main test runner"""
    print("🚨 WinTestLab v4.3 Fixed Modules Verification")
    print("=" * 60)
    
    tests = [
        ("D3 Interactions Fixed", test_d3_interactions_fixed()),
        ("CLAUDETECHMAP Validator Fixed", test_claudetechmap_validator_fixed()),
        ("Secure Imports Integration", test_secure_imports_integration())
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_coro in tests:
        print(f"\n🧪 Running: {test_name}")
        try:
            if asyncio.iscoroutine(test_coro):
                result = await test_coro
            else:
                result = test_coro
            
            if result:
                passed += 1
                print(f"✅ {test_name}: PASSED")
            else:
                print(f"❌ {test_name}: FAILED")
        except Exception as e:
            print(f"❌ {test_name}: ERROR - {e}")
    
    print("\n" + "=" * 60)
    print(f"📊 VERIFICATION RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL FIXED MODULES VERIFIED SUCCESSFULLY!")
        print("✅ WinTestLab v4.3 security fix is complete and functional")
        return 0
    else:
        print("❌ Some verification tests failed")
        return 1

if __name__ == "__main__":
    import sys
    sys.exit(asyncio.run(main()))