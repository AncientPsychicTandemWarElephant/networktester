/**
 * WINTESTLAB Recording Toolbar
 * Injected into web pages to enable user-driven test recording
 */

class WinTestLabRecorder {
    constructor() {
        this.isRecording = false;
        this.isPaused = false;
        this.recordingSession = null;
        this.eventListeners = [];
        this.interactionCount = 0;
        
        this.init();
    }

    init() {
        this.injectCSS();
        this.createToolbar();
        this.setupEventHandlers();
    }

    injectCSS() {
        const style = document.createElement('style');
        style.textContent = `
            #wintestlab-recorder-toolbar {
                position: fixed;
                top: 10px;
                right: 10px;
                z-index: 999999;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                border-radius: 8px;
                padding: 10px;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                font-size: 12px;
                box-shadow: 0 4px 20px rgba(0,0,0,0.3);
                backdrop-filter: blur(10px);
                border: 1px solid rgba(255,255,255,0.2);
            }
            
            .wtl-btn {
                background: rgba(255,255,255,0.9);
                border: none;
                padding: 6px 10px;
                margin: 2px;
                border-radius: 4px;
                cursor: pointer;
                font-size: 11px;
                font-weight: 500;
                transition: all 0.2s ease;
                color: #333;
            }
            
            .wtl-btn:hover {
                background: rgba(255,255,255,1);
                transform: translateY(-1px);
            }
            
            .wtl-btn:disabled {
                background: rgba(255,255,255,0.5);
                cursor: not-allowed;
                transform: none;
            }
            
            .wtl-btn.recording {
                background: #ff4757;
                color: white;
                animation: pulse 1.5s infinite;
            }
            
            .wtl-btn.paused {
                background: #ffa502;
                color: white;
            }
            
            @keyframes pulse {
                0% { opacity: 1; }
                50% { opacity: 0.7; }
                100% { opacity: 1; }
            }
            
            #wtl-recording-status {
                color: white;
                font-size: 10px;
                margin-top: 5px;
                text-align: center;
                font-weight: 500;
            }
            
            .wtl-highlight {
                outline: 2px solid #ff6b6b !important;
                outline-offset: 2px;
                background-color: rgba(255, 107, 107, 0.1) !important;
                transition: all 0.2s ease;
            }
            
            .wtl-interaction-indicator {
                position: fixed;
                background: #ff6b6b;
                color: white;
                padding: 4px 8px;
                border-radius: 12px;
                font-size: 10px;
                font-weight: bold;
                z-index: 1000000;
                pointer-events: none;
                animation: fadeInOut 2s ease-in-out;
            }
            
            @keyframes fadeInOut {
                0% { opacity: 0; transform: scale(0.5); }
                20% { opacity: 1; transform: scale(1); }
                80% { opacity: 1; transform: scale(1); }
                100% { opacity: 0; transform: scale(0.5); }
            }
        `;
        document.head.appendChild(style);
    }

    createToolbar() {
        const toolbar = document.createElement('div');
        toolbar.id = 'wintestlab-recorder-toolbar';
        toolbar.innerHTML = `
            <div style="display: flex; flex-wrap: wrap; gap: 2px;">
                <button id="wtl-start-recording" class="wtl-btn">🔴 Record</button>
                <button id="wtl-pause-recording" class="wtl-btn" disabled>⏸️ Pause</button>
                <button id="wtl-add-assertion" class="wtl-btn" disabled>✓ Assert</button>
                <button id="wtl-take-snapshot" class="wtl-btn" disabled>📸 Snap</button>
                <button id="wtl-stop-recording" class="wtl-btn" disabled>⏹️ Stop</button>
            </div>
            <div id="wtl-recording-status">Ready to Record</div>
        `;
        
        document.body.appendChild(toolbar);
        this.toolbar = toolbar;
    }

    setupEventHandlers() {
        document.getElementById('wtl-start-recording').onclick = () => this.startRecording();
        document.getElementById('wtl-pause-recording').onclick = () => this.togglePause();
        document.getElementById('wtl-add-assertion').onclick = () => this.addAssertion();
        document.getElementById('wtl-take-snapshot').onclick = () => this.takeSnapshot();
        document.getElementById('wtl-stop-recording').onclick = () => this.stopRecording();
    }

