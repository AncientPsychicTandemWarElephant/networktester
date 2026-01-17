"""
SOW-106 R5: Input sanitization tests

Tests from SOW-038 stress testing recommendations for XSS/injection prevention.
"""

import pytest
from src.utils.sanitize import sanitize_event_name, sanitize_string


class TestEventNameSanitization:
    """SOW-106 R5: Input sanitization tests from SOW-038."""

    def test_xss_script_tag(self):
        """E1: XSS in event name - script tags removed."""
        dirty = "<script>alert(1)</script>"
        clean = sanitize_event_name(dirty, log_changes=False)
        assert "<script>" not in clean
        assert "alert" not in clean  # Script content also removed with tags

    def test_xss_img_onerror(self):
        """XSS via img tag with onerror handler."""
        dirty = '<img src="x" onerror="alert(1)">'
        clean = sanitize_event_name(dirty, log_changes=False)
        assert "<img" not in clean
        assert "onerror" not in clean

    def test_xss_event_handler(self):
        """XSS via event handler attribute."""
        dirty = '<div onclick="evil()">Click</div>'
        clean = sanitize_event_name(dirty, log_changes=False)
        assert "<div" not in clean
        assert "onclick" not in clean
        assert "Click" in clean  # Text content preserved

    def test_sql_injection(self):
        """E2: SQL injection attempt - semicolons removed."""
        dirty = "'; DROP TABLE sessions; --"
        clean = sanitize_event_name(dirty, log_changes=False)
        assert ";" not in clean
        assert "'" not in clean
        # Words are fine, just dangerous chars removed
        assert "DROP TABLE sessions" in clean

    def test_command_injection_semicolon(self):
        """E3: Command injection via semicolon."""
        dirty = "; rm -rf /"
        clean = sanitize_event_name(dirty, log_changes=False)
        assert ";" not in clean

    def test_command_injection_pipe(self):
        """Command injection via pipe."""
        dirty = "test | cat /etc/passwd"
        clean = sanitize_event_name(dirty, log_changes=False)
        assert "|" not in clean

    def test_command_injection_backtick(self):
        """Command injection via backtick."""
        dirty = "`whoami`"
        clean = sanitize_event_name(dirty, log_changes=False)
        assert "`" not in clean

    def test_command_injection_dollar_paren(self):
        """Command injection via $()."""
        dirty = "$(cat /etc/passwd)"
        clean = sanitize_event_name(dirty, log_changes=False)
        assert "$" not in clean
        assert "(" not in clean
        assert ")" not in clean

    def test_html_entities_escaped(self):
        """HTML entities are escaped."""
        dirty = "Test <b>bold</b> & stuff"
        clean = sanitize_event_name(dirty, log_changes=False)
        assert "<b>" not in clean
        assert "&amp;" in clean  # & escaped to &amp;

    def test_max_length_truncation(self):
        """Names are truncated to max length."""
        dirty = "A" * 100
        clean = sanitize_event_name(dirty, max_length=50, log_changes=False)
        assert len(clean) <= 50
        assert clean.endswith("...")

    def test_empty_after_sanitization(self):
        """Empty names get default value."""
        dirty = "<><><>"
        clean = sanitize_event_name(dirty, log_changes=False)
        assert clean == "Unnamed Event"

    def test_only_dangerous_chars(self):
        """Names with only dangerous chars get default value."""
        dirty = ";|`$(){}"
        clean = sanitize_event_name(dirty, log_changes=False)
        assert clean == "Unnamed Event"

    def test_null_input(self):
        """None/empty input returns default."""
        assert sanitize_event_name("", log_changes=False) == "Unnamed Event"
        assert sanitize_event_name(None, log_changes=False) == "Unnamed Event"  # type: ignore

    def test_normal_names_unchanged(self):
        """Normal names pass through unchanged."""
        normal = "Baseline TCP Test"
        assert sanitize_event_name(normal, log_changes=False) == normal

    def test_normal_with_numbers(self):
        """Names with numbers pass through."""
        normal = "Test Run 123"
        assert sanitize_event_name(normal, log_changes=False) == normal

    def test_normal_with_dashes(self):
        """Names with dashes pass through."""
        normal = "video-4k60-stress"
        assert sanitize_event_name(normal, log_changes=False) == normal

    def test_unicode_preserved(self):
        """Non-ASCII unicode is preserved."""
        name = "Test Caf\u00e9"  # "Test Café"
        clean = sanitize_event_name(name, log_changes=False)
        assert "\u00e9" in clean  # é preserved

    def test_null_byte_removed(self):
        """Null bytes are removed."""
        dirty = "Test\x00Name"
        clean = sanitize_event_name(dirty, log_changes=False)
        assert "\x00" not in clean
        assert "TestName" in clean

    def test_newline_removed(self):
        """Newlines are removed."""
        dirty = "Test\nName"
        clean = sanitize_event_name(dirty, log_changes=False)
        assert "\n" not in clean

    def test_tab_removed(self):
        """Tabs are removed."""
        dirty = "Test\tName"
        clean = sanitize_event_name(dirty, log_changes=False)
        assert "\t" not in clean


class TestSanitizeString:
    """Tests for general-purpose string sanitization."""

    def test_basic_sanitization(self):
        """Basic dangerous chars removed."""
        dirty = "test; rm -rf /"
        clean = sanitize_string(dirty)
        assert ";" not in clean

    def test_allows_newlines_when_enabled(self):
        """Newlines preserved when allow_newlines=True."""
        dirty = "Line 1\nLine 2"
        clean = sanitize_string(dirty, allow_newlines=True)
        assert "\n" in clean

    def test_removes_newlines_by_default(self):
        """Newlines removed by default."""
        dirty = "Line 1\nLine 2"
        clean = sanitize_string(dirty, allow_newlines=False)
        assert "\n" not in clean

    def test_empty_returns_empty(self):
        """Empty string returns empty (not 'Unnamed Event')."""
        assert sanitize_string("") == ""

    def test_truncation(self):
        """Long strings are truncated."""
        dirty = "A" * 500
        clean = sanitize_string(dirty, max_length=255)
        assert len(clean) <= 255
