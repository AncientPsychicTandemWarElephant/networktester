#!/usr/bin/env python3
"""Backend wrapper with debug error logging."""
import sys
import traceback
import asyncio

# Patch fail_session to log the error
from packages.kiosk_backend.src.services import session_manager

original_fail_session = session_manager.SessionManager.fail_session

def patched_fail_session(self, error):
    with open("/tmp/fail_errors.log", "a") as f:
        f.write(f"FAIL_SESSION called with error: {error}\n")
        f.write(traceback.format_exc())
        f.write("\n---\n")
    return original_fail_session(self, error)

session_manager.SessionManager.fail_session = patched_fail_session

# Now import and run the app
import uvicorn
from packages.kiosk_backend.src.main import app
uvicorn.run(app, host="0.0.0.0", port=3001, log_level="info")
