# NETWORKTESTER Agent

The agent node runs on the secondary RPI and responds to test commands from the controller.

## Installation

```bash
pip3 install -r requirements.txt
```

## Usage

```bash
# Check status
python3 -m src.main status

# Start agent server
python3 -m src.main start --port 5201
```

## Commands

| Command | Description |
|---------|-------------|
| `status` | Show agent status and network info |
| `start` | Start the agent server |

## Configuration

| Option | Default | Description |
|--------|---------|-------------|
| `--port` | 5201 | Port to listen on |
| `--bind` | 0.0.0.0 | Address to bind to |
