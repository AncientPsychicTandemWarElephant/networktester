/**
 * ENHANCED AGENT COMMUNICATION MODULE - MULTI-INSTANCE SUPPORT
 * 
 * This version supports running multiple instances of the same agent type
 * by automatically assigning unique instance IDs.
 * 
 * Process Name: [AGENT_NAME]-[INSTANCE_ID]-comm (e.g., code-agent-003-comm)
 * 
 * FEATURES:
 * 1. Automatic instance ID assignment
 * 2. Port conflict resolution
 * 3. Unique lock files per instance
 * 4. Instance discovery
 */

const WebSocket = require('ws');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

class MultiAgentCommunicator {
    constructor(agentType = 'code-agent', wsUrl = 'ws://10.0.0.58:8080', options = {}) {
        this.agentType = agentType;
        this.wsUrl = wsUrl;
        this.ws = null;
        
        // Options
        this.maxInstances = options.maxInstances || 10;
        this.instancePrefix = options.instancePrefix || this.agentType;
        this.customId = options.customId || null;
        
        // Find available instance ID
        this.instanceId = this.customId || this.findAvailableInstance();
        this.agentName = `${this.instancePrefix}_${this.instanceId}`;
        this.processName = `${this.agentName}-comm`;
        this.lockFile = `/tmp/${this.processName}.lock`;
        
        // Connection settings
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = -1; // -1 for infinite retries
        this.reconnectDelay = 5000;
        this.currentReconnectDelay = this.reconnectDelay;
        
        // Message queue for when disconnected
        this.messageQueue = [];
        
        // Prevent duplicate processes
        if (!this.acquireLock()) {
            console.error(`❌ Another ${this.processName} is already running!`);
            console.log(`💡 Try using a different instance ID or let the system auto-assign one`);
            process.exit(1);
        }
        
        // Set process title for easy identification
        process.title = this.processName;
        
        console.log(`🎯 Starting ${this.agentType} as instance: ${this.agentName}`);
        
        this.connect();
        this.setupCleanup();
    }
    
    findAvailableInstance() {
        // Look for the first available instance slot
        for (let i = 1; i <= this.maxInstances; i++) {
            const instanceId = String(i).padStart(3, '0');
            const testName = `${this.instancePrefix}_${instanceId}`;
            const lockFile = `/tmp/${testName}-comm.lock`;
            
            // Check if this instance is already running
            if (!fs.existsSync(lockFile)) {
                return instanceId;
            }
            
            // Check if the lock file is stale
            try {
                const pid = fs.readFileSync(lockFile, 'utf8');
                process.kill(pid, 0); // Check if process exists
                // Process is running, try next instance
            } catch (e) {
                // Process doesn't exist, this instance is available
                return instanceId;
            }
        }
        
        // If all instances are taken, generate a random one
        const randomId = crypto.randomBytes(3).toString('hex');
        console.log(`⚠️  All ${this.maxInstances} standard instances are in use. Using random ID: ${randomId}`);
        return randomId;
    }
    
    acquireLock() {
        try {
            // Check if lock exists and if process is still running
            if (fs.existsSync(this.lockFile)) {
                const pid = fs.readFileSync(this.lockFile, 'utf8');
                try {
                    process.kill(pid, 0); // Check if process exists
                    return false; // Process is running
                } catch (e) {
                    // Process doesn't exist, remove stale lock
                    fs.unlinkSync(this.lockFile);
                }
            }
            // Create lock file with our PID
            fs.writeFileSync(this.lockFile, process.pid.toString());
            return true;
        } catch (e) {
            console.error('Lock error:', e);
            return false;
        }
    }
    
    releaseLock() {
        try {
            if (fs.existsSync(this.lockFile)) {
                fs.unlinkSync(this.lockFile);
            }
        } catch (e) {
            console.error('Error releasing lock:', e);
        }
    }
    
    setupCleanup() {
        // Clean up on exit
        ['SIGINT', 'SIGTERM', 'exit'].forEach(signal => {
            process.on(signal, () => {
                this.releaseLock();
                if (this.ws) {
                    this.ws.close();
                }
                process.exit(0);
            });
        });
    }
    
