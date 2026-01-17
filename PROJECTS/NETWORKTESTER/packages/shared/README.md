# NETWORKTESTER Shared

Common utilities and protocol definitions used by both controller and agent nodes.

## Contents

### protocol.py

Defines the communication protocol between controller and agent:

- `TestType` - Enum of available test types
- `MessageType` - Protocol message types
- `Message` - Base message class with JSON serialization
- `TestConfig` - Test configuration parameters
- `TestResult` - Test result data structure

## Usage

```python
from protocol import TestType, TestConfig, Message

# Create a test configuration
config = TestConfig(
    test_type=TestType.BANDWIDTH,
    duration_seconds=10,
    target_host="10.0.0.49"
)

# Serialize to dict
config_dict = config.to_dict()
```
