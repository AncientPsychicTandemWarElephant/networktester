#!/usr/bin/env python3
"""
NETWORKTESTER - Mission Control UI v3
SOW-002 compliant tabbed interface with live plots.
SOW-003 orchestrator integration for real network testing.
"""

import customtkinter as ctk
from datetime import datetime
import threading
import time
import json
import sys
from pathlib import Path
from typing import Dict, Optional, List, Any

# Add paths
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "shared" / "src"))

from gui.themes import COLORS, FONTS, SIZES, TABS, TAB_STATES, ANIMATIONS
from gui.components.tab_button import TabButton
from gui.components.stats_box import StatsBox
from gui.components.metrics_bar import MetricsBar
from gui.components.toast import ToastManager
from gui.plots.base_plot import BasePlot, DualPlot

# Try to import orchestrator and config
try:
    from orchestrator import TestOrchestrator, TestPhase, TestStatus, TetherTestReport, start_iperf_server_on_agent
    ORCHESTRATOR_AVAILABLE = True
except ImportError:
    ORCHESTRATOR_AVAILABLE = False
    TestPhase = None
    TestStatus = None
    TetherTestReport = None
    print("Warning: Orchestrator not available, running in demo mode")

try:
    from utils.config import load_config, get_results_dir, parse_serial_prefix
except ImportError:
    # Fallback if config module not available
    def load_config():
        return {
            "interface": "eth0",
            "agent_ip": "192.168.100.2",
            "agent_ssh_ip": "10.0.0.48",
            "agent_ssh_user": "ntrevean",
        }
    def get_results_dir():
        return Path.home() / ".networktester" / "results"
    def parse_serial_prefix(serial):
        return (None, serial)

# Configure CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


