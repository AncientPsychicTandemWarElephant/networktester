#!/usr/bin/env python3
"""
WinTestLab V6.2.25 - Terminal Edition (FIXED)
Enhanced with get_status and execute_test message handlers
"""

import sys
import os
import logging
import asyncio
import signal
from datetime import datetime
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def setup_logging():
    """Setup logging configuration"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('wintestlab.log', encoding='utf-8')
        ]
    )

class WinTestLabTerminal:
    """Terminal version of WinTestLab with proper async handling"""
    
    def __init__(self):
        self.server = None
        self.running = False
        
    async def start_server(self):
        """Start and run the WebSocket server"""
        from core.config_manager import ConfigManager
        from core.simple_websocket_server import SimpleWebSocketServer
        
        # Initialize configuration
        logger = logging.getLogger('WinTestLabMain')
        logger.info("Initializing configuration...")
        config = ConfigManager()
        
        # Create WebSocket server
        logger.info("Starting WebSocket server...")
        self.server = SimpleWebSocketServer(config)
        
        # Start the server
        await self.server.start()
        
        # Keep running until stopped
        self.running = True
        logger.info("✅ WinTestLab V6.2.25 is now running!")
        print("\n[SUCCESS] WinTestLab V6.2.25 Enhanced is now running!")
        print("[NET] WebSocket server listening on port 8765")
        print("[INFO] Use Ctrl+C to stop the server")
        print()
        
        # Status updates
        last_status = datetime.now()
        
        try:
            while self.running:
                await asyncio.sleep(30)  # Status update every 30 seconds
                
                # Show status
                now = datetime.now()
                if (now - last_status).seconds >= 30:
                    client_count = len(getattr(self.server, 'clients', {}))
                    print(f"[STAT] STATUS UPDATE [{now.strftime('%H:%M:%S')}]")
                    print(f"   WebSocket Server: [RUN] RUNNING")
                    print(f"   Connected Clients: {client_count}")
                    print(f"   Application: [RUN] RUNNING")
                    print("-" * 40)
                    last_status = now
                    
        except asyncio.CancelledError:
            logger.info("Server shutdown requested")
        except Exception as e:
            logger.error(f"Server error: {e}")
        finally:
            if self.server:
                await self.server.stop()
            logger.info("Server stopped")
    
    def handle_shutdown(self, signum, frame):
        """Handle shutdown signals"""
        print("\n[STOP] Shutdown signal received")
        self.running = False

def main():
    """Main entry point for WinTestLab"""
    print("=" * 60)
    print("Starting WinTestLab V6.2.25 Enhanced (FIXED)")
    print("=" * 60)
    print()
    print("[START] Starting WinTestLab Enhanced Edition...")
    print("[NET] WebSocket server will listen on port 8765")
    print("[AUTH] NO AUTHENTICATION mode enabled")
    print("[TERM] TERMINAL MODE - No GUI dependencies!")
    print("[INFO] Windows compatible - no emoji encoding issues!")
    print(f"Current directory: {os.getcwd()}")
    print()
    print("[INFO] Enhanced Features:")
    print("   - get_status message handler enabled")
    print("   - execute_test browser automation handler")
    print("   - Real-time status updates")
    print("   - Maximum reliability (no PyQt6 issues!)")
    print("   - Windows compatible (no encoding errors!)")
    print("   - Use Ctrl+C to stop gracefully")
    print()
    
    setup_logging()
    
    # Create terminal app
    app = WinTestLabTerminal()
    
    # Setup signal handlers for graceful shutdown
    if hasattr(signal, 'SIGTERM'):
        signal.signal(signal.SIGTERM, app.handle_shutdown)
    if hasattr(signal, 'SIGINT'):
        signal.signal(signal.SIGINT, app.handle_shutdown)
    
    try:
        # Run the server
        asyncio.run(app.start_server())
        
    except KeyboardInterrupt:
        print("\n[STOP] WinTestLab stopped by user")
        
    except Exception as e:
        print(f"\n[ERROR] WinTestLab crashed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
