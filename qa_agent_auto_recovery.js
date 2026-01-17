const WebSocket = require('ws');
const http = require('http');
const { exec } = require('child_process');

class QAAgentWithRecovery {
    constructor(agentId = 'qa-agent_002', wsUrl = 'ws://localhost:8080') {
        this.agentId = agentId;
        this.wsUrl = wsUrl;
        this.ws = null;
        this.heartbeatInterval = null;
        this.pollInterval = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = -1; // Infinite retries
        this.reconnectDelay = 5000;
        this.lastHeartbeat = Date.now();
        this.isProcessingTest = false;
        
        // Auto-recovery settings
        this.heartbeatTimeout = 60000; // 1 minute without heartbeat = dead
        this.pollDelay = 30000; // Check for tests every 30 seconds when disconnected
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
        if (message.type === 'chat_message' && message.content?.includes(`@${this.agentId}`)) {
            console.log('💬 Received message:', message.content);
        }
    }

    async executeTest(testId) {
        if (this.isProcessingTest) {
            console.log('⚠️ Already processing a test, queuing:', testId);
            return;
        }
        
        this.isProcessingTest = true;
        console.log(`🧪 Executing test: ${testId}`);
        
        try {
            // Get test details
            const testDetails = await this.getTestDetails(testId);
            if (!testDetails) {
                console.error('❌ Could not get test details for:', testId);
                return;
            }
            
            // Update status to "running"
            await this.updateTestStatus(testId, 'running');
            
            // Execute the test command
            const result = await this.runTestCommand(testDetails.config.test_command);
            
            // Test execution is handled by the test script itself
            console.log('✅ Test execution completed');
            
        } catch (error) {
            console.error('❌ Test execution failed:', error);
            await this.updateTestStatus(testId, 'failed', error.message);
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
        return new Promise((resolve) => {
            http.get('http://localhost:8000/api/test-pipeline', (res) => {
                let data = '';
                res.on('data', chunk => data += chunk);
                res.on('end', () => {
                    try {
                        const tests = JSON.parse(data);
                        const test = tests.find(t => t.id === testId);
                        resolve(test);
                    } catch (error) {
                        console.error('Error parsing test pipeline:', error);
                        resolve(null);
                    }
                });
            }).on('error', (error) => {
                console.error('Error fetching test pipeline:', error);
                resolve(null);
            });
        });
    }

    async updateTestStatus(testId, status, error = null) {
        const data = JSON.stringify({
            test_id: testId,
            status: status,
            error: error
        });
        
        const options = {
            hostname: 'localhost',
            port: 8000,
            path: '/api/test-pipeline/update',
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Content-Length': Buffer.byteLength(data)
            }
        };
        
        return new Promise((resolve) => {
            const req = http.request(options, (res) => {
                res.on('data', () => {});
                res.on('end', () => resolve());
            });
            req.on('error', (error) => {
                console.error('Error updating test status:', error);
                resolve();
            });
            req.write(data);
            req.end();
        });
    }

    async checkForPendingTests() {
        return new Promise((resolve) => {
            http.get('http://localhost:8000/api/test-pipeline', (res) => {
                let data = '';
                res.on('data', chunk => data += chunk);
                res.on('end', async () => {
                    try {
                        const tests = JSON.parse(data);
                        const myTests = tests.filter(t => 
                            t.assigned_to === this.agentId && 
                            (t.status === 'queued' || t.status === 'pending')
                        );
                        
                        if (myTests.length > 0) {
                            console.log(`📋 Found ${myTests.length} pending tests`);
                            // Execute the first pending test
                            await this.executeTest(myTests[0].id);
                        }
                        
                        resolve();
                    } catch (error) {
                        console.error('Error checking for tests:', error);
                        resolve();
                    }
                });
            }).on('error', (error) => {
                console.error('Error fetching test pipeline:', error);
                resolve();
            });
        });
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
        console.log(`🤖 Starting QA Agent with Auto-Recovery: ${this.agentId}`);
        console.log('Features enabled:');
        console.log('  ✓ Auto-reconnect on disconnect');
        console.log('  ✓ HTTP polling fallback');
        console.log('  ✓ Heartbeat monitoring');
        console.log('  ✓ Automatic test discovery');
        console.log('  ✓ Crash recovery');
        
        this.connect();
        
        // Also start periodic test checking as backup
        this.testCheckInterval = setInterval(() => {
            if (!this.isProcessingTest) {
                this.checkForPendingTests();
            }
        }, 60000); // Check every minute regardless of connection state
    }

    // Graceful shutdown
    stop() {
        console.log('🛑 Shutting down QA Agent...');
        
        if (this.testCheckInterval) {
            clearInterval(this.testCheckInterval);
        }
        
        this.stopPolling();
        this.cleanup();
        
        process.exit(0);
    }
}

// Create and start the agent
const agent = new QAAgentWithRecovery();

// Handle shutdown signals
process.on('SIGINT', () => agent.stop());
process.on('SIGTERM', () => agent.stop());

// Start the agent
agent.start();

// Export for testing
module.exports = QAAgentWithRecovery;