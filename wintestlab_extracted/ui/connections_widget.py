"""
Connections Widget for WinTestLab
Manages client connections and test requests
"""

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget,
                            QTreeWidgetItem, QPushButton, QLabel, QGroupBox,
                            QMessageBox, QMenu, QHeaderView)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QAction, QBrush, QColor
from datetime import datetime

class ConnectionsWidget(QWidget):
    """Widget for managing client connections"""
    
    # Signals
    test_requested = pyqtSignal(dict)
    connection_selected = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.connections = {}
        
        self.init_ui()
        
        # Update timer for connection status
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_connection_status)
        self.update_timer.start(5000)  # Update every 5 seconds
        
    def init_ui(self):
        """Initialize the connections UI"""
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("Client Connections")
        title.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title)
        
        # Connection tree
        self.connection_tree = QTreeWidget()
        self.connection_tree.setHeaderLabels([
            "Client", "Status", "IP Address", "Platform", "Connected Since", "Last Seen"
        ])
        
        # Set column widths
        header = self.connection_tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        
        # Context menu
        self.connection_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.connection_tree.customContextMenuRequested.connect(self.show_context_menu)
        
        # Selection change
        self.connection_tree.itemSelectionChanged.connect(self.on_selection_changed)
        
        layout.addWidget(self.connection_tree)
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh)
        button_layout.addWidget(self.refresh_btn)
        
        self.test_selected_btn = QPushButton("Run Test on Selected")
        self.test_selected_btn.clicked.connect(self.test_selected_client)
        self.test_selected_btn.setEnabled(False)
        button_layout.addWidget(self.test_selected_btn)
        
        self.test_all_btn = QPushButton("Run Test on All")
        self.test_all_btn.clicked.connect(self.test_all_clients)
        button_layout.addWidget(self.test_all_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # Statistics
        stats_group = QGroupBox("Connection Statistics")
        stats_layout = QVBoxLayout(stats_group)
        
        self.total_connections_label = QLabel("Total Connections: 0")
        self.active_connections_label = QLabel("Active Connections: 0")
        self.offline_connections_label = QLabel("Offline Connections: 0")
        
        stats_layout.addWidget(self.total_connections_label)
        stats_layout.addWidget(self.active_connections_label)
        stats_layout.addWidget(self.offline_connections_label)
        
        layout.addWidget(stats_group)
        
        # Add some sample connections for demonstration
        self.add_sample_connections()
        
    def add_sample_connections(self):
        """Add sample connections for demonstration"""
        sample_connections = [
            {
                'id': 'client-001',
                'name': 'Windows-PC-001',
                'ip': '192.168.1.100',
                'platform': 'Windows 11',
                'status': 'online',
                'connected_since': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'last_seen': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            },
            {
                'id': 'client-002', 
                'name': 'Windows-PC-002',
                'ip': '192.168.1.101',
                'platform': 'Windows 10',
                'status': 'offline',
                'connected_since': '2025-09-22 09:30:00',
                'last_seen': '2025-09-22 12:15:00'
            }
        ]
        
        for conn in sample_connections:
            self.add_connection(conn['id'], conn)
    
    def add_connection(self, client_id, client_info):
        """Add a new connection to the tree"""
        self.connections[client_id] = client_info
        
        item = QTreeWidgetItem([
            client_info.get('name', client_id),
            client_info.get('status', 'unknown'),
            client_info.get('ip', 'N/A'),
            client_info.get('platform', 'Unknown'),
            client_info.get('connected_since', 'N/A'),
            client_info.get('last_seen', 'N/A')
        ])
        
        # Set status color
        status = client_info.get('status', 'unknown')
        if status == 'online':
            item.setBackground(1, QBrush(QColor(Qt.GlobalColor.green).lighter(180)))
        elif status == 'offline':
            item.setBackground(1, QBrush(QColor(Qt.GlobalColor.red).lighter(180)))
        else:
            item.setBackground(1, QBrush(QColor(Qt.GlobalColor.yellow).lighter(180)))
        
        # Store client ID in item data
        item.setData(0, Qt.ItemDataRole.UserRole, client_id)
        
        self.connection_tree.addTopLevelItem(item)
        self.update_statistics()
        
    def remove_connection(self, client_id):
        """Remove a connection from the tree"""
        if client_id in self.connections:
            del self.connections[client_id]
            
        # Find and remove tree item
        for i in range(self.connection_tree.topLevelItemCount()):
            item = self.connection_tree.topLevelItem(i)
            if item.data(0, Qt.ItemDataRole.UserRole) == client_id:
                self.connection_tree.takeTopLevelItem(i)
                break
                
        self.update_statistics()
        
    def update_connection_status(self):
        """Update connection status indicators"""
        current_time = datetime.now()
        
        for i in range(self.connection_tree.topLevelItemCount()):
            item = self.connection_tree.topLevelItem(i)
            client_id = item.data(0, Qt.ItemDataRole.UserRole)
            
            if client_id in self.connections:
                # Update last seen time
                item.setText(5, current_time.strftime("%Y-%m-%d %H:%M:%S"))
                
    def show_context_menu(self, position):
        """Show context menu for connection"""
        item = self.connection_tree.itemAt(position)
        if not item:
            return
            
        menu = QMenu()
        
        # Test actions
        test_action = menu.addAction("Run Test")
        test_action.triggered.connect(lambda: self.test_client(item))
        
        menu.addSeparator()
        
        # Connection actions
        disconnect_action = menu.addAction("Disconnect")
        disconnect_action.triggered.connect(lambda: self.disconnect_client(item))
        
        remove_action = menu.addAction("Remove")
        remove_action.triggered.connect(lambda: self.remove_client(item))
        
        menu.exec(self.connection_tree.mapToGlobal(position))
        
    def on_selection_changed(self):
        """Handle selection change"""
        selected_items = self.connection_tree.selectedItems()
        self.test_selected_btn.setEnabled(len(selected_items) > 0)
        
        if selected_items:
            client_id = selected_items[0].data(0, Qt.ItemDataRole.UserRole)
            self.connection_selected.emit(client_id)
            
    def test_client(self, item):
        """Run test on specific client"""
        client_id = item.data(0, Qt.ItemDataRole.UserRole)
        client_name = item.text(0)
        
        test_config = {
            'name': f'Quick Test - {client_name}',
            'client_id': client_id,
            'type': 'quick_test',
            'timestamp': datetime.now().isoformat()
        }
        
        self.test_requested.emit(test_config)
        
    def test_selected_client(self):
        """Run test on selected client"""
        selected_items = self.connection_tree.selectedItems()
        if selected_items:
            self.test_client(selected_items[0])
            
    def test_all_clients(self):
        """Run test on all connected clients"""
        online_clients = []
        
        for i in range(self.connection_tree.topLevelItemCount()):
            item = self.connection_tree.topLevelItem(i)
            if item.text(1) == 'online':
                online_clients.append(item)
                
        if not online_clients:
            QMessageBox.information(self, "No Clients", "No online clients available for testing.")
            return
            
        reply = QMessageBox.question(self, "Test All Clients",
                                   f"Run tests on {len(online_clients)} online clients?",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            for item in online_clients:
                self.test_client(item)
                
    def disconnect_client(self, item):
        """Disconnect a client"""
        client_name = item.text(0)
        reply = QMessageBox.question(self, "Disconnect Client",
                                   f"Disconnect client '{client_name}'?",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            # TODO: Implement actual disconnection
            item.setText(1, "offline")
            item.setBackground(1, QBrush(QColor(Qt.GlobalColor.red).lighter(180)))
            
    def remove_client(self, item):
        """Remove a client from the list"""
        client_name = item.text(0)
        client_id = item.data(0, Qt.ItemDataRole.UserRole)
        
        reply = QMessageBox.question(self, "Remove Client", 
                                   f"Remove client '{client_name}' from the list?",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            self.remove_connection(client_id)
            
    def update_statistics(self):
        """Update connection statistics"""
        total = len(self.connections)
        active = sum(1 for conn in self.connections.values() 
                    if conn.get('status') == 'online')
        offline = total - active
        
        self.total_connections_label.setText(f"Total Connections: {total}")
        self.active_connections_label.setText(f"Active Connections: {active}")
        self.offline_connections_label.setText(f"Offline Connections: {offline}")
        
    def refresh(self):
        """Refresh connections data"""
        self.update_connection_status()
        self.update_statistics()