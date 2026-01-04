"""
Base Plot Component for NETWORKTESTER v2
Matplotlib-based plotting with dark theme.
SOW-002 compliant
"""

import customtkinter as ctk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
from collections import deque
from typing import Optional, Tuple
from ..themes import COLORS, PLOT_THEME


class BasePlot:
    """Base class for embedded matplotlib plots."""

    def __init__(
        self,
        parent,
        title: str = '',
        ylabel: str = '',
        line_color: str = None,
        max_points: int = 60,
        figsize: Tuple[float, float] = (8, 4),
    ):
        self.max_points = max_points
        self.data = deque(maxlen=max_points)
        self.line_color = line_color or COLORS['accent']

        # Create figure with dark theme
        self.fig = Figure(figsize=figsize, dpi=100, facecolor=PLOT_THEME['bg_color'])
        self.ax = self.fig.add_subplot(111)
        self._apply_theme()

        # Title
        if title:
            self.ax.set_title(
                title,
                color=PLOT_THEME['title_color'],
                fontsize=PLOT_THEME['title_size'],
                loc='left',
                pad=15
            )

        # Y-axis label
        if ylabel:
            self.ax.set_ylabel(
                ylabel,
                color=PLOT_THEME['text_color'],
                fontsize=PLOT_THEME['axis_label_size']
            )

        # Initial empty line
        self.line, = self.ax.plot([], [], color=self.line_color, linewidth=PLOT_THEME['line_width'])

        # Fill under line
        self.fill = None

        # Set initial limits
        self.ax.set_xlim(0, max_points)
        self.ax.set_ylim(0, 100)

        self.fig.tight_layout(pad=2)

        # Embed in tkinter
        self.canvas = FigureCanvasTkAgg(self.fig, parent)
        self.widget = self.canvas.get_tk_widget()
        self.widget.configure(bg=PLOT_THEME['bg_color'], highlightthickness=0)

    def _apply_theme(self):
        """Apply dark theme to axes."""
        self.ax.set_facecolor(PLOT_THEME['bg_color'])

        # Spines
        for spine in ['top', 'right']:
            self.ax.spines[spine].set_visible(False)
        for spine in ['bottom', 'left']:
            self.ax.spines[spine].set_color(PLOT_THEME['axis_color'])

        # Ticks
        self.ax.tick_params(
            colors=PLOT_THEME['text_color'],
            labelsize=PLOT_THEME['tick_label_size']
        )

        # Grid
        self.ax.grid(
            True,
            color=PLOT_THEME['grid_color'],
            alpha=PLOT_THEME['grid_alpha'],
            linestyle=PLOT_THEME['grid_style']
        )

        # Hide x-axis labels (time-based, not meaningful)
        self.ax.set_xticklabels([])

    def add_point(self, value: float):
        """Add a data point and update plot."""
        self.data.append(value)
        self._update_plot()

    def _update_plot(self):
        """Update the plot with current data."""
        if not self.data:
            return

        x = list(range(len(self.data)))
        y = list(self.data)

        # Update line
        self.line.set_data(x, y)

        # Update fill
        if self.fill:
            self.fill.remove()
        self.fill = self.ax.fill_between(
            x, y, alpha=PLOT_THEME['fill_alpha'], color=self.line_color
        )

        # Auto-scale Y axis with padding
        ymin, ymax = min(y), max(y)
        padding = (ymax - ymin) * 0.1 or 10
        self.ax.set_ylim(max(0, ymin - padding), ymax + padding)

        # Adjust X limits for scrolling effect
        if len(self.data) >= self.max_points:
            self.ax.set_xlim(0, self.max_points)
        else:
            self.ax.set_xlim(0, max(self.max_points, len(self.data)))

        self.canvas.draw_idle()

    def clear(self):
        """Clear all data."""
        self.data.clear()
        self.line.set_data([], [])
        if self.fill:
            self.fill.remove()
            self.fill = None
        self.canvas.draw_idle()

    def set_title(self, title: str):
        """Update plot title."""
        self.ax.set_title(
            title,
            color=PLOT_THEME['title_color'],
            fontsize=PLOT_THEME['title_size'],
            loc='left',
            pad=15
        )
        self.canvas.draw_idle()


class DualPlot(BasePlot):
    """Plot with two lines (for stress test TX+RX overlay)."""

    def __init__(self, parent, title: str = '', **kwargs):
        super().__init__(parent, title=title, **kwargs)

        # Second line for RX
        self.line2, = self.ax.plot(
            [], [],
            color=COLORS['plot_rx'],
            linewidth=PLOT_THEME['line_width']
        )
        self.data2 = deque(maxlen=self.max_points)
        self.fill2 = None

    def add_points(self, value1: float, value2: float):
        """Add data points for both lines."""
        self.data.append(value1)
        self.data2.append(value2)
        self._update_dual_plot()

    def _update_dual_plot(self):
        """Update both lines."""
        if not self.data:
            return

        x = list(range(len(self.data)))
        y1 = list(self.data)
        y2 = list(self.data2)

        # Update lines
        self.line.set_data(x, y1)
        self.line2.set_data(x, y2)

        # Update fills
        if self.fill:
            self.fill.remove()
        if self.fill2:
            self.fill2.remove()

        self.fill = self.ax.fill_between(
            x, y1, alpha=PLOT_THEME['fill_alpha'], color=self.line_color
        )
        self.fill2 = self.ax.fill_between(
            x, y2, alpha=PLOT_THEME['fill_alpha'], color=COLORS['plot_rx']
        )

        # Auto-scale Y axis
        all_y = y1 + y2
        ymin, ymax = min(all_y), max(all_y)
        padding = (ymax - ymin) * 0.1 or 10
        self.ax.set_ylim(max(0, ymin - padding), ymax + padding)

        self.canvas.draw_idle()

    def clear(self):
        """Clear all data."""
        super().clear()
        self.data2.clear()
        self.line2.set_data([], [])
        if self.fill2:
            self.fill2.remove()
            self.fill2 = None
