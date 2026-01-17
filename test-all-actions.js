const fs = require('fs');
const path = require('path');

const requestsDir = './cc-bridge/requests';
const responsesDir = './cc-bridge/responses';

async function sendRequest(action, data = {}) {
    const requestId = `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    const request = {
        id: requestId,
        timestamp: new Date().toISOString(),
        type: "command",
        action: action,
        data: data
    };

    const requestFile = path.join(requestsDir, `${requestId}.json`);
    const responseFile = path.join(responsesDir, `${requestId}.json`);

    console.log(`\n📤 Testing action: ${action}`);
    fs.writeFileSync(requestFile, JSON.stringify(request, null, 2));

    // Wait for response
    return new Promise((resolve) => {
        const startTime = Date.now();
        const checkInterval = setInterval(() => {
            if (fs.existsSync(responseFile)) {
                clearInterval(checkInterval);
                const response = JSON.parse(fs.readFileSync(responseFile, 'utf8'));
                console.log(`✅ Response received (${Date.now() - startTime}ms)`);
                console.log(`Status: ${response.status}`);
                if (response.data.message) {
                    console.log(`Message: ${response.data.message}`);
                }
                fs.unlinkSync(responseFile);
                resolve(response);
            } else if (Date.now() - startTime > 5000) {
                clearInterval(checkInterval);
                console.log('❌ Timeout');
                if (fs.existsSync(requestFile)) {
                    fs.unlinkSync(requestFile);
                }
                resolve(null);
            }
        }, 50);
    });
}

async function runTests() {
    console.log('🧪 Testing all CC Bridge actions...\n');

    // Test each action
    await sendRequest('list-agents');
    await sendRequest('list-projects');
    await sendRequest('list-approvals');
    await sendRequest('pause-agent', { agentId: 'agent_001' });
    await sendRequest('resume-agent', { agentId: 'agent_001' });
    await sendRequest('approve', { approvalId: 'approval_001' });
    await sendRequest('reject', { approvalId: 'approval_002', reason: 'Needs more testing' });

    console.log('\n✨ All tests completed!');
}

runTests();