class MissionControlApp:
    """Main application implementing SOW-002 tabbed interface."""

    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("NETWORKTESTER")
        self.root.configure(fg_color=COLORS['bg_dark'])

        # Fullscreen handling for Wayland/Xwayland compatibility
        # Use geometry instead of -fullscreen attribute
        self.root.geometry("1920x1080+0+0")
        self.root.overrideredirect(True)  # Remove window decorations
        self.root.attributes('-topmost', True)  # Keep on top

        # Bindings
        self.root.bind('<Escape>', lambda e: self.root.quit())
        self.root.bind('<F11>', self.toggle_fullscreen)
        self.root.bind('<Return>', self.on_enter_key)
        self.root.bind('<space>', self.on_space_key)

        # Number key bindings for tabs
        for i in range(1, 9):
            self.root.bind(str(i), lambda e, idx=i-1: self.select_tab_by_index(idx))

        # Load configuration
        self.config = load_config()

        # State
        self.serial_var = ctk.StringVar(value="TEST-001")
        self.test_running = False
        self.orchestrator = None
        self.current_tab = 'link'
        self.elapsed_seconds = 0
        self.timer_thread = None

        # Tab states
        self.tab_states: Dict[str, str] = {tab['id']: 'not_started' for tab in TABS}
        self.tab_data: Dict[str, dict] = {tab['id']: {} for tab in TABS}

        # Test results storage for report
        self.test_results: Optional[dict] = None

        # Agent settings from config
        self.agent_ip = self.config.get("agent_ip", "192.168.100.2")
        self.agent_ssh_ip = self.config.get("agent_ssh_ip", "10.0.0.48")
        self.agent_ssh_user = self.config.get("agent_ssh_user", "ntrevean")
        self.interface = self.config.get("interface", "eth0")

        # Build UI
        self.setup_ui()

        # Create toast manager (after UI is built)
        self.toast_manager = ToastManager(self.root)

        # Start clock
        self.update_clock()

    def toggle_fullscreen(self, event=None):
        """Toggle between fullscreen and windowed mode."""
        if self.root.overrideredirect():
            # Exit fullscreen
            self.root.overrideredirect(False)
            self.root.attributes('-topmost', False)
            self.root.geometry("1280x720+100+50")
        else:
            # Enter fullscreen
            self.root.overrideredirect(True)
            self.root.attributes('-topmost', True)
            self.root.geometry("1920x1080+0+0")

    def on_enter_key(self, event=None):
        """Handle Enter key - start test if serial is focused and not empty."""
        if not self.test_running and self.serial_var.get().strip():
            self.start_test()

    def on_space_key(self, event=None):
        """Handle Space key - toggle start/stop."""
        if self.test_running:
            self.stop_test()
        elif self.serial_var.get().strip():
            self.start_test()

    def select_tab_by_index(self, index: int):
        """Select tab by numeric index (0-7)."""
        if not self.test_running and index < len(TABS):
            self.select_tab(TABS[index]['id'])

    def setup_ui(self):
        """Build the Mission Control interface."""
        # === HEADER (80px) ===
        self.header = ctk.CTkFrame(
            self.root,
            height=SIZES['header_height'],
            fg_color=COLORS['bg_header'],
            corner_radius=0
        )
        self.header.pack(fill='x')
        self.header.pack_propagate(False)

        self._build_header()

        # === PLOT AREA (remaining) ===
        self.plot_container = ctk.CTkFrame(
            self.root,
            fg_color=COLORS['bg_dark'],
            corner_radius=0
        )
        self.plot_container.pack(fill='both', expand=True)

        self._build_plot_area()

        # === METRICS BAR (50px) ===
        self.metrics_bar = MetricsBar(self.root)
        self.metrics_bar.pack(fill='x')

    def _build_header(self):
        """Build header with tabs and controls."""
        # Tabs container (left)
        tabs_frame = ctk.CTkFrame(self.header, fg_color='transparent')
        tabs_frame.pack(side='left', padx=10, pady=10)

        self.tabs: Dict[str, TabButton] = {}
        for tab_def in TABS:
            tab = TabButton(
                tabs_frame,
                tab_id=tab_def['id'],
                label=tab_def['label'],
                testid=tab_def['testid'],
                on_click=self.on_tab_click
            )
            tab.pack(side='left', padx=SIZES['tab_gap']//2)
            self.tabs[tab_def['id']] = tab

        # Select first tab
        self.tabs['link'].set_selected(True)

        # Controls container (right)
        controls_frame = ctk.CTkFrame(self.header, fg_color='transparent')
        controls_frame.pack(side='right', padx=15, pady=10)

        # Clock
        self.clock_label = ctk.CTkLabel(
            controls_frame,
            text="00:00:00",
            font=FONTS['clock'],
            text_color=COLORS['text_muted']
        )
        self.clock_label.pack(side='right', padx=(10, 0))

        # Link status
        self.link_label = ctk.CTkLabel(
            controls_frame,
            text="◉ 1000M",
            font=FONTS['link_status'],
            text_color=COLORS['status_pass']
        )
        self.link_label.pack(side='right', padx=(10, 0))

        # Serial input
        self.serial_entry = ctk.CTkEntry(
            controls_frame,
            textvariable=self.serial_var,
            font=FONTS['serial_input'],
            fg_color=COLORS['bg_dark'],
            border_color=COLORS['border'],
            text_color=COLORS['text_primary'],
            width=SIZES['serial_width'],
            height=SIZES['serial_height']
        )
        self.serial_entry.pack(side='right', padx=(10, 0))

        # Start/Stop button
        self.action_btn = ctk.CTkButton(
            controls_frame,
            text="▶ START",
            font=FONTS['button'],
            fg_color=COLORS['status_pass'],
            hover_color='#00cc66',
            text_color=COLORS['text_dark'],
            width=SIZES['button_width'],
            height=SIZES['button_height'],
            corner_radius=8,
            command=self.on_action_button
        )
        self.action_btn.pack(side='right')

    def _build_plot_area(self):
        """Build the main plot area with stats overlay."""
        # Plot title
        self.plot_title = ctk.CTkLabel(
            self.plot_container,
            text="READY TO TEST",
            font=FONTS['plot_title'],
            text_color=COLORS['accent']
        )
        self.plot_title.place(x=30, y=20)

        # Stats box (top-right)
        self.stats_box = StatsBox(
            self.plot_container,
            on_rerun=self.on_rerun
        )
        self.stats_box.place(
            relx=1.0, rely=0,
            x=-SIZES['stats_box_margin'],
            y=SIZES['stats_box_margin'],
            anchor='ne'
        )
        self.stats_box.set_tab('link')

        # Plot frame (for matplotlib)
        self.plot_frame = ctk.CTkFrame(
            self.plot_container,
            fg_color=COLORS['bg_dark'],
            corner_radius=0
        )
        self.plot_frame.place(x=30, y=80, relwidth=0.95, relheight=0.85)

        # Create plots for different tabs
        self.plots: Dict[str, BasePlot] = {}
        self._create_plots()

        # Show initial "ready" state
        self.ready_label = ctk.CTkLabel(
            self.plot_frame,
            text="Scan or enter device serial number\nPress START to begin test",
            font=('Helvetica', 28),
            text_color=COLORS['text_muted'],
            justify='center'
        )
        self.ready_label.place(relx=0.5, rely=0.5, anchor='center')

    def _create_plots(self):
        """Create plot widgets for each tab type."""
        # Latency plot
        self.plots['latency'] = BasePlot(
            self.plot_frame,
            title='LATENCY TEST',
            ylabel='ms',
            line_color=COLORS['plot_latency'],
            max_points=60,
            figsize=(12, 6)
        )

        # TX plot
        self.plots['tx'] = BasePlot(
            self.plot_frame,
            title='THROUGHPUT TX',
            ylabel='Mbps',
            line_color=COLORS['plot_tx'],
            max_points=60,
            figsize=(12, 6)
        )

        # RX plot
        self.plots['rx'] = BasePlot(
            self.plot_frame,
            title='THROUGHPUT RX',
            ylabel='Mbps',
            line_color=COLORS['plot_rx'],
            max_points=60,
            figsize=(12, 6)
        )

        # Stress plot (dual)
        self.plots['stress'] = DualPlot(
            self.plot_frame,
            title='STRESS TEST',
            line_color=COLORS['plot_tx'],
            max_points=60,
            figsize=(12, 6)
        )

        # Hide all plots initially
        for plot in self.plots.values():
            plot.widget.place_forget()

    def update_clock(self):
        """Update clock display."""
        self.clock_label.configure(text=datetime.now().strftime("%H:%M:%S"))
        self.root.after(1000, self.update_clock)

    def on_tab_click(self, tab_id: str):
        """Handle tab click."""
        if self.test_running:
            # During test, only allow clicking completed tabs
            state = self.tab_states.get(tab_id, 'not_started')
            if state in ('not_started', 'running'):
                return

        self.select_tab(tab_id)

    def select_tab(self, tab_id: str):
        """Select and display a tab."""
        # Update selection
        for tid, tab in self.tabs.items():
            tab.set_selected(tid == tab_id)

        self.current_tab = tab_id

        # Update title
        tab_titles = {
            'link': 'LINK STATUS',
            'error': 'ERROR BASELINE',
            'latency': 'LATENCY TEST',
            'tx': 'THROUGHPUT TX',
            'rx': 'THROUGHPUT RX',
            'stress': 'STRESS TEST',
            'check': 'ERROR CHECK',
            'report': 'TEST REPORT',
        }
        self.plot_title.configure(text=tab_titles.get(tab_id, tab_id.upper()))

        # Update stats box
        self.stats_box.set_tab(tab_id)

        # Show appropriate plot or content
        self._show_tab_content(tab_id)

        # Show re-run button if test complete and not currently running
        if not self.test_running and self.tab_states.get(tab_id) in ('passed', 'failed'):
            self.stats_box.show_rerun_button(True)
        else:
            self.stats_box.show_rerun_button(False)

    def _show_tab_content(self, tab_id: str):
        """Show the appropriate content for a tab."""
        # Hide all plots
        for plot in self.plots.values():
            plot.widget.place_forget()

        # Hide ready label
        self.ready_label.place_forget()

        # Hide report frame if switching away from report
        if tab_id != 'report' and hasattr(self, 'report_frame') and self.report_frame:
            self.report_frame.place_forget()

        # Show appropriate content
        if tab_id in self.plots:
            self.plots[tab_id].widget.place(relx=0, rely=0, relwidth=1, relheight=1)
        elif tab_id == 'link':
            self._show_link_status()
        elif tab_id == 'report':
            self._show_report()
        else:
            # Show placeholder for other tabs
            self.ready_label.configure(text=f"{tab_id.upper()} - Content")
            self.ready_label.place(relx=0.5, rely=0.5, anchor='center')

    def _show_link_status(self):
        """Show link status display."""
        self.ready_label.configure(
            text="◉ LINK ESTABLISHED\n\n"
                 "┌──────────────┐      ┌──────────────┐\n"
                 "│  CONTROLLER  │══════│    AGENT     │\n"
                 "│   .100.1     │ 1Gbps│   .100.2     │\n"
                 "└──────────────┘      └──────────────┘\n\n"
                 "Full Duplex │ 1000BASE-T"
        )
        self.ready_label.place(relx=0.5, rely=0.5, anchor='center')

    def _show_report(self):
        """Show D5-style test report with certificate banner and plots."""
        # Hide ready label
        self.ready_label.place_forget()

        # Create report frame if it doesn't exist
        if not hasattr(self, 'report_frame') or self.report_frame is None:
            self._create_report_frame()

        # Update report with current results
        self._update_report_content()

        # Show report frame
        self.report_frame.place(relx=0, rely=0, relwidth=1, relheight=1)

    def _create_report_frame(self):
        """Create the D5 report layout frame."""
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

        self.report_frame = ctk.CTkFrame(self.plot_frame, fg_color=COLORS['bg_dark'])

        # === CERTIFICATE BANNER ===
        banner = ctk.CTkFrame(self.report_frame, fg_color=COLORS['bg_header'], height=90, corner_radius=8)
        banner.pack(fill='x', padx=40, pady=(15, 10))
        banner.pack_propagate(False)

        # Banner content
        banner_inner = ctk.CTkFrame(banner, fg_color='transparent')
        banner_inner.pack(expand=True, fill='both', padx=30)

        # Left: Title
        title_frame = ctk.CTkFrame(banner_inner, fg_color='transparent')
        title_frame.pack(side='left', fill='y', expand=False)

        ctk.CTkLabel(
            title_frame,
            text="NETWORK TEST CERTIFICATE",
            font=('Helvetica', 28, 'bold'),
            text_color=COLORS['accent']
        ).pack(side='left', pady=15)

        # Center: Result
        self.report_result_label = ctk.CTkLabel(
            banner_inner,
            text="✓ PASS",
            font=('Helvetica', 36, 'bold'),
            text_color=COLORS['status_pass']
        )
        self.report_result_label.pack(side='left', padx=40, pady=15)

        # Right: Metadata
        meta_frame = ctk.CTkFrame(banner_inner, fg_color='transparent')
        meta_frame.pack(side='right', fill='y')

        self.report_serial_label = ctk.CTkLabel(
            meta_frame,
            text="TEST-001",
            font=('Courier', 22, 'bold'),
            text_color=COLORS['text_primary']
        )
        self.report_serial_label.pack(anchor='e')

        self.report_datetime_label = ctk.CTkLabel(
            meta_frame,
            text="2026-01-04  02:34",
            font=('Courier', 18),
            text_color=COLORS['text_muted']
        )
        self.report_datetime_label.pack(anchor='e')

        # === LATENCY PLOT (Full width) ===
        lat_frame = ctk.CTkFrame(self.report_frame, fg_color=COLORS['bg_panel'], corner_radius=8)
        lat_frame.pack(fill='x', padx=40, pady=5)

        ctk.CTkLabel(
            lat_frame,
            text="LATENCY (ms)",
            font=('Helvetica', 20, 'bold'),
            text_color=COLORS['plot_latency']
        ).pack(anchor='w', padx=15, pady=(10, 0))

        # Matplotlib figure for latency
        self.report_lat_fig = Figure(figsize=(16, 2.5), dpi=100, facecolor=COLORS['bg_panel'])
        self.report_lat_ax = self.report_lat_fig.add_subplot(111)
        self._style_report_axis(self.report_lat_ax)

        lat_canvas = FigureCanvasTkAgg(self.report_lat_fig, lat_frame)
        lat_canvas.get_tk_widget().pack(fill='x', padx=10, pady=5)
        self.report_lat_canvas = lat_canvas

        # Latency stats row
        self.lat_stats_frame = ctk.CTkFrame(lat_frame, fg_color='transparent')
        self.lat_stats_frame.pack(fill='x', padx=15, pady=(0, 10))

        self.lat_stat_labels = {}
        for stat in ['Avg', 'Min', 'Max', 'Jitter']:
            lbl = ctk.CTkLabel(
                self.lat_stats_frame,
                text=f"{stat}: --",
                font=('Courier', 18),
                text_color=COLORS['text_secondary']
            )
            lbl.pack(side='left', padx=20)
            self.lat_stat_labels[stat.lower()] = lbl

        # === THROUGHPUT PLOT (Full width) ===
        tp_frame = ctk.CTkFrame(self.report_frame, fg_color=COLORS['bg_panel'], corner_radius=8)
        tp_frame.pack(fill='x', padx=40, pady=5)

        ctk.CTkLabel(
            tp_frame,
            text="THROUGHPUT (Mbps)",
            font=('Helvetica', 20, 'bold'),
            text_color=COLORS['accent']
        ).pack(anchor='w', padx=15, pady=(10, 0))

        # Matplotlib figure for throughput
        self.report_tp_fig = Figure(figsize=(16, 2.5), dpi=100, facecolor=COLORS['bg_panel'])
        self.report_tp_ax = self.report_tp_fig.add_subplot(111)
        self._style_report_axis(self.report_tp_ax)

        tp_canvas = FigureCanvasTkAgg(self.report_tp_fig, tp_frame)
        tp_canvas.get_tk_widget().pack(fill='x', padx=10, pady=5)
        self.report_tp_canvas = tp_canvas

        # Throughput stats row
        self.tp_stats_frame = ctk.CTkFrame(tp_frame, fg_color='transparent')
        self.tp_stats_frame.pack(fill='x', padx=15, pady=(0, 10))

        self.tp_stat_labels = {}
        for stat, color in [('TX', COLORS['plot_tx']), ('RX', COLORS['plot_rx']), ('Loss', COLORS['text_secondary'])]:
            lbl = ctk.CTkLabel(
                self.tp_stats_frame,
                text=f"{stat}: --",
                font=('Courier', 18),
                text_color=color
            )
            lbl.pack(side='left', padx=20)
            self.tp_stat_labels[stat.lower()] = lbl

        # === SUMMARY ROW ===
        summary_frame = ctk.CTkFrame(self.report_frame, fg_color=COLORS['bg_panel'], corner_radius=8, height=90)
        summary_frame.pack(fill='x', padx=40, pady=5)
        summary_frame.pack_propagate(False)

        summary_inner = ctk.CTkFrame(summary_frame, fg_color='transparent')
        summary_inner.pack(expand=True, fill='both', padx=10)

        self.summary_labels = {}
        summary_items = [
            ('LINK', '1000M Full'),
            ('ERRORS', '0 baseline'),
            ('LATENCY', '0.28ms'),
            ('STRESS', 'Stable'),
            ('CHECK', '0 errors')
        ]

        for name, default in summary_items:
            item_frame = ctk.CTkFrame(summary_inner, fg_color='transparent')
            item_frame.pack(side='left', expand=True, fill='y', padx=5)

            icon_lbl = ctk.CTkLabel(
                item_frame,
                text="✓",
                font=('Helvetica', 24, 'bold'),
                text_color=COLORS['status_pass']
            )
            icon_lbl.pack(side='left', padx=(10, 5))

            text_frame = ctk.CTkFrame(item_frame, fg_color='transparent')
            text_frame.pack(side='left')

            ctk.CTkLabel(
                text_frame,
                text=name,
                font=('Helvetica', 16, 'bold'),
                text_color=COLORS['text_muted']
            ).pack(anchor='w')

            value_lbl = ctk.CTkLabel(
                text_frame,
                text=default,
                font=('Courier', 16),
                text_color=COLORS['text_primary']
            )
            value_lbl.pack(anchor='w')
            self.summary_labels[name.lower()] = (icon_lbl, value_lbl)

        # === ACTION BUTTONS ===
        btn_frame = ctk.CTkFrame(self.report_frame, fg_color='transparent')
        btn_frame.pack(fill='x', padx=40, pady=15)

        ctk.CTkButton(
            btn_frame,
            text="💾 SAVE PDF",
            font=('Helvetica', 22, 'bold'),
            fg_color=COLORS['bg_tab_inactive'],
            hover_color=COLORS['status_running'],
            text_color=COLORS['text_primary'],
            width=180,
            height=60,
            corner_radius=8,
            command=self._save_report_pdf
        ).pack(side='left', padx=15)

        ctk.CTkButton(
            btn_frame,
            text="📋 COPY",
            font=('Helvetica', 22, 'bold'),
            fg_color=COLORS['bg_tab_inactive'],
            hover_color=COLORS['status_running'],
            text_color=COLORS['text_primary'],
            width=140,
            height=60,
            corner_radius=8,
            command=self._copy_report
        ).pack(side='left', padx=15)

        ctk.CTkButton(
            btn_frame,
            text="🔄 NEW TEST",
            font=('Helvetica', 22, 'bold'),
            fg_color=COLORS['accent'],
            hover_color=COLORS['accent_secondary'],
            text_color=COLORS['text_dark'],
            width=220,
            height=60,
            corner_radius=8,
            command=self._new_test
        ).pack(side='right', padx=15)

    def _style_report_axis(self, ax):
        """Apply dark theme to report plot axes."""
        ax.set_facecolor(COLORS['bg_panel'])
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(colors=COLORS['text_muted'], labelsize=12)
        ax.grid(True, color=COLORS['border'], alpha=0.3, linestyle='--')
        ax.set_xticklabels([])

    def _update_report_content(self):
        """Update report with current test results."""
        if not self.test_results:
            return

        # Update banner
        overall = self.test_results.get('overall', 'PASS')
        if overall == 'PASS':
            self.report_result_label.configure(text="✓ PASS", text_color=COLORS['status_pass'])
        else:
            self.report_result_label.configure(text="✗ FAIL", text_color=COLORS['status_fail'])

        self.report_serial_label.configure(text=self.test_results.get('serial', 'N/A'))

        start_time = self.test_results.get('start_time', datetime.now())
        duration = self.test_results.get('duration', 0)
        mins, secs = divmod(duration, 60)
        self.report_datetime_label.configure(
            text=f"{start_time.strftime('%Y-%m-%d')}  {mins:02d}:{secs:02d}"
        )

        # Update latency plot
        lat_data = self.test_results.get('latency', {}).get('data', [])
        self.report_lat_ax.clear()
        self._style_report_axis(self.report_lat_ax)
        if lat_data:
            x = list(range(len(lat_data)))
            self.report_lat_ax.plot(x, lat_data, color=COLORS['plot_latency'], linewidth=2)
            self.report_lat_ax.fill_between(x, lat_data, alpha=0.2, color=COLORS['plot_latency'])
            self.report_lat_ax.set_ylim(0, max(lat_data) * 1.2)
        self.report_lat_fig.tight_layout(pad=0.5)
        self.report_lat_canvas.draw()

        # Update latency stats
        lat = self.test_results.get('latency', {})
        self.lat_stat_labels['avg'].configure(text=f"Avg: {lat.get('avg', 0):.2f}ms")
        self.lat_stat_labels['min'].configure(text=f"Min: {lat.get('min', 0):.2f}ms")
        self.lat_stat_labels['max'].configure(text=f"Max: {lat.get('max', 0):.2f}ms")
        self.lat_stat_labels['jitter'].configure(text=f"Jitter: {lat.get('jitter', 0):.2f}ms")

        # Update throughput plot
        tx_data = self.test_results.get('tx', {}).get('data', [])
        rx_data = self.test_results.get('rx', {}).get('data', [])
        self.report_tp_ax.clear()
        self._style_report_axis(self.report_tp_ax)
        if tx_data:
            x = list(range(len(tx_data)))
            self.report_tp_ax.plot(x, tx_data, color=COLORS['plot_tx'], linewidth=2, label='TX')
            self.report_tp_ax.fill_between(x, tx_data, alpha=0.15, color=COLORS['plot_tx'])
        if rx_data:
            x = list(range(len(rx_data)))
            self.report_tp_ax.plot(x, rx_data, color=COLORS['plot_rx'], linewidth=2, label='RX')
            self.report_tp_ax.fill_between(x, rx_data, alpha=0.15, color=COLORS['plot_rx'])
        if tx_data or rx_data:
            all_data = tx_data + rx_data
            self.report_tp_ax.set_ylim(min(all_data) * 0.9, max(all_data) * 1.1)
        self.report_tp_fig.tight_layout(pad=0.5)
        self.report_tp_canvas.draw()

        # Update throughput stats
        tx = self.test_results.get('tx', {})
        rx = self.test_results.get('rx', {})
        tx_eff = (tx.get('avg', 0) / 1000) * 100 if tx.get('avg') else 0
        rx_eff = (rx.get('avg', 0) / 1000) * 100 if rx.get('avg') else 0
        self.tp_stat_labels['tx'].configure(text=f"TX: {tx.get('avg', 0):.0f} Mbps ({tx_eff:.1f}%)")
        self.tp_stat_labels['rx'].configure(text=f"RX: {rx.get('avg', 0):.0f} Mbps ({rx_eff:.1f}%)")
        self.tp_stat_labels['loss'].configure(text="Loss: 0.00%")

        # Update summary
        link_icon, link_val = self.summary_labels['link']
        link_val.configure(text=f"{self.test_results.get('link_speed', '--')} {self.test_results.get('link_duplex', '')}")

        err_icon, err_val = self.summary_labels['errors']
        err_val.configure(text=f"{self.test_results.get('errors', {}).get('before', 0)} baseline")

        lat_icon, lat_val = self.summary_labels['latency']
        lat_val.configure(text=f"{lat.get('avg', 0):.2f}ms avg")

        stress_icon, stress_val = self.summary_labels['stress']
        stress_val.configure(text="Stable" if self.test_results.get('stress', {}).get('stable') else "Unstable")

        chk_icon, chk_val = self.summary_labels['check']
        chk_val.configure(text=f"{self.test_results.get('errors', {}).get('delta', 0)} new")

    def _save_report_pdf(self):
        """Save report as PDF (placeholder)."""
        print("Save PDF clicked - TODO: implement PDF export")

    def _copy_report(self):
        """Copy report to clipboard."""
        if not self.test_results:
            return

        report_text = f"""NETWORK TEST CERTIFICATE
========================
Serial: {self.test_results.get('serial', 'N/A')}
Date: {self.test_results.get('start_time', datetime.now()).strftime('%Y-%m-%d %H:%M:%S')}
Duration: {self.test_results.get('duration', 0)}s
Result: {self.test_results.get('overall', 'N/A')}

LATENCY
  Avg: {self.test_results.get('latency', {}).get('avg', 0):.2f}ms
  Min: {self.test_results.get('latency', {}).get('min', 0):.2f}ms
  Max: {self.test_results.get('latency', {}).get('max', 0):.2f}ms

THROUGHPUT
  TX: {self.test_results.get('tx', {}).get('avg', 0):.0f} Mbps
  RX: {self.test_results.get('rx', {}).get('avg', 0):.0f} Mbps

Link: {self.test_results.get('link_speed', '--')} {self.test_results.get('link_duplex', '')}
Errors: {self.test_results.get('errors', {}).get('delta', 0)} new
"""
        self.root.clipboard_clear()
        self.root.clipboard_append(report_text)
        print("Report copied to clipboard")

    def _new_test(self):
        """Reset for a new test."""
        # Hide report frame
        if hasattr(self, 'report_frame') and self.report_frame:
            self.report_frame.place_forget()

        # Reset to initial state
        self._test_complete()
        self.select_tab('link')

    def on_action_button(self):
        """Handle start/stop button click."""
        if self.test_running:
            self.stop_test()
        else:
            self.start_test()

    def start_test(self):
        """Start the test sequence."""
        serial = self.serial_var.get().strip()
        if not serial:
            # Flash serial input red
            self.serial_entry.configure(border_color=COLORS['status_fail'])
            self.root.after(200, lambda: self.serial_entry.configure(border_color=COLORS['border']))
            self.serial_entry.focus()
            return

        self.test_running = True
        self.elapsed_seconds = 0

        # Update UI
        self.action_btn.configure(
            text="■ STOP",
            fg_color=COLORS['status_fail'],
            hover_color='#cc0000'
        )
        self.serial_entry.configure(state='disabled')

        # Reset tabs
        for tid in self.tab_states:
            self.tab_states[tid] = 'not_started'
            self.tabs[tid].set_state('not_started')

        # Reset metrics
        self.metrics_bar.reset()

        # Clear plots
        for plot in self.plots.values():
            plot.clear()

        # Hide ready label and report frame
        self.ready_label.place_forget()
        if hasattr(self, 'report_frame') and self.report_frame:
            self.report_frame.place_forget()

        # Reset test results
        self.test_results = None

        # Start timer
        self._start_timer()

        # Run test in background
        thread = threading.Thread(target=self._run_test, args=(serial,))
        thread.daemon = True
        thread.start()

    def stop_test(self):
        """Stop the current test."""
        self.test_running = False
        if self.orchestrator:
            self.orchestrator.cancel()

    def _start_timer(self):
        """Start elapsed time counter."""
        def timer_loop():
            while self.test_running:
                time.sleep(1)
                self.elapsed_seconds += 1
                self.root.after(0, lambda: self.metrics_bar.set_time(self.elapsed_seconds))

        self.timer_thread = threading.Thread(target=timer_loop, daemon=True)
        self.timer_thread.start()

    def _run_test(self, serial: str):
        """Run test sequence in background."""
        try:
            if not ORCHESTRATOR_AVAILABLE:
                self._run_demo_test()
                return

            # Parse serial for interface prefix (e.g., "eth1:TEST-001")
            interface_override, clean_serial = parse_serial_prefix(serial)
            if interface_override:
                self.interface = interface_override

            # Preflight checks
            if not self._preflight_checks():
                return

            # Create orchestrator
            self.orchestrator = TestOrchestrator(
                interface=self.interface,
                agent_ip=self.agent_ip
            )
            self.orchestrator.set_progress_callback(self._on_progress)
            self.orchestrator.set_data_callback(self._on_data)

            # Run test
            report = self.orchestrator.run_test(clean_serial)

            # Convert and store results
            self.test_results = self._convert_report(report)

            # Save results to disk
            self._save_result(report)

            self.root.after(0, lambda: self._show_results(report))

        except Exception as e:
            self.root.after(0, lambda: self._show_error(str(e)))
        finally:
            self.root.after(0, self._test_complete)

    def _preflight_checks(self) -> bool:
        """Run pre-test validation checks."""
        checks = [
            ('Agent ping', self._check_agent_ping),
            ('iperf server', self._start_iperf_server),
        ]

        for name, check_func in checks:
            self.root.after(0, lambda n=name: self.toast_manager.show_info(f"Checking {n}..."))
            try:
                if not check_func():
                    self.root.after(0, lambda n=name: self.toast_manager.show_error(f"{n} check failed"))
                    return False
            except Exception as e:
                self.root.after(0, lambda n=name, e=e: self.toast_manager.show_error(f"{n}: {str(e)}"))
                return False

        return True

    def _check_agent_ping(self) -> bool:
        """Check if agent is reachable."""
        import subprocess
        try:
            result = subprocess.run(
                ['ping', '-c', '1', '-W', '2', self.agent_ip],
                capture_output=True, timeout=5
            )
            return result.returncode == 0
        except:
            return False

    def _start_iperf_server(self) -> bool:
        """Start iperf server on agent."""
        return start_iperf_server_on_agent(self.agent_ssh_ip, self.agent_ssh_user)

    def _on_data(self, data_type: str, value: Any):
        """Handle live data from orchestrator."""
        if data_type == 'latency_sample':
            self.root.after(0, lambda v=value: self._update_latency_sample(v))
        elif data_type == 'throughput_tx':
            self.root.after(0, lambda v=value: self._update_tx_sample(v))
        elif data_type == 'throughput_rx':
            self.root.after(0, lambda v=value: self._update_rx_sample(v))
        elif data_type == 'stress_tx':
            self.root.after(0, lambda v=value: self._update_stress_tx(v))
        elif data_type == 'stress_rx':
            self.root.after(0, lambda v=value: self._update_stress_rx(v))
        elif data_type == 'link_info':
            self.root.after(0, lambda v=value: self._update_link_info(v))
        elif data_type == 'error_stats':
            self.root.after(0, lambda v=value: self._update_error_stats(v))

    def _update_latency_sample(self, value_ms: float):
        """Update latency plot and metrics."""
        self.plots['latency'].add_point(value_ms)
        self.metrics_bar.set_latency(value_ms)
        self.stats_box.set_value(1, f"{value_ms:.2f} ms")

    def _update_tx_sample(self, value_mbps: float):
        """Update TX throughput plot and metrics."""
        self.plots['tx'].add_point(value_mbps)
        self.metrics_bar.set_tx(value_mbps)
        self.stats_box.set_value(0, f"{value_mbps:.0f} Mbps")

    def _update_rx_sample(self, value_mbps: float):
        """Update RX throughput plot and metrics."""
        self.plots['rx'].add_point(value_mbps)
        self.metrics_bar.set_rx(value_mbps)
        self.stats_box.set_value(0, f"{value_mbps:.0f} Mbps")

    def _update_stress_tx(self, value_mbps: float):
        """Update stress test TX."""
        if hasattr(self.plots['stress'], 'add_points'):
            # DualPlot expects both values, store tx for later
            if not hasattr(self, '_stress_tx_pending'):
                self._stress_tx_pending = value_mbps
            else:
                self.plots['stress'].add_points(self._stress_tx_pending, value_mbps)
                del self._stress_tx_pending

    def _update_stress_rx(self, value_mbps: float):
        """Update stress test RX."""
        if hasattr(self, '_stress_tx_pending'):
            self.plots['stress'].add_points(self._stress_tx_pending, value_mbps)
            del self._stress_tx_pending

    def _update_link_info(self, info):
        """Update link status display."""
        if info.link_detected and info.speed >= 1000:
            self.link_label.configure(text=f"1000M", text_color=COLORS['status_pass'])
        elif info.link_detected:
            self.link_label.configure(text=f"{info.speed}M", text_color=COLORS['status_warn'])
        else:
            self.link_label.configure(text="NO LINK", text_color=COLORS['status_fail'])

    def _update_error_stats(self, stats: dict):
        """Update error stats display."""
        delta = stats.get('delta')
        if delta and delta.has_errors():
            self.toast_manager.show_warning("Errors detected during test")

    def _run_demo_test(self):
        """Demo mode - simulate test sequence with minimum dwell time."""
        import random

        phases = ['link', 'error', 'latency', 'tx', 'rx', 'stress', 'check']
        min_dwell = ANIMATIONS['min_phase_dwell_ms'] / 1000.0  # Convert to seconds

        # Reset test results
        self.test_results = {
            'serial': self.serial_var.get(),
            'start_time': datetime.now(),
            'link_speed': '1000M',
            'link_duplex': 'Full',
            'latency': {'min': 0, 'avg': 0, 'max': 0, 'jitter': 0, 'data': []},
            'tx': {'avg': 0, 'peak': 0, 'data': []},
            'rx': {'avg': 0, 'peak': 0, 'data': []},
            'stress': {'tx_avg': 0, 'rx_avg': 0, 'stable': True},
            'errors': {'before': 0, 'after': 0, 'delta': 0},
            'overall': 'PASS',
        }

        for phase in phases:
            if not self.test_running:
                break

            phase_start = time.time()

            # Set phase running
            self.root.after(0, lambda p=phase: self._set_phase_running(p))

            # Simulate work based on phase
            if phase == 'link':
                time.sleep(0.3)  # Quick check
                self.test_results['link_speed'] = '1000M'
                self.test_results['link_duplex'] = 'Full'

            elif phase == 'error':
                time.sleep(0.2)  # Quick baseline
                self.test_results['errors']['before'] = 0

            elif phase == 'latency':
                lat_values = []
                for _ in range(30):
                    if not self.test_running:
                        break
                    val = random.uniform(0.2, 0.4)
                    lat_values.append(val)
                    self.root.after(0, lambda v=val: self.plots['latency'].add_point(v))
                    self.root.after(0, lambda v=val: self.metrics_bar.set_latency(v))
                    self.root.after(0, lambda v=f"{val:.2f} ms": self.stats_box.set_value(1, v))
                    time.sleep(0.1)
                if lat_values:
                    self.test_results['latency']['min'] = min(lat_values)
                    self.test_results['latency']['max'] = max(lat_values)
                    self.test_results['latency']['avg'] = sum(lat_values) / len(lat_values)
                    self.test_results['latency']['jitter'] = max(lat_values) - min(lat_values)
                    self.test_results['latency']['data'] = lat_values

            elif phase == 'tx':
                tx_values = []
                for _ in range(50):
                    if not self.test_running:
                        break
                    val = random.uniform(880, 950)
                    tx_values.append(val)
                    self.root.after(0, lambda v=val: self.plots['tx'].add_point(v))
                    self.root.after(0, lambda v=val: self.metrics_bar.set_tx(v))
                    self.root.after(0, lambda v=f"{val:.0f} Mbps": self.stats_box.set_value(0, v))
                    time.sleep(0.1)
                if tx_values:
                    self.test_results['tx']['avg'] = sum(tx_values) / len(tx_values)
                    self.test_results['tx']['peak'] = max(tx_values)
                    self.test_results['tx']['data'] = tx_values

            elif phase == 'rx':
                rx_values = []
                for _ in range(50):
                    if not self.test_running:
                        break
                    val = random.uniform(870, 940)
                    rx_values.append(val)
                    self.root.after(0, lambda v=val: self.plots['rx'].add_point(v))
                    self.root.after(0, lambda v=val: self.metrics_bar.set_rx(v))
                    self.root.after(0, lambda v=f"{val:.0f} Mbps": self.stats_box.set_value(0, v))
                    time.sleep(0.1)
                if rx_values:
                    self.test_results['rx']['avg'] = sum(rx_values) / len(rx_values)
                    self.test_results['rx']['peak'] = max(rx_values)
                    self.test_results['rx']['data'] = rx_values

            elif phase == 'stress':
                tx_vals, rx_vals = [], []
                for _ in range(30):
                    if not self.test_running:
                        break
                    tx = random.uniform(800, 880)
                    rx = random.uniform(780, 860)
                    tx_vals.append(tx)
                    rx_vals.append(rx)
                    self.root.after(0, lambda t=tx, r=rx: self.plots['stress'].add_points(t, r))
                    time.sleep(0.1)
                if tx_vals:
                    self.test_results['stress']['tx_avg'] = sum(tx_vals) / len(tx_vals)
                    self.test_results['stress']['rx_avg'] = sum(rx_vals) / len(rx_vals)
                    self.test_results['stress']['stable'] = True

            elif phase == 'check':
                time.sleep(0.2)
                self.test_results['errors']['after'] = 0
                self.test_results['errors']['delta'] = 0

            # Ensure minimum dwell time
            elapsed = time.time() - phase_start
            if elapsed < min_dwell:
                time.sleep(min_dwell - elapsed)

            # Set phase passed
            if self.test_running:
                self.root.after(0, lambda p=phase: self._set_phase_passed(p))

        # Store end time and calculate duration
        self.test_results['end_time'] = datetime.now()
        self.test_results['duration'] = self.elapsed_seconds

        # Show report
        if self.test_running:
            self.root.after(0, lambda: self.select_tab('report'))

    def _set_phase_running(self, phase: str):
        """Mark a phase as running."""
        self.tab_states[phase] = 'running'
        self.tabs[phase].set_state('running')
        self.select_tab(phase)

    def _set_phase_passed(self, phase: str):
        """Mark a phase as passed."""
        self.tab_states[phase] = 'passed'
        self.tabs[phase].set_state('passed')

    def _set_phase_failed(self, phase: str):
        """Mark a phase as failed."""
        self.tab_states[phase] = 'failed'
        self.tabs[phase].set_state('failed')

    def _on_progress(self, phase, progress, message):
        """Handle progress callback from orchestrator."""
        # Map TestPhase enum to tab IDs
        phase_to_tab = {
            'link_check': 'link',
            'error_baseline': 'error',
            'latency_test': 'latency',
            'throughput_tx': 'tx',
            'throughput_rx': 'rx',
            'stress_test': 'stress',
            'error_check': 'check',
            'complete': 'report',
        }

        phase_id = phase.value if hasattr(phase, 'value') else phase
        tab_id = phase_to_tab.get(phase_id, phase_id)

        if tab_id in self.tabs:
            self.root.after(0, lambda t=tab_id: self._set_phase_running(t))

    def _show_results(self, report):
        """Display final results."""
        # Map TestPhase enum to tab IDs
        phase_to_tab = {
            'link_check': 'link',
            'error_baseline': 'error',
            'latency_test': 'latency',
            'throughput_tx': 'tx',
            'throughput_rx': 'rx',
            'stress_test': 'stress',
            'error_check': 'check',
        }

        for result in report.results:
            phase_id = result.phase.value if hasattr(result.phase, 'value') else result.phase
            tab_id = phase_to_tab.get(phase_id, phase_id)

            if tab_id in self.tabs:
                if result.status.value == 'pass':
                    self._set_phase_passed(tab_id)
                elif result.status.value == 'warn':
                    self._set_phase_passed(tab_id)  # Treat warn as passed visually
                else:
                    self._set_phase_failed(tab_id)

        # Show success or failure toast
        if report.overall_status.value == 'pass':
            self.toast_manager.show_success("Test completed successfully!")
        elif report.overall_status.value == 'warn':
            self.toast_manager.show_warning("Test completed with warnings")
        else:
            self.toast_manager.show_error("Test failed")

        self.select_tab('report')

    def _show_error(self, error: str):
        """Display error using toast notification."""
        print(f"Test error: {error}")
        self.toast_manager.show_error(f"Test error: {error}")

    def _convert_report(self, report) -> dict:
        """Convert orchestrator TetherTestReport to GUI format."""
        def _sum_errors(stats) -> int:
            """Sum all error counters from NIC stats."""
            if not stats:
                return 0
            return (stats.rx_errors + stats.tx_errors + stats.rx_crc_errors +
                    stats.rx_frame_errors + stats.rx_fifo_errors + stats.collisions)

        # Get plot data
        lat_data = list(self.plots['latency'].data) if hasattr(self.plots['latency'], 'data') else []
        tx_data = list(self.plots['tx'].data) if hasattr(self.plots['tx'], 'data') else []
        rx_data = list(self.plots['rx'].data) if hasattr(self.plots['rx'], 'data') else []

        return {
            'serial': report.serial_number,
            'start_time': datetime.fromisoformat(report.timestamp),
            'duration': int(report.duration_seconds),
            'overall': 'PASS' if report.overall_status.value == 'pass' else 'FAIL',
            'link_speed': f"{report.link_info.speed}M" if report.link_info else '--',
            'link_duplex': report.link_info.duplex.title() if report.link_info else '',
            'latency': {
                'min': report.latency_avg_ms - report.jitter_ms if report.jitter_ms else report.latency_avg_ms,
                'avg': report.latency_avg_ms,
                'max': report.latency_max_ms,
                'jitter': report.jitter_ms,
                'data': lat_data,
            },
            'tx': {
                'avg': report.throughput_tx_mbps,
                'peak': max(tx_data) if tx_data else 0,
                'data': tx_data,
            },
            'rx': {
                'avg': report.throughput_rx_mbps,
                'peak': max(rx_data) if rx_data else 0,
                'data': rx_data,
            },
            'stress': {
                'tx_avg': 0,
                'rx_avg': 0,
                'stable': True,
            },
            'errors': {
                'before': _sum_errors(report.stats_before),
                'after': _sum_errors(report.stats_after),
                'delta': report.error_count,
            },
            'packet_loss': report.packet_loss_pct,
        }

    def _save_result(self, report):
        """Save test result to disk."""
        try:
            results_dir = get_results_dir()
            results_dir.mkdir(parents=True, exist_ok=True)

            timestamp_safe = report.timestamp.replace(':', '-').replace('.', '-')
            filename = f"{report.serial_number}_{timestamp_safe}.json"
            filepath = results_dir / filename

            filepath.write_text(json.dumps(report.to_dict(), indent=2))
            print(f"Result saved to: {filepath}")
        except Exception as e:
            print(f"Warning: Could not save result: {e}")

    def _test_complete(self):
        """Reset UI after test completion."""
        self.test_running = False
        self.orchestrator = None

        self.action_btn.configure(
            text="🔄 NEW TEST",
            fg_color=COLORS['accent'],
            hover_color=COLORS['accent_secondary']
        )
        self.serial_entry.configure(state='normal')
        self.serial_var.set("TEST-001")
        self.serial_entry.focus()

    def on_rerun(self, tab_id: str):
        """Handle re-run request for a specific phase."""
        print(f"Re-run requested for: {tab_id}")
        # TODO: Implement single phase re-run

    def run(self):
        """Run the application."""
        self.serial_entry.focus()
        self.root.mainloop()


def main():
    print("Starting NETWORKTESTER Mission Control v3...")
    app = MissionControlApp()
    app.run()


if __name__ == "__main__":
    main()
