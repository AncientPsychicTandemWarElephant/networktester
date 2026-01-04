"""
Mission Control Theme for NETWORKTESTER v2
SOW-002 compliant - Scaled for 7" 1080p (271 DPI)
"""

# === COLOR PALETTE ===
COLORS = {
    # Backgrounds
    'bg_dark': '#0a0a0f',
    'bg_panel': '#12121a',
    'bg_header': '#1a1a2a',
    'bg_tab_inactive': '#2a2a3a',
    'bg_stats_box': '#0a0a0f',  # 90% opacity applied in widget
    'stats_box_alpha': 0.90,

    # Borders
    'border': '#2a3a4a',
    'border_active': '#00ffcc',

    # Status
    'status_pass': '#00ff88',
    'status_fail': '#ff4444',
    'status_warn': '#ffaa00',
    'status_running': '#00aaff',
    'status_pending': '#606070',

    # Accent
    'accent': '#00ffcc',
    'accent_secondary': '#00aaff',

    # Text
    'text_primary': '#e0e0e0',
    'text_secondary': '#aaaaaa',
    'text_muted': '#606070',
    'text_dark': '#000000',

    # Plot lines
    'plot_tx': '#00ffcc',
    'plot_rx': '#00aaff',
    'plot_latency': '#ffaa00',
    'plot_error': '#ff4444',

    # Glow effects (as RGB tuples for tkinter)
    'glow_running': (0, 170, 255),
    'glow_pass': (0, 255, 136),
    'glow_fail': (255, 68, 68),
}

# === TYPOGRAPHY (Scaled for 271 DPI) ===
FONTS = {
    # Headers (larger tabs)
    'tab_label': ('Helvetica', 24, 'bold'),
    'tab_icon': ('Helvetica', 30),
    'plot_title': ('Helvetica', 32, 'bold'),

    # Data display
    'stats_label': ('Courier', 20),
    'stats_value': ('Courier', 24, 'bold'),
    'metrics_bar': ('Courier', 24),

    # Controls
    'button': ('Helvetica', 26, 'bold'),
    'serial_input': ('Courier', 26, 'bold'),

    # Status
    'clock': ('Courier', 20),
    'link_status': ('Helvetica', 18),

    # Plot
    'plot_axis_label': ('Helvetica', 20),
    'plot_tick_label': ('Helvetica', 16),
}

# === LAYOUT SIZES ===
SIZES = {
    # Screen regions
    'header_height': 100,
    'metrics_bar_height': 50,
    'plot_area_height': 930,

    # Tabs (larger for better touch/visibility)
    'tab_width': 100,
    'tab_height': 80,
    'tab_gap': 6,

    # Controls
    'button_width': 160,
    'button_height': 60,
    'serial_width': 420,
    'serial_height': 60,

    # Stats box
    'stats_box_width': 220,
    'stats_box_height': 140,
    'stats_box_margin': 20,
    'stats_box_padding': 12,
    'stats_box_radius': 8,

    # Touch targets
    'min_touch_target': 44,
    'rerun_button_height': 44,

    # Borders
    'selected_border': 4,
    'stats_border': 1,
}

# === TAB STATES ===
TAB_STATES = {
    'not_started': {
        'bg': COLORS['bg_tab_inactive'],
        'icon': '○',
        'text': COLORS['text_muted'],
        'glow': None,
    },
    'running': {
        'bg': COLORS['status_running'],
        'icon': '●',
        'text': COLORS['text_primary'],
        'glow': '0 0 15px rgba(0, 170, 255, 0.6)',
    },
    'passed': {
        'bg': COLORS['status_pass'],
        'icon': '✓',
        'text': COLORS['text_dark'],
        'glow': None,
    },
    'failed': {
        'bg': COLORS['status_fail'],
        'icon': '✗',
        'text': COLORS['text_primary'],
        'glow': None,
    },
    'skipped': {
        'bg': COLORS['bg_tab_inactive'],
        'icon': '–',
        'text': COLORS['text_muted'],
        'glow': None,
    },
}

# === TAB DEFINITIONS ===
TABS = [
    {'id': 'link', 'label': 'LINK', 'testid': 'tab-link'},
    {'id': 'error', 'label': 'ERR', 'testid': 'tab-error'},
    {'id': 'latency', 'label': 'LAT', 'testid': 'tab-latency'},
    {'id': 'tx', 'label': 'TX', 'testid': 'tab-tx'},
    {'id': 'rx', 'label': 'RX', 'testid': 'tab-rx'},
    {'id': 'stress', 'label': 'STRS', 'testid': 'tab-stress'},
    {'id': 'check', 'label': 'CHK', 'testid': 'tab-check'},
    {'id': 'report', 'label': 'REPORT', 'testid': 'tab-report'},
]

# === PLOT THEME ===
PLOT_THEME = {
    'bg_color': '#0a0a0f',
    'grid_color': '#1a2a3a',
    'grid_alpha': 0.3,
    'grid_style': '--',
    'axis_color': '#2a3a4a',
    'text_color': '#e0e0e0',
    'title_color': '#00ffcc',
    'title_size': 28,
    'axis_label_size': 20,
    'tick_label_size': 16,
    'line_width': 2.5,
    'fill_alpha': 0.15,
}

# === ANIMATION TIMINGS ===
ANIMATIONS = {
    'tab_transition_ms': 150,
    'pulse_cycle_ms': 1000,
    'plot_update_ms': 200,
    'status_flash_ms': 100,
    'error_flash_ms': 200,
    'toast_duration_ms': 3000,
    'min_phase_dwell_ms': 1500,  # Minimum time to display each phase
}

# === STATS BOX CONTENT ===
STATS_CONTENT = {
    'link': ['Speed', 'Duplex', 'Cable', 'MAC'],
    'error': ['RX Err', 'TX Err', 'CRC', 'Drops'],
    'latency': ['MIN', 'AVG', 'MAX', 'JIT'],
    'tx': ['NOW', 'PEAK', 'AVG', 'TOTAL'],
    'rx': ['NOW', 'PEAK', 'AVG', 'TOTAL'],
    'stress': ['TX', 'RX', 'COMB', 'DUR'],
    'check': ['BEFORE', 'AFTER', 'DELTA', 'STATUS'],
    'report': ['TESTS', 'PASSED', 'FAILED', 'GRADE'],
}

# === TEST IDS ===
TEST_IDS = {
    # Tabs
    'tab-link': 'tab-link',
    'tab-error': 'tab-error',
    'tab-latency': 'tab-latency',
    'tab-tx': 'tab-tx',
    'tab-rx': 'tab-rx',
    'tab-stress': 'tab-stress',
    'tab-check': 'tab-check',
    'tab-report': 'tab-report',

    # Controls
    'btn-start': 'btn-start',
    'btn-stop': 'btn-stop',
    'btn-new': 'btn-new',
    'btn-rerun': 'btn-rerun',
    'btn-save': 'btn-save',
    'btn-upload': 'btn-upload',
    'btn-print': 'btn-print',
    'input-serial': 'input-serial',

    # Display
    'plot-area': 'plot-area',
    'stats-box': 'stats-box',
    'metrics-bar': 'metrics-bar',
    'toast-error': 'toast-error',
    'toast-warning': 'toast-warning',
    'toast-success': 'toast-success',
}