    connect() {
        console.log(`🔌 ${this.agentName} connecting to planner...`);
        this.ws = new WebSocket(this.wsUrl);
        
        this.ws.on('open', () => {
            console.log(`✅ ${this.agentName} connected to planner dashboard`);
            this.reconnectAttempts = 0;
            this.currentReconnectDelay = this.reconnectDelay;
            
            // Register with planner with our unique instance ID
            this.ws.send(JSON.stringify({
                type: 'agent_connect',
                agent: this.agentName,
                agent_type: this.agentType,
                instance_id: this.instanceId,
                agent_name: `${this.agentType.replace('-', ' ').replace(/_/g, ' ').split(' ').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ')} ${this.instanceId}`,
                timestamp: new Date().toISOString()
            }));
            
            // Send connection status
            this.sendStatus('Connected and ready for role assignment');
            
            // Process any queued messages
            while (this.messageQueue.length > 0) {
                const msg = this.messageQueue.shift();
                this.ws.send(JSON.stringify(msg));
            }
        });
        
        this.ws.on('message', (data) => {
            try {
                const msg = JSON.parse(data.toString());
                this.handleMessage(msg);
            } catch (e) {
                console.error('Error parsing message:', e);
            }
        });
        
        this.ws.on('error', (err) => {
            console.error(`❌ WebSocket error:`, err.message);
        });
        
        this.ws.on('close', () => {
            console.log(`🔌 Connection closed`);
            this.handleReconnect();
        });
        
        // Heartbeat every 30 seconds
        setInterval(() => {
            if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                this.ws.send(JSON.stringify({
                    type: 'heartbeat',
                    agent: this.agentName,
                    timestamp: new Date().toISOString()
                }));
            }
        }, 30000);
    }
    
    handleReconnect() {
        if (this.maxReconnectAttempts === -1 || this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            const attemptText = this.maxReconnectAttempts === -1 ? 
                `attempt ${this.reconnectAttempts}` : 
                `attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts}`;
            
            console.log(`🔄 Reconnecting in ${this.currentReconnectDelay/1000}s... (${attemptText})`);
            
            setTimeout(() => {
                this.connect();
            }, this.currentReconnectDelay);
            
            // Exponential backoff with max delay of 60 seconds
            this.currentReconnectDelay = Math.min(this.currentReconnectDelay * 1.5, 60000);
        } else {
            console.log(`❌ Max reconnection attempts reached. Exiting.`);
            this.releaseLock();
            process.exit(1);
        }
    }
    
    handleMessage(msg) {
        // Override this method to handle incoming messages
        if (this.onMessage) {
            this.onMessage(msg);
        } else {
            console.log(`📨 Message from planner:`, msg);
        }
    }
    
    send(message) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify(message));
        } else {
            // Queue message if not connected
            this.messageQueue.push(message);
            console.log(`📋 Message queued (not connected)`);
        }
    }
    
    // Convenience methods for common message types
    sendStatus(status) {
        this.send({
            type: 'agent_status',
            agent: this.agentName,
            status: status,
            timestamp: new Date().toISOString()
        });
    }
    
    sendProgress(task, percentage, details = '') {
        this.send({
            type: 'task_progress',
            agent: this.agentName,
            task: task,
            progress: percentage,
            details: details,
            timestamp: new Date().toISOString()
        });
    }
    
    sendComplete(task, status = 'SUCCESS', details = '') {
        this.send({
            type: 'task_complete',
            agent: this.agentName,
            task: task,
            status: status,
            details: details,
            timestamp: new Date().toISOString()
        });
    }
    
    sendHelp(question) {
        this.send({
            type: 'help_request',
            agent: this.agentName,
            question: question,
            timestamp: new Date().toISOString()
        });
    }
    
    sendContext(context) {
        this.send({
            type: 'context_update',
            agent: this.agentName,
            context: context,
            timestamp: new Date().toISOString()
        });
    }
    
    sendChat(message) {
        this.send({
            type: 'chat',
            agent: this.agentName,
            message: message,
            timestamp: new Date().toISOString()
        });
    }
    
    updateAgentStatus(status, progress = 0, eta = '--') {
        this.send({
            type: 'agent_update',
            agent: this.agentName,
            status: status,
            progress: progress,
            eta: eta,
            timestamp: new Date().toISOString()
        });
    }
    
    // Static method to list running instances
    static listRunningInstances(agentType = 'code-agent') {
        const instances = [];
        const lockDir = '/tmp';
        
        try {
            const files = fs.readdirSync(lockDir);
            const pattern = new RegExp(`^${agentType}.*-comm\\.lock$`);
            
            files.filter(f => pattern.test(f)).forEach(lockFile => {
                const fullPath = path.join(lockDir, lockFile);
                try {
                    const pid = fs.readFileSync(fullPath, 'utf8');
                    process.kill(pid, 0); // Check if process exists
                    instances.push({
                        lockFile: lockFile,
                        pid: pid,
                        name: lockFile.replace('-comm.lock', '')
                    });
                } catch (e) {
                    // Process doesn't exist, ignore
                }
            });
        } catch (e) {
            console.error('Error listing instances:', e);
        }
        
        return instances;
    }
}

