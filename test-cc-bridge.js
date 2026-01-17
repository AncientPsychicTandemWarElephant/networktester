const fs = require('fs');
const path = require('path');

const requestsDir = './cc-bridge/requests';
const responsesDir = './cc-bridge/responses';

// Ensure directories exist
if (!fs.existsSync(requestsDir)) {
    fs.mkdirSync(requestsDir, { recursive: true });
}
if (!fs.existsSync(responsesDir)) {
    fs.mkdirSync(responsesDir, { recursive: true });
}

// Create test request
const requestId = `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
const request = {
    id: requestId,
    timestamp: new Date().toISOString(),
    type: "command",
    action: "list-agents",
    data: {}
};

const requestFile = path.join(requestsDir, `${requestId}.json`);
const responseFile = path.join(responsesDir, `${requestId}.json`);

console.log('📤 Sending test request:', requestId);
console.log('Action:', request.action);

// Write request file
fs.writeFileSync(requestFile, JSON.stringify(request, null, 2));

console.log('⏳ Waiting for response...');

// Monitor for response
const startTime = Date.now();
const checkInterval = setInterval(() => {
    if (fs.existsSync(responseFile)) {
        clearInterval(checkInterval);
        
        // Read response
        const response = JSON.parse(fs.readFileSync(responseFile, 'utf8'));
        
        console.log('\n✅ Response received!');
        console.log('Status:', response.status);
        console.log('Response time:', Date.now() - startTime, 'ms');
        console.log('\nResponse data:');
        console.log(JSON.stringify(response.data, null, 2));
        
        // Clean up response file
        fs.unlinkSync(responseFile);
    } else if (Date.now() - startTime > 10000) {
        clearInterval(checkInterval);
        console.log('\n❌ Timeout: No response received after 10 seconds');
        // Clean up request file if still exists
        if (fs.existsSync(requestFile)) {
            fs.unlinkSync(requestFile);
        }
    }
}, 100);