    startRecording() {
        if (this.isRecording) return;
        
        this.isRecording = true;
        this.isPaused = false;
        this.interactionCount = 0;
        
        // Initialize recording session
        this.recordingSession = {
            id: `recording_${Date.now()}`,
            name: `Test Recording ${new Date().toLocaleString()}`,
            url: window.location.href,
            viewport: {
                width: window.innerWidth,
                height: window.innerHeight
            },
            userAgent: navigator.userAgent,
            startTime: Date.now(),
            interactions: [],
            assertions: [],
            snapshots: []
        };

        // Update UI
        this.updateUI();
        this.updateStatus('🔴 Recording... Click around to capture interactions');

        // Start capturing interactions
        this.attachEventListeners();
        
        // Take initial snapshot
        this.takeSnapshot('initial_state');
        
        console.log('WinTestLab: Recording started', this.recordingSession);
    }

    togglePause() {
        if (!this.isRecording) return;
        
        this.isPaused = !this.isPaused;
        
        if (this.isPaused) {
            this.updateStatus('⏸️ Recording Paused');
            this.detachEventListeners();
        } else {
            this.updateStatus('🔴 Recording Resumed');
            this.attachEventListeners();
        }
        
        this.updateUI();
    }

    stopRecording() {
        if (!this.isRecording) return;
        
        this.isRecording = false;
        this.isPaused = false;
        
        // Finalize session
        this.recordingSession.endTime = Date.now();
        this.recordingSession.duration = this.recordingSession.endTime - this.recordingSession.startTime;
        
        // Remove event listeners
        this.detachEventListeners();
        
        // Take final snapshot
        this.takeSnapshot('final_state');
        
        // Update UI
        this.updateUI();
        this.updateStatus(`✅ Recorded ${this.interactionCount} interactions - Saving...`);
        
        // Save the recording
        this.saveRecording();
        
        console.log('WinTestLab: Recording stopped', this.recordingSession);
    }

    attachEventListeners() {
        // Click events
        const clickHandler = (e) => this.captureClick(e);
        document.addEventListener('click', clickHandler, true);
        this.eventListeners.push({ type: 'click', handler: clickHandler });

        // Keyboard events
        const keyHandler = (e) => this.captureKeyboard(e);
        document.addEventListener('keydown', keyHandler, true);
        this.eventListeners.push({ type: 'keydown', handler: keyHandler });

        // Form input events
        const inputHandler = (e) => this.captureInput(e);
        document.addEventListener('input', inputHandler, true);
        this.eventListeners.push({ type: 'input', handler: inputHandler });

        // Mouse events for drag detection
        const mouseDownHandler = (e) => this.captureMouseDown(e);
        const mouseUpHandler = (e) => this.captureMouseUp(e);
        document.addEventListener('mousedown', mouseDownHandler, true);
        document.addEventListener('mouseup', mouseUpHandler, true);
        this.eventListeners.push({ type: 'mousedown', handler: mouseDownHandler });
        this.eventListeners.push({ type: 'mouseup', handler: mouseUpHandler });

        // Scroll events
        const scrollHandler = (e) => this.captureScroll(e);
        document.addEventListener('scroll', scrollHandler, true);
        this.eventListeners.push({ type: 'scroll', handler: scrollHandler });
    }

    detachEventListeners() {
        this.eventListeners.forEach(({ type, handler }) => {
            document.removeEventListener(type, handler, true);
        });
        this.eventListeners = [];
    }

    captureClick(event) {
        if (this.isPaused || event.target.closest('#wintestlab-recorder-toolbar')) return;
        
        const interaction = {
            type: 'click',
            timestamp: Date.now(),
            element: this.getSmartSelector(event.target),
            position: { x: event.clientX, y: event.clientY },
            context: this.getElementContext(event.target),
            modifiers: {
                ctrl: event.ctrlKey,
                shift: event.shiftKey,
                alt: event.altKey,
                meta: event.metaKey
            }
        };
        
        this.recordingSession.interactions.push(interaction);
        this.interactionCount++;
        
        // Visual feedback
        this.highlightElement(event.target);
        this.showInteractionIndicator(event.clientX, event.clientY, 'CLICK');
        
        this.updateStatus(`🔴 Recorded: ${this.interactionCount} interactions`);
        
        console.log('WinTestLab: Captured click', interaction);
    }

