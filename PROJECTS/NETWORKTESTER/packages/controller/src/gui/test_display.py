#!/usr/bin/env python3
"""
NETWORKTESTER - Test Display
Shows system info and network status on the Pi screen.
"""

import tkinter as tk
from tkinter import ttk
import socket
import platform
import subprocess
import threading
import time
from datetime import datetime


class NetworkTesterDisplay:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("NETWORKTESTER")
        self.root.geometry("800x480")  # Common Pi display size
        self.root.configure(bg='#1a1a2e')

        # Make fullscreen on Pi (press Escape to exit)
        self.root.bind('<Escape>', lambda e: self.root.quit())
        self.root.bind('<F11>', self.toggle_fullscreen)

        self.setup_ui()
        self.update_stats()

    def toggle_fullscreen(self, event=None):
        state = not self.root.attributes('-fullscreen')
        self.root.attributes('-fullscreen', state)

    def setup_ui(self):
        # Main container
        main = tk.Frame(self.root, bg='#1a1a2e')
        main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Header
        header = tk.Label(
            main,
            text="NETWORKTESTER",
            font=('Helvetica', 36, 'bold'),
            fg='#00ff88',
            bg='#1a1a2e'
        )
        header.pack(pady=(0, 10))

        subtitle = tk.Label(
            main,
            text="Network Load Testing System",
            font=('Helvetica', 14),
            fg='#888888',
            bg='#1a1a2e'
        )
        subtitle.pack(pady=(0, 30))

        # Status panels container
        panels = tk.Frame(main, bg='#1a1a2e')
        panels.pack(fill=tk.BOTH, expand=True)

        # Left panel - System Info
        left = self.create_panel(panels, "SYSTEM INFO")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        self.hostname_label = self.add_stat(left, "Hostname", "...")
        self.ip_label = self.add_stat(left, "IP Address", "...")
        self.platform_label = self.add_stat(left, "Platform", "...")
        self.python_label = self.add_stat(left, "Python", "...")
        self.uptime_label = self.add_stat(left, "Uptime", "...")

        # Right panel - Network Status
        right = self.create_panel(panels, "NETWORK STATUS")
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))

        self.status_label = self.add_stat(right, "Status", "...", fg='#ffff00')
        self.interface_label = self.add_stat(right, "Interface", "...")
        self.gateway_label = self.add_stat(right, "Gateway", "...")
        self.dns_label = self.add_stat(right, "DNS", "...")
        self.ping_label = self.add_stat(right, "Ping (8.8.8.8)", "...")

        # Bottom status bar
        status_bar = tk.Frame(main, bg='#16213e', height=60)
        status_bar.pack(fill=tk.X, pady=(20, 0))
        status_bar.pack_propagate(False)

        self.time_label = tk.Label(
            status_bar,
            text="",
            font=('Helvetica', 12),
            fg='#00ff88',
            bg='#16213e'
        )
        self.time_label.pack(side=tk.LEFT, padx=20, pady=15)

        self.refresh_label = tk.Label(
            status_bar,
            text="Refreshing every 2s | Press ESC to exit | F11 for fullscreen",
            font=('Helvetica', 10),
            fg='#666666',
            bg='#16213e'
        )
        self.refresh_label.pack(side=tk.RIGHT, padx=20, pady=15)

    def create_panel(self, parent, title):
        panel = tk.Frame(parent, bg='#16213e', relief=tk.FLAT, bd=0)

        # Title bar
        title_bar = tk.Frame(panel, bg='#0f3460', height=40)
        title_bar.pack(fill=tk.X)
        title_bar.pack_propagate(False)

        title_label = tk.Label(
            title_bar,
            text=title,
            font=('Helvetica', 12, 'bold'),
            fg='#e94560',
            bg='#0f3460'
        )
        title_label.pack(side=tk.LEFT, padx=15, pady=8)

        # Content area
        content = tk.Frame(panel, bg='#16213e')
        content.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)

        return content

    def add_stat(self, parent, label, value, fg='#ffffff'):
        row = tk.Frame(parent, bg='#16213e')
        row.pack(fill=tk.X, pady=8)

        lbl = tk.Label(
            row,
            text=label + ":",
            font=('Helvetica', 11),
            fg='#888888',
            bg='#16213e',
            width=12,
            anchor='w'
        )
        lbl.pack(side=tk.LEFT)

        val = tk.Label(
            row,
            text=value,
            font=('Helvetica', 11, 'bold'),
            fg=fg,
            bg='#16213e',
            anchor='w'
        )
        val.pack(side=tk.LEFT, fill=tk.X, expand=True)

        return val

    def get_ip(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "No connection"

    def get_gateway(self):
        try:
            result = subprocess.run(
                ['ip', 'route', 'show', 'default'],
                capture_output=True, text=True, timeout=5
            )
            if result.stdout:
                parts = result.stdout.split()
                if 'via' in parts:
                    return parts[parts.index('via') + 1]
        except:
            pass
        return "Unknown"

    def get_interface(self):
        try:
            result = subprocess.run(
                ['ip', 'route', 'show', 'default'],
                capture_output=True, text=True, timeout=5
            )
            if result.stdout:
                parts = result.stdout.split()
                if 'dev' in parts:
                    return parts[parts.index('dev') + 1]
        except:
            pass
        return "Unknown"

    def get_dns(self):
        try:
            with open('/etc/resolv.conf', 'r') as f:
                for line in f:
                    if line.startswith('nameserver'):
                        return line.split()[1]
        except:
            pass
        return "Unknown"

    def get_ping(self):
        try:
            result = subprocess.run(
                ['ping', '-c', '1', '-W', '2', '8.8.8.8'],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                # Extract time from output
                for line in result.stdout.split('\n'):
                    if 'time=' in line:
                        time_part = line.split('time=')[1].split()[0]
                        return f"{time_part} ms"
            return "Failed"
        except:
            return "Timeout"

    def get_uptime(self):
        try:
            with open('/proc/uptime', 'r') as f:
                uptime_seconds = float(f.readline().split()[0])
                hours = int(uptime_seconds // 3600)
                minutes = int((uptime_seconds % 3600) // 60)
                return f"{hours}h {minutes}m"
        except:
            return "Unknown"

    def update_stats(self):
        def do_update():
            # System info
            self.hostname_label.config(text=socket.gethostname())
            self.ip_label.config(text=self.get_ip())
            self.platform_label.config(text=f"{platform.system()} {platform.machine()}")
            self.python_label.config(text=platform.python_version())
            self.uptime_label.config(text=self.get_uptime())

            # Network info
            ip = self.get_ip()
            if ip != "No connection":
                self.status_label.config(text="ONLINE", fg='#00ff88')
            else:
                self.status_label.config(text="OFFLINE", fg='#ff4444')

            self.interface_label.config(text=self.get_interface())
            self.gateway_label.config(text=self.get_gateway())
            self.dns_label.config(text=self.get_dns())
            self.ping_label.config(text=self.get_ping())

            # Time
            self.time_label.config(text=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

        # Run in thread to avoid blocking UI
        thread = threading.Thread(target=do_update)
        thread.daemon = True
        thread.start()

        # Schedule next update
        self.root.after(2000, self.update_stats)

    def run(self):
        self.root.mainloop()


def main():
    print("Starting NETWORKTESTER Display...")
    print("Press ESC to exit, F11 for fullscreen")
    app = NetworkTesterDisplay()
    app.run()


if __name__ == "__main__":
    main()
