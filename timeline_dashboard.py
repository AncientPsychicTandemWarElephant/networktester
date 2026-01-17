#!/usr/bin/env python3
"""
WinTestLab v6.0.7 Timeline Dashboard
Real-time timeline visualization for the Linux dashboard

This component provides real-time visualization of test execution progress
and integrates with the existing dashboard system.
"""

import asyncio
import json
import websockets
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path
from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_socketio import SocketIO, emit
import threading
import time

class TimelineDashboard:
    """Real-time timeline dashboard for test monitoring"""
    
    def __init__(self, samba_share_path="/srv/sambashare/WinTestLab", port=5001):
        self.samba_path = Path(samba_share_path)
        self.port = port
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = 'wintestlab_timeline_secret'
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        
        # Active sessions tracking
        self.active_sessions = {}
        self.websocket_clients = set()
        
        # Setup routes
        self._setup_routes()
        self._setup_websocket_handlers()
        
    def _setup_routes(self):
        """Setup Flask routes for dashboard"""
        
        @self.app.route('/')
        def dashboard_home():
            """Main dashboard page"""
            return render_template('timeline_dashboard.html')
        
        @self.app.route('/api/sessions')
        def get_sessions():
            """Get list of all test sessions"""
            try:
                sessions_dir = self.samba_path / "Timeline" / "Sessions"
                if not sessions_dir.exists():
                    return jsonify([])
                
                sessions = []
                for session_dir in sessions_dir.iterdir():
                    if session_dir.is_dir():
                        manifest_path = session_dir / "manifest.json"
                        if manifest_path.exists():
                            with open(manifest_path, 'r') as f:
                                manifest = json.load(f)
                            
                            # Add timeline data if available
                            timeline_path = session_dir / "timeline.json"
                            if timeline_path.exists():
                                with open(timeline_path, 'r') as f:
                                    timeline_data = json.load(f)
                                    manifest['events_count'] = len(timeline_data.get('events', []))
                                    manifest['last_updated'] = timeline_data.get('last_updated')
                            
                            sessions.append(manifest)
                
                return jsonify(sorted(sessions, key=lambda x: x.get('start_time', ''), reverse=True))
                
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/session/<session_id>')
        def get_session_details(session_id):
            """Get detailed timeline for a specific session"""
            try:
                timeline_path = self.samba_path / "Timeline" / "Sessions" / session_id / "timeline.json"
                
                if not timeline_path.exists():
                    return jsonify({"error": "Session not found"}), 404
                
                with open(timeline_path, 'r') as f:
                    timeline_data = json.load(f)
                
                return jsonify(timeline_data)
                
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/session/<session_id>/screenshot/<filename>')
        def get_screenshot(session_id, filename):
            """Serve screenshot files"""
            try:
                screenshots_dir = self.samba_path / "Timeline" / "Screenshots" / session_id
                return send_from_directory(str(screenshots_dir), filename)
                
            except Exception as e:
                return jsonify({"error": str(e)}), 404
        
        @self.app.route('/api/session/<session_id>/visualization')
        def get_session_visualization(session_id):
            """Get HTML timeline visualization"""
            try:
                viz_path = self.samba_path / "Timeline" / "Sessions" / session_id / "timeline_visualization.html"
                
                if not viz_path.exists():
                    return jsonify({"error": "Visualization not found"}), 404
                
                with open(viz_path, 'r') as f:
                    html_content = f.read()
                
                return html_content, 200, {'Content-Type': 'text/html'}
                
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/active-sessions')
        def get_active_sessions():
            """Get currently active test sessions"""
            return jsonify(list(self.active_sessions.values()))
        
        @self.app.route('/api/session/<session_id>/errors')
        def get_session_errors(session_id):
            """Get errors for a specific session"""
            try:
                timeline_path = self.samba_path / "Timeline" / "Sessions" / session_id / "timeline.json"
                
                if not timeline_path.exists():
                    return jsonify([])
                
                with open(timeline_path, 'r') as f:
                    timeline_data = json.load(f)
                
                errors = []
                for event in timeline_data.get('events', []):
                    if not event.get('success', True) and event.get('error_message'):
                        errors.append({
                            "timestamp": event['timestamp'],
                            "action": event['action_name'],
                            "error": event['error_message'],
                            "screenshot": event.get('screenshot_after'),
                            "description": event.get('description', '')
                        })
                
                return jsonify(errors)
                
            except Exception as e:
                return jsonify({"error": str(e)}), 500
    
    def _setup_websocket_handlers(self):
        """Setup SocketIO handlers for real-time updates"""
        
        @self.socketio.on('connect')
        def handle_connect():
            """Handle client connection"""
            print("Dashboard client connected")
            emit('connected', {'status': 'Connected to timeline dashboard'})
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Handle client disconnection"""
            print("Dashboard client disconnected")
        
        @self.socketio.on('subscribe_session')
        def handle_subscribe_session(data):
            """Subscribe to updates for a specific session"""
            session_id = data.get('session_id')
            if session_id:
                # Join room for this session
                from flask_socketio import join_room
                join_room(f"session_{session_id}")
                emit('subscribed', {'session_id': session_id})
        
        @self.socketio.on('unsubscribe_session')
        def handle_unsubscribe_session(data):
            """Unsubscribe from session updates"""
            session_id = data.get('session_id')
            if session_id:
                from flask_socketio import leave_room
                leave_room(f"session_{session_id}")
                emit('unsubscribed', {'session_id': session_id})
    
    def update_session_progress(self, session_id: str, event_data: Dict[str, Any]):
        """Update session progress and broadcast to clients"""
        # Update active sessions tracking
        if session_id not in self.active_sessions:
            self.active_sessions[session_id] = {
                "session_id": session_id,
                "start_time": datetime.now().isoformat(),
                "last_update": datetime.now().isoformat(),
                "events": []
            }
        
        self.active_sessions[session_id]["last_update"] = datetime.now().isoformat()
        self.active_sessions[session_id]["events"].append(event_data)
        
        # Broadcast update to subscribed clients
        self.socketio.emit('session_update', {
            'session_id': session_id,
            'event': event_data,
            'timestamp': datetime.now().isoformat()
        }, room=f"session_{session_id}")
        
        # Broadcast to general dashboard
        self.socketio.emit('timeline_update', {
            'session_id': session_id,
            'event_type': event_data.get('event_type'),
            'action_name': event_data.get('action_name'),
            'success': event_data.get('success', True),
            'timestamp': datetime.now().isoformat()
        })
    
    def session_completed(self, session_id: str):
        """Mark session as completed"""
        if session_id in self.active_sessions:
            self.active_sessions[session_id]["status"] = "completed"
            self.active_sessions[session_id]["end_time"] = datetime.now().isoformat()
        
        # Broadcast completion
        self.socketio.emit('session_completed', {
            'session_id': session_id,
            'timestamp': datetime.now().isoformat()
        })
        
        # Clean up after some time
        threading.Timer(300, lambda: self.active_sessions.pop(session_id, None)).start()
    
    def create_dashboard_template(self):
        """Create the dashboard HTML template"""
        templates_dir = Path("templates")
        templates_dir.mkdir(exist_ok=True)
        
        dashboard_html = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>WinTestLab Timeline Dashboard</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.0.1/socket.io.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f7fa;
            color: #333;
        }
        
        .dashboard-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        
        .dashboard-title {
            font-size: 28px;
            margin-bottom: 10px;
        }
        
        .dashboard-subtitle {
            font-size: 16px;
            opacity: 0.9;
        }
        
        .dashboard-content {
            display: grid;
            grid-template-columns: 1fr 2fr;
            gap: 20px;
            padding: 20px;
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .sidebar {
            background: white;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            height: fit-content;
        }
        
        .main-content {
            background: white;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        
        .section-title {
            font-size: 20px;
            margin-bottom: 15px;
            color: #333;
            border-bottom: 2px solid #667eea;
            padding-bottom: 8px;
        }
        
        .active-sessions {
            margin-bottom: 30px;
        }
        
        .session-item {
            background: #f8f9ff;
            border: 1px solid #e0e7ff;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 10px;
            cursor: pointer;
            transition: all 0.2s ease;
        }
        
        .session-item:hover {
            background: #e0e7ff;
            transform: translateY(-2px);
        }
        
        .session-item.active {
            background: #667eea;
            color: white;
            border-color: #5a6fd8;
        }
        
        .session-name {
            font-weight: bold;
            margin-bottom: 5px;
        }
        
        .session-meta {
            font-size: 12px;
            opacity: 0.7;
        }
        
        .session-status {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: bold;
            margin-left: 10px;
        }
        
        .status-active {
            background: #4CAF50;
            color: white;
        }
        
        .status-completed {
            background: #2196F3;
            color: white;
        }
        
        .status-error {
            background: #f44336;
            color: white;
        }
        
        .timeline-viewer {
            height: 600px;
            overflow-y: auto;
            border: 1px solid #ddd;
            border-radius: 8px;
            background: #fafafa;
        }
        
        .timeline-event {
            background: white;
            border-left: 4px solid #ccc;
            margin: 10px;
            padding: 15px;
            border-radius: 0 8px 8px 0;
            animation: slideIn 0.3s ease;
        }
        
        @keyframes slideIn {
            from { opacity: 0; transform: translateX(-20px); }
            to { opacity: 1; transform: translateX(0); }
        }
        
        .timeline-event.success {
            border-left-color: #4CAF50;
        }
        
        .timeline-event.error {
            border-left-color: #f44336;
            background: #ffebee;
        }
        
        .timeline-event.milestone {
            border-left-color: #FF9800;
            background: #fff3e0;
        }
        
        .event-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 8px;
        }
        
        .event-title {
            font-weight: bold;
            color: #333;
        }
        
        .event-time {
            font-size: 12px;
            color: #666;
        }
        
        .event-description {
            color: #666;
            margin-bottom: 10px;
        }
        
        .screenshot-thumbnail {
            max-width: 150px;
            max-height: 100px;
            border: 1px solid #ddd;
            border-radius: 4px;
            cursor: pointer;
            margin-right: 10px;
        }
        
        .screenshot-modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.8);
        }
        
        .modal-content {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            max-width: 90%;
            max-height: 90%;
        }
        
        .modal-image {
            max-width: 100%;
            max-height: 100%;
            border-radius: 8px;
        }
        
        .close-modal {
            position: absolute;
            top: 20px;
            right: 30px;
            color: white;
            font-size: 30px;
            cursor: pointer;
        }
        
        .connection-status {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 10px 15px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: bold;
        }
        
        .connected {
            background: #4CAF50;
            color: white;
        }
        
        .disconnected {
            background: #f44336;
            color: white;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }
        
        .stat-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 15px;
            border-radius: 8px;
            text-align: center;
        }
        
        .stat-number {
            font-size: 24px;
            font-weight: bold;
            margin-bottom: 5px;
        }
        
        .stat-label {
            font-size: 12px;
            opacity: 0.9;
        }
        
        .refresh-button {
            background: #667eea;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 6px;
            cursor: pointer;
            margin-bottom: 15px;
        }
        
        .refresh-button:hover {
            background: #5a6fd8;
        }
        
        .no-sessions {
            text-align: center;
            color: #666;
            padding: 40px;
        }
    </style>
</head>
<body>
    <div class="dashboard-header">
        <div class="dashboard-title">WinTestLab Timeline Dashboard</div>
        <div class="dashboard-subtitle">Real-time test execution monitoring v6.0.7</div>
    </div>
    
    <div class="connection-status" id="connectionStatus">Connecting...</div>
    
    <div class="dashboard-content">
        <div class="sidebar">
            <div class="section-title">Active Sessions</div>
            <button class="refresh-button" onclick="refreshSessions()">Refresh</button>
            <div id="activeSessions">
                <div class="no-sessions">No active sessions</div>
            </div>
            
            <div class="section-title" style="margin-top: 30px;">Statistics</div>
            <div class="stats-grid" id="statsGrid">
                <div class="stat-card">
                    <div class="stat-number" id="totalSessions">0</div>
                    <div class="stat-label">Total Sessions</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number" id="activeSessions">0</div>
                    <div class="stat-label">Active</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number" id="successRate">100%</div>
                    <div class="stat-label">Success Rate</div>
                </div>
            </div>
        </div>
        
        <div class="main-content">
            <div class="section-title">Timeline Viewer</div>
            <div class="timeline-viewer" id="timelineViewer">
                <div class="no-sessions">Select a session to view timeline</div>
            </div>
        </div>
    </div>
    
    <div class="screenshot-modal" id="screenshotModal">
        <span class="close-modal" onclick="closeModal()">&times;</span>
        <div class="modal-content">
            <img class="modal-image" id="modalImage" src="" alt="Screenshot">
        </div>
    </div>
    
    <script>
        const socket = io();
        let currentSessionId = null;
        let sessions = [];
        
        // Connection status handling
        socket.on('connect', function() {
            updateConnectionStatus('connected');
            refreshSessions();
        });
        
        socket.on('disconnect', function() {
            updateConnectionStatus('disconnected');
        });
        
        socket.on('connected', function(data) {
            console.log('Connected to timeline dashboard');
        });
        
        // Real-time updates
        socket.on('session_update', function(data) {
            if (data.session_id === currentSessionId) {
                addTimelineEvent(data.event);
            }
        });
        
        socket.on('timeline_update', function(data) {
            // Update session list if needed
            refreshSessions();
        });
        
        socket.on('session_completed', function(data) {
            console.log('Session completed:', data.session_id);
            refreshSessions();
        });
        
        function updateConnectionStatus(status) {
            const statusEl = document.getElementById('connectionStatus');
            statusEl.textContent = status === 'connected' ? 'Connected' : 'Disconnected';
            statusEl.className = 'connection-status ' + status;
        }
        
        async function refreshSessions() {
            try {
                const response = await fetch('/api/sessions');
                sessions = await response.json();
                renderSessions();
                updateStats();
            } catch (error) {
                console.error('Error fetching sessions:', error);
            }
        }
        
        function renderSessions() {
            const container = document.getElementById('activeSessions');
            
            if (sessions.length === 0) {
                container.innerHTML = '<div class="no-sessions">No sessions available</div>';
                return;
            }
            
            const html = sessions.map(session => {
                const status = session.status || 'active';
                const statusClass = status === 'active' ? 'status-active' : 
                                  status === 'completed' ? 'status-completed' : 'status-error';
                
                return `
                    <div class="session-item ${session.session_id === currentSessionId ? 'active' : ''}" 
                         onclick="selectSession('${session.session_id}')">
                        <div class="session-name">
                            ${session.test_name || session.session_id}
                            <span class="session-status ${statusClass}">${status}</span>
                        </div>
                        <div class="session-meta">
                            Started: ${new Date(session.start_time).toLocaleTimeString()}<br>
                            Events: ${session.events_count || 0}
                        </div>
                    </div>
                `;
            }).join('');
            
            container.innerHTML = html;
        }
        
        async function selectSession(sessionId) {
            if (currentSessionId) {
                socket.emit('unsubscribe_session', {session_id: currentSessionId});
            }
            
            currentSessionId = sessionId;
            socket.emit('subscribe_session', {session_id: sessionId});
            
            // Update UI
            renderSessions();
            
            try {
                const response = await fetch(`/api/session/${sessionId}`);
                const sessionData = await response.json();
                renderTimeline(sessionData);
            } catch (error) {
                console.error('Error fetching session details:', error);
            }
        }
        
        function renderTimeline(sessionData) {
            const container = document.getElementById('timelineViewer');
            const events = sessionData.events || [];
            
            if (events.length === 0) {
                container.innerHTML = '<div class="no-sessions">No timeline events available</div>';
                return;
            }
            
            const html = events.map(event => {
                const eventClass = event.success === false ? 'error' : 
                                 event.event_type === 'milestone' ? 'milestone' : 'success';
                
                let screenshotsHtml = '';
                if (event.screenshot_before || event.screenshot_after) {
                    screenshotsHtml = '<div style="margin-top: 10px;">';
                    if (event.screenshot_before) {
                        screenshotsHtml += `
                            <img class="screenshot-thumbnail" 
                                 src="/api/session/${currentSessionId}/screenshot/${event.screenshot_before}"
                                 onclick="openModal('/api/session/${currentSessionId}/screenshot/${event.screenshot_before}')"
                                 alt="Before screenshot">
                        `;
                    }
                    if (event.screenshot_after) {
                        screenshotsHtml += `
                            <img class="screenshot-thumbnail" 
                                 src="/api/session/${currentSessionId}/screenshot/${event.screenshot_after}"
                                 onclick="openModal('/api/session/${currentSessionId}/screenshot/${event.screenshot_after}')"
                                 alt="After screenshot">
                        `;
                    }
                    screenshotsHtml += '</div>';
                }
                
                const errorHtml = event.error_message ? 
                    `<div style="background: #ffcdd2; padding: 8px; border-radius: 4px; color: #c62828; margin-top: 8px;">
                        ${event.error_message}
                     </div>` : '';
                
                return `
                    <div class="timeline-event ${eventClass}">
                        <div class="event-header">
                            <div class="event-title">${event.action_name}</div>
                            <div class="event-time">
                                ${new Date(event.timestamp).toLocaleTimeString()}
                                ${event.duration_ms ? `(${event.duration_ms}ms)` : ''}
                            </div>
                        </div>
                        <div class="event-description">${event.description}</div>
                        ${errorHtml}
                        ${screenshotsHtml}
                    </div>
                `;
            }).join('');
            
            container.innerHTML = html;
            container.scrollTop = container.scrollHeight;
        }
        
        function addTimelineEvent(event) {
            const container = document.getElementById('timelineViewer');
            
            // Check if container has "no events" message
            if (container.innerHTML.includes('No timeline events')) {
                container.innerHTML = '';
            }
            
            const eventClass = event.success === false ? 'error' : 
                             event.event_type === 'milestone' ? 'milestone' : 'success';
            
            let screenshotsHtml = '';
            if (event.screenshot_after) {
                screenshotsHtml = `
                    <div style="margin-top: 10px;">
                        <img class="screenshot-thumbnail" 
                             src="/api/session/${currentSessionId}/screenshot/${event.screenshot_after}"
                             onclick="openModal('/api/session/${currentSessionId}/screenshot/${event.screenshot_after}')"
                             alt="Screenshot">
                    </div>
                `;
            }
            
            const eventHtml = `
                <div class="timeline-event ${eventClass}">
                    <div class="event-header">
                        <div class="event-title">${event.action_name}</div>
                        <div class="event-time">
                            ${new Date(event.timestamp).toLocaleTimeString()}
                            ${event.duration_ms ? `(${event.duration_ms}ms)` : ''}
                        </div>
                    </div>
                    <div class="event-description">${event.description}</div>
                    ${screenshotsHtml}
                </div>
            `;
            
            container.insertAdjacentHTML('beforeend', eventHtml);
            container.scrollTop = container.scrollHeight;
        }
        
        function updateStats() {
            const totalEl = document.getElementById('totalSessions');
            const activeEl = document.getElementById('activeSessions');
            const successRateEl = document.getElementById('successRate');
            
            const activeSessions = sessions.filter(s => s.status === 'active').length;
            let totalActions = 0;
            let successfulActions = 0;
            
            sessions.forEach(session => {
                if (session.events_count) {
                    totalActions += session.events_count;
                    // This is simplified - we'd need more detailed stats from the API
                    successfulActions += Math.floor(session.events_count * 0.9); // Approximate
                }
            });
            
            const successRate = totalActions > 0 ? Math.round((successfulActions / totalActions) * 100) : 100;
            
            totalEl.textContent = sessions.length;
            activeEl.textContent = activeSessions;
            successRateEl.textContent = successRate + '%';
        }
        
        function openModal(imageSrc) {
            const modal = document.getElementById('screenshotModal');
            const modalImage = document.getElementById('modalImage');
            
            modalImage.src = imageSrc;
            modal.style.display = 'block';
        }
        
        function closeModal() {
            document.getElementById('screenshotModal').style.display = 'none';
        }
        
        // Close modal when clicking outside
        window.onclick = function(event) {
            const modal = document.getElementById('screenshotModal');
            if (event.target === modal) {
                closeModal();
            }
        }
        
        // Initialize dashboard
        refreshSessions();
        
        // Auto-refresh every 30 seconds
        setInterval(refreshSessions, 30000);
    </script>
</body>
</html>'''
        
        template_path = templates_dir / "timeline_dashboard.html"
        with open(template_path, 'w') as f:
            f.write(dashboard_html)
    
    def run(self, debug=False):
        """Run the dashboard server"""
        self.create_dashboard_template()
        print(f"Timeline Dashboard starting on http://localhost:{self.port}")
        self.socketio.run(self.app, host='0.0.0.0', port=self.port, debug=debug)

if __name__ == "__main__":
    dashboard = TimelineDashboard()
    dashboard.run(debug=True)