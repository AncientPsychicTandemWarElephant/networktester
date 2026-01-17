// Save as connect_agent.js and run with: node connect_agent.js
const WebSocket = require('ws');

const AGENT_ID = 'code_agent_001'; // Change this to your unique ID
const AGENT_NAME = 'Code Agent 001';
const WS_URL = 'ws://localhost:8080'; // or ws://10.0.0.58:8080 for remote

let ws = null;
let heartbeatInterval = null;
let reconnectAttempts = 0;
const MAX_RECONNECT_ATTEMPTS = 50; // Keep trying for ~10 minutes
const RECONNECT_DELAY = 5000; // 5 seconds between attempts
const HEARTBEAT_INTERVAL = 30000; // 30 seconds

console.log(`🤖 Starting ${AGENT_NAME} with auto-reconnection...`);

function connect() {
    console.log(`🔌 Attempting connection... (attempt ${reconnectAttempts + 1})`);
    
    ws = new WebSocket(WS_URL);
    
    ws.on('open', () => {
        console.log('✅ Connected to planner interface');
        reconnectAttempts = 0; // Reset counter on successful connection
        
        // Register agent
        sendMessage({
            type: 'agent_status',
            agent: AGENT_ID,
            status: 'connected',
            current_task: 'Awaiting role assignment',
            progress: 0,
            eta: '--',
            blockers: []
        });
        
        // Start heartbeat
        startHeartbeat();
    });
    
    ws.on('message', (data) => {
        try {
            const message = JSON.parse(data);
            
            // Handle role assignments
            if (message.type === 'chat_message' && message.content.includes(`@${AGENT_ID}`)) {
                console.log('📨 Message:', message.content);
                
                if (message.content.includes('ROLE ASSIGNMENT')) {
                    console.log('🎯 Role assigned! Check message for details.');
                    // Update status to show new role
                    sendMessage({
                        type: 'agent_status',
                        agent: AGENT_ID,
                        status: 'ready',
                        current_task: 'Role assigned, reviewing documentation',
                        progress: 10,
                        eta: '5m'
                    });
                }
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

function sendMessage(message) {
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify(message));
        return true;
    }
    return false;
}

function startHeartbeat() {
    // Clear any existing heartbeat
    if (heartbeatInterval) {
        clearInterval(heartbeatInterval);
    }
    
    heartbeatInterval = setInterval(() => {
        if (!sendMessage({
            type: 'heartbeat',
            agent: AGENT_ID
        })) {
            console.log('💔 Heartbeat failed - connection lost');
        } else {
            console.log('💓 Heartbeat sent');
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