"""
Metrics Bar Component for NETWORKTESTER v2
Bottom bar showing live metrics.
SOW-002 compliant
"""

import customtkinter as ctk
from typing import Dict
from ..themes import COLORS, FONTS, SIZES


class MetricsBar(ctk.CTkFrame):
    """Bottom metrics bar showing live test data."""

    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            height=SIZES['metrics_bar_height'],
            fg_color=COLORS['bg_panel'],
            corner_radius=0,
            **kwargs
        )

        # Prevent resizing
        self.pack_propagate(False)

        # Metrics container
        self.metrics_frame = ctk.CTkFrame(self, fg_color='transparent')
        self.metrics_frame.pack(expand=True)

        # Define metrics
        metrics = [
            ('tx', 'TX:', '-- Mbps', COLORS['plot_tx']),
            ('rx', 'RX:', '-- Mbps', COLORS['plot_rx']),
            ('lat', 'LAT:', '-- ms', COLORS['plot_latency']),
            ('loss', 'LOSS:', '--%', COLORS['text_primary']),
            ('err', 'ERR:', '--', COLORS['text_primary']),
            ('time', '', '00:00', COLORS['text_muted']),
        ]

        self.metric_labels: Dict[str, ctk.CTkLabel] = {}
        self.metric_values: Dict[str, ctk.CTkLabel] = {}

        for i, (metric_id, label_text, default_value, color) in enumerate(metrics):
            # Separator (except first)
            if i > 0:
                sep = ctk.CTkLabel(
                    self.metrics_frame,
                    text='│',
                    font=FONTS['metrics_bar'],
                    text_color=COLORS['border'],
                )
                sep.pack(side='left', padx=10)

            # Label (if any)
            if label_text:
                label = ctk.CTkLabel(
                    self.metrics_frame,
                    text=label_text,
                    font=FONTS['metrics_bar'],
                    text_color=COLORS['text_muted'],
                )
                label.pack(side='left')
                self.metric_labels[metric_id] = label

            # Value
            value = ctk.CTkLabel(
                self.metrics_frame,
                text=default_value,
                font=FONTS['metrics_bar'],
                text_color=color,
            )
            value.pack(side='left', padx=(2, 0) if label_text else 0)
            self.metric_values[metric_id] = value

    def set_metric(self, metric_id: str, value: str, color: str = None):
        """Update a metric value."""
        if metric_id in self.metric_values:
            self.metric_values[metric_id].configure(text=value)
            if color:
                self.metric_values[metric_id].configure(text_color=color)

    def set_tx(self, value: float):
        """Set TX throughput in Mbps."""
        self.set_metric('tx', f'{value:.0f} Mbps')

    def set_rx(self, value: float):
        """Set RX throughput in Mbps."""
        self.set_metric('rx', f'{value:.0f} Mbps')

    def set_latency(self, value: float):
        """Set latency in ms."""
        self.set_metric('lat', f'{value:.2f} ms')

    def set_loss(self, value: float):
        """Set packet loss percentage."""
        color = COLORS['status_fail'] if value > 0 else COLORS['text_primary']
        self.set_metric('loss', f'{value:.1f}%', color)

    def set_errors(self, value: int):
        """Set error count."""
        color = COLORS['status_fail'] if value > 0 else COLORS['text_primary']
        self.set_metric('err', str(value), color)

    def set_time(self, seconds: int):
        """Set elapsed time."""
        mins, secs = divmod(seconds, 60)
        self.set_metric('time', f'{mins:02d}:{secs:02d}')

    def reset(self):
        """Reset all metrics to defaults."""
        self.set_metric('tx', '-- Mbps', COLORS['plot_tx'])
        self.set_metric('rx', '-- Mbps', COLORS['plot_rx'])
        self.set_metric('lat', '-- ms', COLORS['plot_latency'])
        self.set_metric('loss', '--%', COLORS['text_primary'])
        self.set_metric('err', '--', COLORS['text_primary'])
        self.set_metric('time', '00:00', COLORS['text_muted'])
