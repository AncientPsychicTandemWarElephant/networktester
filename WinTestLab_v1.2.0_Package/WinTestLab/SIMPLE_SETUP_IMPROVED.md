# WinTestLab Simple - Complete Setup Guide

A simplified version of WinTestLab for single CC terminal connection with Playwright testing.

## 📋 Prerequisites

Before starting, ensure you have:

### 1. **Python 3.9+ (64-bit)**
- Download from [python.org](https://www.python.org/downloads/)
- ✅ Check "Add Python to PATH" during installation
- Verify: `python --version` (should show 3.9.0 or higher)
- Verify 64-bit: `python -c "import sys; print(sys.maxsize > 2**32)"` (should print True)

### 2. **Visual C++ Redistributable** (for PyQt6)
- Download: [VC++ 2019 Redistributable x64](https://aka.ms/vs/17/release/vc_redist.x64.exe)
- Install and restart if prompted

### 3. **Git** (optional but recommended)
- Download from [git-scm.com](https://git-scm.com/download/win)

## 🚀 Quick Setup (10 minutes)

### Step 1: Run Setup Helper

First, run our setup helper to check your environment:

```cmd
cd WINTESTLAB
python setup_helper.py
```

This will:
- ✅ Check Python version and architecture
- ✅ Verify pip is working
- ✅ Check for Visual C++ Redistributable
- ✅ Test network ports
- ✅ Create default configuration
- ✅ Show your local IP addresses

### Step 2: Create Virtual Environment (Recommended)

```cmd
# Create virtual environment
python -m venv venv

# Activate it
venv\Scripts\activate

# Upgrade pip
python -m pip install --upgrade pip
```

**Note:** You'll need to activate the virtual environment each time you open a new terminal.

### Step 3: Install Python Dependencies

```cmd
# Use improved requirements file if available
pip install -r requirements_simple_improved.txt

# Or use original
pip install -r requirements_simple.txt
```

**Common Issues:**

If you see **"error: Microsoft Visual C++ 14.0 is required"**:
- Make sure you installed the Visual C++ Redistributable (Prerequisites #2)
- Try: `pip install --only-binary :all: PyQt6`

If you see **"pip is not recognized"**:
- Use: `python -m pip install -r requirements_simple.txt`

### Step 4: Install Playwright Browsers

```cmd
python -m playwright install
```

This downloads browser binaries (~300MB).

**Behind a corporate proxy?**
```cmd
set HTTPS_PROXY=http://proxy.company.com:8080
set HTTP_PROXY=http://proxy.company.com:8080
python -m playwright install
```

**Only need Chromium?**
```cmd
python -m playwright install chromium
```

### Step 5: Configure Windows Firewall

**Option A: Run as Administrator** (Recommended)
```cmd
# Open cmd as Administrator, then:
netsh advfirewall firewall add rule name="WinTestLab" dir=in action=allow protocol=TCP localport=8765
```

**Option B: Manual Configuration**
1. Open Windows Defender Firewall
2. Click "Allow an app or feature..."
3. Add Python.exe from your installation/venv
4. Check both Private and Public networks

### Step 6: Run WinTestLab Simple

```cmd
python simple_main.py
```

You should see:
- 🖥️ Dark-themed window titled "WinTestLab Simple - Playwright Testing"
- 🟡 WebSocket status: "Listening on port 8765"
- 📝 Test log showing "WinTestLab Simple started"
- 🌐 Your local IP addresses in the log

### Step 7: Test It's Working

1. Click **"Run Test"** with default settings
2. You should see:
   - Chromium browser launch
   - Navigate to the URL
   - Run position fix validation
   - Show results in log

## 🔗 Connecting from CLAUDETECHMAP

### Find Your Windows IP

Look in the WinTestLab log window for:
```
Local IP(s): 192.168.1.100
CC terminals should connect to: ws://192.168.1.100:8765
```

### Option 1: Python Test Client

From CLAUDETECHMAP server:
```bash
python simple_client_test.py 192.168.1.100
```

### Option 2: Node.js Test Client

```bash
node test_from_claudetechmap.js 192.168.1.100
```

### Option 3: Direct WebSocket

```javascript
const WebSocket = require('ws');
const ws = new WebSocket('ws://192.168.1.100:8765');

ws.on('open', () => {
    ws.send(JSON.stringify({
        type: 'test_request',
        test_config: {
            url: 'http://10.0.0.26:4004/tech-tree-from-working-latest.html',
            test_type: 'position_fix',
            browser: 'chromium'
        }
    }));
});
```

## 🔧 Configuration

### Default Config File

`wintestlab_config.json` is created automatically:

```json
{
  "websocket": {
    "port": 8765,
    "host": "0.0.0.0",
    "timeout": 30
  },
  "playwright": {
    "default_timeout": 30000,
    "screenshot_dir": "./screenshots",
    "headless": false
  },
  "defaults": {
    "test_url": "http://10.0.0.26:4004/tech-tree-from-working-latest.html",
    "browser": "chromium",
    "test_type": "position_fix"
  }
}
```

### Change Port

Edit `wintestlab_config.json`:
```json
"websocket": {
  "port": 9999,  // Your custom port
  ...
}
```

## 🐛 Troubleshooting

### Run Diagnostics First

```cmd
python setup_helper.py
```

### Common Issues

#### "ModuleNotFoundError: No module named 'PyQt6'"
```cmd
# Make sure virtual environment is activated
venv\Scripts\activate

# Reinstall
pip install --upgrade --force-reinstall PyQt6
```

#### "DLL load failed while importing QtCore"
- Install Visual C++ Redistributable 2019 x64
- Restart your computer
- Try again

#### "[WinError 10048] Only one usage of each socket address"
```cmd
# Find what's using port 8765
netstat -ano | findstr :8765

# Kill the process (replace 1234 with actual PID)
taskkill /PID 1234 /F
```

#### "WebSocket connection refused from CC terminal"
1. Check Windows IP hasn't changed: `ipconfig`
2. Check WinTestLab is running and shows "Listening"
3. Test local connection: `telnet localhost 8765`
4. Check firewall: `netsh advfirewall firewall show rule name="WinTestLab"`

#### "Playwright: Executable doesn't exist"
```cmd
# Reinstall browsers
python -m playwright install --force

# Or just Chromium
python -m playwright install --force chromium
```

#### "Browser launches but test fails immediately"
- Check the test URL is accessible from Windows laptop
- Try increasing timeout in config
- Check browser console for errors (F12)

### Debug Mode

Add to `simple_main.py` for more logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Check Logs

- Application log: `wintestlab.log`
- Error log: `wintestlab_error.log`
- Screenshots: `screenshots/` directory

## 📊 Performance Tips

1. **Use Chromium** - Fastest startup time
2. **Keep browser visible** - `headless: false` helps debug
3. **Reuse browser** - Modify code to keep browser instance
4. **Local caching** - Browsers cache resources automatically

## 🔐 Security Notes

1. **Local Network Only** - Default `0.0.0.0` binding
2. **No Authentication** - Add if needed for production
3. **Firewall Rules** - Only allow specific IPs if needed
4. **HTTPS/WSS** - Consider for sensitive data

## 📝 Message Protocol Reference

### Test Request (CC → WinTestLab)
```json
{
  "type": "test_request",
  "test_config": {
    "url": "http://example.com",
    "test_type": "position_fix",  // or "basic_load"
    "browser": "chromium"  // or "firefox", "webkit"
  }
}
```

### Test Result (WinTestLab → CC)
```json
{
  "type": "test_result",
  "result": {
    "passed": true,
    "message": "No nodes clustered at (0,0)",
    "details": {
      "totalNodes": 150,
      "validPositions": 150,
      "clusteredNodes": 0
    }
  }
}
```

## 🎯 Quick Validation Checklist

- [ ] Python 3.9+ (64-bit) installed
- [ ] Virtual environment created and activated
- [ ] All dependencies installed without errors
- [ ] Playwright browsers downloaded
- [ ] WinTestLab starts without errors
- [ ] WebSocket shows "Listening on port 8765"
- [ ] Local test works (Run Test button)
- [ ] Firewall configured
- [ ] Can connect from CLAUDETECHMAP server

## 💡 Pro Tips

1. **Save Time**: Keep WinTestLab running, browsers stay cached
2. **Multiple Tests**: Queue tests by sending multiple requests
3. **Custom Validation**: Add your own test methods
4. **Network Issues**: Use static IP for Windows laptop
5. **Debugging**: Watch browser DevTools during tests

---

**Ready to test!** This improved setup handles most Windows-specific issues automatically.
