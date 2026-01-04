"""
Production Theme for NETWORKTESTER
Touch-optimized dark theme for factory floor use.
"""

# Colors
COLORS = {
    # Backgrounds
    'bg_primary': '#1a1a2e',      # Main background
    'bg_secondary': '#16213e',    # Panel background
    'bg_tertiary': '#0f3460',     # Header/accent background

    # Status colors
    'success': '#00ff88',         # Pass/OK
    'warning': '#ffaa00',         # Warning
    'error': '#ff4444',           # Fail/Error
    'info': '#00aaff',            # Info/neutral

    # Text
    'text_primary': '#ffffff',    # Main text
    'text_secondary': '#aaaaaa',  # Secondary text
    'text_muted': '#666666',      # Muted text

    # Accent
    'accent': '#e94560',          # Accent color (buttons, highlights)
    'accent_hover': '#ff6b8a',    # Hover state

    # Status indicators
    'status_pass': '#00ff88',
    'status_fail': '#ff4444',
    'status_warn': '#ffaa00',
    'status_pending': '#666666',
    'status_running': '#00aaff',
}

# Fonts (using system fonts that work on Pi)
FONTS = {
    'title': ('Helvetica', 32, 'bold'),
    'subtitle': ('Helvetica', 18),
    'heading': ('Helvetica', 16, 'bold'),
    'body': ('Helvetica', 14),
    'body_bold': ('Helvetica', 14, 'bold'),
    'small': ('Helvetica', 12),
    'tiny': ('Helvetica', 10),
    'mono': ('Courier', 14),
    'mono_large': ('Courier', 18, 'bold'),

    # Touch-optimized (larger)
    'button': ('Helvetica', 18, 'bold'),
    'input': ('Helvetica', 20),
    'status_large': ('Helvetica', 48, 'bold'),
    'serial': ('Courier', 24, 'bold'),
}

# Sizes (touch-friendly)
SIZES = {
    'button_height': 60,
    'button_width': 200,
    'input_height': 50,
    'padding_small': 5,
    'padding_medium': 10,
    'padding_large': 20,
    'border_radius': 8,
    'icon_size': 32,
}

# Button styles
BUTTON_STYLES = {
    'primary': {
        'bg': COLORS['accent'],
        'fg': COLORS['text_primary'],
        'active_bg': COLORS['accent_hover'],
        'font': FONTS['button'],
    },
    'success': {
        'bg': COLORS['success'],
        'fg': '#000000',
        'active_bg': '#00cc66',
        'font': FONTS['button'],
    },
    'danger': {
        'bg': COLORS['error'],
        'fg': COLORS['text_primary'],
        'active_bg': '#cc0000',
        'font': FONTS['button'],
    },
    'secondary': {
        'bg': COLORS['bg_tertiary'],
        'fg': COLORS['text_primary'],
        'active_bg': COLORS['bg_secondary'],
        'font': FONTS['button'],
    },
}

# Panel styles
PANEL_STYLES = {
    'default': {
        'bg': COLORS['bg_secondary'],
        'fg': COLORS['text_primary'],
        'header_bg': COLORS['bg_tertiary'],
        'header_fg': COLORS['accent'],
    },
    'results': {
        'bg': COLORS['bg_secondary'],
        'fg': COLORS['text_primary'],
    },
}


def get_status_color(status: str) -> str:
    """Get color for a status value."""
    status_map = {
        'pass': COLORS['status_pass'],
        'passed': COLORS['status_pass'],
        'ok': COLORS['status_pass'],
        'success': COLORS['status_pass'],
        'fail': COLORS['status_fail'],
        'failed': COLORS['status_fail'],
        'error': COLORS['status_fail'],
        'warn': COLORS['status_warn'],
        'warning': COLORS['status_warn'],
        'pending': COLORS['status_pending'],
        'waiting': COLORS['status_pending'],
        'running': COLORS['status_running'],
        'in_progress': COLORS['status_running'],
        'testing': COLORS['status_running'],
    }
    return status_map.get(status.lower(), COLORS['text_primary'])


def get_status_icon(status: str) -> str:
    """Get icon character for a status value."""
    status_map = {
        'pass': '\u2713',      # ✓
        'passed': '\u2713',
        'ok': '\u2713',
        'success': '\u2713',
        'fail': '\u2717',      # ✗
        'failed': '\u2717',
        'error': '\u2717',
        'warn': '\u26A0',      # ⚠
        'warning': '\u26A0',
        'pending': '\u25CB',   # ○
        'waiting': '\u25CB',
        'running': '\u25CF',   # ●
        'in_progress': '\u25CF',
        'testing': '\u25CF',
        'skip': '-',
    }
    return status_map.get(status.lower(), '?')