    captureKeyboard(event) {
        if (this.isPaused || event.target.closest('#wintestlab-recorder-toolbar')) return;
        
        // Skip modifier-only keys
        if (['Control', 'Shift', 'Alt', 'Meta'].includes(event.key)) return;
        
        const interaction = {
            type: 'keydown',
            timestamp: Date.now(),
            key: event.key,
            keyCode: event.keyCode,
            element: this.getSmartSelector(event.target),
            modifiers: {
                ctrl: event.ctrlKey,
                shift: event.shiftKey,
                alt: event.altKey,
                meta: event.metaKey
            }
        };
        
        this.recordingSession.interactions.push(interaction);
        this.interactionCount++;
        
        // Visual feedback for special keys
        if (['Enter', 'Tab', 'Escape', ' '].includes(event.key)) {
            this.showInteractionIndicator(
                event.target.getBoundingClientRect().left,
                event.target.getBoundingClientRect().top,
                `KEY: ${event.key === ' ' ? 'SPACE' : event.key}`
            );
        }
        
        this.updateStatus(`🔴 Recorded: ${this.interactionCount} interactions`);
    }

    captureInput(event) {
        if (this.isPaused || event.target.closest('#wintestlab-recorder-toolbar')) return;
        
        const interaction = {
            type: 'input',
            timestamp: Date.now(),
            element: this.getSmartSelector(event.target),
            value: event.target.value,
            inputType: event.inputType || 'insertText'
        };
        
        this.recordingSession.interactions.push(interaction);
        this.interactionCount++;
        
        this.updateStatus(`🔴 Recorded: ${this.interactionCount} interactions`);
    }

    captureMouseDown(event) {
        if (this.isPaused || event.target.closest('#wintestlab-recorder-toolbar')) return;
        
        this.dragStart = {
            x: event.clientX,
            y: event.clientY,
            timestamp: Date.now(),
            element: event.target
        };
    }

    captureMouseUp(event) {
        if (this.isPaused || !this.dragStart || event.target.closest('#wintestlab-recorder-toolbar')) return;
        
        const deltaX = event.clientX - this.dragStart.x;
        const deltaY = event.clientY - this.dragStart.y;
        const distance = Math.sqrt(deltaX * deltaX + deltaY * deltaY);
        
        // If moved more than 5 pixels, consider it a drag
        if (distance > 5) {
            const interaction = {
                type: 'drag',
                timestamp: this.dragStart.timestamp,
                element: this.getSmartSelector(this.dragStart.element),
                from: { x: this.dragStart.x, y: this.dragStart.y },
                to: { x: event.clientX, y: event.clientY },
                distance: distance,
                duration: Date.now() - this.dragStart.timestamp
            };
            
            this.recordingSession.interactions.push(interaction);
            this.interactionCount++;
            
            this.showInteractionIndicator(
                event.clientX,
                event.clientY,
                `DRAG: ${Math.round(distance)}px`
            );
            
            this.updateStatus(`🔴 Recorded: ${this.interactionCount} interactions`);
        }
        
        this.dragStart = null;
    }

    captureScroll(event) {
        if (this.isPaused) return;
        
        // Throttle scroll events
        if (this.lastScrollTime && Date.now() - this.lastScrollTime < 200) return;
        this.lastScrollTime = Date.now();
        
        const interaction = {
            type: 'scroll',
            timestamp: Date.now(),
            element: this.getSmartSelector(event.target),
            scrollX: window.scrollX,
            scrollY: window.scrollY
        };
        
        this.recordingSession.interactions.push(interaction);
        this.interactionCount++;
        
        this.updateStatus(`🔴 Recorded: ${this.interactionCount} interactions`);
    }

