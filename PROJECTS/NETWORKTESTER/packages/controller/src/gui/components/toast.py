#!/usr/bin/env python3
"""
NETWORKTESTER - Toast Notification Component
SOW-003 § 4.2: Toast Notifications
"""

import customtkinter as ctk
from typing import Optional, Callable
import sys
from pathlib import Path

# Add theme
sys.path.insert(0, str(Path(__file__).parent.parent))
from themes import COLORS, FONTS, ANIMATIONS, TEST_IDS


class Toast(ctk.CTkFrame):
    """
    Temporary notification toast that auto-dismisses.

    Usage:
        toast = Toast(parent, "Error message", level='error')
        toast.show()  # Auto-dismisses after duration
    """

    def __init__(
        self,
        parent,
        message: str,
        level: str = 'error',
        duration_ms: int = None,
        on_dismiss: Optional[Callable] = None,
    ):
        # Colors for each level
        level_colors = {
            'error': COLORS['status_fail'],
            'warning': COLORS['status_warn'],
            'success': COLORS['status_pass'],
            'info': COLORS['accent'],
        }

        # Icons for each level
        level_icons = {
            'error': '✗',
            'warning': '⚠',
            'success': '✓',
            'info': 'ℹ',
        }

        # Test IDs for each level
        level_testids = {
            'error': TEST_IDS.get('toast-error', 'toast-error'),
            'warning': TEST_IDS.get('toast-warning', 'toast-warning'),
            'success': TEST_IDS.get('toast-success', 'toast-success'),
            'info': 'toast-info',
        }

        self.color = level_colors.get(level, COLORS['bg_panel'])
        self.icon = level_icons.get(level, 'ℹ')
        self.testid = level_testids.get(level, 'toast')
        self.duration_ms = duration_ms or ANIMATIONS.get('toast_duration_ms', 3000)
        self.on_dismiss = on_dismiss
        self.parent = parent
        self._dismiss_job = None

        super().__init__(
            parent,
            fg_color=self.color,
            corner_radius=8,
            height=60,
        )

        # Don't show immediately
        self.place_forget()

        # Build toast content
        self._build_content(message)

    def _build_content(self, message: str):
        """Build the toast UI."""
        # Icon
        icon_label = ctk.CTkLabel(
            self,
            text=self.icon,
            font=('Helvetica', 24, 'bold'),
            text_color=COLORS['text_dark'] if self.color == COLORS['status_pass'] else COLORS['text_primary'],
            width=40,
        )
        icon_label.pack(side='left', padx=(15, 5), pady=15)

        # Message
        msg_label = ctk.CTkLabel(
            self,
            text=message,
            font=('Helvetica', 18),
            text_color=COLORS['text_dark'] if self.color == COLORS['status_pass'] else COLORS['text_primary'],
            anchor='w',
        )
        msg_label.pack(side='left', fill='x', expand=True, padx=(5, 10), pady=15)

        # Dismiss button
        dismiss_btn = ctk.CTkButton(
            self,
            text='✕',
            font=('Helvetica', 18),
            fg_color='transparent',
            hover_color=COLORS['bg_dark'],
            text_color=COLORS['text_dark'] if self.color == COLORS['status_pass'] else COLORS['text_primary'],
            width=40,
            height=40,
            corner_radius=4,
            command=self.dismiss,
        )
        dismiss_btn.pack(side='right', padx=10, pady=10)

        # Bind click to dismiss
        self.bind('<Button-1>', lambda e: self.dismiss())

    def show(self):
        """Show the toast at bottom center of parent."""
        # Position at bottom center
        self.place(
            relx=0.5,
            rely=1.0,
            y=-80,
            anchor='center',
        )

        # Lift above other widgets
        self.lift()

        # Schedule auto-dismiss
        if self._dismiss_job:
            self.after_cancel(self._dismiss_job)
        self._dismiss_job = self.after(self.duration_ms, self.dismiss)

    def dismiss(self):
        """Hide and destroy the toast."""
        if self._dismiss_job:
            self.after_cancel(self._dismiss_job)
            self._dismiss_job = None

        self.place_forget()

        if self.on_dismiss:
            self.on_dismiss()

        # Destroy after animation would complete
        self.after(100, self.destroy)


class ToastManager:
    """
    Manages multiple toasts, stacking them if needed.

    Usage:
        manager = ToastManager(root)
        manager.show_error("Connection failed")
        manager.show_success("Test complete")
    """

    def __init__(self, parent):
        self.parent = parent
        self.active_toasts = []

    def _on_toast_dismiss(self, toast: Toast):
        """Handle toast dismissal."""
        if toast in self.active_toasts:
            self.active_toasts.remove(toast)
        self._reposition_toasts()

    def _reposition_toasts(self):
        """Reposition remaining toasts after one is dismissed."""
        for i, toast in enumerate(self.active_toasts):
            y_offset = -80 - (i * 70)  # Stack upward
            toast.place(
                relx=0.5,
                rely=1.0,
                y=y_offset,
                anchor='center',
            )

    def _show_toast(self, message: str, level: str, duration_ms: int = None):
        """Show a toast with the given level."""
        toast = Toast(
            self.parent,
            message,
            level=level,
            duration_ms=duration_ms,
            on_dismiss=lambda: self._on_toast_dismiss(toast),
        )
        self.active_toasts.append(toast)

        # Position with stacking
        y_offset = -80 - ((len(self.active_toasts) - 1) * 70)
        toast.place(
            relx=0.5,
            rely=1.0,
            y=y_offset,
            anchor='center',
        )
        toast.lift()

        # Schedule auto-dismiss
        toast._dismiss_job = toast.after(
            toast.duration_ms,
            toast.dismiss
        )

        return toast

    def show_error(self, message: str, duration_ms: int = None) -> Toast:
        """Show an error toast."""
        return self._show_toast(message, 'error', duration_ms)

    def show_warning(self, message: str, duration_ms: int = None) -> Toast:
        """Show a warning toast."""
        return self._show_toast(message, 'warning', duration_ms)

    def show_success(self, message: str, duration_ms: int = None) -> Toast:
        """Show a success toast."""
        return self._show_toast(message, 'success', duration_ms)

    def show_info(self, message: str, duration_ms: int = None) -> Toast:
        """Show an info toast."""
        return self._show_toast(message, 'info', duration_ms)

    def clear_all(self):
        """Dismiss all active toasts."""
        for toast in self.active_toasts[:]:
            toast.dismiss()


if __name__ == "__main__":
    # Quick test
    ctk.set_appearance_mode("dark")

    root = ctk.CTk()
    root.geometry("800x600")
    root.title("Toast Test")

    manager = ToastManager(root)

    # Test buttons
    btn_frame = ctk.CTkFrame(root)
    btn_frame.pack(pady=20)

    ctk.CTkButton(
        btn_frame, text="Error",
        command=lambda: manager.show_error("Connection failed!")
    ).pack(side='left', padx=5)

    ctk.CTkButton(
        btn_frame, text="Warning",
        command=lambda: manager.show_warning("High latency detected")
    ).pack(side='left', padx=5)

    ctk.CTkButton(
        btn_frame, text="Success",
        command=lambda: manager.show_success("Test complete!")
    ).pack(side='left', padx=5)

    ctk.CTkButton(
        btn_frame, text="Info",
        command=lambda: manager.show_info("Starting test sequence...")
    ).pack(side='left', padx=5)

    root.mainloop()
