#!/usr/bin/env python3
"""
WinTestLab Logging Configuration
Provides robust logging setup for the application
"""

import logging
import logging.handlers
import os
import sys
from pathlib import Path
from datetime import datetime


def setup_logging(
    log_level=logging.INFO,
    log_to_file=True,
    log_dir="logs",
    max_bytes=10 * 1024 * 1024,  # 10MB
    backup_count=5,
    console_output=True
):
    """
    Setup comprehensive logging for WinTestLab
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_to_file: Whether to log to file
        log_dir: Directory for log files
        max_bytes: Maximum log file size before rotation
        backup_count: Number of backup log files to keep
        console_output: Whether to output to console
    
    Returns:
        logging.Logger: Configured logger
    """
    
    # Create logs directory if it doesn't exist
    if log_to_file:
        log_path = Path(log_dir)
        log_path.mkdir(exist_ok=True)
    
    # Create logger
    logger = logging.getLogger('wintestlab')
    logger.setLevel(log_level)
    
    # Clear any existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console handler
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # File handler with rotation
    if log_to_file:
        log_filename = log_path / f"wintestlab_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.handlers.RotatingFileHandler(
            log_filename,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    # Error file handler (separate file for errors only)
    if log_to_file:
        error_filename = log_path / f"wintestlab_errors_{datetime.now().strftime('%Y%m%d')}.log"
        error_handler = logging.handlers.RotatingFileHandler(
            error_filename,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(formatter)
        logger.addHandler(error_handler)
    
    # Set logging level for other modules to reduce noise
    logging.getLogger('websockets').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)
    logging.getLogger('asyncio').setLevel(logging.WARNING)
    
    # Log initial setup message
    logger.info("🔧 Logging system initialized")
    logger.info(f"📁 Log directory: {log_path if log_to_file else 'Console only'}")
    logger.info(f"📊 Log level: {logging.getLevelName(log_level)}")
    
    return logger


def get_logger(name=None):
    """
    Get a logger instance
    
    Args:
        name: Logger name (optional)
    
    Returns:
        logging.Logger: Logger instance
    """
    if name:
        return logging.getLogger(f'wintestlab.{name}')
    else:
        return logging.getLogger('wintestlab')


def log_system_info():
    """Log system information for debugging"""
    logger = get_logger('system')
    
    logger.info("🖥️ System Information:")
    logger.info(f"   Platform: {sys.platform}")
    logger.info(f"   Python: {sys.version}")
    logger.info(f"   Working Directory: {os.getcwd()}")
    logger.info(f"   Script Path: {sys.argv[0]}")


def setup_debug_logging():
    """Setup debug-level logging for troubleshooting"""
    return setup_logging(
        log_level=logging.DEBUG,
        log_to_file=True,
        console_output=True
    )


def setup_production_logging():
    """Setup production-level logging"""
    return setup_logging(
        log_level=logging.INFO,
        log_to_file=True,
        console_output=False
    )


def setup_simple_logging():
    """Setup simple console-only logging"""
    return setup_logging(
        log_level=logging.INFO,
        log_to_file=False,
        console_output=True
    )


# Exception hook to log uncaught exceptions
def log_uncaught_exceptions(exc_type, exc_value, exc_traceback):
    """Log uncaught exceptions"""
    if issubclass(exc_type, KeyboardInterrupt):
        # Don't log keyboard interrupts
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    
    logger = get_logger('exceptions')
    logger.critical(
        "💥 Uncaught exception",
        exc_info=(exc_type, exc_value, exc_traceback)
    )


def install_exception_hook():
    """Install the exception hook to catch uncaught exceptions"""
    sys.excepthook = log_uncaught_exceptions


# Module initialization
__all__ = [
    'setup_logging',
    'get_logger',
    'log_system_info',
    'setup_debug_logging',
    'setup_production_logging',
    'setup_simple_logging',
    'install_exception_hook'
]