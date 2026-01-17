const WebSocket = require('ws');
const http = require('http');
const { exec } = require('child_process');

class QAAgentEnhancedRecovery {
    constructor(agentId = 'qa-agent_002', wsUrl = 'ws://localhost:8080') {
        this.agentId = agentId;
        this.wsUrl = wsUrl;
        this.ws = null;
        this.heartbeatInterval = null;
        this.pollInterval = null;
        this.chatMonitorInterval = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = -1; // Infinite retries
        this.reconnectDelay = 5000;
        this.lastHeartbeat = Date.now();
        this.isProcessingTest = false;
        this.lastChatMessageId = 0;
        
        // Auto-recovery settings
        this.heartbeatTimeout = 60000; // 1 minute without heartbeat = dead
        this.pollDelay = 30000; // Check for tests every 30 seconds when disconnected
        this.chatCheckDelay = 15000; // Check chat messages every 15 seconds
        this.testCheckInterval = null;
    }

    connect() {
        console.log(`🔌 [${new Date().toISOString()}] Attempting WebSocket connection...`);
        
        this.ws = new WebSocket(this.wsUrl);
        
        this.ws.on('open', () => {
            console.log('✅ Connected to planner interface');
            this.reconnectAttempts = 0;
            this.registerAgent();
            this.startHeartbeat();
            this.stopPolling(); // Stop HTTP polling when WebSocket is connected
        });
        
        this.ws.on('message', async (data) => {
            try {
                const message = JSON.parse(data);
                await this.handleMessage(message);
            } catch (error) {
                console.error('❌ Error parsing message:', error);
            }
        });
        
        this.ws.on('error', (error) => {
            console.error('❌ WebSocket error:', error.message);
        });
        
        this.ws.on('close', () => {
            console.log('🔌 WebSocket disconnected');
            this.cleanup();
            this.startPolling(); // Start HTTP polling as fallback
            this.scheduleReconnect();
        });
    }

    async handleMessage(message) {
        // Handle test execution requests
        if (message.type === 'test_execution_request' || 
            (message.type === 'test_assignment' && message.agent_id === this.agentId)) {
            console.log('📋 Received test execution request:', message.test_id);
            await this.executeTest(message.test_id);
        }
        
        // Handle direct messages
        if (message.type === 'chat_message') {
            console.log('💬 Received chat message:', message.content);
            // Update last message ID if provided
            if (message.id) {
                this.lastChatMessageId = Math.max(this.lastChatMessageId, message.id);
            }
            
            // Parse for test instructions
            if (message.content?.includes(`@${this.agentId}`)) {
                await this.handleChatCommand(message);
            }
        }
    }

    async handleChatCommand(message) {
        const content = message.content.toLowerCase();
        
        // Check for test execution commands
        if (content.includes('execute') || content.includes('run') || content.includes('test')) {
            console.log('📋 Processing test command from chat');
            
            // Extract test name or check queue
            if (content.includes('immediately')) {
                await this.checkForPendingTests();
            }
        }
        
        // Check for status requests
        if (content.includes('status')) {
            this.sendChatMessage(`Status: ${this.isProcessingTest ? 'Processing test' : 'Idle and ready'}`);
        }
    }

    async checkChatMessages() {
        try {
            const response = await this.httpGet(`http://localhost:8000/api/chat/messages?limit=10`);
            
            if (response && response.messages) {
                const newMessages = response.messages.filter(msg => {
                    // Only process messages newer than our last seen ID
                    return msg.id > this.lastChatMessageId && 
                           msg.content.includes(`@${this.agentId}`);
                });
                
                for (const msg of newMessages) {
                    console.log(`📨 New chat message from ${msg.sender}: ${msg.content.substring(0, 100)}...`);
                    this.lastChatMessageId = msg.id;
                    
                    // Process the message
                    await this.handleChatCommand(msg);
                    
                    // Check if it mentions tests
                    if (msg.content.toLowerCase().includes('test') || 
                        msg.content.toLowerCase().includes('assigned') ||
                        msg.content.toLowerCase().includes('critical') ||
                        msg.content.toLowerCase().includes('priority')) {
                        console.log('🚨 Test-related message detected, checking test queue...');
                        await this.checkForPendingTests();
                    }
                }
            }
        } catch (error) {
            console.error('Error checking chat messages:', error.message);
        }
    }