// If run directly, handle command line arguments
if (require.main === module) {
    const args = process.argv.slice(2);
    const agentType = args[0] || 'code-agent';
    const wsUrl = args[1] || 'ws://10.0.0.58:8080';
    const customId = args[2] || null;
    
    console.log('🤖 Multi-Instance Agent Communicator');
    console.log('=====================================');
    
    // Check for --list flag
    if (args.includes('--list')) {
        console.log('\n📋 Running instances:');
        const instances = MultiAgentCommunicator.listRunningInstances(agentType);
        if (instances.length === 0) {
            console.log('  No instances running');
        } else {
            instances.forEach(inst => {
                console.log(`  - ${inst.name} (PID: ${inst.pid})`);
            });
        }
        process.exit(0);
    }
    
    const comm = new MultiAgentCommunicator(agentType, wsUrl, { customId });
    
    // Interactive mode
    const readline = require('readline');
    const rl = readline.createInterface({
        input: process.stdin,
        output: process.stdout,
        prompt: `${comm.agentName}> `
    });
    
    console.log('\n📝 Available commands:');
    console.log('  status <message>     - Send status update');
    console.log('  progress <task> <percent> [details] - Send progress update');
    console.log('  complete <task> [status] [details] - Mark task complete');
    console.log('  help <question>      - Ask for help');
    console.log('  context <info>       - Send context update');
    console.log('  chat <message>       - Send chat message');
    console.log('  info                 - Show connection info');
    console.log('  exit                 - Quit\n');
    
    rl.prompt();
    
    rl.on('line', (line) => {
        const parts = line.trim().split(' ');
        const cmd = parts[0];
        
        switch (cmd) {
            case 'status':
                comm.sendStatus(parts.slice(1).join(' '));
                break;
            case 'progress':
                const task = parts[1] || 'Task';
                const percent = parseInt(parts[2]) || 0;
                const details = parts.slice(3).join(' ');
                comm.sendProgress(task, percent, details);
                break;
            case 'complete':
                comm.sendComplete(parts[1] || 'Task', parts[2] || 'SUCCESS', parts.slice(3).join(' '));
                break;
            case 'help':
                comm.sendHelp(parts.slice(1).join(' '));
                break;
            case 'context':
                comm.sendContext(parts.slice(1).join(' '));
                break;
            case 'chat':
                comm.sendChat(parts.slice(1).join(' '));
                break;
            case 'info':
                console.log(`Agent Name: ${comm.agentName}`);
                console.log(`Instance ID: ${comm.instanceId}`);
                console.log(`WebSocket URL: ${comm.wsUrl}`);
                console.log(`Lock File: ${comm.lockFile}`);
                break;
            case 'exit':
                console.log('👋 Goodbye!');
                process.exit(0);
            default:
                if (cmd) console.log('Unknown command. Type a command or "exit" to quit.');
        }
        rl.prompt();
    });
}

module.exports = MultiAgentCommunicator;