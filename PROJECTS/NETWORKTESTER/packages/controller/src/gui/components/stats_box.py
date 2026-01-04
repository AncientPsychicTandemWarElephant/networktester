"""
Stats Box Component for NETWORKTESTER v2
Floating overlay panel showing metrics for current tab.
SOW-002 compliant
"""

import customtkinter as ctk
from typing import Dict, List, Optional, Callable
from ..themes import COLORS, FONTS, SIZES, STATS_CONTENT


class StatsBox(ctk.CTkFrame):
    """Floating stats panel that appears in top-right of plot area."""

    def __init__(self, parent, on_rerun: Optional[Callable] = None, **kwargs):
        super().__init__(
            parent,
            width=SIZES['stats_box_width'],
            height=SIZES['stats_box_height'],
            corner_radius=SIZES['stats_box_radius'],
            fg_color=COLORS['bg_dark'],
            border_width=SIZES['stats_border'],
            border_color=COLORS['border'],
            **kwargs
        )

        self.on_rerun = on_rerun
        self._current_tab = 'link'
        self._show_rerun = False

        # Prevent resizing
        self.pack_propagate(False)
        self.grid_propagate(False)

        # Stats container
        self.stats_frame = ctk.CTkFrame(self, fg_color='transparent')
        self.stats_frame.pack(fill='both', expand=True, padx=SIZES['stats_box_padding'], pady=SIZES['stats_box_padding'])

        # Create 4 stat rows
        self.stat_labels: Dict[str, ctk.CTkLabel] = {}
        self.stat_values: Dict[str, ctk.CTkLabel] = {}

        for i in range(4):
            row = ctk.CTkFrame(self.stats_frame, fg_color='transparent')
            row.pack(fill='x', pady=2)

            label = ctk.CTkLabel(
                row,
                text='',
                font=FONTS['stats_label'],
                text_color=COLORS['text_muted'],
                width=80,
                anchor='w'
            )
            label.pack(side='left')

            value = ctk.CTkLabel(
                row,
                text='--',
                font=FONTS['stats_value'],
                text_color=COLORS['text_primary'],
                anchor='e'
            )
            value.pack(side='right')

            self.stat_labels[str(i)] = label
            self.stat_values[str(i)] = value

        # Re-run button (hidden by default)
        self.rerun_btn = ctk.CTkButton(
            self,
            text='↻ RE-RUN TEST',
            font=('Helvetica', 18, 'bold'),
            fg_color=COLORS['bg_tab_inactive'],
            hover_color=COLORS['status_running'],
            text_color=COLORS['text_primary'],
            height=SIZES['rerun_button_height'],
            corner_radius=4,
            command=self._handle_rerun
        )
        # Button is placed at bottom when visible

    def _handle_rerun(self):
        """Handle re-run button click."""
        if self.on_rerun:
            self.on_rerun(self._current_tab)

    def set_tab(self, tab_id: str):
        """Update stats box for a different tab."""
        self._current_tab = tab_id
        labels = STATS_CONTENT.get(tab_id, ['', '', '', ''])

        for i, lbl in enumerate(labels):
            if str(i) in self.stat_labels:
                self.stat_labels[str(i)].configure(text=f'{lbl}:' if lbl else '')

        # Reset values
        self.set_values(['--', '--', '--', '--'])

    def set_values(self, values: List[str]):
        """Update stat values."""
        for i, val in enumerate(values[:4]):
            if str(i) in self.stat_values:
                self.stat_values[str(i)].configure(text=val)

    def set_value(self, index: int, value: str, color: Optional[str] = None):
        """Update a single stat value."""
        if str(index) in self.stat_values:
            self.stat_values[str(index)].configure(text=value)
            if color:
                self.stat_values[str(index)].configure(text_color=color)

    def show_rerun_button(self, show: bool = True):
        """Show or hide the re-run button."""
        self._show_rerun = show
        if show:
            self.rerun_btn.pack(side='bottom', fill='x', padx=SIZES['stats_box_padding'], pady=(0, SIZES['stats_box_padding']))
        else:
            self.rerun_btn.pack_forget()

    def hide_rerun_button(self):
        """Hide the re-run button."""
        self.show_rerun_button(False)