    async sendChatMessage(content) {
        const data = JSON.stringify({
            sender: this.agentId,
            content: content,
            message_type: 'agent',
            project_id: 1
        });
        
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            // Send via WebSocket
            this.ws.send(JSON.stringify({
                type: 'chat_message',
                sender: this.agentId,
                message: content,
                message_type: 'agent'
            }));
        } else {
            // Fallback to HTTP if WebSocket is down
            await this.httpPost('http://localhost:8000/api/chat/messages', data);
        }
    }

    async httpGet(url) {
        return new Promise((resolve) => {
            http.get(url, (res) => {
                let data = '';
                res.on('data', chunk => data += chunk);
                res.on('end', () => {
                    try {
                        resolve(JSON.parse(data));
                    } catch (error) {
                        resolve(null);
                    }
                });
            }).on('error', () => resolve(null));
        });
    }

    async httpPost(url, data) {
        return new Promise((resolve) => {
            const urlObj = new URL(url);
            const options = {
                hostname: urlObj.hostname,
                port: urlObj.port,
                path: urlObj.pathname,
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Content-Length': Buffer.byteLength(data)
                }
            };
            
            const req = http.request(options, (res) => {
                res.on('data', () => {});
                res.on('end', () => resolve());
            });
            req.on('error', () => resolve());
            req.write(data);
            req.end();
        });
    }

    async executeTest(testId) {
        if (this.isProcessingTest) {
            console.log('⚠️ Already processing a test, queuing:', testId);
            return;
        }
        
        this.isProcessingTest = true;
        console.log(`🧪 Executing test: ${testId}`);
        
        // Notify via chat
        await this.sendChatMessage(`Starting execution of test: ${testId}`);
        
        try {
            // Get test details
            const testDetails = await this.getTestDetails(testId);
            if (!testDetails) {
                console.error('❌ Could not get test details for:', testId);
                await this.sendChatMessage(`ERROR: Could not find test details for ${testId}`);
                return;
            }
            
            // Update status to "running"
            await this.updateTestStatus(testId, 'running');
            
            // Execute the test command
            const result = await this.runTestCommand(testDetails.config.test_command);
            
            // Test execution is handled by the test script itself
            console.log('✅ Test execution completed');
            await this.sendChatMessage(`Completed test: ${testDetails.test_name}. Check dashboard for results.`);
            
        } catch (error) {
            console.error('❌ Test execution failed:', error);
            await this.updateTestStatus(testId, 'failed', error.message);
            await this.sendChatMessage(`ERROR executing test ${testId}: ${error.message}`);
        } finally {
            this.isProcessingTest = false;
            // Check for more tests
            await this.checkForPendingTests();
        }
    }

    async runTestCommand(command) {
        return new Promise((resolve, reject) => {
            console.log(`🚀 Running: ${command}`);
            
            const testProcess = exec(command, {
                cwd: '/home/nicktrevean/roadmap-app/planner-interface',
                maxBuffer: 10 * 1024 * 1024 // 10MB buffer
            }, (error, stdout, stderr) => {
                if (error) {
                    console.error('Test execution error:', error);
                    reject(error);
                    return;
                }
                console.log('Test output:', stdout);
                if (stderr) console.error('Test stderr:', stderr);
                resolve({ stdout, stderr });
            });
            
            // Kill test after timeout
            setTimeout(() => {
                testProcess.kill('SIGTERM');
            }, 120000); // 2 minute timeout
        });
    }

    async getTestDetails(testId) {
        const response = await this.httpGet('http://localhost:8000/api/test-pipeline');
        if (response) {
            return response.find(t => t.id === testId);
        }
        return null;
    }

    async updateTestStatus(testId, status, error = null) {
        const data = JSON.stringify({
            test_id: testId,
            status: status,
            error: error
        });
        
        await this.httpPost('http://localhost:8000/api/test-pipeline/update', data);
    }

    async checkForPendingTests() {
        const response = await this.httpGet('http://localhost:8000/api/test-pipeline');
        
        if (response) {
            const myTests = response.filter(t => 
                t.assigned_to === this.agentId && 
                (t.status === 'queued' || t.status === 'pending')
            );
            
            if (myTests.length > 0) {
                console.log(`📋 Found ${myTests.length} pending tests`);
                // Sort by priority (critical > high > medium > low)
                const priorityOrder = { critical: 0, high: 1, medium: 2, low: 3 };
                myTests.sort((a, b) => 
                    (priorityOrder[a.priority] || 99) - (priorityOrder[b.priority] || 99)
                );
                
                // Execute the highest priority test
                await this.executeTest(myTests[0].id);
            } else {
                console.log('✅ No pending tests in queue');
            }
        }
    }

    startPolling() {
        if (this.pollInterval) return;
        
        console.log('🔄 Starting HTTP polling fallback...');
        
        // Check immediately
        this.checkForPendingTests();
        
        // Then check periodically
        this.pollInterval = setInterval(() => {
            console.log(`🔍 [${new Date().toISOString()}] Polling for pending tests...`);
            this.checkForPendingTests();
        }, this.pollDelay);
    }

    stopPolling() {
        if (this.pollInterval) {
            clearInterval(this.pollInterval);
            this.pollInterval = null;
            console.log('🛑 Stopped HTTP polling');
        }
    }

    startChatMonitoring() {
        console.log('💬 Starting chat message monitoring...');
        
        // Get initial chat message ID
        this.httpGet('http://localhost:8000/api/chat/messages?limit=1').then(response => {
            if (response && response.messages && response.messages.length > 0) {
                this.lastChatMessageId = response.messages[0].id;
                console.log(`📝 Starting from chat message ID: ${this.lastChatMessageId}`);
            }
        });
        
        // Check immediately
        this.checkChatMessages();
        
        // Then check periodically
        this.chatMonitorInterval = setInterval(() => {
            this.checkChatMessages();
        }, this.chatCheckDelay);
    }

    stopChatMonitoring() {
        if (this.chatMonitorInterval) {
            clearInterval(this.chatMonitorInterval);
            this.chatMonitorInterval = null;
            console.log('🛑 Stopped chat monitoring');
        }
    }

    registerAgent() {
        this.sendMessage({
            type: 'agent_status',
            agent: this.agentId,
            status: 'connected',
            current_task: 'Ready for test execution',
            progress: 0,
            eta: '--',
            blockers: [],
            capabilities: ['ui_test', 'api_test', 'integration_test']
        });
    }

    sendMessage(message) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify(message));
            return true;
        }
        return false;
    }

    startHeartbeat() {
        if (this.heartbeatInterval) {
            clearInterval(this.heartbeatInterval);
        }
        
        this.heartbeatInterval = setInterval(() => {
            const sent = this.sendMessage({
                type: 'heartbeat',
                agent: this.agentId,
                timestamp: Date.now()
            });
            
            if (sent) {
                this.lastHeartbeat = Date.now();
                console.log('💓 Heartbeat sent');
            } else {
                console.log('💔 Heartbeat failed');
            }
        }, 30000); // Every 30 seconds
        
        // Monitor heartbeat health
        this.startHeartbeatMonitor();
    }

    startHeartbeatMonitor() {
        setInterval(() => {
            const timeSinceLastHeartbeat = Date.now() - this.lastHeartbeat;
            if (timeSinceLastHeartbeat > this.heartbeatTimeout) {
                console.error('☠️ Heartbeat timeout detected! Force reconnecting...');
                this.cleanup();
                this.connect();
            }
        }, 10000); // Check every 10 seconds
    }

    cleanup() {
        if (this.heartbeatInterval) {
            clearInterval(this.heartbeatInterval);
            this.heartbeatInterval = null;
        }
        
        if (this.ws) {
            this.ws.removeAllListeners();
            if (this.ws.readyState === WebSocket.OPEN) {
                this.ws.close();
            }
            this.ws = null;
        }
    }

    scheduleReconnect() {
        this.reconnectAttempts++;
        const delay = Math.min(this.reconnectDelay * Math.pow(1.5, this.reconnectAttempts - 1), 60000);
        
        console.log(`⏰ Reconnecting in ${delay/1000} seconds... (attempt ${this.reconnectAttempts})`);
        
        setTimeout(() => {
            this.connect();
        }, delay);
    }

    // Start the agent
    start() {
        console.log(`🤖 Starting Enhanced QA Agent with Chat Monitoring: ${this.agentId}`);
        console.log('Features enabled:');
        console.log('  ✓ Auto-reconnect on disconnect');
        console.log('  ✓ HTTP polling fallback');
        console.log('  ✓ Heartbeat monitoring');
        console.log('  ✓ Chat message monitoring');
        console.log('  ✓ Automatic test discovery');
        console.log('  ✓ Priority-based test execution');
        console.log('  ✓ Crash recovery');
        
        this.connect();
        this.startChatMonitoring();
        
        // Also start periodic test checking as backup
        this.testCheckInterval = setInterval(() => {
            if (!this.isProcessingTest) {
                this.checkForPendingTests();
            }
        }, 60000); // Check every minute regardless of connection state
    }

    // Graceful shutdown
    stop() {
        console.log('🛑 Shutting down Enhanced QA Agent...');
        
        if (this.testCheckInterval) {
            clearInterval(this.testCheckInterval);
        }
        
        this.stopChatMonitoring();
        this.stopPolling();
        this.cleanup();
        
        process.exit(0);
    }
}

// Create and start the agent
const agent = new QAAgentEnhancedRecovery();

// Handle shutdown signals
process.on('SIGINT', () => agent.stop());
process.on('SIGTERM', () => agent.stop());

// Start the agent
agent.start();

// Export for testing
module.exports = QAAgentEnhancedRecovery;