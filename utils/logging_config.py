"""
Logging Configuration for WinTestLab
Sets up structured logging with appropriate handlers and formatters
"""

import logging
import logging.handlers
import os
import sys
from pathlib import Path
from datetime import datetime

def setup_logging(log_level=logging.INFO, log_dir=None):
    """
    Setup comprehensive logging configuration for WinTestLab
    
    Args:
        log_level: Logging level (default: INFO)
        log_dir: Directory for log files (default: ./logs)
    """
    
    # Create logs directory if not specified
    if log_dir is None:
        log_dir = Path.cwd() / "logs"
    else:
        log_dir = Path(log_dir)
    
    log_dir.mkdir(exist_ok=True)
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
    )
    
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Root logger setup
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Clear any existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(simple_formatter)
    root_logger.addHandler(console_handler)
    
    # File handler for main log
    main_log_file = log_dir / f"wintestlab_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.handlers.RotatingFileHandler(
        main_log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(detailed_formatter)
    root_logger.addHandler(file_handler)
    
    # Error file handler
    error_log_file = log_dir / f"wintestlab_errors_{datetime.now().strftime('%Y%m%d')}.log"
    error_handler = logging.handlers.RotatingFileHandler(
        error_log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(detailed_formatter)
    root_logger.addHandler(error_handler)
    
    # Setup specific loggers
    setup_websocket_logging(log_dir, detailed_formatter)
    setup_test_logging(log_dir, detailed_formatter)
    setup_security_logging(log_dir, detailed_formatter)
    
    # Log startup message
    logger = logging.getLogger('WinTestLab')
    logger.info("Logging system initialized")
    logger.info(f"Log directory: {log_dir}")
    logger.info(f"Log level: {logging.getLevelName(log_level)}")
    
    return logger

def setup_websocket_logging(log_dir, formatter):
    """Setup WebSocket specific logging"""
    ws_logger = logging.getLogger('WinTestLab.WebSocket')
    
    ws_log_file = log_dir / "websocket.log"
    ws_handler = logging.handlers.RotatingFileHandler(
        ws_log_file,
        maxBytes=5 * 1024 * 1024,  # 5MB
        backupCount=3
    )
    ws_handler.setFormatter(formatter)
    ws_logger.addHandler(ws_handler)
    
def setup_test_logging(log_dir, formatter):
    """Setup test execution logging"""
    test_logger = logging.getLogger('WinTestLab.TestManager')
    
    test_log_file = log_dir / "test_execution.log"
    test_handler = logging.handlers.RotatingFileHandler(
        test_log_file,
        maxBytes=20 * 1024 * 1024,  # 20MB
        backupCount=5
    )
    test_handler.setFormatter(formatter)
    test_logger.addHandler(test_handler)
    
def setup_security_logging(log_dir, formatter):
    """Setup security event logging"""
    security_logger = logging.getLogger('WinTestLab.Security')
    
    security_log_file = log_dir / "security.log"
    security_handler = logging.handlers.RotatingFileHandler(
        security_log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10  # Keep more security logs
    )
    security_handler.setFormatter(formatter)
    security_logger.addHandler(security_handler)

def get_logger(name):
    """Get a configured logger instance"""
    return logging.getLogger(f'WinTestLab.{name}')