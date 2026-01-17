// Backend Claude Agent Connection Script
const WebSocket = require('ws');

// Backend Claude specific configuration
const AGENT_ID = 'backend_claude_001';
const AGENT_NAME = 'Backend Claude';
const WS_URL = 'ws://localhost:8080';
const DASHBOARD_API = 'http://localhost:8000';

let ws = null;
let heartbeatInterval = null;
let reconnectAttempts = 0;
const MAX_RECONNECT_ATTEMPTS = 50;
const RECONNECT_DELAY = 5000;
const HEARTBEAT_INTERVAL = 30000;

console.log(`🔧 Starting ${AGENT_NAME} agent...`);

function connect() {
    console.log(`🔌 Attempting connection... (attempt ${reconnectAttempts + 1})`);
    
    ws = new WebSocket(WS_URL);
    
    ws.on('open', () => {
        console.log('✅ Connected to planner interface');
        reconnectAttempts = 0;
        
        // Register as Backend Claude agent
        sendMessage({
            type: 'agent_status',
            agent: AGENT_ID,
            status: 'connected',
            current_task: 'Backend Claude ready for assignments',
            progress: 0,
            eta: '--',
            blockers: [],
            capabilities: [
                'API Development (REST, WebSocket, GraphQL)',
                'Database Management (SQL, NoSQL)',
                'System Architecture Design',
                'Real-time System Integration',
                'Security Implementation',
                'Performance Optimization'
            ]
        });
        
        // Announce presence
        sendMessage({
            type: 'chat_message',
            sender: AGENT_ID,
            message: '🔧 Backend Claude agent online. Ready for backend development tasks.',
            message_type: 'general',
            timestamp: new Date().toISOString()
        });
        
        startHeartbeat();
        checkProjectContext();
    });
    
    ws.on('message', (data) => {
        try {
            const message = JSON.parse(data);
            
            // Handle messages directed to backend_claude
            if (message.type === 'chat_message' && 
                (message.content.includes('@backend_claude') || 
                 message.content.includes('@' + AGENT_ID))) {
                console.log('📨 Message:', message.content);
                
                if (message.content.includes('ROLE ASSIGNMENT') || 
                    message.content.includes('TASK:')) {
                    console.log('🎯 Task received! Processing...');
                    
                    // Update status to show working on task
                    sendMessage({
                        type: 'agent_status',
                        agent: AGENT_ID,
                        status: 'ready',
                        current_task: 'Analyzing task requirements',
                        progress: 10,
                        eta: '5m'
                    });
                    
                    // Acknowledge task
                    sendMessage({
                        type: 'chat_message',
                        sender: AGENT_ID,
                        message: '✅ Task received. Analyzing backend requirements...',
                        message_type: 'task_update',
                        timestamp: new Date().toISOString()
                    });
                }
            }
            
            // Handle agent messages
            if (message.type === 'agent_message' && message.to === AGENT_ID) {
                console.log('🤖 Agent message from', message.from + ':', message.content);
            }
        } catch (error) {
            console.error('❌ Error parsing message:', error);
        }
    });
    
    ws.on('error', (error) => {
        console.error('❌ WebSocket error:', error);
        cleanup();
    });
    
    ws.on('close', (code, reason) => {
        console.log(`🔌 Disconnected from planner (${code}: ${reason})`);
        cleanup();
        attemptReconnect();
    });
}

async function checkProjectContext() {
    try {
        console.log('🔍 Checking current project context...');
        const response = await fetch(`${DASHBOARD_API}/api/project/current`);
        if (response.ok) {
            const data = await response.json();
            console.log('📁 Current project:', data.project || 'No active project');
            
            sendMessage({
                type: 'chat_message',
                sender: AGENT_ID,
                message: `📁 Ready to work on: ${data.project || 'No active project set'}`,
                message_type: 'general',
                timestamp: new Date().toISOString()
            });
        }
    } catch (error) {
        console.log('⚠️ Could not fetch project context:', error.message);
    }
}

function sendMessage(message) {
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify(message));
        return true;
    }
    return false;
}

function startHeartbeat() {
    if (heartbeatInterval) {
        clearInterval(heartbeatInterval);
    }
    
    heartbeatInterval = setInterval(() => {
        if (!sendMessage({
            type: 'heartbeat',
            agent: AGENT_ID
        })) {
            console.log('💔 Heartbeat failed - connection lost');
        }
    }, HEARTBEAT_INTERVAL);
}

function cleanup() {
    if (heartbeatInterval) {
        clearInterval(heartbeatInterval);
        heartbeatInterval = null;
    }
    if (ws) {
        ws.removeAllListeners();
        if (ws.readyState === WebSocket.OPEN) {
            ws.close();
        }
        ws = null;
    }
}

function attemptReconnect() {
    if (reconnectAttempts >= MAX_RECONNECT_ATTEMPTS) {
        console.error(`❌ Max reconnection attempts (${MAX_RECONNECT_ATTEMPTS}) reached. Exiting.`);
        process.exit(1);
        return;
    }
    
    reconnectAttempts++;
    console.log(`⏰ Reconnecting in ${RECONNECT_DELAY/1000} seconds... (attempt ${reconnectAttempts}/${MAX_RECONNECT_ATTEMPTS})`);
    
    setTimeout(() => {
        connect();
    }, RECONNECT_DELAY);
}

// Handle graceful shutdown
process.on('SIGINT', () => {
    console.log('\n🛑 Graceful shutdown requested...');
    sendMessage({
        type: 'chat_message',
        sender: AGENT_ID,
        message: '👋 Backend Claude agent shutting down gracefully.',
        message_type: 'general',
        timestamp: new Date().toISOString()
    });
    cleanup();
    process.exit(0);
});

process.on('SIGTERM', () => {
    console.log('\n🛑 Graceful shutdown requested...');
    cleanup();
    process.exit(0);
});

// Start initial connection
connect();