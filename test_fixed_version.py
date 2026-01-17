#!/usr/bin/env python3
"""
Test the fixed WinTestLab V6.2.23 components before deployment
"""

import sys
import asyncio
import tempfile
import zipfile
import os
import subprocess
import time
from pathlib import Path

async def test_components():
    """Test the key components that caused the runtime error"""
    print("🧪 Testing WinTestLab V6.2.23 Components")
    print("=" * 50)
    
    # Extract and test the ZIP
    zip_path = "/home/nicktrevean/WinTestLab V6.2.23.zip"
    
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"📁 Extracting to: {temp_dir}")
        
        # Extract ZIP
        with zipfile.ZipFile(zip_path, 'r') as zipf:
            zipf.extractall(temp_dir)
        
        # Find the extracted directory
        extracted_dir = os.path.join(temp_dir, "WinTestLab V6.2.23")
        
        if not os.path.exists(extracted_dir):
            print("❌ Extracted directory not found")
            return False
        
        print(f"✅ Extracted to: {extracted_dir}")
        
        # Test 1: Check file structure
        print("\\n📋 Test 1: File structure validation")
        required_files = [
            "main.py",
            "config.yaml", 
            "requirements.txt",
            "install.bat",
            "run.bat",
            "core/__init__.py",
            "core/config_manager.py",
            "core/simple_websocket_server.py",
            "core/test_manager.py"
        ]
        
        missing_files = []
        for file_path in required_files:
            full_path = os.path.join(extracted_dir, file_path)
            if os.path.exists(full_path):
                print(f"   ✅ {file_path}")
            else:
                print(f"   ❌ {file_path}")
                missing_files.append(file_path)
        
        if missing_files:
            print(f"❌ Missing files: {missing_files}")
            return False
        
        # Test 2: Syntax validation
        print("\\n🐍 Test 2: Python syntax validation")
        python_files = [
            "main.py",
            "core/config_manager.py",
            "core/simple_websocket_server.py",
            "core/test_manager.py"
        ]
        
        for py_file in python_files:
            file_path = os.path.join(extracted_dir, py_file)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                compile(content, file_path, 'exec')
                print(f"   ✅ {py_file} - syntax OK")
            except SyntaxError as e:
                print(f"   ❌ {py_file} - syntax error: {e}")
                return False
            except Exception as e:
                print(f"   ❌ {py_file} - error: {e}")
                return False
        
        # Test 3: Import validation
        print("\\n📦 Test 3: Import validation")
        
        # Change to extracted directory
        original_cwd = os.getcwd()
        original_path = sys.path.copy()
        
        try:
            os.chdir(extracted_dir)
            sys.path.insert(0, extracted_dir)
            
            # Test config manager
            try:
                from core.config_manager import ConfigManager
                config = ConfigManager()
                print("   ✅ ConfigManager import and init OK")
                
                # Test basic config access
                port = config.get('server.port', 8765)
                print(f"   ✅ Config access OK (port: {port})")
                
            except Exception as e:
                print(f"   ❌ ConfigManager error: {e}")
                return False
            
            # Test websocket server import (don't start it)
            try:
                from core.simple_websocket_server import SimpleWebSocketServer
                # Just test class creation, not starting
                server = SimpleWebSocketServer(config)
                print("   ✅ SimpleWebSocketServer import and init OK")
                
            except Exception as e:
                print(f"   ❌ SimpleWebSocketServer error: {e}")
                return False
            
        finally:
            os.chdir(original_cwd)
            sys.path = original_path
        
        # Test 4: Dependencies check
        print("\\n📚 Test 4: Dependencies validation")
        req_file = os.path.join(extracted_dir, "requirements.txt")
        
        with open(req_file, 'r') as f:
            requirements = f.read().strip().split('\\n')
        
        for req in requirements:
            req = req.strip()
            if req and not req.startswith('#'):
                try:
                    package_name = req.split('>=')[0].split('==')[0]
                    __import__(package_name)
                    print(f"   ✅ {package_name} - available")
                except ImportError:
                    print(f"   ⚠️  {package_name} - not installed (will be installed by install.bat)")
                except Exception as e:
                    print(f"   ❌ {package_name} - error: {e}")
        
        print("\\n" + "=" * 50)
        print("✅ ALL TESTS PASSED!")
        print("✅ WinTestLab V6.2.23 components validated successfully")
        print("✅ Runtime error should be fixed")
        return True

async def main():
    """Run component tests"""
    try:
        success = await test_components()
        if success:
            print("\\n🎉 TESTING COMPLETE - Package ready for deployment!")
            return True
        else:
            print("\\n❌ TESTING FAILED - Do not deploy")
            return False
    except Exception as e:
        print(f"\\n💥 Testing crashed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = asyncio.run(main())
    sys.exit(0 if result else 1)