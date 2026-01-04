#!/usr/bin/env python3
"""
NETWORKTESTER - Mission Control UI v2
Professional test equipment aesthetic with live plots.
"""

import customtkinter as ctk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import numpy as np
import threading
import time
import sys
from pathlib import Path
from datetime import datetime
from collections import deque

# Add paths
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "shared" / "src"))

try:
    from orchestrator import TestOrchestrator, TestPhase, TestStatus, start_iperf_server_on_agent
except ImportError:
    TestOrchestrator = None
    print("Warning: orchestrator not available, running in demo mode")

# Configure CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

# === MISSION CONTROL THEME ===
THEME = {
    # Backgrounds
    'bg_dark': '#0a0a0f',
    'bg_panel': '#12121a',
    'bg_header': '#1a1a2a',
    'border': '#2a3a4a',

    # Technical colors
    'cyan': '#00ffcc',
    'blue': '#00aaff',
    'green': '#00ff88',
    'red': '#ff4444',
    'amber': '#ffaa00',
    'white': '#e0e0e0',
    'muted': '#606070',

    # Plot colors
    'plot_bg': '#0a0a0f',
    'plot_grid': '#1a2a3a',
    'plot_line_tx': '#00ffcc',
    'plot_line_rx': '#00aaff',
    'plot_line_latency': '#ffaa00',
}

# Scaled fonts for 7" high-DPI (1080p)
FONTS = {
    'title': ('Helvetica', 36, 'bold'),
    'heading': ('Helvetica', 24, 'bold'),
    'body': ('Helvetica', 20),
    'mono': ('Courier', 22, 'bold'),
    'mono_small': ('Courier', 18),
    'button': ('Helvetica', 24, 'bold'),
    'status_big': ('Helvetica', 72, 'bold'),
    'data': ('Courier', 28, 'bold'),
}


class LivePlot:
    """Embedded matplotlib plot for real-time data."""

    def __init__(self, parent, title="", ylabel="", color=THEME['cyan'], max_points=50):
        self.max_points = max_points
        self.data = deque(maxlen=max_points)
        self.color = color

        # Create figure with dark theme
        self.fig = Figure(figsize=(4, 1.5), dpi=100, facecolor=THEME['plot_bg'])
        self.ax = self.fig.add_subplot(111)
        self.ax.set_facecolor(THEME['plot_bg'])

        # Style
        self.ax.spines['top'].set_visible(False)
        self.ax.spines['right'].set_visible(False)
        self.ax.spines['bottom'].set_color(THEME['border'])
        self.ax.spines['left'].set_color(THEME['border'])
        self.ax.tick_params(colors=THEME['muted'], labelsize=10)
        self.ax.grid(True, color=THEME['plot_grid'], alpha=0.3, linestyle='--')

        if title:
            self.ax.set_title(title, color=THEME['cyan'], fontsize=12, loc='left', pad=5)
        if ylabel:
            self.ax.set_ylabel(ylabel, color=THEME['muted'], fontsize=10)

        # Initial empty line
        self.line, = self.ax.plot([], [], color=self.color, linewidth=2)
        self.ax.set_xlim(0, max_points)
        self.ax.set_ylim(0, 100)

        self.fig.tight_layout(pad=1)

        # Embed in tkinter
        self.canvas = FigureCanvasTkAgg(self.fig, parent)
        self.widget = self.canvas.get_tk_widget()
        self.widget.configure(bg=THEME['plot_bg'], highlightthickness=0)

    def add_point(self, value):
        """Add a data point and update plot."""
        self.data.append(value)
        x = list(range(len(self.data)))
        y = list(self.data)
        self.line.set_data(x, y)

        # Auto-scale Y axis with padding
        if y:
            ymin, ymax = min(y), max(y)
            padding = (ymax - ymin) * 0.1 or 10
            self.ax.set_ylim(max(0, ymin - padding), ymax + padding)

        self.canvas.draw_idle()

    def clear(self):
        """Clear all data."""
        self.data.clear()
        self.line.set_data([], [])
        self.canvas.draw_idle()


