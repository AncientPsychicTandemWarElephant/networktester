#!/usr/bin/env python3
"""
WinTestLab Unified Application v5.5.0
Production-ready version with all syntax errors fixed
Windows compatibility and runtime error handling enhanced
"""

import asyncio
import logging
import sys
import platform
from pathlib import Path
from typing import Optional

# Add the core module to path
sys.path.insert(0, str(Path(__file__).parent / "wintestlab_core"))

# Import with error handling
try:
    from wintestlab_core import WinTestLabCore
    HAS_CORE = True
except ImportError as e:
    print(f"ERROR: Failed to import WinTestLabCore: {e}")
    HAS_CORE = False
    WinTestLabCore = None

try:
    from wintestlab_core.gui_adapters.tkinter_adapter import TkinterAdapter
    HAS_GUI = True
except ImportError as e:
    print(f"WARNING: Failed to import TkinterAdapter: {e}")
    print("Running in headless mode")
    HAS_GUI = False
    TkinterAdapter = None

class WinTestLabApp:
    """Main application class with enhanced error handling"""
    
    def __init__(self):
        self.core = None
        self.gui = None
        self.loop = None
        self.logger = None
        self.is_windows = platform.system().lower() == "windows"
        
        # Setup basic logging first
        self._setup_basic_logging()
        
        # Initialize components with error handling
        self._initialize_components()
        
    def _setup_basic_logging(self):
        """Setup basic logging before core initialization"""
        try:
            logging.basicConfig(
                level=logging.INFO,
                format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                handlers=[
                    logging.StreamHandler()
                ]
            )
            self.logger = logging.getLogger("WinTestLabApp")
            self.logger.info(f"Application starting on {platform.system()}")
        except Exception as e:
            print(f"Failed to setup logging: {e}")
            
    def _initialize_components(self):
        """Initialize core components with error handling"""
        # Initialize core
        if not HAS_CORE:
            error_msg = "Cannot initialize - core module not available"
            if self.logger:
                self.logger.error(error_msg)
            else:
                print(f"ERROR: {error_msg}")
            return
            
        try:
            self.core = WinTestLabCore()
            if self.logger:
                self.logger.info("Core module initialized successfully")
        except Exception as e:
            error_msg = f"Failed to initialize core module: {e}"
            if self.logger:
                self.logger.error(error_msg)
            else:
                print(f"ERROR: {error_msg}")
            return
        
        # Initialize GUI if available
        if HAS_GUI and TkinterAdapter:
            try:
                self.gui = TkinterAdapter(title="WinTestLab v5.5.0 - Production", width=1200, height=800)
                if self.logger:
                    self.logger.info("GUI adapter initialized successfully")
            except Exception as e:
                error_msg = f"Failed to initialize GUI: {e}"
                if self.logger:
                    self.logger.warning(error_msg)
                else:
                    print(f"WARNING: {error_msg}")
                self.gui = None
        else:
            if self.logger:
                self.logger.info("Running in headless mode - GUI not available")
            else:
                print("INFO: Running in headless mode - GUI not available")
        
    def setup(self):
        """Setup the application"""
        if not self.core:
            error_msg = "Cannot setup - core not initialized"
            if self.logger:
                self.logger.error(error_msg)
            else:
                print(f"ERROR: {error_msg}")
            return False
            
        try:
            # Set GUI adapter in core if available
            if self.gui:
                self.core.set_gui_adapter(self.gui)
                
                # Create GUI
                self.gui.create_window()
                self.gui.create_menu({})
                
                if self.logger:
                    self.logger.info("GUI setup completed")
            
            # Setup event loop for asyncio
            try:
                self.loop = asyncio.new_event_loop()
                asyncio.set_event_loop(self.loop)
                
                if self.logger:
                    self.logger.info("Event loop configured")
            except Exception as e:
                error_msg = f"Failed to setup event loop: {e}"
                if self.logger:
                    self.logger.error(error_msg)
                else:
                    print(f"ERROR: {error_msg}")
                return False
            
            # Override GUI event handlers to use asyncio if GUI is available
            if self.gui:
                try:
                    self._setup_async_handlers()
                    if self.logger:
                        self.logger.info("Async handlers configured")
                except Exception as e:
                    error_msg = f"Failed to setup async handlers: {e}"
                    if self.logger:
                        self.logger.warning(error_msg)
                    else:
                        print(f"WARNING: {error_msg}")
            
            # Log startup messages
            if self.gui:
                websocket_host = self.core.config_manager.get('websocket_host', 'localhost')
                websocket_port = self.core.config_manager.get('websocket_port', 8765)
                
                self.gui.log("WinTestLab v5.5.0 Production started")
                self.gui.log(f"Platform: {platform.system()} {platform.release()}")
                self.gui.log(f"WebSocket server configured for {websocket_host}:{websocket_port}")
                self.gui.update_status("Application ready")
            
            if self.logger:
                self.logger.info("Application setup completed successfully")
            
            return True
            
        except Exception as e:
            error_msg = f"Application setup failed: {e}"
            if self.logger:
                self.logger.error(error_msg)
            else:
                print(f"ERROR: {error_msg}")
            return False
        
    def _setup_async_handlers(self):
        """Setup async event handlers"""
        if not self.gui or not hasattr(self.gui, 'event_handlers'):
            return
            
        try:
            original_handlers = self.gui.event_handlers.copy()
            
            # Wrap start_websocket handler
            if "start_websocket" in original_handlers:
                def async_start_websocket():
                    def run_async():
                        try:
                            if self.loop and self.core:
                                self.loop.run_until_complete(self.core._handle_start_websocket())
                        except Exception as e:
                            error_msg = f"Error starting WebSocket: {e}"
                            if self.gui:
                                self.gui.log(error_msg)
                                self.gui.show_message(error_msg, "error")
                            if self.logger:
                                self.logger.error(error_msg)
                    return run_async
                self.gui.register_event_handler("start_websocket", async_start_websocket())
                
            # Wrap stop_websocket handler
            if "stop_websocket" in original_handlers:
                def async_stop_websocket():
                    def run_async():
                        try:
                            if self.loop and self.core:
                                self.loop.run_until_complete(self.core._handle_stop_websocket())
                        except Exception as e:
                            error_msg = f"Error stopping WebSocket: {e}"
                            if self.gui:
                                self.gui.log(error_msg)
                            if self.logger:
                                self.logger.error(error_msg)
                    return run_async
                self.gui.register_event_handler("stop_websocket", async_stop_websocket())
                
            # Wrap create_browser handler
            if "create_browser" in original_handlers:
                def async_create_browser(config):
                    def run_async():
                        try:
                            if self.loop and self.core:
                                session_id = self.loop.run_until_complete(self.core._handle_gui_create_browser(config))
                                if session_id:
                                    if self.gui:
                                        self.gui.log(f"Browser session created: {session_id}")
                                    if self.logger:
                                        self.logger.info(f"Browser session created: {session_id}")
                                else:
                                    error_msg = "Failed to create browser session"
                                    if self.gui:
                                        self.gui.log(error_msg)
                                    if self.logger:
                                        self.logger.error(error_msg)
                        except Exception as e:
                            error_msg = f"Error creating browser: {e}"
                            if self.gui:
                                self.gui.log(error_msg)
                            if self.logger:
                                self.logger.error(error_msg)
                    return run_async
                self.gui.register_event_handler("create_browser", lambda config: async_create_browser(config)())
                
        except Exception as e:
            if self.logger:
                self.logger.error(f"Error setting up async handlers: {e}")
            raise
    
    def run(self):
        """Run the application"""
        if not self.core:
            error_msg = "Cannot run - application not properly initialized"
            if self.logger:
                self.logger.error(error_msg)
            else:
                print(f"ERROR: {error_msg}")
            return 1
        
        exit_code = 0
        
        try:
            if self.gui:
                # Run with GUI
                if self.logger:
                    self.logger.info("Starting GUI application")
                self.gui.run()
            else:
                # Run in headless mode
                if self.logger:
                    self.logger.info("Starting headless application")
                else:
                    print("INFO: Starting headless application")
                
                # Start the core services
                if self.loop:
                    try:
                        self.loop.run_until_complete(self.core.start())
                        if self.logger:
                            self.logger.info("Core services started - press Ctrl+C to stop")
                        else:
                            print("INFO: Core services started - press Ctrl+C to stop")
                        
                        # Keep running until interrupted
                        self.loop.run_forever()
                        
                    except KeyboardInterrupt:
                        if self.logger:
                            self.logger.info("Application interrupted by user")
                        else:
                            print("INFO: Application interrupted by user")
                    except Exception as e:
                        error_msg = f"Error running headless application: {e}"
                        if self.logger:
                            self.logger.error(error_msg)
                        else:
                            print(f"ERROR: {error_msg}")
                        exit_code = 1
                else:
                    error_msg = "Cannot run headless - event loop not available"
                    if self.logger:
                        self.logger.error(error_msg)
                    else:
                        print(f"ERROR: {error_msg}")
                    exit_code = 1
                    
        except KeyboardInterrupt:
            if self.logger:
                self.logger.info("Application interrupted by user")
            else:
                print("INFO: Application interrupted by user")
        except Exception as e:
            error_msg = f"Application error: {e}"
            if self.logger:
                self.logger.error(error_msg)
            else:
                print(f"ERROR: {error_msg}")
            exit_code = 1
        finally:
            try:
                self.cleanup()
            except Exception as e:
                error_msg = f"Error during cleanup: {e}"
                if self.logger:
                    self.logger.error(error_msg)
                else:
                    print(f"ERROR: {error_msg}")
        
        return exit_code
            
    def cleanup(self):
        """Cleanup resources"""
        if self.logger:
            self.logger.info("Starting application cleanup")
        
        try:
            if self.loop and not self.loop.is_closed():
                try:
                    # Stop core services
                    if self.core:
                        self.loop.run_until_complete(self.core.stop())
                        if self.logger:
                            self.logger.info("Core services stopped")
                except Exception as e:
                    if self.logger:
                        self.logger.error(f"Error stopping core services: {e}")
                
                try:
                    # Close the event loop
                    self.loop.close()
                    if self.logger:
                        self.logger.info("Event loop closed")
                except Exception as e:
                    if self.logger:
                        self.logger.warning(f"Error closing event loop: {e}")
            
            # Clean up GUI
            if self.gui:
                try:
                    self.gui.quit()
                    if self.logger:
                        self.logger.info("GUI closed")
                except Exception as e:
                    if self.logger:
                        self.logger.warning(f"Error closing GUI: {e}")
            
            if self.logger:
                self.logger.info("Application cleanup completed")
            else:
                print("INFO: Application cleanup completed")
                
        except Exception as e:
            error_msg = f"Error during cleanup: {e}"
            if self.logger:
                self.logger.error(error_msg)
            else:
                print(f"ERROR: {error_msg}")

def main():
    """Main entry point with comprehensive error handling"""
    print("WinTestLab v5.5.0 Production Ready")
    print("=" * 40)
    print(f"Platform: {platform.system()} {platform.release()}")
    print("Starting unified application...")
    
    exit_code = 0
    app = None
    
    try:
        # Check Python version
        if sys.version_info < (3, 7):
            print("ERROR: Python 3.7 or higher is required")
            return 1
        
        # Create application
        app = WinTestLabApp()
        
        # Setup application
        if not app.setup():
            print("ERROR: Application setup failed")
            return 1
        
        # Run application
        exit_code = app.run()
        
    except KeyboardInterrupt:
        print("\nINFO: Application interrupted by user")
    except Exception as e:
        print(f"FATAL ERROR: {e}")
        exit_code = 1
    finally:
        # Ensure cleanup happens
        if app:
            try:
                app.cleanup()
            except Exception as e:
                print(f"ERROR: Cleanup failed: {e}")
        
        print("Application shutdown complete")
    
    return exit_code

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)