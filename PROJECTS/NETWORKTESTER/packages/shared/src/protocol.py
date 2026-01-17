"""
Network Test Protocol Definitions
Defines message formats between controller and agent nodes.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional
import json


class TestType(Enum):
    """Available network test types."""
    BANDWIDTH = "bandwidth"
    LATENCY = "latency"
    PACKET_LOSS = "packet_loss"
    JITTER = "jitter"
    STRESS = "stress"


class MessageType(Enum):
    """Protocol message types."""
    PING = "ping"
    PONG = "pong"
    START_TEST = "start_test"
    TEST_ACK = "test_ack"
    TEST_RESULT = "test_result"
    ERROR = "error"


@dataclass
class Message:
    """Base protocol message."""
    type: MessageType
    payload: dict
    timestamp: float

    def to_json(self) -> str:
        return json.dumps({
            "type": self.type.value,
            "payload": self.payload,
            "timestamp": self.timestamp
        })

    @classmethod
    def from_json(cls, data: str) -> "Message":
        parsed = json.loads(data)
        return cls(
            type=MessageType(parsed["type"]),
            payload=parsed["payload"],
            timestamp=parsed["timestamp"]
        )


@dataclass
class TestConfig:
    """Configuration for a network test."""
    test_type: TestType
    duration_seconds: int = 10
    packet_size: int = 1024
    target_host: Optional[str] = None
    target_port: int = 5201

    def to_dict(self) -> dict:
        return {
            "test_type": self.test_type.value,
            "duration_seconds": self.duration_seconds,
            "packet_size": self.packet_size,
            "target_host": self.target_host,
            "target_port": self.target_port
        }


@dataclass
class TestResult:
    """Results from a network test."""
    test_type: TestType
    success: bool
    duration_ms: float
    metrics: dict  # Test-specific metrics
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "test_type": self.test_type.value,
            "success": self.success,
            "duration_ms": self.duration_ms,
            "metrics": self.metrics,
            "error": self.error
        }
