#!/usr/bin/env python3
"""
Remote control for WinTestLab v2 - Send live configuration updates
"""

import json
import os
import time
from datetime import datetime

class WinTestLabRemote:
    def __init__(self):
        self.config_dir = "/srv/sambashare/WinTestLab/Config"
        self.logs_dir = "/srv/sambashare/WinTestLab/Logs"
        os.makedirs(self.config_dir, exist_ok=True)
        os.makedirs(self.logs_dir, exist_ok=True)
        
    def send_config(self, config):
        """Send configuration update to WinTestLab"""
        config_path = os.path.join(self.config_dir, "live_config.json")
        config['timestamp'] = datetime.now().isoformat()
        
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        print(f"✅ Config sent: {config}")
    
    def read_latest_log(self):
        """Read the latest log from WinTestLab"""
        try:
            # Find most recent log file
            log_files = [f for f in os.listdir(self.logs_dir) if f.startswith("wintestlab_")]
            if not log_files:
                print("No logs found")
                return
            
            latest_log = max(log_files, key=lambda f: os.path.getmtime(os.path.join(self.logs_dir, f)))
            log_path = os.path.join(self.logs_dir, latest_log)
            
            # Read last 50 lines
            with open(log_path, 'r') as f:
                lines = f.readlines()
                for line in lines[-50:]:
                    print(line.strip())
                    
        except Exception as e:
            print(f"Error reading logs: {e}")
    
    def fix_asyncio_issue(self):
        """Send fix for asyncio NotImplementedError"""
        self.send_config({
            'action': 'restart',
            'fix': 'use_proactor_loop',
            'message': 'Switching to ProactorEventLoop for Windows subprocess support'
        })
    
    def set_viewport(self, width=1920, height=1080):
        """Update browser viewport size"""
        self.send_config({
            'action': 'update_viewport',
            'viewport': {'width': width, 'height': height}
        })
    
    def enable_headless(self, enabled=True):
        """Toggle headless mode"""
        self.send_config({
            'action': 'set_headless',
            'headless': enabled
        })
    
    def set_timeout(self, timeout_seconds):
        """Update test timeout"""
        self.send_config({
            'action': 'set_timeout',
            'timeout': timeout_seconds * 1000
        })
    
    def monitor_logs(self):
        """Continuously monitor logs"""
        print("📊 Monitoring WinTestLab logs...")
        print("Press Ctrl+C to stop")
        
        last_size = 0
        while True:
            try:
                log_files = [f for f in os.listdir(self.logs_dir) if f.startswith("wintestlab_")]
                if log_files:
                    latest_log = max(log_files, key=lambda f: os.path.getmtime(os.path.join(self.logs_dir, f)))
                    log_path = os.path.join(self.logs_dir, latest_log)
                    
                    current_size = os.path.getsize(log_path)
                    if current_size > last_size:
                        with open(log_path, 'r') as f:
                            f.seek(last_size)
                            new_content = f.read()
                            if new_content:
                                print(new_content, end='')
                        last_size = current_size
                
                time.sleep(1)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Monitor error: {e}")
                time.sleep(1)

def main():
    remote = WinTestLabRemote()
    
    print("WinTestLab Remote Control")
    print("=" * 40)
    print("Commands:")
    print("1. Fix asyncio issue")
    print("2. Read latest log")
    print("3. Monitor logs (live)")
    print("4. Set viewport size")
    print("5. Toggle headless mode")
    print("6. Set test timeout")
    print("0. Exit")
    
    while True:
        choice = input("\nEnter choice: ")
        
        if choice == '1':
            remote.fix_asyncio_issue()
        elif choice == '2':
            remote.read_latest_log()
        elif choice == '3':
            remote.monitor_logs()
        elif choice == '4':
            width = int(input("Width (default 1920): ") or "1920")
            height = int(input("Height (default 1080): ") or "1080")
            remote.set_viewport(width, height)
        elif choice == '5':
            headless = input("Enable headless? (y/n): ").lower() == 'y'
            remote.enable_headless(headless)
        elif choice == '6':
            timeout = int(input("Timeout in seconds: "))
            remote.set_timeout(timeout)
        elif choice == '0':
            break
        else:
            print("Invalid choice")

if __name__ == "__main__":
    main()