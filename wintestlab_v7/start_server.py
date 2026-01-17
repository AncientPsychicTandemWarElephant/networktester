#!/usr/bin/env python3
"""
WinTestLab v7.0 - Simple Server Startup
Start the desktop API server without full database dependency for development
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def main():
    """Start the WinTestLab v7 API server"""
    print("Starting WinTestLab v7 Desktop API Server...")
    print("=" * 50)
    print("Server will be available at: http://localhost:3000")
    print("API Documentation: http://localhost:3000/docs")
    print("Health Check: http://localhost:3000/health")
    print("=" * 50)
    print("Press Ctrl+C to stop the server")
    print("")
    
    try:
        import uvicorn
        from src.api.main import create_app
        
        # Create the FastAPI application
        app = create_app()
        
        # Start the server
        uvicorn.run(
            app,
            host="localhost",
            port=3000,
            log_level="info",
            access_log=True,
            reload=False
        )
        
    except KeyboardInterrupt:
        print("\nServer stopped by user")
    except Exception as e:
        print(f"Server error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()