    getSmartSelector(element) {
        const selectors = {
            primary: null,
            fallback1: null,
            fallback2: null,
            fallback3: null,
            xpath: null
        };

        // Priority 1: ID selector
        if (element.id) {
            selectors.primary = `#${element.id}`;
        }

        // Priority 2: data-testid
        if (element.getAttribute('data-testid')) {
            selectors.fallback1 = `[data-testid="${element.getAttribute('data-testid')}"]`;
        }

        // Priority 3: Text content (for buttons, links)
        if (element.textContent && element.textContent.trim().length < 50) {
            const tag = element.tagName.toLowerCase();
            const text = element.textContent.trim();
            if (['button', 'a', 'span', 'div'].includes(tag)) {
                selectors.fallback2 = `${tag}:contains("${text}")`;
            }
        }

        // Priority 4: Class-based selector
        if (element.className && typeof element.className === 'string') {
            const classes = element.className.split(' ').filter(c => c && !c.startsWith('wtl-'));
            if (classes.length > 0) {
                selectors.fallback3 = `${element.tagName.toLowerCase()}.${classes[0]}`;
            }
        }

        // Priority 5: XPath
        selectors.xpath = this.getXPath(element);

        return selectors;
    }

    getXPath(element) {
        if (element.id) return `id("${element.id}")`;
        if (element === document.body) return '//body';
        
        let xpath = '';
        for (; element && element.nodeType === 1; element = element.parentNode) {
            let index = 0;
            for (let sibling = element.previousSibling; sibling; sibling = sibling.previousSibling) {
                if (sibling.nodeType === 1 && sibling.tagName === element.tagName) index++;
            }
            
            const tagName = element.tagName.toLowerCase();
            const indexStr = index ? `[${index + 1}]` : '';
            xpath = `/${tagName}${indexStr}${xpath}`;
        }
        
        return xpath;
    }

    getElementContext(element) {
        return {
            tagName: element.tagName,
            className: element.className,
            nearbyText: this.getNearbyText(element),
            parentStructure: this.getParentStructure(element),
            isInViewport: this.isInViewport(element),
            attributes: this.getRelevantAttributes(element)
        };
    }

    getNearbyText(element) {
        const texts = [];
        
        // Get element's own text
        if (element.textContent) {
            texts.push(element.textContent.trim().substring(0, 50));
        }
        
        // Get sibling text
        if (element.previousSibling && element.previousSibling.textContent) {
            texts.push(element.previousSibling.textContent.trim().substring(0, 30));
        }
        if (element.nextSibling && element.nextSibling.textContent) {
            texts.push(element.nextSibling.textContent.trim().substring(0, 30));
        }
        
        return texts.filter(t => t.length > 0);
    }

    getParentStructure(element) {
        const parents = [];
        let current = element.parentElement;
        let depth = 0;
        
        while (current && depth < 3) {
            parents.push({
                tagName: current.tagName,
                className: current.className,
                id: current.id
            });
            current = current.parentElement;
            depth++;
        }
        
        return parents;
    }

    isInViewport(element) {
        const rect = element.getBoundingClientRect();
        return (
            rect.top >= 0 &&
            rect.left >= 0 &&
            rect.bottom <= window.innerHeight &&
            rect.right <= window.innerWidth
        );
    }

    getRelevantAttributes(element) {
        const relevant = ['type', 'name', 'value', 'href', 'src', 'alt', 'title', 'placeholder'];
        const attributes = {};
        
        relevant.forEach(attr => {
            if (element.hasAttribute(attr)) {
                attributes[attr] = element.getAttribute(attr);
            }
        });
        
        return attributes;
    }

    addAssertion() {
        if (!this.isRecording) return;
        
        const assertion = {
            type: 'assertion',
            timestamp: Date.now(),
            check: 'custom',
            description: prompt('What should this assertion check?', 'Element is visible'),
            element: null // Will be set by next click
        };
        
        if (assertion.description) {
            this.recordingSession.assertions.push(assertion);
            this.updateStatus('👆 Click on element to assert...');
            
            // Set up one-time click listener for assertion target
            const assertionHandler = (e) => {
                if (e.target.closest('#wintestlab-recorder-toolbar')) return;
                
                assertion.element = this.getSmartSelector(e.target);
                this.highlightElement(e.target, '#4CAF50');
                this.updateStatus(`✅ Assertion added: ${assertion.description}`);
                
                document.removeEventListener('click', assertionHandler, true);
                e.stopPropagation();
                e.preventDefault();
            };
            
            document.addEventListener('click', assertionHandler, true);
        }
    }

