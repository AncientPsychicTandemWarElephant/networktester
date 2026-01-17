# NETWORKTESTER Controller

The controller node orchestrates network tests and collects results from agent nodes.

## Installation

```bash
pip3 install -r requirements.txt
```

## Usage

```bash
# Check status
python3 -m src.main status

# Connect to agent
python3 -m src.main connect --agent 10.0.0.X

# Run bandwidth test
python3 -m src.main test --agent 10.0.0.X --type bandwidth

# Run all tests
python3 -m src.main test --agent 10.0.0.X --type all
```

## Commands

| Command | Description |
|---------|-------------|
| `status` | Show controller status |
| `connect` | Test connection to agent |
| `test` | Run network test against agent |

## Test Types

- `bandwidth` - Maximum throughput measurement
- `latency` - Round-trip time measurement
- `packet_loss` - Reliability under load
- `jitter` - Latency variance
- `stress` - Combined load test
- `all` - Run all test types
