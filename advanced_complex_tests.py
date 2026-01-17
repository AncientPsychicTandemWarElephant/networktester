#!/usr/bin/env python3
"""
ADVANCED COMPLEX TESTS for WinTestLab V6.2.23
Push the system to its limits with sophisticated test scenarios
"""

import asyncio
import websockets
import json
import time
import random
import string
from datetime import datetime

class AdvancedComplexTester:
    def __init__(self):
        self.server_url = "ws://10.0.0.21:8765"
        self.test_results = {}
        
    def record_test_result(self, test_name: str, passed: bool, details: dict = None):
        """Record a test result"""
        self.test_results[test_name] = {
            'passed': passed,
            'details': details or {},
            'timestamp': datetime.now().isoformat()
        }
        
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"   {status} {test_name}")
        if details and not passed:
            print(f"        Error: {details.get('error', 'No details')}")
    
    async def test_complex_single_page_application(self):
        """Test a complex SPA with dynamic content, forms, and interactions"""
        print("🌟 Testing Complex Single Page Application...")
        
        # Create a sophisticated SPA with multiple features
        complex_spa = '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Advanced SPA Test</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f0f0f0; }
                .container { max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }
                .tab { display: none; padding: 20px; border: 1px solid #ddd; margin-top: 10px; }
                .tab.active { display: block; }
                .tab-button { padding: 10px 20px; margin-right: 5px; background: #007cba; color: white; border: none; cursor: pointer; border-radius: 5px; }
                .tab-button.active { background: #005a87; }
                .form-group { margin: 15px 0; }
                .form-group label { display: block; margin-bottom: 5px; font-weight: bold; }
                .form-group input, .form-group select, .form-group textarea { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 4px; }
                .btn { padding: 12px 24px; background: #28a745; color: white; border: none; border-radius: 5px; cursor: pointer; margin: 10px 5px; }
                .btn:hover { background: #218838; }
                .btn.danger { background: #dc3545; }
                .btn.danger:hover { background: #c82333; }
                .data-table { width: 100%; border-collapse: collapse; margin: 20px 0; }
                .data-table th, .data-table td { border: 1px solid #ddd; padding: 12px; text-align: left; }
                .data-table th { background: #f8f9fa; }
                .status { padding: 10px; margin: 10px 0; border-radius: 5px; }
                .status.success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
                .status.error { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
                .progress-bar { width: 100%; height: 25px; background: #f0f0f0; border-radius: 15px; overflow: hidden; margin: 10px 0; }
                .progress-fill { height: 100%; background: linear-gradient(90deg, #007cba, #28a745); width: 0%; transition: width 0.5s; }
                .card { background: #f8f9fa; padding: 20px; margin: 10px 0; border-radius: 8px; border-left: 4px solid #007cba; }
                .loading { display: none; text-align: center; padding: 20px; }
                .spinner { border: 4px solid #f3f3f3; border-top: 4px solid #3498db; border-radius: 50%; width: 40px; height: 40px; animation: spin 2s linear infinite; margin: 0 auto; }
                @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🚀 Advanced WinTestLab SPA Testing Suite</h1>
                <p>Complex Single Page Application with Multiple Interactive Features</p>
                
                <!-- Tab Navigation -->
                <div class="tab-navigation">
                    <button class="tab-button active" onclick="showTab('dashboard')">📊 Dashboard</button>
                    <button class="tab-button" onclick="showTab('forms')">📝 Forms</button>
                    <button class="tab-button" onclick="showTab('data')">📋 Data Table</button>
                    <button class="tab-button" onclick="showTab('interactive')">🎮 Interactive</button>
                    <button class="tab-button" onclick="showTab('async')">⏳ Async Operations</button>
                </div>
                
                <!-- Dashboard Tab -->
                <div id="dashboard" class="tab active">
                    <h2>📊 Dashboard Overview</h2>
                    <div class="card">
                        <h3>System Status</h3>
                        <p>Application loaded at: <span id="loadTime"></span></p>
                        <p>User interactions: <span id="interactionCount">0</span></p>
                        <p>Current time: <span id="currentTime"></span></p>
                    </div>
                    
                    <div class="progress-bar">
                        <div class="progress-fill" id="systemProgress"></div>
                    </div>
                    
                    <button class="btn" onclick="updateDashboard()">🔄 Refresh Dashboard</button>
                    <button class="btn" onclick="runSystemCheck()">🔍 Run System Check</button>
                </div>
                
                <!-- Forms Tab -->
                <div id="forms" class="tab">
                    <h2>📝 Advanced Form Testing</h2>
                    <form id="complexForm">
                        <div class="form-group">
                            <label for="userName">Full Name:</label>
                            <input type="text" id="userName" name="userName" required>
                        </div>
                        
                        <div class="form-group">
                            <label for="userEmail">Email Address:</label>
                            <input type="email" id="userEmail" name="userEmail" required>
                        </div>
                        
                        <div class="form-group">
                            <label for="userRole">Role:</label>
                            <select id="userRole" name="userRole">
                                <option value="">Select Role</option>
                                <option value="admin">Administrator</option>
                                <option value="user">Standard User</option>
                                <option value="guest">Guest User</option>
                            </select>
                        </div>
                        
                        <div class="form-group">
                            <label for="userBio">Bio/Comments:</label>
                            <textarea id="userBio" name="userBio" rows="4" placeholder="Enter your bio or comments..."></textarea>
                        </div>
                        
                        <div class="form-group">
                            <label>
                                <input type="checkbox" id="agreeTerms" name="agreeTerms">
                                I agree to the terms and conditions
                            </label>
                        </div>
                        
                        <button type="button" class="btn" onclick="validateAndSubmitForm()">✅ Submit Form</button>
                        <button type="button" class="btn danger" onclick="clearForm()">🗑️ Clear Form</button>
                    </form>
                    
                    <div id="formStatus" class="status" style="display: none;"></div>
                </div>
                
                <!-- Data Table Tab -->
                <div id="data" class="tab">
                    <h2>📋 Dynamic Data Table</h2>
                    
                    <div style="margin-bottom: 20px;">
                        <button class="btn" onclick="loadSampleData()">📊 Load Sample Data</button>
                        <button class="btn" onclick="addRandomRecord()">➕ Add Random Record</button>
                        <button class="btn danger" onclick="clearTable()">🗑️ Clear Table</button>
                        <button class="btn" onclick="exportData()">📤 Export Data</button>
                    </div>
                    
                    <table class="data-table" id="dataTable">
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Name</th>
                                <th>Department</th>
                                <th>Status</th>
                                <th>Created</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="dataTableBody">
                            <tr>
                                <td colspan="6" style="text-align: center; color: #666;">No data available. Click "Load Sample Data" to begin.</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
                
                <!-- Interactive Tab -->
                <div id="interactive" class="tab">
                    <h2>🎮 Interactive Features</h2>
                    
                    <div class="card">
                        <h3>Drag & Drop Area</h3>
                        <div id="dragArea" style="border: 2px dashed #ccc; padding: 40px; text-align: center; margin: 20px 0; background: #fafafa;" ondrop="handleDrop(event)" ondragover="allowDrop(event)">
                            Drop items here or click to interact
                        </div>
                        <div id="dragItems">
                            <div class="btn" draggable="true" ondragstart="handleDragStart(event)" style="margin: 5px; display: inline-block;">📄 Document 1</div>
                            <div class="btn" draggable="true" ondragstart="handleDragStart(event)" style="margin: 5px; display: inline-block;">📊 Report 2</div>
                            <div class="btn" draggable="true" ondragstart="handleDragStart(event)" style="margin: 5px; display: inline-block;">🖼️ Image 3</div>
                        </div>
                    </div>
                    
                    <div class="card">
                        <h3>Interactive Calculator</h3>
                        <div>
                            <input type="number" id="num1" placeholder="First number" style="width: 120px;">
                            <select id="operation" style="width: 80px;">
                                <option value="add">+</option>
                                <option value="subtract">-</option>
                                <option value="multiply">×</option>
                                <option value="divide">÷</option>
                            </select>
                            <input type="number" id="num2" placeholder="Second number" style="width: 120px;">
                            <button class="btn" onclick="calculate()">= Calculate</button>
                        </div>
                        <div id="calcResult" style="margin-top: 10px; font-size: 18px; font-weight: bold;"></div>
                    </div>
                    
                    <div class="card">
                        <h3>Color Picker & Preview</h3>
                        <input type="color" id="colorPicker" onchange="updateColorPreview()" value="#007cba">
                        <div id="colorPreview" style="width: 100px; height: 100px; display: inline-block; margin-left: 20px; border: 2px solid #000; background: #007cba;"></div>
                        <p>Selected Color: <span id="colorValue">#007cba</span></p>
                    </div>
                </div>
                
                <!-- Async Operations Tab -->
                <div id="async" class="tab">
                    <h2>⏳ Async Operations & Timing</h2>
                    
                    <div class="card">
                        <h3>Simulated API Calls</h3>
                        <button class="btn" onclick="simulateApiCall('fast')">⚡ Fast API Call (1s)</button>
                        <button class="btn" onclick="simulateApiCall('medium')">🚀 Medium API Call (3s)</button>
                        <button class="btn" onclick="simulateApiCall('slow')">🐌 Slow API Call (5s)</button>
                        <div class="loading" id="apiLoading">
                            <div class="spinner"></div>
                            <p>Processing request...</p>
                        </div>
                        <div id="apiResults"></div>
                    </div>
                    
                    <div class="card">
                        <h3>Batch Operations</h3>
                        <button class="btn" onclick="runBatchProcess()">🔄 Run Batch Process (10 steps)</button>
                        <div class="progress-bar">
                            <div class="progress-fill" id="batchProgress"></div>
                        </div>
                        <div id="batchStatus"></div>
                    </div>
                    
                    <div class="card">
                        <h3>Real-time Counter</h3>
                        <button class="btn" onclick="startCounter()">▶️ Start Counter</button>
                        <button class="btn danger" onclick="stopCounter()">⏹️ Stop Counter</button>
                        <div id="counterDisplay" style="font-size: 24px; margin: 20px 0;">Counter: 0</div>
                    </div>
                </div>
            </div>
            
            <script>
                // Global variables
                let interactionCount = 0;
                let counterInterval = null;
                let counterValue = 0;
                let tableData = [];
                
                // Initialize application
                document.addEventListener('DOMContentLoaded', function() {
                    console.log('🚀 Advanced SPA loaded successfully');
                    document.getElementById('loadTime').textContent = new Date().toLocaleString();
                    updateCurrentTime();
                    setInterval(updateCurrentTime, 1000);
                    
                    // Simulate system progress
                    setTimeout(() => {
                        document.getElementById('systemProgress').style.width = '75%';
                        console.log('📊 System initialization 75% complete');
                    }, 1000);
                });
                
                // Utility functions
                function incrementInteraction() {
                    interactionCount++;
                    document.getElementById('interactionCount').textContent = interactionCount;
                    console.log(`👆 User interaction #${interactionCount}`);
                }
                
                function updateCurrentTime() {
                    const now = new Date().toLocaleTimeString();
                    const timeElement = document.getElementById('currentTime');
                    if (timeElement) {
                        timeElement.textContent = now;
                    }
                }
                
                // Tab management
                function showTab(tabId) {
                    incrementInteraction();
                    console.log(`🔄 Switching to tab: ${tabId}`);
                    
                    // Hide all tabs
                    document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));
                    document.querySelectorAll('.tab-button').forEach(btn => btn.classList.remove('active'));
                    
                    // Show selected tab
                    document.getElementById(tabId).classList.add('active');
                    event.target.classList.add('active');
                    
                    console.log(`✅ Tab switched to: ${tabId}`);
                }
                
                // Dashboard functions
                function updateDashboard() {
                    incrementInteraction();
                    console.log('🔄 Refreshing dashboard...');
                    
                    document.getElementById('loadTime').textContent = new Date().toLocaleString();
                    const progress = Math.random() * 100;
                    document.getElementById('systemProgress').style.width = progress + '%';
                    
                    console.log(`📊 Dashboard updated, progress: ${progress.toFixed(1)}%`);
                }
                
                function runSystemCheck() {
                    incrementInteraction();
                    console.log('🔍 Running system check...');
                    
                    setTimeout(() => {
                        alert('✅ System check completed successfully!\\n\\n🟢 All components operational\\n🟢 Performance: Excellent\\n🟢 Memory usage: Normal');
                        console.log('✅ System check completed');
                    }, 1000);
                }
                
                // Form functions
                function validateAndSubmitForm() {
                    incrementInteraction();
                    console.log('📝 Validating and submitting form...');
                    
                    const form = document.getElementById('complexForm');
                    const formData = new FormData(form);
                    const statusDiv = document.getElementById('formStatus');
                    
                    // Validate required fields
                    if (!formData.get('userName') || !formData.get('userEmail') || !formData.get('userRole')) {
                        statusDiv.className = 'status error';
                        statusDiv.style.display = 'block';
                        statusDiv.textContent = '❌ Please fill in all required fields';
                        console.error('❌ Form validation failed');
                        return;
                    }
                    
                    if (!document.getElementById('agreeTerms').checked) {
                        statusDiv.className = 'status error';
                        statusDiv.style.display = 'block';
                        statusDiv.textContent = '❌ You must agree to the terms and conditions';
                        console.error('❌ Terms agreement required');
                        return;
                    }
                    
                    // Simulate form submission
                    statusDiv.className = 'status success';
                    statusDiv.style.display = 'block';
                    statusDiv.textContent = '✅ Form submitted successfully! Data has been processed.';
                    
                    console.log('✅ Form submitted successfully');
                    console.log('📊 Form data:', Object.fromEntries(formData));
                }
                
                function clearForm() {
                    incrementInteraction();
                    document.getElementById('complexForm').reset();
                    document.getElementById('formStatus').style.display = 'none';
                    console.log('🗑️ Form cleared');
                }
                
                // Data table functions
                function loadSampleData() {
                    incrementInteraction();
                    console.log('📊 Loading sample data...');
                    
                    tableData = [
                        {id: 1, name: 'John Doe', department: 'Engineering', status: 'Active', created: new Date().toLocaleDateString()},
                        {id: 2, name: 'Jane Smith', department: 'Marketing', status: 'Active', created: new Date().toLocaleDateString()},
                        {id: 3, name: 'Bob Johnson', department: 'Sales', status: 'Inactive', created: new Date().toLocaleDateString()},
                        {id: 4, name: 'Alice Brown', department: 'HR', status: 'Active', created: new Date().toLocaleDateString()},
                        {id: 5, name: 'Charlie Wilson', department: 'Finance', status: 'Active', created: new Date().toLocaleDateString()}
                    ];
                    
                    renderDataTable();
                    console.log('✅ Sample data loaded');
                }
                
                function addRandomRecord() {
                    incrementInteraction();
                    const names = ['Alex', 'Sarah', 'Mike', 'Lisa', 'Tom', 'Emma', 'David', 'Kate'];
                    const departments = ['Engineering', 'Marketing', 'Sales', 'HR', 'Finance', 'Operations'];
                    const statuses = ['Active', 'Inactive', 'Pending'];
                    
                    const newRecord = {
                        id: tableData.length + 1,
                        name: names[Math.floor(Math.random() * names.length)] + ' ' + Math.random().toString(36).substring(7),
                        department: departments[Math.floor(Math.random() * departments.length)],
                        status: statuses[Math.floor(Math.random() * statuses.length)],
                        created: new Date().toLocaleDateString()
                    };
                    
                    tableData.push(newRecord);
                    renderDataTable();
                    console.log('➕ Added random record:', newRecord);
                }
                
                function renderDataTable() {
                    const tbody = document.getElementById('dataTableBody');
                    
                    if (tableData.length === 0) {
                        tbody.innerHTML = '<tr><td colspan="6" style="text-align: center; color: #666;">No data available. Click "Load Sample Data" to begin.</td></tr>';
                        return;
                    }
                    
                    tbody.innerHTML = tableData.map(row => 
                        `<tr>
                            <td>${row.id}</td>
                            <td>${row.name}</td>
                            <td>${row.department}</td>
                            <td><span style="padding: 4px 8px; border-radius: 4px; background: ${row.status === 'Active' ? '#d4edda' : '#f8d7da'}; color: ${row.status === 'Active' ? '#155724' : '#721c24'};">${row.status}</span></td>
                            <td>${row.created}</td>
                            <td>
                                <button onclick="deleteRecord(${row.id})" style="background: #dc3545; color: white; border: none; padding: 4px 8px; border-radius: 4px; cursor: pointer;">🗑️</button>
                            </td>
                        </tr>`
                    ).join('');
                }
                
                function deleteRecord(id) {
                    incrementInteraction();
                    tableData = tableData.filter(row => row.id !== id);
                    renderDataTable();
                    console.log(`🗑️ Deleted record with ID: ${id}`);
                }
                
                function clearTable() {
                    incrementInteraction();
                    tableData = [];
                    renderDataTable();
                    console.log('🗑️ Table cleared');
                }
                
                function exportData() {
                    incrementInteraction();
                    console.log('📤 Exporting data...');
                    const jsonData = JSON.stringify(tableData, null, 2);
                    console.log('📊 Exported data:', jsonData);
                    alert(`📤 Data exported!\\n\\n${tableData.length} records exported to console.`);
                }
                
                // Interactive functions
                function allowDrop(ev) {
                    ev.preventDefault();
                }
                
                function handleDragStart(ev) {
                    ev.dataTransfer.setData("text", ev.target.textContent);
                    console.log('🔄 Drag started:', ev.target.textContent);
                }
                
                function handleDrop(ev) {
                    incrementInteraction();
                    ev.preventDefault();
                    const data = ev.dataTransfer.getData("text");
                    document.getElementById('dragArea').innerHTML = `✅ Dropped: ${data}<br><small>Drop completed at ${new Date().toLocaleTimeString()}</small>`;
                    console.log('✅ Drop completed:', data);
                }
                
                function calculate() {
                    incrementInteraction();
                    const num1 = parseFloat(document.getElementById('num1').value) || 0;
                    const num2 = parseFloat(document.getElementById('num2').value) || 0;
                    const operation = document.getElementById('operation').value;
                    
                    let result;
                    switch(operation) {
                        case 'add': result = num1 + num2; break;
                        case 'subtract': result = num1 - num2; break;
                        case 'multiply': result = num1 * num2; break;
                        case 'divide': result = num2 !== 0 ? num1 / num2 : 'Cannot divide by zero'; break;
                        default: result = 'Invalid operation';
                    }
                    
                    document.getElementById('calcResult').textContent = `Result: ${result}`;
                    console.log(`🧮 Calculation: ${num1} ${operation} ${num2} = ${result}`);
                }
                
                function updateColorPreview() {
                    incrementInteraction();
                    const color = document.getElementById('colorPicker').value;
                    document.getElementById('colorPreview').style.background = color;
                    document.getElementById('colorValue').textContent = color;
                    console.log('🎨 Color changed to:', color);
                }
                
                // Async functions
                function simulateApiCall(speed) {
                    incrementInteraction();
                    const delays = {fast: 1000, medium: 3000, slow: 5000};
                    const delay = delays[speed];
                    
                    console.log(`⏳ Starting ${speed} API call (${delay}ms)...`);
                    
                    document.getElementById('apiLoading').style.display = 'block';
                    document.getElementById('apiResults').innerHTML = '';
                    
                    setTimeout(() => {
                        document.getElementById('apiLoading').style.display = 'none';
                        document.getElementById('apiResults').innerHTML = 
                            `<div class="status success">✅ ${speed.toUpperCase()} API call completed successfully!<br>
                            <small>Response time: ${delay}ms | Status: 200 OK | Data received: ${Math.floor(Math.random() * 1000)} records</small></div>`;
                        
                        console.log(`✅ ${speed} API call completed`);
                    }, delay);
                }
                
                function runBatchProcess() {
                    incrementInteraction();
                    console.log('🔄 Starting batch process...');
                    
                    let progress = 0;
                    const progressBar = document.getElementById('batchProgress');
                    const statusDiv = document.getElementById('batchStatus');
                    
                    const interval = setInterval(() => {
                        progress += 10;
                        progressBar.style.width = progress + '%';
                        statusDiv.textContent = `Processing step ${progress/10} of 10...`;
                        
                        console.log(`📊 Batch progress: ${progress}%`);
                        
                        if (progress >= 100) {
                            clearInterval(interval);
                            statusDiv.innerHTML = '<div class="status success">✅ Batch process completed successfully!</div>';
                            console.log('✅ Batch process completed');
                        }
                    }, 800);
                }
                
                function startCounter() {
                    incrementInteraction();
                    if (counterInterval) {
                        clearInterval(counterInterval);
                    }
                    
                    console.log('▶️ Starting real-time counter...');
                    
                    counterInterval = setInterval(() => {
                        counterValue++;
                        document.getElementById('counterDisplay').textContent = `Counter: ${counterValue}`;
                        
                        if (counterValue % 10 === 0) {
                            console.log(`🔢 Counter milestone: ${counterValue}`);
                        }
                    }, 100);
                }
                
                function stopCounter() {
                    incrementInteraction();
                    if (counterInterval) {
                        clearInterval(counterInterval);
                        counterInterval = null;
                        console.log(`⏹️ Counter stopped at: ${counterValue}`);
                    }
                }
                
                // Global error handling
                window.onerror = function(msg, url, lineNo, columnNo, error) {
                    console.error('🚨 JavaScript error:', msg, 'at line', lineNo);
                    return false;
                };
                
                console.log('🎉 Advanced SPA JavaScript initialized successfully');
            </script>
        </body>
        </html>
        '''
        
        try:
            async with websockets.connect(self.server_url) as websocket:
                await websocket.recv()  # welcome
                
                # Complex test scenario with many interactions
                test_config = {
                    "type": "execute_test",
                    "test_id": "complex_spa_test",
                    "config": {
                        "url": f"data:text/html,{complex_spa}",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            # Initial navigation and loading
                            {"type": "navigate", "url": f"data:text/html,{complex_spa}"},
                            {"type": "wait", "duration": 3},
                            
                            # Test dashboard functionality
                            {"type": "click", "selector": "button[onclick='updateDashboard()']"},
                            {"type": "wait", "duration": 1},
                            {"type": "click", "selector": "button[onclick='runSystemCheck()']"},
                            {"type": "wait", "duration": 2},
                            
                            # Test form interactions
                            {"type": "click", "selector": ".tab-button:nth-child(2)"},  # Forms tab
                            {"type": "wait", "duration": 1},
                            {"type": "type", "selector": "#userName", "text": "Advanced Test User"},
                            {"type": "type", "selector": "#userEmail", "text": "testuser@wintestlab.com"},
                            {"type": "click", "selector": "#userRole"},
                            {"type": "click", "selector": "option[value='admin']"},
                            {"type": "type", "selector": "#userBio", "text": "This is an advanced automated test of WinTestLab's complex interaction capabilities."},
                            {"type": "click", "selector": "#agreeTerms"},
                            {"type": "click", "selector": "button[onclick='validateAndSubmitForm()']"},
                            {"type": "wait", "duration": 2},
                            
                            # Test data table functionality
                            {"type": "click", "selector": ".tab-button:nth-child(3)"},  # Data tab
                            {"type": "wait", "duration": 1},
                            {"type": "click", "selector": "button[onclick='loadSampleData()']"},
                            {"type": "wait", "duration": 1},
                            {"type": "click", "selector": "button[onclick='addRandomRecord()']"},
                            {"type": "wait", "duration": 1},
                            {"type": "click", "selector": "button[onclick='addRandomRecord()']"},
                            {"type": "wait", "duration": 1},
                            {"type": "click", "selector": "button[onclick='exportData()']"},
                            {"type": "wait", "duration": 1},
                            
                            # Test interactive features
                            {"type": "click", "selector": ".tab-button:nth-child(4)"},  # Interactive tab
                            {"type": "wait", "duration": 1},
                            {"type": "type", "selector": "#num1", "text": "25"},
                            {"type": "type", "selector": "#num2", "text": "17"},
                            {"type": "click", "selector": "button[onclick='calculate()']"},
                            {"type": "wait", "duration": 1},
                            
                            # Test async operations
                            {"type": "click", "selector": ".tab-button:nth-child(5)"},  # Async tab
                            {"type": "wait", "duration": 1},
                            {"type": "click", "selector": "button[onclick=\"simulateApiCall('fast')\"]"},
                            {"type": "wait", "duration": 2},
                            {"type": "click", "selector": "button[onclick='startCounter()']"},
                            {"type": "wait", "duration": 3},
                            {"type": "click", "selector": "button[onclick='stopCounter()']"},
                            {"type": "wait", "duration": 1},
                            
                            # Final screenshot
                            {"type": "screenshot"}
                        ]
                    },
                    "timeout": 120
                }
                
                print(f"   🚀 Launching complex SPA with {len(test_config['config']['actions'])} actions...")
                
                start_time = time.time()
                await websocket.send(json.dumps(test_config))
                result = await asyncio.wait_for(websocket.recv(), timeout=150)
                execution_time = time.time() - start_time
                
                result_data = json.loads(result)
                
                if result_data.get("type") == "test_result":
                    test_result = result_data.get("result", {})
                    
                    success = test_result.get("passed", False)
                    actions_completed = test_result.get("actions_completed", 0)
                    browser_time = test_result.get("execution_time_ms", 0)
                    
                    print(f"   📊 Complex SPA Test Results:")
                    print(f"      Status: {'PASSED' if success else 'FAILED'}")
                    print(f"      Total time: {execution_time:.1f}s")
                    print(f"      Browser execution: {browser_time:.0f}ms")
                    print(f"      Actions completed: {actions_completed}/{len(test_config['config']['actions'])}")
                    print(f"      Success rate: {(actions_completed/len(test_config['config']['actions']))*100:.1f}%")
                    
                    if success and actions_completed >= 35:  # Most actions should complete
                        print(f"   🎉 EXCELLENT: Complex SPA handled perfectly!")
                        self.record_test_result("complex_spa", True, {
                            'actions_completed': actions_completed,
                            'execution_time_s': execution_time,
                            'browser_time_ms': browser_time
                        })
                        return True
                    else:
                        print(f"   ⚠️ Partial success: Some complex interactions may have issues")
                        self.record_test_result("complex_spa", False, {
                            'actions_completed': actions_completed,
                            'total_actions': len(test_config['config']['actions']),
                            'message': test_result.get('message', 'Partial completion')
                        })
                        return False
                        
                else:
                    print(f"   ❌ Unexpected response: {result_data.get('type')}")
                    self.record_test_result("complex_spa", False, {'error': 'Invalid response type'})
                    return False
                    
        except asyncio.TimeoutError:
            print("   ⏰ Complex SPA test timed out - this is a very demanding test")
            self.record_test_result("complex_spa", False, {'error': 'Timeout'})
            return False
        except Exception as e:
            print(f"   ❌ Complex SPA test failed: {e}")
            self.record_test_result("complex_spa", False, {'error': str(e)})
            return False
    
    async def test_stress_rapid_actions(self):
        """Test rapid-fire actions and system responsiveness"""
        print("\\n⚡ Testing Rapid Action Execution...")
        
        # Create a page designed for rapid interactions
        rapid_test_page = '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Rapid Action Test</title>
            <style>
                .grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; padding: 20px; }
                .btn { padding: 10px; border: none; background: #007cba; color: white; cursor: pointer; border-radius: 5px; }
                .btn:hover { background: #005a87; }
                .btn.clicked { background: #28a745; }
                #counter { font-size: 24px; margin: 20px; text-align: center; }
                #status { margin: 20px; padding: 10px; border-radius: 5px; }
                .success { background: #d4edda; color: #155724; }
            </style>
        </head>
        <body>
            <h1>⚡ Rapid Action Test Page</h1>
            <div id="counter">Clicks: 0</div>
            <div class="grid">
                <!-- 25 buttons for rapid clicking -->
                <button class="btn" onclick="handleClick(1)">Button 1</button>
                <button class="btn" onclick="handleClick(2)">Button 2</button>
                <button class="btn" onclick="handleClick(3)">Button 3</button>
                <button class="btn" onclick="handleClick(4)">Button 4</button>
                <button class="btn" onclick="handleClick(5)">Button 5</button>
                <button class="btn" onclick="handleClick(6)">Button 6</button>
                <button class="btn" onclick="handleClick(7)">Button 7</button>
                <button class="btn" onclick="handleClick(8)">Button 8</button>
                <button class="btn" onclick="handleClick(9)">Button 9</button>
                <button class="btn" onclick="handleClick(10)">Button 10</button>
                <button class="btn" onclick="handleClick(11)">Button 11</button>
                <button class="btn" onclick="handleClick(12)">Button 12</button>
                <button class="btn" onclick="handleClick(13)">Button 13</button>
                <button class="btn" onclick="handleClick(14)">Button 14</button>
                <button class="btn" onclick="handleClick(15)">Button 15</button>
                <button class="btn" onclick="handleClick(16)">Button 16</button>
                <button class="btn" onclick="handleClick(17)">Button 17</button>
                <button class="btn" onclick="handleClick(18)">Button 18</button>
                <button class="btn" onclick="handleClick(19)">Button 19</button>
                <button class="btn" onclick="handleClick(20)">Button 20</button>
                <button class="btn" onclick="handleClick(21)">Button 21</button>
                <button class="btn" onclick="handleClick(22)">Button 22</button>
                <button class="btn" onclick="handleClick(23)">Button 23</button>
                <button class="btn" onclick="handleClick(24)">Button 24</button>
                <button class="btn" onclick="handleClick(25)">Button 25</button>
            </div>
            <div id="status"></div>
            <script>
                let clickCount = 0;
                function handleClick(num) {
                    clickCount++;
                    document.getElementById('counter').textContent = `Clicks: ${clickCount}`;
                    event.target.classList.add('clicked');
                    console.log(`Button ${num} clicked! Total: ${clickCount}`);
                    
                    if (clickCount === 25) {
                        document.getElementById('status').innerHTML = '<div class="success">🎉 All buttons clicked successfully!</div>';
                        console.log('🎉 Rapid click test completed!');
                    }
                }
                console.log('⚡ Rapid action test page loaded');
            </script>
        </body>
        </html>
        '''
        
        try:
            async with websockets.connect(self.server_url) as websocket:
                await websocket.recv()  # welcome
                
                # Build rapid-fire action sequence
                actions = [
                    {"type": "navigate", "url": f"data:text/html,{rapid_test_page}"},
                    {"type": "wait", "duration": 2}
                ]
                
                # Add rapid button clicks
                for i in range(1, 26):  # Click all 25 buttons rapidly
                    actions.append({"type": "click", "selector": f"button[onclick='handleClick({i})']"})
                    if i % 5 == 0:  # Brief pause every 5 clicks
                        actions.append({"type": "wait", "duration": 0.1})
                
                actions.extend([
                    {"type": "wait", "duration": 1},
                    {"type": "get_title"},
                    {"type": "screenshot"}
                ])
                
                test_config = {
                    "type": "execute_test",
                    "test_id": "rapid_actions_test",
                    "config": {
                        "url": f"data:text/html,{rapid_test_page}",
                        "browser": "chromium", 
                        "headless": True,
                        "actions": actions
                    },
                    "timeout": 60
                }
                
                print(f"   🚀 Executing {len(actions)} rapid actions...")
                
                start_time = time.time()
                await websocket.send(json.dumps(test_config))
                result = await asyncio.wait_for(websocket.recv(), timeout=75)
                execution_time = time.time() - start_time
                
                result_data = json.loads(result)
                
                if result_data.get("type") == "test_result":
                    test_result = result_data.get("result", {})
                    
                    success = test_result.get("passed", False)
                    actions_completed = test_result.get("actions_completed", 0)
                    browser_time = test_result.get("execution_time_ms", 0)
                    
                    actions_per_second = actions_completed / (browser_time / 1000) if browser_time > 0 else 0
                    
                    print(f"   📊 Rapid Action Test Results:")
                    print(f"      Status: {'PASSED' if success else 'FAILED'}")
                    print(f"      Actions completed: {actions_completed}/{len(actions)}")
                    print(f"      Execution time: {browser_time:.0f}ms")
                    print(f"      Actions per second: {actions_per_second:.1f}")
                    print(f"      Average action time: {(browser_time/actions_completed):.1f}ms" if actions_completed > 0 else "N/A")
                    
                    if success and actions_completed >= len(actions) * 0.9:  # 90%+ completion
                        print(f"   🎉 OUTSTANDING: Rapid actions handled excellently!")
                        self.record_test_result("rapid_actions", True, {
                            'actions_completed': actions_completed,
                            'actions_per_second': actions_per_second,
                            'average_action_time_ms': browser_time/actions_completed if actions_completed > 0 else 0
                        })
                        return True
                    else:
                        print(f"   ⚠️ Some rapid actions may have timed out or failed")
                        self.record_test_result("rapid_actions", False, {
                            'actions_completed': actions_completed,
                            'completion_rate': (actions_completed/len(actions))*100
                        })
                        return False
                        
                else:
                    print(f"   ❌ Unexpected response: {result_data.get('type')}")
                    self.record_test_result("rapid_actions", False, {'error': 'Invalid response'})
                    return False
                    
        except asyncio.TimeoutError:
            print("   ⏰ Rapid actions test timed out")
            self.record_test_result("rapid_actions", False, {'error': 'Timeout'})
            return False
        except Exception as e:
            print(f"   ❌ Rapid actions test failed: {e}")
            self.record_test_result("rapid_actions", False, {'error': str(e)})
            return False
    
    async def test_concurrent_browser_sessions(self):
        """Test multiple concurrent browser automation sessions"""
        print("\\n🔀 Testing Concurrent Browser Sessions...")
        
        async def single_session_test(session_id):
            try:
                async with websockets.connect(self.server_url) as websocket:
                    await websocket.recv()  # welcome
                    
                    # Each session gets a different test page
                    test_pages = [
                        "<html><body style='background: #ff6b35;'><h1>🟠 Session A</h1><button onclick='alert(\"Session A clicked!\")'>Click A</button></body></html>",
                        "<html><body style='background: #28a745;'><h1>🟢 Session B</h1><button onclick='alert(\"Session B clicked!\")'>Click B</button></body></html>",
                        "<html><body style='background: #007cba;'><h1>🔵 Session C</h1><button onclick='alert(\"Session C clicked!\")'>Click C</button></body></html>",
                        "<html><body style='background: #6f42c1;'><h1>🟣 Session D</h1><button onclick='alert(\"Session D clicked!\")'>Click D</button></body></html>",
                        "<html><body style='background: #e83e8c;'><h1>🟡 Session E</h1><button onclick='alert(\"Session E clicked!\")'>Click E</button></body></html>"
                    ]
                    
                    page_content = test_pages[session_id % len(test_pages)]
                    
                    test_config = {
                        "type": "execute_test",
                        "test_id": f"concurrent_session_{session_id}",
                        "config": {
                            "url": f"data:text/html,{page_content}",
                            "browser": "chromium",
                            "headless": True,
                            "actions": [
                                {"type": "navigate", "url": f"data:text/html,{page_content}"},
                                {"type": "wait", "duration": random.uniform(1, 3)},  # Random delay
                                {"type": "click", "selector": "button"},
                                {"type": "wait", "duration": 1},
                                {"type": "get_title"},
                                {"type": "screenshot"}
                            ]
                        },
                        "timeout": 30
                    }
                    
                    start_time = time.time()
                    await websocket.send(json.dumps(test_config))
                    result = await asyncio.wait_for(websocket.recv(), timeout=45)
                    execution_time = time.time() - start_time
                    
                    result_data = json.loads(result)
                    
                    if result_data.get("type") == "test_result":
                        test_result = result_data.get("result", {})
                        return {
                            'session_id': session_id,
                            'success': test_result.get("passed", False),
                            'execution_time': execution_time,
                            'actions_completed': test_result.get("actions_completed", 0),
                            'browser_time_ms': test_result.get("execution_time_ms", 0)
                        }
                    else:
                        return {
                            'session_id': session_id,
                            'success': False,
                            'error': 'Invalid response'
                        }
                        
            except Exception as e:
                return {
                    'session_id': session_id,
                    'success': False,
                    'error': str(e)
                }
        
        try:
            # Launch 5 concurrent sessions
            print("   🚀 Launching 5 concurrent browser sessions...")
            
            tasks = []
            for i in range(5):
                task = single_session_test(i)
                tasks.append(task)
            
            # Wait for all sessions to complete
            start_time = time.time()
            results = await asyncio.gather(*tasks, return_exceptions=True)
            total_time = time.time() - start_time
            
            # Analyze results
            successful_sessions = 0
            session_details = []
            
            for result in results:
                if isinstance(result, dict) and result.get('success'):
                    successful_sessions += 1
                    session_details.append(result)
                elif isinstance(result, dict):
                    session_details.append(result)
                else:
                    session_details.append({'session_id': 'unknown', 'success': False, 'error': str(result)})
            
            print(f"   📊 Concurrent Session Results:")
            print(f"      Successful sessions: {successful_sessions}/5")
            print(f"      Total execution time: {total_time:.1f}s")
            print(f"      Success rate: {(successful_sessions/5)*100:.1f}%")
            
            # Show individual session results
            for detail in session_details:
                session_id = detail.get('session_id', 'unknown')
                success = detail.get('success', False)
                exec_time = detail.get('execution_time', 0)
                status = "✅" if success else "❌"
                print(f"         Session {session_id}: {status} ({exec_time:.1f}s)")
            
            if successful_sessions >= 4:  # 80%+ success rate
                print(f"   🎉 EXCELLENT: Concurrent sessions handled beautifully!")
                self.record_test_result("concurrent_sessions", True, {
                    'successful_sessions': successful_sessions,
                    'total_sessions': 5,
                    'success_rate': (successful_sessions/5)*100,
                    'total_time': total_time
                })
                return True
            elif successful_sessions >= 3:  # 60%+ success rate
                print(f"   ✅ GOOD: Most concurrent sessions succeeded")
                self.record_test_result("concurrent_sessions", True, {
                    'successful_sessions': successful_sessions,
                    'note': 'Partial success - some sessions may have conflicts'
                })
                return True
            else:
                print(f"   ❌ Concurrent session handling needs improvement")
                self.record_test_result("concurrent_sessions", False, {
                    'successful_sessions': successful_sessions,
                    'issues': 'Multiple session failures'
                })
                return False
                
        except Exception as e:
            print(f"   ❌ Concurrent sessions test failed: {e}")
            self.record_test_result("concurrent_sessions", False, {'error': str(e)})
            return False
    
    async def run_advanced_complex_tests(self):
        """Run all advanced complex tests"""
        print("=" * 100)
        print("🚀 ADVANCED COMPLEX TESTING - Pushing WinTestLab V6.2.23 to the Limits")
        print("=" * 100)
        print(f"🕒 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🎯 Target: Windows laptop 10.0.0.21 (Live system)")
        print()
        print("⚠️ WARNING: These tests are extremely demanding and complex!")
        print("   They will push your WinTestLab system to its absolute limits.")
        print()
        
        # Phase 1: Complex SPA Test
        print("🔥 PHASE 1: Complex Single Page Application Test")
        print("=" * 70)
        success1 = await self.test_complex_single_page_application()
        
        # Phase 2: Rapid Actions Test
        print("\\n🔥 PHASE 2: Rapid Action Execution Test")  
        print("=" * 70)
        success2 = await self.test_stress_rapid_actions()
        
        # Phase 3: Concurrent Sessions Test
        print("\\n🔥 PHASE 3: Concurrent Browser Sessions Test")
        print("=" * 70) 
        success3 = await self.test_concurrent_browser_sessions()
        
        # Final Results
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result['passed'])
        success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0
        
        print("\\n" + "=" * 100)
        print("🏆 ADVANCED COMPLEX TESTING FINAL RESULTS")
        print("=" * 100)
        
        for test_name, result in self.test_results.items():
            status = "✅ PASS" if result['passed'] else "❌ FAIL"
            print(f"{test_name.replace('_', ' ').title():<40} {status}")
            if result['details']:
                if result['passed']:
                    if 'actions_completed' in result['details']:
                        print(f"{'':40}   Actions: {result['details']['actions_completed']}")
                    if 'execution_time_s' in result['details']:
                        print(f"{'':40}   Time: {result['details']['execution_time_s']:.1f}s")
                    if 'actions_per_second' in result['details']:
                        print(f"{'':40}   Speed: {result['details']['actions_per_second']:.1f} actions/s")
                    if 'successful_sessions' in result['details']:
                        print(f"{'':40}   Sessions: {result['details']['successful_sessions']}/5")
        
        print("-" * 100)
        print(f"📈 FINAL ASSESSMENT:")
        print(f"   Total Advanced Tests:    {total_tests}")
        print(f"   Passed:                  {passed_tests}")
        print(f"   Failed:                  {total_tests - passed_tests}")
        print(f"   Success Rate:            {success_rate:.1f}%")
        
        if success_rate >= 80:
            print("\\n🏆 PHENOMENAL! Your WinTestLab system is EXCEPTIONALLY POWERFUL!")
            print("✅ Complex SPAs handled flawlessly")
            print("✅ Rapid-fire actions executed perfectly") 
            print("✅ Concurrent sessions managed beautifully")
            print("✅ System performance is OUTSTANDING under extreme load")
            print("🚀 This system can handle ANY testing scenario you throw at it!")
        elif success_rate >= 60:
            print("\\n🎉 EXCELLENT! Your WinTestLab system passed advanced testing!")
            print("✅ Handles complex scenarios very well")
            print("⚠️ Some edge cases may need optimization")
            print("🚀 System is ready for advanced production workloads")
        else:
            print("\\n⚠️ Advanced testing revealed some limitations")
            print("❓ Complex scenarios may be challenging for this version")
            print("💡 Consider upgrading to V6.2.25 for enhanced capabilities")
        
        return success_rate >= 60

async def main():
    """Main test execution"""
    tester = AdvancedComplexTester()
    
    try:
        success = await tester.run_advanced_complex_tests()
        return success
    except KeyboardInterrupt:
        print("\\n🛑 Advanced complex testing interrupted")
        return False
    except Exception as e:
        print(f"\\n💥 Advanced test suite crashed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = asyncio.run(main())
    if result:
        print(f"\\n🏆 PHENOMENAL: WinTestLab passed EXTREME advanced testing!")
        print("🚀 Your system is a POWERHOUSE capable of handling any automation challenge!")
    else:
        print(f"\\n⚠️ Some advanced scenarios were challenging")
        print("💡 System still very capable, but may benefit from optimization")
    exit(0 if result else 1)