    takeSnapshot() {
        if (!this.isRecording) return;
        
        const snapshot = {
            type: 'snapshot',
            timestamp: Date.now(),
            name: prompt('Snapshot name:', `Snapshot ${this.recordingSession.snapshots.length + 1}`),
            url: window.location.href,
            viewport: {
                width: window.innerWidth,
                height: window.innerHeight
            },
            scroll: {
                x: window.scrollX,
                y: window.scrollY
            }
        };
        
        if (snapshot.name) {
            this.recordingSession.snapshots.push(snapshot);
            this.updateStatus(`📸 Snapshot taken: ${snapshot.name}`);
        }
    }

    highlightElement(element, color = '#ff6b6b') {
        element.classList.add('wtl-highlight');
        element.style.setProperty('outline-color', color, 'important');
        
        setTimeout(() => {
            element.classList.remove('wtl-highlight');
        }, 1000);
    }

    showInteractionIndicator(x, y, text) {
        const indicator = document.createElement('div');
        indicator.className = 'wtl-interaction-indicator';
        indicator.textContent = text;
        indicator.style.left = `${x + 10}px`;
        indicator.style.top = `${y - 10}px`;
        
        document.body.appendChild(indicator);
        
        setTimeout(() => {
            if (indicator.parentNode) {
                indicator.parentNode.removeChild(indicator);
            }
        }, 2000);
    }

    updateUI() {
        const startBtn = document.getElementById('wtl-start-recording');
        const pauseBtn = document.getElementById('wtl-pause-recording');
        const assertBtn = document.getElementById('wtl-add-assertion');
        const snapBtn = document.getElementById('wtl-take-snapshot');
        const stopBtn = document.getElementById('wtl-stop-recording');

        if (this.isRecording) {
            startBtn.disabled = true;
            pauseBtn.disabled = false;
            assertBtn.disabled = false;
            snapBtn.disabled = false;
            stopBtn.disabled = false;
            
            if (this.isPaused) {
                pauseBtn.textContent = '▶️ Resume';
                pauseBtn.className = 'wtl-btn paused';
            } else {
                pauseBtn.textContent = '⏸️ Pause';
                pauseBtn.className = 'wtl-btn';
                startBtn.className = 'wtl-btn recording';
            }
        } else {
            startBtn.disabled = false;
            pauseBtn.disabled = true;
            assertBtn.disabled = true;
            snapBtn.disabled = true;
            stopBtn.disabled = true;
            
            startBtn.className = 'wtl-btn';
            pauseBtn.className = 'wtl-btn';
        }
    }

    updateStatus(message) {
        document.getElementById('wtl-recording-status').textContent = message;
    }

    saveRecording() {
        // Generate test file content
        const testContent = this.generateTestFile();
        
        // Send to WinTestLab for saving
        if (window.WinTestLabAPI) {
            window.WinTestLabAPI.saveRecording(this.recordingSession, testContent);
        } else {
            // Fallback: download as JSON
            this.downloadRecording(testContent);
        }
        
        // Reset for next recording
        this.recordingSession = null;
        this.interactionCount = 0;
        this.updateStatus('✅ Recording saved! Ready for next recording.');
    }

    generateTestFile() {
        return {
            version: '1.0',
            metadata: {
                name: this.recordingSession.name,
                url: this.recordingSession.url,
                recorded: new Date(this.recordingSession.startTime).toISOString(),
                duration: this.recordingSession.duration,
                viewport: this.recordingSession.viewport,
                userAgent: this.recordingSession.userAgent
            },
            interactions: this.recordingSession.interactions,
            assertions: this.recordingSession.assertions,
            snapshots: this.recordingSession.snapshots
        };
    }

    downloadRecording(testContent) {
        const blob = new Blob([JSON.stringify(testContent, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${this.recordingSession.id}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    }

    // Public API for external control
    destroy() {
        this.stopRecording();
        if (this.toolbar) {
            this.toolbar.remove();
        }
        this.detachEventListeners();
    }
}

// Auto-initialize when script is loaded
if (typeof window !== 'undefined') {
    window.WinTestLabRecorder = new WinTestLabRecorder();
    console.log('WinTestLab Recording Toolbar initialized');
}