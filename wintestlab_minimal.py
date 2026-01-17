#!/usr/bin/env python3
"""
WinTestLab v4.3.1 - Minimal Test Version
A minimal GUI to test if PyQt6 is working
"""

import sys

try:
    from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QPushButton, QLabel, QTextEdit
    from PyQt6.QtCore import Qt
    print("✓ PyQt6 imported successfully")
except ImportError as e:
    print(f"✗ Failed to import PyQt6: {e}")
    print("\nPlease ensure PyQt6 is installed:")
    print("  pip install PyQt6==6.4.2")
    sys.exit(1)

class MinimalWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("WinTestLab v4.3.1 - Minimal Test")
        self.setGeometry(100, 100, 600, 400)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Layout
        layout = QVBoxLayout(central_widget)
        
        # Label
        label = QLabel("WinTestLab v4.3.1 - PyQt6 Test")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)
        
        # Text area
        self.text_area = QTextEdit()
        self.text_area.setPlainText("If you can see this window, PyQt6 is working correctly!\n\nDependencies installed:\n✓ PyQt6\n")
        layout.addWidget(self.text_area)
        
        # Button
        button = QPushButton("Test Button")
        button.clicked.connect(self.on_button_click)
        layout.addWidget(button)
        
    def on_button_click(self):
        self.text_area.append("Button clicked! GUI is working.")

def main():
    print("Starting WinTestLab Minimal Test...")
    app = QApplication(sys.argv)
    window = MinimalWindow()
    window.show()
    print("Window should be visible now.")
    sys.exit(app.exec())

if __name__ == "__main__":
    main()