class MissionControlApp:
    """Main application with Mission Control aesthetic."""

    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("NETWORKTESTER")
        self.root.configure(fg_color=THEME['bg_dark'])
        self.root.attributes('-fullscreen', True)

        # Bindings
        self.root.bind('<Escape>', lambda e: self.root.quit())
        self.root.bind('<F11>', self.toggle_fullscreen)
        self.root.bind('<Return>', self.on_enter_key)

        # State
        self.serial_var = ctk.StringVar(value="TEST-001")
        self.test_running = False
        self.orchestrator = None
        self.current_phase = ""

        # Agent settings
        self.agent_ip = "192.168.100.2"
        self.agent_ssh_ip = "10.0.0.48"
        self.interface = "eth0"

        # Build UI
        self.setup_ui()

        # Start clock
        self.update_clock()

    def toggle_fullscreen(self, event=None):
        state = not self.root.attributes('-fullscreen')
        self.root.attributes('-fullscreen', state)

    def on_enter_key(self, event=None):
        if not self.test_running and self.serial_var.get().strip():
            self.start_test()

    def setup_ui(self):
        """Build the Mission Control interface."""
        # Main container
        main = ctk.CTkFrame(self.root, fg_color=THEME['bg_dark'])
        main.pack(fill='both', expand=True, padx=20, pady=15)

        # === HEADER BAR ===
        header = ctk.CTkFrame(main, fg_color=THEME['bg_header'], corner_radius=10, height=60)
        header.pack(fill='x', pady=(0, 15))
        header.pack_propagate(False)

        # Title
        ctk.CTkLabel(
            header, text="NETWORKTESTER",
            font=FONTS['title'],
            text_color=THEME['cyan']
        ).pack(side='left', padx=20)

        # Status indicators (right side)
        status_frame = ctk.CTkFrame(header, fg_color='transparent')
        status_frame.pack(side='right', padx=20)

        self.link_indicator = ctk.CTkLabel(
            status_frame, text="◉ LINK",
            font=FONTS['body'],
            text_color=THEME['green']
        )
        self.link_indicator.pack(side='left', padx=10)

        self.clock_label = ctk.CTkLabel(
            status_frame, text="00:00:00",
            font=('Courier', 20),
            text_color=THEME['muted']
        )
        self.clock_label.pack(side='left', padx=10)

        # === MAIN CONTENT (Two columns) ===
        content = ctk.CTkFrame(main, fg_color='transparent')
        content.pack(fill='both', expand=True)

        # Left column - Controls & Status
        left = ctk.CTkFrame(content, fg_color='transparent', width=450)
        left.pack(side='left', fill='both', padx=(0, 15))
        left.pack_propagate(False)

        self._build_controls(left)
        self._build_status_panel(left)

        # Right column - Plots
        right = ctk.CTkFrame(content, fg_color=THEME['bg_panel'], corner_radius=10)
        right.pack(side='right', fill='both', expand=True)

        self._build_plots(right)

        # === FOOTER ===
        footer = ctk.CTkFrame(main, fg_color='transparent', height=40)
        footer.pack(fill='x', pady=(15, 0))

        ctk.CTkLabel(
            footer, text="ESC=Exit | F11=Fullscreen | ENTER=Start",
            font=('Helvetica', 14),
            text_color=THEME['muted']
        ).pack(side='right')

    def _build_controls(self, parent):
        """Build input and control section."""
        # Serial number panel
        serial_panel = ctk.CTkFrame(parent, fg_color=THEME['bg_panel'], corner_radius=10)
        serial_panel.pack(fill='x', pady=(0, 15))

        ctk.CTkLabel(
            serial_panel, text="DEVICE UNDER TEST",
            font=FONTS['heading'],
            text_color=THEME['cyan']
        ).pack(anchor='w', padx=20, pady=(15, 5))

        self.serial_entry = ctk.CTkEntry(
            serial_panel,
            textvariable=self.serial_var,
            font=FONTS['mono'],
            fg_color=THEME['bg_dark'],
            border_color=THEME['border'],
            text_color=THEME['white'],
            height=60
        )
        self.serial_entry.pack(fill='x', padx=20, pady=(0, 15))

        # Buttons
        btn_frame = ctk.CTkFrame(parent, fg_color='transparent')
        btn_frame.pack(fill='x', pady=(0, 15))

        self.start_btn = ctk.CTkButton(
            btn_frame,
            text="▶  START TEST",
            font=FONTS['button'],
            fg_color=THEME['green'],
            hover_color='#00cc66',
            text_color='#000000',
            height=70,
            corner_radius=10,
            command=self.start_test
        )
        self.start_btn.pack(fill='x', pady=(0, 10))

        self.cancel_btn = ctk.CTkButton(
            btn_frame,
            text="■  CANCEL",
            font=FONTS['button'],
            fg_color=THEME['bg_panel'],
            hover_color=THEME['red'],
            text_color=THEME['muted'],
            height=50,
            corner_radius=10,
            state='disabled',
            command=self.cancel_test
        )
        self.cancel_btn.pack(fill='x')

    def _build_status_panel(self, parent):
        """Build status and results panel."""
        status_panel = ctk.CTkFrame(parent, fg_color=THEME['bg_panel'], corner_radius=10)
        status_panel.pack(fill='both', expand=True)

        # Phase indicators
        phase_frame = ctk.CTkFrame(status_panel, fg_color='transparent')
        phase_frame.pack(fill='x', padx=20, pady=15)

        ctk.CTkLabel(
            phase_frame, text="TEST SEQUENCE",
            font=FONTS['heading'],
            text_color=THEME['cyan']
        ).pack(anchor='w')

        # Phase dots
        self.phase_indicators = {}
        phases = ['LINK', 'ERR', 'LAT', 'TX', 'RX', 'STRESS', 'VERIFY']

        dots_frame = ctk.CTkFrame(phase_frame, fg_color='transparent')
        dots_frame.pack(fill='x', pady=10)

        for phase in phases:
            frame = ctk.CTkFrame(dots_frame, fg_color='transparent')
            frame.pack(side='left', expand=True)

            dot = ctk.CTkLabel(frame, text="○", font=('Helvetica', 28), text_color=THEME['muted'])
            dot.pack()

            label = ctk.CTkLabel(frame, text=phase, font=('Helvetica', 12), text_color=THEME['muted'])
            label.pack()

            self.phase_indicators[phase] = dot

        # Progress bar
        self.progress = ctk.CTkProgressBar(
            status_panel,
            fg_color=THEME['bg_dark'],
            progress_color=THEME['cyan'],
            height=20
        )
        self.progress.pack(fill='x', padx=20, pady=(0, 10))
        self.progress.set(0)

        # Current action label
        self.action_label = ctk.CTkLabel(
            status_panel,
            text="Ready to test",
            font=FONTS['mono_small'],
            text_color=THEME['muted']
        )
        self.action_label.pack(anchor='w', padx=20)

        # Big result display
        self.result_frame = ctk.CTkFrame(status_panel, fg_color=THEME['bg_dark'], corner_radius=10)
        self.result_frame.pack(fill='both', expand=True, padx=20, pady=15)

        self.result_label = ctk.CTkLabel(
            self.result_frame,
            text="—",
            font=FONTS['status_big'],
            text_color=THEME['muted']
        )
        self.result_label.pack(expand=True)

        self.metrics_label = ctk.CTkLabel(
            self.result_frame,
            text="",
            font=FONTS['mono_small'],
            text_color=THEME['muted']
        )
        self.metrics_label.pack(pady=(0, 20))

    def _build_plots(self, parent):
        """Build live plot section."""
        ctk.CTkLabel(
            parent, text="LIVE METRICS",
            font=FONTS['heading'],
            text_color=THEME['cyan']
        ).pack(anchor='w', padx=20, pady=15)

        # Throughput plot
        throughput_frame = ctk.CTkFrame(parent, fg_color=THEME['bg_dark'], corner_radius=8)
        throughput_frame.pack(fill='x', padx=20, pady=(0, 10))

        self.throughput_plot = LivePlot(
            throughput_frame,
            title="THROUGHPUT (Mbps)",
            color=THEME['cyan']
        )
        self.throughput_plot.widget.pack(fill='x', padx=10, pady=10)

        # Latency plot
        latency_frame = ctk.CTkFrame(parent, fg_color=THEME['bg_dark'], corner_radius=8)
        latency_frame.pack(fill='x', padx=20, pady=(0, 10))

        self.latency_plot = LivePlot(
            latency_frame,
            title="LATENCY (ms)",
            color=THEME['amber']
        )
        self.latency_plot.widget.pack(fill='x', padx=10, pady=10)

        # Live stats panel
        stats_frame = ctk.CTkFrame(parent, fg_color=THEME['bg_dark'], corner_radius=8)
        stats_frame.pack(fill='x', padx=20, pady=(0, 15))

        stats_inner = ctk.CTkFrame(stats_frame, fg_color='transparent')
        stats_inner.pack(fill='x', padx=20, pady=15)

        self.stat_labels = {}
        stats = [
            ('TX', '— Mbps', THEME['cyan']),
            ('RX', '— Mbps', THEME['blue']),
            ('LAT', '— ms', THEME['amber']),
            ('LOSS', '— %', THEME['white']),
        ]

        for stat_id, default, color in stats:
            frame = ctk.CTkFrame(stats_inner, fg_color='transparent')
            frame.pack(side='left', expand=True)

            ctk.CTkLabel(frame, text=stat_id, font=FONTS['body'], text_color=THEME['muted']).pack()
            lbl = ctk.CTkLabel(frame, text=default, font=FONTS['data'], text_color=color)
            lbl.pack()
            self.stat_labels[stat_id] = lbl

    def update_clock(self):
        """Update clock display."""
        self.clock_label.configure(text=datetime.now().strftime("%H:%M:%S"))
        self.root.after(1000, self.update_clock)

    def reset_ui(self):
        """Reset UI to initial state."""
        for dot in self.phase_indicators.values():
            dot.configure(text="○", text_color=THEME['muted'])

        self.progress.set(0)
        self.action_label.configure(text="Starting test...")
        self.result_label.configure(text="—", text_color=THEME['muted'])
        self.metrics_label.configure(text="")

        for lbl in self.stat_labels.values():
            lbl.configure(text="—")

        self.throughput_plot.clear()
        self.latency_plot.clear()

    def set_phase(self, phase_name, status='running'):
        """Update phase indicator."""
        phase_map = {
            'link_check': 'LINK',
            'error_baseline': 'ERR',
            'latency_test': 'LAT',
            'throughput_tx': 'TX',
            'throughput_rx': 'RX',
            'stress_test': 'STRESS',
            'error_check': 'VERIFY',
        }

        display_name = phase_map.get(phase_name, phase_name)

        if display_name in self.phase_indicators:
            if status == 'running':
                self.phase_indicators[display_name].configure(text="●", text_color=THEME['blue'])
            elif status == 'pass':
                self.phase_indicators[display_name].configure(text="✓", text_color=THEME['green'])
            elif status == 'fail':
                self.phase_indicators[display_name].configure(text="✗", text_color=THEME['red'])

    def start_test(self):
        """Start the test sequence."""
        serial = self.serial_var.get().strip()
        if not serial:
            return

        self.test_running = True
        self.start_btn.configure(state='disabled')
        self.cancel_btn.configure(state='normal', text_color=THEME['white'])
        self.serial_entry.configure(state='disabled')

        self.reset_ui()

        # Run test in background
        thread = threading.Thread(target=self._run_test, args=(serial,))
        thread.daemon = True
        thread.start()

    def _run_test(self, serial: str):
        """Run test sequence (background thread)."""
        try:
            if TestOrchestrator is None:
                # Demo mode - simulate test
                self._run_demo_test()
                return

            # Start iperf server
            self.root.after(0, lambda: self.action_label.configure(text="Starting iperf server..."))
            start_iperf_server_on_agent(self.agent_ssh_ip)

            # Create orchestrator
            self.orchestrator = TestOrchestrator(
                interface=self.interface,
                agent_ip=self.agent_ip
            )
            self.orchestrator.set_progress_callback(self._on_progress)

            # Run test
            report = self.orchestrator.run_test(serial)

            # Display results
            self.root.after(0, lambda: self._show_results(report))

        except Exception as e:
            self.root.after(0, lambda: self._show_error(str(e)))
        finally:
            self.root.after(0, self._test_complete)

    def _run_demo_test(self):
        """Demo mode - simulate a test run."""
        import random

        phases = [
            ('link_check', 'Checking link status...', 1),
            ('error_baseline', 'Recording error baseline...', 1),
            ('latency_test', 'Testing latency...', 3),
            ('throughput_tx', 'Testing TX throughput...', 5),
            ('throughput_rx', 'Testing RX throughput...', 5),
            ('stress_test', 'Running stress test...', 3),
            ('error_check', 'Verifying no new errors...', 1),
        ]

        total_phases = len(phases)

        for i, (phase, msg, duration) in enumerate(phases):
            self.root.after(0, lambda p=phase: self.set_phase(p, 'running'))
            self.root.after(0, lambda m=msg: self.action_label.configure(text=m))
            self.root.after(0, lambda v=(i/total_phases): self.progress.set(v))

            # Simulate data points
            for _ in range(duration * 5):
                if not self.test_running:
                    return

                if phase in ('throughput_tx', 'throughput_rx'):
                    val = random.uniform(880, 950)
                    self.root.after(0, lambda v=val: self.throughput_plot.add_point(v))
                    self.root.after(0, lambda v=f"{val:.0f} Mbps": self.stat_labels['TX'].configure(text=v))
                elif phase == 'latency_test':
                    val = random.uniform(0.2, 0.4)
                    self.root.after(0, lambda v=val: self.latency_plot.add_point(v))
                    self.root.after(0, lambda v=f"{val:.2f} ms": self.stat_labels['LAT'].configure(text=v))

                time.sleep(0.2)

            self.root.after(0, lambda p=phase: self.set_phase(p, 'pass'))

        self.root.after(0, lambda: self.progress.set(1.0))

        # Show pass
        self.root.after(0, lambda: self.result_label.configure(text="✓ PASS", text_color=THEME['green']))
        self.root.after(0, lambda: self.metrics_label.configure(text="941 Mbps  |  0.28 ms  |  0% loss"))
        self.root.after(0, lambda: self.action_label.configure(text="Test completed successfully"))

    def _on_progress(self, phase, progress, message):
        """Handle progress callback from orchestrator."""
        def update():
            self.progress.set(progress / 100)
            self.action_label.configure(text=message)
            self.set_phase(phase.value, 'running')
        self.root.after(0, update)

    def _show_results(self, report):
        """Display final results."""
        # Update phase indicators
        for result in report.results:
            status = 'pass' if result.status == TestStatus.PASS else 'fail'
            self.set_phase(result.phase.value, status)

        # Big status
        if report.overall_status == TestStatus.PASS:
            self.result_label.configure(text="✓ PASS", text_color=THEME['green'])
        elif report.overall_status == TestStatus.WARN:
            self.result_label.configure(text="⚠ WARN", text_color=THEME['amber'])
        else:
            self.result_label.configure(text="✗ FAIL", text_color=THEME['red'])

        # Metrics
        self.metrics_label.configure(
            text=f"{report.throughput_tx_mbps:.0f} Mbps  |  {report.latency_avg_ms:.2f} ms  |  {report.packet_loss_pct:.1f}% loss"
        )

        self.stat_labels['TX'].configure(text=f"{report.throughput_tx_mbps:.0f} Mbps")
        self.stat_labels['RX'].configure(text=f"{report.throughput_rx_mbps:.0f} Mbps")
        self.stat_labels['LAT'].configure(text=f"{report.latency_avg_ms:.2f} ms")
        self.stat_labels['LOSS'].configure(text=f"{report.packet_loss_pct:.1f} %")

    def _show_error(self, error: str):
        """Display error."""
        self.result_label.configure(text="ERROR", text_color=THEME['red'])
        self.action_label.configure(text=f"Error: {error}")

    def _test_complete(self):
        """Reset UI after test."""
        self.test_running = False
        self.orchestrator = None
        self.start_btn.configure(state='normal')
        self.cancel_btn.configure(state='disabled', text_color=THEME['muted'])
        self.serial_entry.configure(state='normal')
        self.serial_var.set("TEST-001")
        self.serial_entry.focus()

    def cancel_test(self):
        """Cancel running test."""
        self.test_running = False
        if self.orchestrator:
            self.orchestrator.cancel()
        self.action_label.configure(text="Cancelling...")

    def run(self):
        """Run the application."""
        self.root.mainloop()


def main():
    print("Starting NETWORKTESTER Mission Control UI...")
    app = MissionControlApp()
    app.run()


if __name__ == "__main__":
    main()
