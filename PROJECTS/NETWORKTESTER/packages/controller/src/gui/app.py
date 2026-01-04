#!/usr/bin/env python3
"""
NETWORKTESTER - Production GUI Application
Main application window for tether validation.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import sys
from pathlib import Path
from datetime import datetime

# Add paths
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "shared" / "src"))

from gui.themes.production import COLORS, FONTS, SIZES, get_status_color, get_status_icon
from orchestrator import TestOrchestrator, TestPhase, TestStatus, start_iperf_server_on_agent


class ProductionApp:
    """Main production GUI application."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("NETWORKTESTER - Tether Validation")
        self.root.configure(bg=COLORS['bg_primary'])

        # Start fullscreen
        self.root.attributes('-fullscreen', True)

        # Fullscreen toggle
        self.root.bind('<Escape>', lambda e: self.root.quit())
        self.root.bind('<F11>', self.toggle_fullscreen)
        self.root.bind('<Return>', self.on_enter_key)

        # State
        self.serial_number = tk.StringVar(value="TEST-001")
        self.test_running = False
        self.orchestrator = None
        self.current_report = None

        # Agent settings
        self.agent_ip = "192.168.100.2"
        self.agent_ssh_ip = "10.0.0.48"
        self.interface = "eth0"

        self.setup_ui()

    def toggle_fullscreen(self, event=None):
        state = not self.root.attributes('-fullscreen')
        self.root.attributes('-fullscreen', state)

    def on_enter_key(self, event=None):
        if not self.test_running and self.serial_number.get().strip():
            self.start_test()

    def setup_ui(self):
        """Build the main UI."""
        # Main container
        main = tk.Frame(self.root, bg=COLORS['bg_primary'])
        main.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

        # Header
        self._build_header(main)

        # Content area (two columns)
        content = tk.Frame(main, bg=COLORS['bg_primary'])
        content.pack(fill=tk.BOTH, expand=True, pady=10)

        # Left column - Input and controls
        left = tk.Frame(content, bg=COLORS['bg_primary'], width=350)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        left.pack_propagate(False)
        self._build_input_panel(left)

        # Right column - Results
        right = tk.Frame(content, bg=COLORS['bg_primary'])
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        self._build_results_panel(right)

        # Footer
        self._build_footer(main)

    def _build_header(self, parent):
        """Build header section."""
        header = tk.Frame(parent, bg=COLORS['bg_primary'])
        header.pack(fill=tk.X)

        # Title
        title = tk.Label(
            header,
            text="NETWORKTESTER",
            font=FONTS['title'],
            fg=COLORS['success'],
            bg=COLORS['bg_primary']
        )
        title.pack(side=tk.LEFT)

        # Status indicator (right side)
        self.status_indicator = tk.Label(
            header,
            text="READY",
            font=FONTS['heading'],
            fg=COLORS['info'],
            bg=COLORS['bg_primary']
        )
        self.status_indicator.pack(side=tk.RIGHT)

    def _build_input_panel(self, parent):
        """Build input and control panel."""
        # Serial number section
        serial_frame = tk.Frame(parent, bg=COLORS['bg_secondary'], padx=15, pady=15)
        serial_frame.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            serial_frame,
            text="SERIAL NUMBER",
            font=FONTS['heading'],
            fg=COLORS['accent'],
            bg=COLORS['bg_secondary']
        ).pack(anchor=tk.W)

        self.serial_entry = tk.Entry(
            serial_frame,
            textvariable=self.serial_number,
            font=FONTS['serial'],
            bg=COLORS['bg_tertiary'],
            fg=COLORS['text_primary'],
            insertbackground=COLORS['text_primary'],
            relief=tk.FLAT,
            width=20
        )
        self.serial_entry.pack(fill=tk.X, pady=(10, 0), ipady=10)
        self.serial_entry.focus()

        # Buttons
        btn_frame = tk.Frame(parent, bg=COLORS['bg_primary'])
        btn_frame.pack(fill=tk.X, pady=10)

        self.start_btn = tk.Button(
            btn_frame,
            text="START TEST",
            font=FONTS['button'],
            bg=COLORS['success'],
            fg='#000000',
            activebackground='#00cc66',
            relief=tk.FLAT,
            height=2,
            command=self.start_test
        )
        self.start_btn.pack(fill=tk.X, pady=(0, 10))

        self.cancel_btn = tk.Button(
            btn_frame,
            text="CANCEL",
            font=FONTS['button'],
            bg=COLORS['bg_tertiary'],
            fg=COLORS['text_primary'],
            activebackground=COLORS['bg_secondary'],
            relief=tk.FLAT,
            height=2,
            state=tk.DISABLED,
            command=self.cancel_test
        )
        self.cancel_btn.pack(fill=tk.X)

        # Progress section
        progress_frame = tk.Frame(parent, bg=COLORS['bg_secondary'], padx=15, pady=15)
        progress_frame.pack(fill=tk.X, pady=10)

        tk.Label(
            progress_frame,
            text="PROGRESS",
            font=FONTS['heading'],
            fg=COLORS['accent'],
            bg=COLORS['bg_secondary']
        ).pack(anchor=tk.W)

        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=100,
            mode='determinate'
        )
        self.progress_bar.pack(fill=tk.X, pady=(10, 5))

        self.progress_label = tk.Label(
            progress_frame,
            text="Ready to test",
            font=FONTS['body'],
            fg=COLORS['text_secondary'],
            bg=COLORS['bg_secondary']
        )
        self.progress_label.pack(anchor=tk.W)

        # Big status display
        self.big_status = tk.Label(
            parent,
            text="",
            font=FONTS['status_large'],
            fg=COLORS['text_primary'],
            bg=COLORS['bg_primary']
        )
        self.big_status.pack(fill=tk.X, pady=10)

    def _build_results_panel(self, parent):
        """Build results display panel."""
        results_frame = tk.Frame(parent, bg=COLORS['bg_secondary'])
        results_frame.pack(fill=tk.BOTH, expand=True)

        # Header
        header = tk.Frame(results_frame, bg=COLORS['bg_tertiary'])
        header.pack(fill=tk.X)

        tk.Label(
            header,
            text="TEST RESULTS",
            font=FONTS['heading'],
            fg=COLORS['accent'],
            bg=COLORS['bg_tertiary'],
            padx=15,
            pady=8
        ).pack(side=tk.LEFT)

        # Results list
        self.results_container = tk.Frame(results_frame, bg=COLORS['bg_secondary'], padx=10, pady=10)
        self.results_container.pack(fill=tk.BOTH, expand=True)

        # Create result rows
        self.result_rows = {}
        tests = [
            ('link_check', 'Link Status'),
            ('error_baseline', 'Error Baseline'),
            ('latency_test', 'Latency Test'),
            ('throughput_tx', 'Throughput TX'),
            ('throughput_rx', 'Throughput RX'),
            ('stress_test', 'Stress Test'),
            ('error_check', 'Error Check'),
        ]

        for test_id, test_name in tests:
            row = self._create_result_row(self.results_container, test_name)
            self.result_rows[test_id] = row

        # Metrics summary
        metrics_frame = tk.Frame(results_frame, bg=COLORS['bg_tertiary'], padx=15, pady=10)
        metrics_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.metrics_labels = {}
        metrics = [
            ('throughput', 'Throughput:'),
            ('latency', 'Latency:'),
            ('loss', 'Loss:'),
            ('errors', 'Errors:'),
        ]

        for i, (metric_id, metric_name) in enumerate(metrics):
            tk.Label(
                metrics_frame,
                text=metric_name,
                font=FONTS['small'],
                fg=COLORS['text_secondary'],
                bg=COLORS['bg_tertiary']
            ).grid(row=0, column=i*2, sticky=tk.E, padx=(10, 2))

            lbl = tk.Label(
                metrics_frame,
                text="--",
                font=FONTS['body_bold'],
                fg=COLORS['text_primary'],
                bg=COLORS['bg_tertiary']
            )
            lbl.grid(row=0, column=i*2+1, sticky=tk.W, padx=(0, 10))
            self.metrics_labels[metric_id] = lbl

    def _create_result_row(self, parent, name):
        """Create a single result row."""
        row = tk.Frame(parent, bg=COLORS['bg_secondary'])
        row.pack(fill=tk.X, pady=2)

        status_lbl = tk.Label(
            row,
            text=get_status_icon('pending'),
            font=FONTS['body_bold'],
            fg=COLORS['status_pending'],
            bg=COLORS['bg_secondary'],
            width=3
        )
        status_lbl.pack(side=tk.LEFT)

        name_lbl = tk.Label(
            row,
            text=name,
            font=FONTS['body'],
            fg=COLORS['text_primary'],
            bg=COLORS['bg_secondary'],
            width=15,
            anchor=tk.W
        )
        name_lbl.pack(side=tk.LEFT)

        value_lbl = tk.Label(
            row,
            text="",
            font=FONTS['body'],
            fg=COLORS['text_secondary'],
            bg=COLORS['bg_secondary'],
            anchor=tk.W
        )
        value_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

        return {'status': status_lbl, 'name': name_lbl, 'value': value_lbl}

    def _build_footer(self, parent):
        """Build footer section."""
        footer = tk.Frame(parent, bg=COLORS['bg_primary'])
        footer.pack(fill=tk.X, pady=(10, 0))

        self.time_label = tk.Label(
            footer,
            text="",
            font=FONTS['small'],
            fg=COLORS['text_muted'],
            bg=COLORS['bg_primary']
        )
        self.time_label.pack(side=tk.LEFT)

        tk.Label(
            footer,
            text="ESC=Exit | F11=Fullscreen | ENTER=Start",
            font=FONTS['tiny'],
            fg=COLORS['text_muted'],
            bg=COLORS['bg_primary']
        ).pack(side=tk.RIGHT)

        self._update_time()

    def _update_time(self):
        """Update time display."""
        self.time_label.config(text=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.root.after(1000, self._update_time)

    def _reset_results(self):
        """Reset all result displays."""
        for row in self.result_rows.values():
            row['status'].config(text=get_status_icon('pending'), fg=COLORS['status_pending'])
            row['value'].config(text="")

        for lbl in self.metrics_labels.values():
            lbl.config(text="--", fg=COLORS['text_primary'])

        self.big_status.config(text="", fg=COLORS['text_primary'])
        self.progress_var.set(0)
        self.progress_label.config(text="Starting...")

    def _update_result(self, phase: str, status: str, value: str):
        """Update a result row."""
        if phase in self.result_rows:
            row = self.result_rows[phase]
            row['status'].config(
                text=get_status_icon(status),
                fg=get_status_color(status)
            )
            row['value'].config(text=value)

    def start_test(self):
        """Start the test sequence."""
        serial = self.serial_number.get().strip()
        if not serial:
            messagebox.showwarning("Input Required", "Please enter a serial number")
            self.serial_entry.focus()
            return

        self.test_running = True
        self.start_btn.config(state=tk.DISABLED)
        self.cancel_btn.config(state=tk.NORMAL)
        self.serial_entry.config(state=tk.DISABLED)
        self.status_indicator.config(text="TESTING", fg=COLORS['status_running'])

        self._reset_results()

        # Run test in background thread
        thread = threading.Thread(target=self._run_test_sequence, args=(serial,))
        thread.daemon = True
        thread.start()

    def _run_test_sequence(self, serial: str):
        """Run the test sequence in background."""
        try:
            # Start iperf server on agent
            self.root.after(0, lambda: self.progress_label.config(text="Starting iperf server on agent..."))
            start_iperf_server_on_agent(self.agent_ssh_ip)

            # Create orchestrator
            self.orchestrator = TestOrchestrator(
                interface=self.interface,
                agent_ip=self.agent_ip
            )
            self.orchestrator.set_progress_callback(self._on_progress)

            # Run test
            report = self.orchestrator.run_test(serial)
            self.current_report = report

            # Update UI with final results
            self.root.after(0, lambda: self._display_final_results(report))

        except Exception as e:
            self.root.after(0, lambda: self._on_test_error(str(e)))

        finally:
            self.root.after(0, self._on_test_complete)

    def _on_progress(self, phase: TestPhase, progress: float, message: str):
        """Handle progress updates from orchestrator."""
        def update():
            self.progress_var.set(progress)
            self.progress_label.config(text=message)

            # Update the current phase as running
            phase_key = phase.value
            if phase_key in self.result_rows:
                self._update_result(phase_key, 'running', 'Testing...')

        self.root.after(0, update)

    def _display_final_results(self, report):
        """Display final test results."""
        # Update each result row
        for result in report.results:
            phase_key = result.phase.value
            status = result.status.value
            value = result.value or result.message
            self._update_result(phase_key, status, value)

        # Update metrics
        self.metrics_labels['throughput'].config(
            text=f"{report.throughput_tx_mbps:.0f}/{report.throughput_rx_mbps:.0f} Mbps"
        )
        self.metrics_labels['latency'].config(
            text=f"{report.latency_avg_ms:.1f}ms"
        )
        self.metrics_labels['loss'].config(
            text=f"{report.packet_loss_pct:.2f}%",
            fg=COLORS['error'] if report.packet_loss_pct > 0 else COLORS['success']
        )
        self.metrics_labels['errors'].config(
            text=str(report.error_count),
            fg=COLORS['error'] if report.error_count > 0 else COLORS['success']
        )

        # Big status
        if report.overall_status == TestStatus.PASS:
            self.big_status.config(text="PASS", fg=COLORS['success'])
        elif report.overall_status == TestStatus.WARN:
            self.big_status.config(text="WARN", fg=COLORS['warning'])
        else:
            self.big_status.config(text="FAIL", fg=COLORS['error'])

    def _on_test_error(self, error: str):
        """Handle test error."""
        self.big_status.config(text="ERROR", fg=COLORS['error'])
        self.progress_label.config(text=f"Error: {error}")

    def _on_test_complete(self):
        """Handle test completion."""
        self.test_running = False
        self.orchestrator = None
        self.start_btn.config(state=tk.NORMAL)
        self.cancel_btn.config(state=tk.DISABLED)
        self.serial_entry.config(state=tk.NORMAL)

        status = "COMPLETE"
        if self.current_report:
            status = self.current_report.overall_status.value.upper()

        self.status_indicator.config(
            text=status,
            fg=get_status_color(status)
        )
        self.progress_label.config(text=f"Test complete - {status}")

        # Clear serial and focus for next test
        self.serial_number.set("")
        self.serial_entry.focus()

    def cancel_test(self):
        """Cancel the current test."""
        if self.orchestrator:
            self.orchestrator.cancel()
        self.progress_label.config(text="Cancelling...")

    def run(self):
        """Run the application."""
        self.root.mainloop()


def main():
    print("Starting NETWORKTESTER Production GUI...")
    app = ProductionApp()
    app.run()


if __name__ == "__main__":
    main()
