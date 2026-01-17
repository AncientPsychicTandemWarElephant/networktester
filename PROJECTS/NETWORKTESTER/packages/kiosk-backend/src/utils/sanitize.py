"""
SOW-106 R5: Input Sanitization Hardening

Sanitizes user input to prevent XSS, SQL injection, and shell injection attacks.
"""

import re
import html
import logging

logger = logging.getLogger(__name__)

# Characters that could be dangerous in shell or SQL contexts
# Also includes newlines (could break log parsing) and null bytes (string termination)
DANGEROUS_CHARS = re.compile(r'[;&|`$(){}[\]<>\'\"\\]')
CONTROL_CHARS = re.compile(r'[\x00-\x1f\x7f]')  # Null, newlines, tabs, etc.

# HTML tag pattern
HTML_TAG = re.compile(r'<[^>]+>')


def sanitize_event_name(name: str, max_length: int = 50, log_changes: bool = True) -> str:
    """
    Sanitize event name for safe storage and display.

    - Removes HTML tags
    - Escapes HTML entities
    - Removes shell metacharacters
    - Removes control characters (null bytes, newlines, etc.)
    - Truncates to max length

    Args:
        name: Raw event name from user input
        max_length: Maximum allowed length
        log_changes: Whether to log sanitization actions (for audit trail - R5.5)

    Returns:
        Sanitized event name
    """
    if not name:
        return "Unnamed Event"

    original = name

    # Strip HTML tags (R5.2)
    clean = HTML_TAG.sub('', name)

    # Remove dangerous shell characters (R5.3)
    clean = DANGEROUS_CHARS.sub('', clean)

    # Remove control characters (null bytes, newlines, tabs, etc.)
    clean = CONTROL_CHARS.sub('', clean)

    # Escape remaining HTML entities (R5.1)
    clean = html.escape(clean)

    # Truncate
    if len(clean) > max_length:
        clean = clean[:max_length - 3] + "..."

    result = clean.strip() or "Unnamed Event"

    # Log sanitization for audit trail (R5.5)
    if log_changes and result != original:
        logger.info(f"Sanitized event name: '{original}' -> '{result}'")

    return result


def sanitize_string(value: str, max_length: int = 255, allow_newlines: bool = False) -> str:
    """
    General-purpose string sanitization.

    Args:
        value: Raw string from user input
        max_length: Maximum allowed length
        allow_newlines: Whether to preserve newlines

    Returns:
        Sanitized string
    """
    if not value:
        return ""

    # Strip HTML tags
    clean = HTML_TAG.sub('', value)

    # Remove dangerous shell characters
    clean = DANGEROUS_CHARS.sub('', clean)

    # Remove control characters (optionally preserve newlines)
    if allow_newlines:
        # Keep newlines, remove other control chars
        clean = re.sub(r'[\x00-\x09\x0b\x0c\x0e-\x1f\x7f]', '', clean)
    else:
        clean = CONTROL_CHARS.sub('', clean)

    # Escape HTML entities
    clean = html.escape(clean)

    # Truncate
    if len(clean) > max_length:
        clean = clean[:max_length - 3] + "..."

    return clean.strip()
