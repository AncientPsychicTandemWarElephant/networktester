"""
Tab Button Component for NETWORKTESTER v2
SOW-002 compliant
"""

import customtkinter as ctk
from typing import Callable, Optional
from ..themes import COLORS, FONTS, SIZES, TAB_STATES


class TabButton(ctk.CTkFrame):
    """A single tab button with state management."""

    def __init__(
        self,
        parent,
        tab_id: str,
        label: str,
        testid: str,
        on_click: Optional[Callable] = None,
        **kwargs
    ):
        super().__init__(
            parent,
            width=SIZES['tab_width'],
            height=SIZES['tab_height'],
            corner_radius=4,
            **kwargs
        )

        self.tab_id = tab_id
        self.testid = testid
        self.on_click = on_click
        self._state = 'not_started'
        self._selected = False
        self._enabled = True

        # Prevent resizing
        self.pack_propagate(False)
        self.grid_propagate(False)

        # Label (top)
        self.label = ctk.CTkLabel(
            self,
            text=label,
            font=FONTS['tab_label'],
            text_color=COLORS['text_muted'],
        )
        self.label.pack(pady=(8, 0))

        # Icon (bottom)
        self.icon = ctk.CTkLabel(
            self,
            text='○',
            font=FONTS['tab_icon'],
            text_color=COLORS['text_muted'],
        )
        self.icon.pack(pady=(0, 4))

        # Selected indicator (bottom border)
        self.selected_indicator = ctk.CTkFrame(
            self,
            height=SIZES['selected_border'],
            fg_color='transparent',
            corner_radius=0,
        )
        self.selected_indicator.pack(side='bottom', fill='x')

        # Bind clicks
        self.bind('<Button-1>', self._handle_click)
        self.label.bind('<Button-1>', self._handle_click)
        self.icon.bind('<Button-1>', self._handle_click)

        # Apply initial state
        self._apply_state()

    def _handle_click(self, event=None):
        """Handle click event."""
        if self._enabled and self.on_click:
            self.on_click(self.tab_id)

    def set_state(self, state: str):
        """Set tab state: not_started, running, passed, failed, skipped."""
        if state in TAB_STATES:
            self._state = state
            self._apply_state()

    def set_selected(self, selected: bool):
        """Set whether this tab is selected."""
        self._selected = selected
        self._apply_state()

    def set_enabled(self, enabled: bool):
        """Enable or disable the tab."""
        self._enabled = enabled
        self.configure(cursor='hand2' if enabled else 'arrow')

    def _apply_state(self):
        """Apply current state styling."""
        state_config = TAB_STATES.get(self._state, TAB_STATES['not_started'])

        # Background
        self.configure(fg_color=state_config['bg'])

        # Text colors
        self.label.configure(text_color=state_config['text'])
        self.icon.configure(
            text=state_config['icon'],
            text_color=state_config['text']
        )

        # Selected indicator
        if self._selected:
            self.selected_indicator.configure(fg_color=COLORS['border_active'])
        else:
            self.selected_indicator.configure(fg_color='transparent')

    @property
    def state(self) -> str:
        return self._state

    @property
    def selected(self) -> bool:
        return self._selected
