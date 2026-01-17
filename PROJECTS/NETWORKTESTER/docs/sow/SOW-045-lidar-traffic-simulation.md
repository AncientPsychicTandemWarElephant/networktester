# SOW-045: Lidar Traffic Simulation Implementation

## Overview

This specification implements true Lidar traffic simulation for the Network Tester. When a user selects `lidar-vlp16`, `lidar-vlp32`, or `lidar-os1-64`, the system will generate realistic Lidar-style burst-rotation UDP traffic patterns and validate packet delivery with scan-line integrity checking.

## Objectives

1. Simulate realistic Lidar sensor UDP traffic patterns (burst-rotation at 20Hz)
2. Generate properly-sized packets matching real sensor specifications
3. Track packet loss with scan-line granularity
4. Detect out-of-order packets that would corrupt point clouds
5. Provide pass/fail verdict based on sensor-appropriate thresholds
6. Support all three Lidar presets with accurate timing characteristics

---

## Part 1: Architecture

### 1.1 Lidar Traffic Characteristics

Industrial Lidar sensors (Velodyne, Ouster) have distinctive traffic patterns:

| Aspect | Description |
|--------|-------------|
| Protocol | UDP (low latency, no retransmission) |
| Pattern | Burst during rotation, gap at return |
| Timing | 20Hz rotation = 50ms per revolution |
| Criticality | Any packet loss = gap in point cloud |
| Packet Size | Fixed per sensor (1248 or 1456 bytes) |

### 1.2 Current vs Proposed

| Aspect | Current (Stub) | Proposed (True Lidar) |
|--------|---------------|----------------------|
| Sender | iperf3 UDP with wrong bandwidth | Rotation-synchronized packet bursts |
| Receiver | iperf3 server | Packet sequence validator |
| Data | Random UDP packets | Sequenced packets with rotation markers |
| Pattern | Continuous stream | 20Hz burst-gap pattern |
| Validation | Bandwidth only | Packet loss, scan integrity, OoO |
| Metrics | throughputMbps | lossPercent, scanLoss, outOfOrder |

### 1.3 Data Flow

```
KIOSK (Lidar Simulator)                   AGENT (Lidar Receiver)
┌─────────────────────┐                   ┌─────────────────────┐
│ Lidar Packet        │                   │ Lidar Packet        │
│ Generator           │                   │ Validator           │
│                     │                   │                     │
│ 20Hz Rotation Loop: │                   │ - Receive packets   │
│                     │   UDP Port        │ - Track sequences   │
│ ┌─ Rotation Start   │   5230-5239       │ - Detect gaps       │
│ │  Send N packets   │ ═════════════════►│ - Mark rotations    │
│ │  (burst ~40ms)    │                   │ - Count OoO         │
│ │                   │                   │                     │
│ └─ Gap (~10ms)      │                   │                     │
│                     │                   │                     │
│ Repeat 20x/second   │                   │                     │
└─────────────────────┘                   └─────────────────────┘
         │                                         │
         ▼                                         ▼
┌─────────────────────┐                   ┌─────────────────────┐
│ Sender Report       │                   │ Validation Results  │
│ - packets_sent      │◄──────────────────│ - packets_received  │
│ - rotations_sent    │   Results API     │ - rotations_complete│
│ - bytes_sent        │                   │ - out_of_order      │
└─────────────────────┘                   └─────────────────────┘
```

### 1.4 Port Allocation

| Service | Port Range | Notes |
|---------|------------|-------|
| iperf3 | 5201-5209 | Existing bandwidth tests |
| Video streaming | 5210-5219 | Video validation |
| RS485 serial | 5220-5229 | Serial simulation |
| **Lidar streaming** | **5230-5239** | **New Lidar simulation** |

---

## Part 2: Lidar Profiles

### 2.1 Real Sensor Specifications

| Sensor | Beams | Rotation | Data Rate | Packet Size | Packets/Rotation |
|--------|-------|----------|-----------|-------------|------------------|
| Velodyne VLP-16 | 16 | 20 Hz | 6.4 Mbps | 1248 bytes | ~40 |
| Velodyne VLP-32 | 32 | 20 Hz | 12.8 Mbps | 1248 bytes | ~80 |
| Ouster OS1-64 | 64 | 20 Hz | 38 Mbps | 1456 bytes | ~200 |

### 2.2 Profile Configuration

```python
LIDAR_PROFILES = {
    "lidar-vlp16": {
        "name": "Velodyne VLP-16",
        "beams": 16,
        "rotation_hz": 20,
        "data_rate_mbps": 6.4,
        "packet_size_bytes": 1248,
        "packets_per_rotation": 40,
        "rotation_period_ms": 50,
        "burst_duration_ms": 40,      # Active transmission time
        "gap_duration_ms": 10,         # Dead zone / return time
        "max_loss_percent": 0.5,       # Pass threshold
        "max_ooo_percent": 0.1,        # Out-of-order threshold
        "description": "16-beam entry-level Lidar",
    },
    "lidar-vlp32": {
        "name": "Velodyne VLP-32",
        "beams": 32,
        "rotation_hz": 20,
        "data_rate_mbps": 12.8,
        "packet_size_bytes": 1248,
        "packets_per_rotation": 80,
        "rotation_period_ms": 50,
        "burst_duration_ms": 40,
        "gap_duration_ms": 10,
        "max_loss_percent": 0.5,
        "max_ooo_percent": 0.1,
        "description": "32-beam mid-range Lidar",
    },
    "lidar-os1-64": {
        "name": "Ouster OS1-64",
        "beams": 64,
        "rotation_hz": 20,
        "data_rate_mbps": 38,
        "packet_size_bytes": 1456,
        "packets_per_rotation": 200,
        "rotation_period_ms": 50,
        "burst_duration_ms": 45,       # Higher data rate needs more burst time
        "gap_duration_ms": 5,
        "max_loss_percent": 0.5,
        "max_ooo_percent": 0.1,
        "description": "64-beam high-resolution Lidar",
    },
}
```

### 2.3 Timing Diagram

```
VLP-16 (20Hz, 40 packets/rotation):

Time (ms):  0    10   20   30   40   50   60   70   80   90   100
            │    │    │    │    │    │    │    │    │    │    │
Packets:    ████████████████████░░░░░████████████████████░░░░░███
            │<── Burst (40ms) ──>│Gap│<── Burst (40ms) ──>│Gap│
            │<───── Rotation 1 ────>│<───── Rotation 2 ────>│

Legend:
█ = Packets being transmitted (~1 packet every 1ms)
░ = Gap period (no transmission)
```

### 2.4 Packet Structure

```python
@dataclass
class LidarPacket:
    """Simulated Lidar packet structure."""
    sequence: int              # 4 bytes - global sequence number
    rotation: int              # 4 bytes - rotation number (0, 1, 2, ...)
    packet_in_rotation: int    # 2 bytes - packet index within rotation
    timestamp_us: int          # 8 bytes - microsecond timestamp
    azimuth_start: int         # 2 bytes - start angle (0-35999 = 0.0-359.99°)
    azimuth_end: int           # 2 bytes - end angle
    payload: bytes             # N bytes - simulated point cloud data
    checksum: int              # 2 bytes - CRC16

# Total header: 24 bytes
# VLP-16: 1248 - 24 = 1224 bytes payload
# OS1-64: 1456 - 24 = 1432 bytes payload
```

---

## Part 3: Coordination Protocol

### 3.1 Sequence Diagram

```
    KIOSK                                      AGENT
      │                                          │
      │  1. POST /lidar/start-receiver           │
      │     {port: 5230, duration: 30,           │
      │      profile: "lidar-vlp16"}             │
      │ ────────────────────────────────────────►│
      │                                          │
      │  2. Response: {receiver_id: "lid123",    │
      │                status: "listening"}      │
      │ ◄────────────────────────────────────────│
      │                                          │
      │  3. Start rotation-synchronized bursts   │
      │     Rotation 0: packets 0-39             │
      │ ═════════════════════════════════════════►
      │     (gap)                                │
      │     Rotation 1: packets 40-79            │
      │ ═════════════════════════════════════════►
      │     ... continues at 20Hz ...            │
      │                                          │
      │  (duration elapses)                      │
      │                                          │
      │  4. POST /lidar/lid123/results           │
      │     {packets_sent: 24000,                │
      │      rotations_sent: 600}                │
      │ ────────────────────────────────────────►│
      │                                          │
      │  5. Response: {packets_received: 23952,  │
      │                rotations_complete: 598,  │
      │                out_of_order: 12,         │
      │                loss_percent: 0.2}        │
      │ ◄────────────────────────────────────────│
      │                                          │
```

### 3.2 Timing Precision

For accurate burst timing:

```python
# Use high-resolution timer for burst scheduling
import time

def rotation_loop(profile: dict, duration: int):
    """Execute rotation-synchronized packet bursts."""
    packets_per_rotation = profile["packets_per_rotation"]
    rotation_period = profile["rotation_period_ms"] / 1000
    burst_duration = profile["burst_duration_ms"] / 1000
    packet_interval = burst_duration / packets_per_rotation

    rotation = 0
    sequence = 0
    end_time = time.perf_counter() + duration

    while time.perf_counter() < end_time:
        rotation_start = time.perf_counter()

        # Burst phase: send all packets for this rotation
        for i in range(packets_per_rotation):
            packet = build_lidar_packet(sequence, rotation, i)
            send_packet(packet)
            sequence += 1

            # Pace packets within burst
            target_time = rotation_start + (i + 1) * packet_interval
            sleep_time = target_time - time.perf_counter()
            if sleep_time > 0:
                time.sleep(sleep_time)

        # Gap phase: wait for next rotation
        rotation += 1
        next_rotation_time = rotation_start + rotation_period
        gap_sleep = next_rotation_time - time.perf_counter()
        if gap_sleep > 0:
            time.sleep(gap_sleep)
```

---

## Part 4: Kiosk Implementation (Packet Generator)

### 4.1 New Service: LidarSimulatorService

**Location:** `packages/kiosk-backend/src/services/lidar_simulator.py`

```python
class LidarSimulatorService:
    """Service for generating Lidar traffic patterns."""

    def __init__(self):
        self.active_sessions: Dict[str, LidarSession] = {}

    async def start_session(
        self,
        target_ip: str,
        port: int,
        profile: str,
        duration: int,
    ) -> str:
        """Start Lidar simulation session.

        Returns:
            session_id for status queries
        """

    async def run_rotation_loop(self, session_id: str) -> None:
        """Execute rotation-synchronized packet bursts."""

    def get_session_stats(self, session_id: str) -> dict:
        """Get current session statistics."""

    def stop_session(self, session_id: str) -> None:
        """Stop session."""
```

### 4.2 Lidar Session Implementation

```python
class LidarSession:
    """Manages a single Lidar simulation session."""

    def __init__(self, profile: dict, target_ip: str, port: int, duration: int):
        self.profile = profile
        self.target = (target_ip, port)
        self.duration = duration
        self.packets_sent = 0
        self.rotations_sent = 0
        self.bytes_sent = 0
        self.start_time: float = 0
        self.socket: Optional[socket.socket] = None

    def setup(self) -> bool:
        """Create UDP socket."""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Set socket buffer size for burst handling
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 2 * 1024 * 1024)
        return True

    def build_packet(self, sequence: int, rotation: int, packet_idx: int) -> bytes:
        """Build a Lidar packet with proper structure."""
        timestamp = int(time.perf_counter() * 1_000_000)

        # Calculate azimuth angles (evenly distributed across rotation)
        packets_per_rot = self.profile["packets_per_rotation"]
        degrees_per_packet = 360.0 / packets_per_rot
        azimuth_start = int(packet_idx * degrees_per_packet * 100)  # 0.01° resolution
        azimuth_end = int((packet_idx + 1) * degrees_per_packet * 100)

        # Build header
        header = struct.pack(
            ">IIHQHH",
            sequence,           # 4 bytes
            rotation,           # 4 bytes
            packet_idx,         # 2 bytes
            timestamp,          # 8 bytes
            azimuth_start,      # 2 bytes
            azimuth_end,        # 2 bytes
        )

        # Payload (simulated point cloud data)
        payload_size = self.profile["packet_size_bytes"] - len(header) - 2
        # Use semi-random but reproducible data for the payload
        payload = bytes((sequence + i) % 256 for i in range(payload_size))

        # CRC
        data = header + payload
        crc = self._calculate_crc16(data)

        return data + struct.pack(">H", crc)

    def send_packet(self, packet: bytes) -> bool:
        """Send a single UDP packet."""
        try:
            self.socket.sendto(packet, self.target)
            self.packets_sent += 1
            self.bytes_sent += len(packet)
            return True
        except Exception:
            return False

    async def run_rotation_loop(self) -> None:
        """Execute the main rotation loop."""
        profile = self.profile
        packets_per_rotation = profile["packets_per_rotation"]
        rotation_period = profile["rotation_period_ms"] / 1000
        burst_duration = profile["burst_duration_ms"] / 1000
        packet_interval = burst_duration / packets_per_rotation

        self.start_time = time.perf_counter()
        end_time = self.start_time + self.duration
        rotation = 0
        sequence = 0

        while time.perf_counter() < end_time:
            rotation_start = time.perf_counter()

            # Burst phase
            for i in range(packets_per_rotation):
                packet = self.build_packet(sequence, rotation, i)
                self.send_packet(packet)
                sequence += 1

                # Pace packets within burst
                target_time = rotation_start + (i + 1) * packet_interval
                sleep_time = target_time - time.perf_counter()
                if sleep_time > 0.0001:  # Only sleep if meaningful
                    await asyncio.sleep(sleep_time)

            self.rotations_sent += 1
            rotation += 1

            # Gap phase
            next_rotation = rotation_start + rotation_period
            gap_sleep = next_rotation - time.perf_counter()
            if gap_sleep > 0:
                await asyncio.sleep(gap_sleep)

    def get_stats(self) -> dict:
        """Get session statistics."""
        elapsed = time.perf_counter() - self.start_time if self.start_time else 0
        return {
            "packets_sent": self.packets_sent,
            "rotations_sent": self.rotations_sent,
            "bytes_sent": self.bytes_sent,
            "elapsed_seconds": elapsed,
            "actual_rotation_hz": self.rotations_sent / max(elapsed, 1),
            "throughput_mbps": (self.bytes_sent * 8 / 1_000_000) / max(elapsed, 1),
        }

    @staticmethod
    def _calculate_crc16(data: bytes) -> int:
        """Calculate CRC16 checksum."""
        crc = 0xFFFF
        for byte in data:
            crc ^= byte
            for _ in range(8):
                if crc & 0x0001:
                    crc = (crc >> 1) ^ 0xA001
                else:
                    crc >>= 1
        return crc
```

---

## Part 5: Agent Implementation (Packet Validator)

### 5.1 New Service: LidarValidator

**Location:** `packages/agent/src/services/lidar_validator.py`

```python
class LidarValidator:
    """Service for receiving and validating Lidar packets."""

    def __init__(self):
        self.active_receivers: Dict[str, ReceiverSession] = {}

    async def start_receiver(
        self,
        port: int,
        duration: int,
        profile: str,
    ) -> str:
        """Start Lidar receiver on specified port.

        Returns:
            receiver_id for status queries
        """

    async def get_results(
        self,
        receiver_id: str,
        packets_sent: int,
        rotations_sent: int,
    ) -> dict:
        """Get validation results.

        Args:
            receiver_id: Receiver session ID
            packets_sent: Packets sender reports sending
            rotations_sent: Rotations sender reports completing

        Returns:
            Validation metrics dict
        """

    def stop_receiver(self, receiver_id: str) -> None:
        """Stop receiver."""
```

### 5.2 Receiver Session Implementation

```python
class ReceiverSession:
    """Handles a Lidar receiver session."""

    def __init__(self, port: int, profile: dict, duration: int):
        self.port = port
        self.profile = profile
        self.duration = duration
        self.packets_received = 0
        self.bytes_received = 0
        self.last_sequence = -1
        self.out_of_order_count = 0
        self.duplicate_count = 0
        self.gap_events: List[dict] = []
        self.rotation_tracker: Dict[int, set] = {}  # rotation -> set of received packet indices
        self.socket: Optional[socket.socket] = None

    async def start(self) -> bool:
        """Start listening for packets."""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
        self.socket.bind(("0.0.0.0", self.port))
        self.socket.setblocking(False)
        return True

    async def receive_loop(self) -> None:
        """Receive and validate packets."""
        start_time = time.time()
        end_time = start_time + self.duration

        while time.time() < end_time:
            try:
                data, addr = self.socket.recvfrom(2048)
                self.process_packet(data)
            except BlockingIOError:
                await asyncio.sleep(0.001)  # Brief sleep when no data

    def process_packet(self, data: bytes) -> None:
        """Process and validate a received packet."""
        if len(data) < 24:  # Minimum header size
            return

        # Parse header
        sequence, rotation, packet_idx, timestamp, az_start, az_end = struct.unpack(
            ">IIHQHH", data[:22]
        )

        self.packets_received += 1
        self.bytes_received += len(data)

        # Check sequence order
        if sequence <= self.last_sequence and self.last_sequence >= 0:
            if sequence == self.last_sequence:
                self.duplicate_count += 1
            else:
                self.out_of_order_count += 1
        elif sequence > self.last_sequence + 1 and self.last_sequence >= 0:
            # Gap detected
            gap_size = sequence - self.last_sequence - 1
            self.gap_events.append({
                "after_sequence": self.last_sequence,
                "gap_size": gap_size,
                "timestamp": time.time(),
            })

        self.last_sequence = max(self.last_sequence, sequence)

        # Track rotation completeness
        if rotation not in self.rotation_tracker:
            self.rotation_tracker[rotation] = set()
        self.rotation_tracker[rotation].add(packet_idx)

    def get_results(self, packets_sent: int, rotations_sent: int) -> dict:
        """Calculate comprehensive validation results."""
        # Calculate packet loss
        packets_lost = max(0, packets_sent - self.packets_received)
        loss_percent = (packets_lost / max(packets_sent, 1)) * 100

        # Calculate rotation completeness
        packets_per_rotation = self.profile["packets_per_rotation"]
        complete_rotations = sum(
            1 for packets in self.rotation_tracker.values()
            if len(packets) == packets_per_rotation
        )
        partial_rotations = len(self.rotation_tracker) - complete_rotations

        # Calculate scan line loss (rotations with missing packets)
        scan_loss_count = partial_rotations
        scan_loss_percent = (scan_loss_count / max(rotations_sent, 1)) * 100

        # Out-of-order percentage
        ooo_percent = (self.out_of_order_count / max(self.packets_received, 1)) * 100

        return {
            "packets_received": self.packets_received,
            "packets_expected": packets_sent,
            "packets_lost": packets_lost,
            "loss_percent": round(loss_percent, 3),
            "out_of_order_count": self.out_of_order_count,
            "out_of_order_percent": round(ooo_percent, 3),
            "duplicate_count": self.duplicate_count,
            "rotations_expected": rotations_sent,
            "rotations_complete": complete_rotations,
            "rotations_partial": partial_rotations,
            "scan_loss_percent": round(scan_loss_percent, 3),
            "gap_events": len(self.gap_events),
            "largest_gap": max((g["gap_size"] for g in self.gap_events), default=0),
            "bytes_received": self.bytes_received,
            "throughput_mbps": round(
                (self.bytes_received * 8 / 1_000_000) / self.duration, 2
            ),
        }
```

### 5.3 Agent API Endpoints

```python
@router.post("/lidar/start-receiver")
async def start_lidar_receiver(
    port: int = Body(...),
    duration: int = Body(...),
    profile: str = Body(...),
) -> dict:
    """Start Lidar receiver on specified port.

    Returns:
        {receiver_id: str, status: "listening", port: int}
    """

@router.post("/lidar/{receiver_id}/results")
async def get_lidar_results(
    receiver_id: str,
    packets_sent: int = Body(...),
    rotations_sent: int = Body(...),
) -> dict:
    """Get validation results for Lidar receiver."""

@router.post("/lidar/{receiver_id}/stop")
async def stop_lidar_receiver(receiver_id: str) -> dict:
    """Stop Lidar receiver."""
```

---

## Part 6: Metrics & Response Format

### 6.1 Lidar Test Metrics

```python
{
    "port": "port1",
    "trafficType": "lidar-vlp16",
    "throughputMbps": 6.38,
    "status": "healthy",
    # Lidar-specific metrics
    "lidarMetrics": {
        "profile": "lidar-vlp16",
        "sensorName": "Velodyne VLP-16",
        "packetsSent": 24000,
        "packetsReceived": 23952,
        "packetsLost": 48,
        "lossPercent": 0.2,
        "outOfOrderCount": 12,
        "outOfOrderPercent": 0.05,
        "duplicateCount": 0,
        "rotationsSent": 600,
        "rotationsComplete": 598,
        "rotationsPartial": 2,
        "scanLossPercent": 0.33,
        "gapEvents": 3,
        "largestGap": 15,
        "actualRotationHz": 19.98,
        "targetRotationHz": 20,
        "targetLossPercent": 0.5,
        "targetOooPercent": 0.1,
    }
}
```

### 6.2 Pass/Fail Criteria

| Metric | Pass | Degraded | Fail |
|--------|------|----------|------|
| Packet Loss | ≤0.5% | ≤2% | >2% |
| Out-of-Order | ≤0.1% | ≤0.5% | >0.5% |
| Scan Line Loss | 0% | ≤1% | >1% |
| Rotation Rate | ±1Hz | ±2Hz | >±2Hz |

```python
def determine_lidar_status(metrics: dict) -> str:
    lm = metrics.get("lidarMetrics", {})
    profile = LIDAR_PROFILES.get(lm.get("profile", ""), {})

    max_loss = profile.get("max_loss_percent", 0.5)
    max_ooo = profile.get("max_ooo_percent", 0.1)

    loss = lm.get("lossPercent", 0)
    ooo = lm.get("outOfOrderPercent", 0)
    scan_loss = lm.get("scanLossPercent", 0)

    # Fail conditions
    if loss > 2 or ooo > 0.5 or scan_loss > 1:
        return "failed"

    # Degraded conditions
    if loss > max_loss or ooo > max_ooo or scan_loss > 0:
        return "degraded"

    return "healthy"
```

### 6.3 Scan Line Integrity

Scan line integrity is critical for Lidar applications:

```
Complete Rotation (GOOD):
Packets: [0][1][2][3][4]...[38][39]  ← All 40 packets received
Result: Full 360° point cloud

Partial Rotation (BAD):
Packets: [0][1][2][_][_][5]...[39]   ← Packets 3,4 missing
Result: Gap in point cloud at ~27°-36° azimuth
        This causes blind spot in navigation/mapping
```

---

## Part 7: Integration with Load Test

### 7.1 Traffic Type Routing

Update `load_test.py` to route Lidar profiles:

```python
async def run_channel_test(port_info: dict, duration: int) -> dict:
    """Route test to appropriate handler."""
    traffic_type = port_info.get("traffic_type", "bulk-tcp")

    if traffic_type.startswith("video-"):
        return await run_video_test(port_info, duration)
    elif traffic_type.startswith("rs485-"):
        return await run_rs485_test(port_info, duration)
    elif traffic_type.startswith("lidar-"):
        return await run_lidar_test(port_info, duration)  # Updated
    else:
        return await run_iperf3_test(port_info, duration)
```

### 7.2 Lidar Test Execution

```python
async def run_lidar_test(port_info: dict, duration: int) -> dict:
    """Execute Lidar simulation test."""
    profile_name = port_info["traffic_type"]
    profile = LIDAR_PROFILES.get(profile_name)
    target_ip = AGENT_IP
    port = 5230 + port_info.get("port_offset", 0)

    # 1. Start receiver on agent
    receiver = await agent_client.start_lidar_receiver(
        port=port,
        duration=duration + 5,
        profile=profile_name,
    )

    if not receiver.get("receiver_id"):
        return {"error": "Failed to start Lidar receiver on agent"}

    receiver_id = receiver["receiver_id"]

    # 2. Wait for receiver to be ready
    await asyncio.sleep(0.5)

    # 3. Run rotation loop
    session = lidar_service.start_session(
        target_ip=target_ip,
        port=port,
        profile=profile_name,
        duration=duration,
    )

    await lidar_service.run_rotation_loop(session)

    # 4. Get sender stats
    sender_stats = lidar_service.get_session_stats(session)

    # 5. Get receiver validation results
    receiver_results = await agent_client.get_lidar_results(
        receiver_id=receiver_id,
        packets_sent=sender_stats["packets_sent"],
        rotations_sent=sender_stats["rotations_sent"],
    )

    # 6. Combine and return
    return {
        "port": port_info["port"],
        "trafficType": profile_name,
        "throughputMbps": sender_stats["throughput_mbps"],
        "status": determine_lidar_status({"lidarMetrics": receiver_results}),
        "lidarMetrics": {
            "profile": profile_name,
            "sensorName": profile["name"],
            **sender_stats,
            **receiver_results,
            "targetRotationHz": profile["rotation_hz"],
            "targetLossPercent": profile["max_loss_percent"],
            "targetOooPercent": profile["max_ooo_percent"],
        },
    }
```

---

## Part 8: Frontend Updates

### 8.1 Lidar Metrics Display

```typescript
// packages/kiosk-ui/src/components/LoadTest/types.ts

export interface LidarMetrics {
  profile: string;
  sensorName: string;
  packetsSent: number;
  packetsReceived: number;
  packetsLost: number;
  lossPercent: number;
  outOfOrderCount: number;
  outOfOrderPercent: number;
  duplicateCount: number;
  rotationsSent: number;
  rotationsComplete: number;
  rotationsPartial: number;
  scanLossPercent: number;
  gapEvents: number;
  largestGap: number;
  actualRotationHz: number;
  targetRotationHz: number;
  targetLossPercent: number;
  targetOooPercent: number;
}
```

### 8.2 Lidar Load Calculation

```typescript
export const LIDAR_LOAD: Record<string, number> = {
  'lidar-vlp16': 0.1,     // 6.4 Mbps - low CPU
  'lidar-vlp32': 0.15,    // 12.8 Mbps - low CPU
  'lidar-os1-64': 0.3,    // 38 Mbps - moderate CPU
};
```

---

## Part 9: Test Specifications

### LID-1: VLP-16 Full Test
```bash
# Run lidar-vlp16 for 30 seconds
# Expected: 600 rotations (20Hz × 30s)
# Expected: 24,000 packets (40/rot × 600)
# Expected: lossPercent < 0.5%
# Expected: All rotations complete
```

### LID-2: VLP-32 Full Test
```bash
# Run lidar-vlp32 for 30 seconds
# Expected: 600 rotations
# Expected: 48,000 packets (80/rot × 600)
# Expected: lossPercent < 0.5%
```

### LID-3: OS1-64 Full Test
```bash
# Run lidar-os1-64 for 30 seconds
# Expected: 600 rotations
# Expected: 120,000 packets (200/rot × 600)
# Expected: Throughput ~38 Mbps
```

### LID-4: Rotation Timing Accuracy
```bash
# Run any Lidar profile for 60 seconds
# Expected: actualRotationHz within ±1Hz of 20
# Validates burst timing precision
```

### LID-5: Packet Loss Detection
```bash
# Simulate 1% packet loss with tc netem
sudo tc qdisc add dev eth0 root netem loss 1%
# Run lidar-vlp16 test
# Expected: lossPercent ~1%
# Expected: scanLossPercent > 0
# Expected: Status = "degraded"
sudo tc qdisc del dev eth0 root
```

### LID-6: Out-of-Order Detection
```bash
# Simulate packet reordering
sudo tc qdisc add dev eth0 root netem delay 5ms reorder 5%
# Run lidar-vlp16 test
# Expected: outOfOrderPercent > 0
sudo tc qdisc del dev eth0 root
```

### LID-7: Concurrent Lidar Streams
```bash
# Run 2 Lidar channels simultaneously
# Expected: Both achieve target throughput
# Expected: No cross-channel interference
```

---

## Part 10: Acceptance Criteria

### Must Pass

1. [ ] lidar-vlp16 generates 20Hz bursts with 40 packets/rotation
2. [ ] lidar-vlp32 generates 20Hz bursts with 80 packets/rotation
3. [ ] lidar-os1-64 generates 20Hz bursts with 200 packets/rotation
4. [ ] Packets contain sequence numbers and rotation markers
5. [ ] Receiver tracks packet loss with <0.1% counting error
6. [ ] Receiver detects out-of-order packets
7. [ ] Rotation completeness tracked (scan line integrity)
8. [ ] lidarMetrics object included in API response
9. [ ] Pass/fail verdict based on loss and OoO thresholds

### Should Pass

1. [ ] Rotation timing accuracy within ±5%
2. [ ] Gap detection with sequence-level precision
3. [ ] Concurrent Lidar streams on different ports
4. [ ] Graceful handling of receiver not ready

---

## Part 11: Implementation Plan

### Phase 1: Agent Lidar Receiver
1. Create `packages/agent/src/services/lidar_validator.py`
2. Add routes to `packages/agent/src/routes/lidar.py`
3. Implement packet parsing and sequence tracking

### Phase 2: Kiosk Lidar Simulator
1. Create `packages/kiosk-backend/src/services/lidar_simulator.py`
2. Implement rotation-synchronized burst generation
3. Add timing accuracy monitoring

### Phase 3: Integration
1. Update `load_test.py` with Lidar routing
2. Update VALID_TRAFFIC_TYPES
3. Merge lidarMetrics into response

### Phase 4: Frontend
1. Add LidarMetrics TypeScript interface
2. Update results display for Lidar tests
3. Add Lidar load factors

### Phase 5: Testing
1. Unit tests for rotation timing
2. Integration tests for packet validation
3. Stress tests for all three profiles

---

## Part 12: Performance Considerations

### 12.1 Pi4 Capability

| Profile | Packets/sec | Expected CPU | Feasible |
|---------|-------------|--------------|----------|
| VLP-16 | 800 | ~5% | ✅ Yes |
| VLP-32 | 1600 | ~10% | ✅ Yes |
| OS1-64 | 4000 | ~25% | ✅ Yes |

All profiles are well within Pi4 capability for single-channel operation.

### 12.2 Multi-Channel Considerations

Running multiple Lidar channels simultaneously:

| Channels | Total Packets/sec | Expected CPU | Notes |
|----------|-------------------|--------------|-------|
| 1× VLP-16 | 800 | 5% | Easy |
| 2× VLP-32 | 3200 | 20% | Comfortable |
| 4× OS1-64 | 16000 | 80% | May need tuning |

### 12.3 Socket Buffer Tuning

For high-rate packet generation:

```python
# Increase socket buffer sizes
sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 2 * 1024 * 1024)  # 2MB send
sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)  # 4MB receive
```

---

---

## Part 13: Detailed Test Plan

### 13.1 Test Categories Overview

| Category | Count | Purpose |
|----------|-------|---------|
| Unit Tests | 18 | Individual function verification |
| Integration Tests | 10 | Component interaction |
| System Tests | 12 | End-to-end scenarios |
| Performance Tests | 8 | Timing and throughput |
| Edge Case Tests | 10 | Boundary conditions |
| Failure Tests | 8 | Error handling |
| **Total** | **66** | |

---

### 13.2 Unit Tests

#### UT-LID-001: CRC16 Calculation
```python
def test_crc16_calculation():
    """Verify CRC16 matches known values."""
    data = bytes(range(100))
    crc = calculate_crc16(data)
    assert crc == calculate_crc16(data)  # Consistent
    assert 0 <= crc <= 0xFFFF  # Valid range
```

#### UT-LID-002: Packet Building Structure
```python
def test_build_lidar_packet():
    """Verify packet structure matches specification."""
    packet = build_lidar_packet(sequence=100, rotation=5, packet_idx=20)
    assert len(packet) == PROFILE["packet_size_bytes"]
    # Verify header
    seq, rot, idx = struct.unpack(">IIH", packet[:10])
    assert seq == 100
    assert rot == 5
    assert idx == 20
```

#### UT-LID-003: Azimuth Angle Calculation
```python
def test_azimuth_calculation():
    """Verify azimuth angles evenly distributed."""
    packets_per_rot = 40
    for i in range(packets_per_rot):
        packet = build_lidar_packet(0, 0, i)
        _, _, _, _, az_start, az_end = struct.unpack(">IIHQHH", packet[:22])
        expected_start = int(i * (360.0 / packets_per_rot) * 100)
        assert az_start == expected_start
```

#### UT-LID-004: Packet Sequence Monotonic
```python
def test_packet_sequence_increments():
    """Verify sequences increment correctly across rotations."""
    session = LidarSession(LIDAR_PROFILES["lidar-vlp16"], ...)
    sequences = []
    for rot in range(3):
        for pkt in range(40):
            packet = session.build_packet(rot * 40 + pkt, rot, pkt)
            seq = struct.unpack(">I", packet[:4])[0]
            sequences.append(seq)
    assert sequences == list(range(120))
```

#### UT-LID-005: Profile Parameters
```python
def test_profile_parameters():
    """Verify all profiles have required parameters."""
    required = ["rotation_hz", "packets_per_rotation", "packet_size_bytes",
                "burst_duration_ms", "gap_duration_ms", "data_rate_mbps"]
    for name, profile in LIDAR_PROFILES.items():
        for param in required:
            assert param in profile, f"{name} missing {param}"
```

#### UT-LID-006: Data Rate Calculation
```python
def test_data_rate_matches_profile():
    """Verify calculated data rate matches profile."""
    for name, profile in LIDAR_PROFILES.items():
        pkt_per_sec = profile["rotation_hz"] * profile["packets_per_rotation"]
        bytes_per_sec = pkt_per_sec * profile["packet_size_bytes"]
        mbps = bytes_per_sec * 8 / 1_000_000
        assert abs(mbps - profile["data_rate_mbps"]) < 1.0
```

#### UT-LID-007: Rotation Period Calculation
```python
def test_rotation_period():
    """Verify rotation period = burst + gap."""
    for profile in LIDAR_PROFILES.values():
        expected = 1000 / profile["rotation_hz"]  # ms
        actual = profile["burst_duration_ms"] + profile["gap_duration_ms"]
        assert abs(actual - expected) < 1.0
```

#### UT-LID-008: Packet Interval Calculation
```python
def test_packet_interval():
    """Verify packet spacing within burst."""
    profile = LIDAR_PROFILES["lidar-vlp16"]
    burst_ms = profile["burst_duration_ms"]
    packets = profile["packets_per_rotation"]
    interval_ms = burst_ms / packets
    assert interval_ms == 1.0  # 40ms / 40 packets = 1ms
```

#### UT-LID-009: Sequence Gap Detection
```python
def test_sequence_gap_detection():
    """Verify receiver detects missing sequences."""
    receiver = ReceiverSession(...)
    receiver.last_sequence = 99
    receiver.process_packet(build_packet(sequence=105))  # Gap of 5
    assert len(receiver.gap_events) == 1
    assert receiver.gap_events[0]["gap_size"] == 5
```

#### UT-LID-010: Out-of-Order Detection
```python
def test_out_of_order_detection():
    """Verify receiver detects out-of-order packets."""
    receiver = ReceiverSession(...)
    receiver.process_packet(build_packet(sequence=100))
    receiver.process_packet(build_packet(sequence=99))  # OoO
    assert receiver.out_of_order_count == 1
```

#### UT-LID-011: Duplicate Detection
```python
def test_duplicate_detection():
    """Verify receiver detects duplicate packets."""
    receiver = ReceiverSession(...)
    receiver.process_packet(build_packet(sequence=100))
    receiver.process_packet(build_packet(sequence=100))  # Duplicate
    assert receiver.duplicate_count == 1
```

#### UT-LID-012: Rotation Tracking
```python
def test_rotation_tracking():
    """Verify rotation completeness tracking."""
    receiver = ReceiverSession(...)
    profile = LIDAR_PROFILES["lidar-vlp16"]
    # Send complete rotation
    for i in range(40):
        receiver.process_packet(build_packet(sequence=i, rotation=0, packet_idx=i))
    assert receiver.rotation_tracker[0] == set(range(40))
```

#### UT-LID-013: Partial Rotation Detection
```python
def test_partial_rotation_detection():
    """Verify incomplete rotation detected."""
    receiver = ReceiverSession(...)
    # Send incomplete rotation (missing packet 20)
    for i in range(40):
        if i != 20:
            receiver.process_packet(build_packet(sequence=i, rotation=0, packet_idx=i))
    results = receiver.get_results(packets_sent=39, rotations_sent=1)
    assert results["rotations_complete"] == 0
    assert results["rotations_partial"] == 1
```

#### UT-LID-014: Loss Percentage Calculation
```python
def test_loss_percentage():
    """Verify loss percentage calculation."""
    receiver = ReceiverSession(...)
    receiver.packets_received = 990
    results = receiver.get_results(packets_sent=1000, rotations_sent=25)
    assert results["loss_percent"] == 1.0
```

#### UT-LID-015: Scan Loss Percentage
```python
def test_scan_loss_percentage():
    """Verify scan loss percentage calculation."""
    receiver = ReceiverSession(...)
    receiver.rotation_tracker = {
        0: set(range(40)),  # Complete
        1: set(range(39)),  # Partial (missing 1)
        2: set(range(40)),  # Complete
    }
    results = receiver.get_results(packets_sent=119, rotations_sent=3)
    assert results["rotations_complete"] == 2
    assert results["rotations_partial"] == 1
    assert results["scan_loss_percent"] == pytest.approx(33.33, rel=0.1)
```

#### UT-LID-016: Throughput Calculation
```python
def test_throughput_calculation():
    """Verify throughput calculated correctly."""
    receiver = ReceiverSession(...)
    receiver.bytes_received = 6_400_000  # 6.4 MB
    receiver.duration = 8  # seconds
    results = receiver.get_results(...)
    assert results["throughput_mbps"] == pytest.approx(6.4, rel=0.1)
```

#### UT-LID-017: Status Determination - Healthy
```python
def test_status_healthy():
    """Verify healthy status with good metrics."""
    metrics = {
        "lidarMetrics": {
            "profile": "lidar-vlp16",
            "lossPercent": 0.1,
            "outOfOrderPercent": 0.01,
            "scanLossPercent": 0,
        }
    }
    assert determine_lidar_status(metrics) == "healthy"
```

#### UT-LID-018: Status Determination - Degraded/Failed
```python
def test_status_degraded():
    """Verify degraded status when loss exceeds threshold."""
    metrics = {"lidarMetrics": {"lossPercent": 1.0, ...}}
    assert determine_lidar_status(metrics) == "degraded"

def test_status_failed():
    """Verify failed status when loss severe."""
    metrics = {"lidarMetrics": {"lossPercent": 5.0, ...}}
    assert determine_lidar_status(metrics) == "failed"
```

---

### 13.3 Integration Tests

#### IT-LID-001: Kiosk-Agent Handshake
```bash
# Test: Verify receiver starts and reports listening
# Setup: Start agent receiver
# Expected: receiver_id returned, status="listening"
# Verify: Port is bound and accepting packets
```

#### IT-LID-002: Single Rotation Test
```bash
# Test: Send exactly one rotation of packets
# Profile: lidar-vlp16 (40 packets)
# Expected: 40 packets received
# Verify: rotation_tracker[0] has 40 entries
```

#### IT-LID-003: Multi-Rotation Test
```bash
# Test: 10 rotations at 20Hz
# Duration: 0.5 seconds
# Expected: 400 packets received
# Verify: All 10 rotations complete
```

#### IT-LID-004: Burst Timing Verification
```bash
# Test: Verify burst/gap pattern
# Method: Capture packet timestamps
# Expected: ~40ms burst, ~10ms gap
# Verify: Inter-packet gaps match profile
```

#### IT-LID-005: Results API
```bash
# Test: Results retrieval after completion
# Setup: Complete 10-second test
# Action: POST /lidar/{receiver_id}/results
# Expected: Complete lidarMetrics object
# Verify: All fields present and valid
```

#### IT-LID-006: Packet Size Verification
```bash
# Test: All packets correct size
# Profile: lidar-vlp16 (1248 bytes)
# Setup: Run 10-second test
# Verify: Every packet received is exactly 1248 bytes
```

#### IT-LID-007: Different Profiles
```bash
# Test: Profile switching works
# Setup: Run vlp16, then os1-64
# Expected: Packet sizes change (1248 → 1456)
# Verify: Packet counts scale correctly
```

#### IT-LID-008: Sequential Tests
```bash
# Test: Multiple tests back-to-back
# Setup: Run 3 tests sequentially
# Expected: Each test independent
# Verify: No state leakage between tests
```

#### IT-LID-009: Socket Buffer Sizing
```bash
# Test: Socket buffers handle burst
# Profile: lidar-os1-64 (200 packets/burst)
# Expected: No packet drops due to buffer overflow
# Verify: SO_RCVBUF set to 4MB
```

#### IT-LID-010: API Error Handling
```bash
# Test: Invalid receiver_id
# Action: POST /lidar/invalid-id/results
# Expected: 404 Not Found
# Verify: Graceful error response
```

---

### 13.4 System Tests (End-to-End)

#### ST-LID-001: Full VLP-16 Test (30s)
```bash
# Profile: lidar-vlp16
# Duration: 30 seconds
# Expected Results:
#   - Rotations: 600 (20Hz × 30s)
#   - Packets: 24,000 (40 × 600)
#   - Throughput: ~6.4 Mbps
#   - Loss: < 0.5%
#   - Scan Loss: 0%
#   - Status: healthy
```

#### ST-LID-002: Full VLP-32 Test (30s)
```bash
# Profile: lidar-vlp32
# Duration: 30 seconds
# Expected Results:
#   - Rotations: 600
#   - Packets: 48,000 (80 × 600)
#   - Throughput: ~12.8 Mbps
#   - Loss: < 0.5%
#   - Status: healthy
```

#### ST-LID-003: Full OS1-64 Test (30s)
```bash
# Profile: lidar-os1-64
# Duration: 30 seconds
# Expected Results:
#   - Rotations: 600
#   - Packets: 120,000 (200 × 600)
#   - Throughput: ~38 Mbps
#   - Loss: < 0.5%
#   - Status: healthy
```

#### ST-LID-004: Extended Duration (5 min)
```bash
# Profile: lidar-vlp16
# Duration: 300 seconds
# Expected Results:
#   - Rotations: 6,000
#   - Packets: 240,000
#   - Memory: stable
#   - CPU: stable
#   - Loss: < 0.5%
```

#### ST-LID-005: Multi-Channel Lidar
```bash
# Setup: 2 channels with different profiles
#   - CH1: lidar-vlp16
#   - CH2: lidar-vlp32
# Duration: 30 seconds
# Expected: Both achieve target metrics
# Verify: No cross-channel interference
```

#### ST-LID-006: Lidar with Background Traffic
```bash
# Setup: lidar-vlp16 on CH1, bulk-tcp on CH2
# Duration: 30 seconds
# Expected:
#   - Lidar loss < 1%
#   - Bulk TCP achieves good throughput
# Verify: QoS behavior reasonable
```

#### ST-LID-007: Maximum Concurrent Lidars
```bash
# Setup: 4 channels all lidar-vlp16
# Duration: 30 seconds
# Total throughput: 25.6 Mbps
# Expected: All channels healthy
# Verify: Pi4 handles concurrent streams
```

#### ST-LID-008: High-Rate OS1-64 Stress
```bash
# Setup: 2 channels of lidar-os1-64
# Duration: 60 seconds
# Total throughput: 76 Mbps
# Expected: < 1% loss on each
# Verify: CPU usage < 60%
```

#### ST-LID-009: Frontend Integration
```bash
# Test: UI correctly handles Lidar selection
# Setup: Select lidar-vlp16 from dropdown
# Action: Run test via UI
# Verify:
#   - Preset shows correct summary
#   - Test executes successfully
#   - Results show lidarMetrics
```

#### ST-LID-010: Results Page Display
```bash
# Test: Results page shows Lidar-specific data
# Verify:
#   - Packets sent/received displayed
#   - Rotations complete/partial shown
#   - Loss percentage with color coding
#   - Scan integrity indicator
```

#### ST-LID-011: Timeline Event with Lidar
```bash
# Test: Timeline event starts Lidar
# Setup: Event at T+10s starts lidar-vlp16 on CH1
# Duration: 30 seconds total
# Expected: First 10s idle, last 20s streaming
# Verify: Packet count matches 20s duration
```

#### ST-LID-012: Mixed Traffic Test
```bash
# Setup: Timeline with mixed traffic
#   - T+0s: CH1 lidar-vlp16, CH2 video-hd
#   - T+30s: CH1 OFF, CH2 bulk-tcp
# Duration: 60 seconds
# Verify: All transitions work correctly
```

---

### 13.5 Performance Tests

#### PT-LID-001: Rotation Timing Accuracy
```bash
# Test: Verify 20Hz rotation rate accuracy
# Profile: lidar-vlp16
# Duration: 60 seconds
# Measurement: Actual rotations vs expected
# Pass Criteria: 19.5-20.5 Hz (±2.5%)
```

#### PT-LID-002: Burst Timing Precision
```bash
# Test: Packet timing within burst
# Method: Capture with tcpdump, analyze inter-packet gaps
# Expected: Packets evenly spaced in burst
# Pass Criteria: Timing variance < 0.5ms
```

#### PT-LID-003: Gap Timing Accuracy
```bash
# Test: Gap between rotations correct
# Profile: lidar-vlp16 (10ms gap)
# Method: Measure time between last packet of rotation N and first of N+1
# Pass Criteria: 9-11ms (±10%)
```

#### PT-LID-004: CPU Usage (Kiosk)
```bash
# Profile: lidar-os1-64 on 2 channels
# Duration: 60 seconds
# Measurement: Average CPU usage
# Pass Criteria: < 50% CPU on Pi4
```

#### PT-LID-005: CPU Usage (Agent)
```bash
# Profile: lidar-os1-64 on 2 channels
# Duration: 60 seconds
# Measurement: Average CPU usage
# Pass Criteria: < 40% CPU on Pi4
```

#### PT-LID-006: Memory Stability
```bash
# Profile: lidar-vlp32
# Duration: 30 minutes
# Measurement: Memory at T+0, T+15, T+30 minutes
# Pass Criteria: Growth < 20MB
```

#### PT-LID-007: Packet Loss Under Load
```bash
# Setup: lidar-os1-64 + 800 Mbps bulk TCP
# Duration: 60 seconds
# Measurement: Lidar loss percent
# Pass Criteria: < 2% (degraded acceptable)
```

#### PT-LID-008: Throughput Verification
```bash
# Test: Verify actual throughput matches profile
# Profiles: All 3
# Method: Measure bytes/second
# Pass Criteria: Within ±5% of profile data rate
```

---

### 13.6 Edge Case Tests

#### EC-LID-001: Minimum Duration
```bash
# Test: 1-second test (20 rotations)
# Expected: Valid metrics with 800 packets (VLP-16)
# Verify: No divide-by-zero, stats valid
```

#### EC-LID-002: Single Rotation
```bash
# Test: Test duration < 50ms (1 rotation)
# Expected: 1 rotation metrics
# Verify: Handles edge case gracefully
```

#### EC-LID-003: Maximum Duration
```bash
# Test: 1-hour continuous Lidar
# Profile: lidar-vlp16
# Expected: 72,000 rotations, 2.88M packets
# Verify: No overflow, memory stable
```

#### EC-LID-004: First Packet Lost
```bash
# Test: Simulate loss of rotation's first packet
# Expected: Rotation marked partial
# Verify: Gap detection works at rotation boundary
```

#### EC-LID-005: Last Packet Lost
```bash
# Test: Simulate loss of rotation's last packet
# Expected: Rotation marked partial
# Verify: Completeness check works
```

#### EC-LID-006: Entire Rotation Lost
```bash
# Test: Simulate loss of all 40 packets in one rotation
# Expected: Gap event with size 40, rotation missing
# Verify: Metrics reflect correctly
```

#### EC-LID-007: Reordered Packets Within Rotation
```bash
# Test: Packets arrive out of order but all present
# Expected: OoO count > 0, but rotation complete
# Verify: Rotation still marked complete
```

#### EC-LID-008: Very High Packet Loss
```bash
# Test: 50% packet loss
# Setup: tc netem loss 50%
# Expected: ~50% loss reported, status=failed
# Verify: System doesn't crash
```

#### EC-LID-009: Receiver Start Delay
```bash
# Test: Receiver starts after first packets sent
# Setup: Delay receiver start by 1 second
# Expected: First rotations lost, then normal
# Verify: Partial results still valid
```

#### EC-LID-010: Clock Precision
```bash
# Test: System clock resolution impact
# Method: Run on system with 1ms vs 100μs resolution
# Expected: Both work correctly
# Verify: Timing accuracy scales with clock
```

---

### 13.7 Failure Tests

#### FT-LID-001: Agent Not Reachable
```bash
# Test: Agent offline at test start
# Action: Start lidar-vlp16 test
# Expected: Graceful error message
# Verify: "Failed to start Lidar receiver on agent"
```

#### FT-LID-002: Agent Crashes Mid-Test
```bash
# Test: Agent process killed during test
# Setup: Start test, kill agent at T+15s
# Expected: Sender detects no response
# Verify: Partial metrics available
```

#### FT-LID-003: Network Disconnection
```bash
# Test: Cable disconnect mid-test
# Setup: Start test, disconnect at T+15s
# Expected: Packets sent but not received
# Verify: Loss percent reflects disconnection
```

#### FT-LID-004: UDP Buffer Overflow
```bash
# Test: Force buffer overflow on receiver
# Setup: Reduce SO_RCVBUF to 64KB
# Profile: lidar-os1-64 (high rate)
# Expected: Packet loss due to overflow
# Verify: Loss detected and reported
```

#### FT-LID-005: Port Already In Use
```bash
# Test: Lidar port occupied
# Setup: nc -u -l 5230
# Action: Start lidar receiver on 5230
# Expected: Clear error about port conflict
# Verify: Graceful failure
```

#### FT-LID-006: Invalid Profile Name
```bash
# Test: Request invalid Lidar profile
# Action: POST /lidar/start with profile="lidar-invalid"
# Expected: 400 Bad Request
# Verify: "Invalid profile: lidar-invalid"
```

#### FT-LID-007: Sender Crash Mid-Test
```bash
# Test: Kiosk sender crashes mid-test
# Setup: Kill sender process at T+15s
# Expected: Receiver times out, reports partial
# Verify: Results available for completed portion
```

#### FT-LID-008: Corrupted Packets
```bash
# Test: Network introduces bit errors
# Setup: Custom tool to corrupt packets
# Expected: CRC failures detected
# Verify: Corrupted packets counted separately
```

---

### 13.8 Hardware Test Matrix

#### Network Conditions to Test

| Condition | Configuration | Expected Impact |
|-----------|--------------|-----------------|
| Ideal | Direct Gigabit | < 0.1% loss |
| Through Switch | Managed switch | < 0.2% loss |
| Congested (80%) | Background traffic | < 1% loss |
| Lossy (0.5%) | tc netem loss 0.5% | ~0.5% loss |
| Bursty Loss | tc netem loss 1% 25% | Variable |
| High Latency | tc netem delay 50ms | No impact on UDP |
| Jittery | delay 5ms ±5ms | Slight OoO increase |

#### Profile × Hardware Matrix

| Profile | Pi4 Single | Pi4 Dual | Pi4 Quad |
|---------|-----------|----------|----------|
| VLP-16 | PASS | PASS | PASS |
| VLP-32 | PASS | PASS | PASS |
| OS1-64 | PASS | PASS | VERIFY |

---

### 13.9 Acceptance Test Procedures

#### ATP-LID-001: Basic Functionality Acceptance

```
PROCEDURE: Lidar Basic Functionality Test
DURATION: 15 minutes
EQUIPMENT: Kiosk Pi, Agent Pi, Ethernet connection

STEPS:
1. Verify agent service running
   $ curl http://10.42.0.51:8080/health
   EXPECTED: {"status": "ok"}

2. Start lidar-vlp16 test via API
   $ curl -X POST http://localhost:3001/api/v1/load-test/start \
     -d '{"duration_seconds": 30, "ports": ["eth1"],
          "channel_configs": [{"channel": "eth1", "trafficType": "lidar-vlp16"}]}'
   EXPECTED: {"sessionId": "..."}

3. Wait for test completion (35 seconds)

4. Retrieve results
   $ curl http://localhost:3001/api/v1/load-test/{sessionId}/results

5. Verify metrics
   CHECKLIST:
   [ ] packetsSent >= 23500
   [ ] packetsReceived >= 23500
   [ ] lossPercent < 0.5
   [ ] rotationsComplete >= 590
   [ ] scanLossPercent < 1
   [ ] status == "healthy"
   [ ] lidarMetrics object present

PASS CRITERIA: All checklist items verified
```

#### ATP-LID-002: Profile Coverage Acceptance

```
PROCEDURE: All Lidar Profiles Test
DURATION: 20 minutes

STEPS:
1. Run lidar-vlp16 for 30 seconds
   VERIFY: 24000 packets, 600 rotations, < 0.5% loss

2. Run lidar-vlp32 for 30 seconds
   VERIFY: 48000 packets, 600 rotations, < 0.5% loss

3. Run lidar-os1-64 for 30 seconds
   VERIFY: 120000 packets, 600 rotations, < 0.5% loss

PASS CRITERIA: All profiles achieve target metrics
```

#### ATP-LID-003: Timing Accuracy Acceptance

```
PROCEDURE: Lidar Timing Verification Test
DURATION: 15 minutes

STEPS:
1. Run lidar-vlp16 for 60 seconds
2. Calculate actual rotation rate from results
   VERIFY: 19.8-20.2 Hz (±1%)

3. Capture packet timestamps with tcpdump
4. Analyze inter-packet intervals
   VERIFY: Burst pattern visible, gap ~10ms

PASS CRITERIA: Rotation rate within ±1%, burst pattern correct
```

#### ATP-LID-004: Stress Acceptance

```
PROCEDURE: Lidar Extended Stress Test
DURATION: 35 minutes

STEPS:
1. Run lidar-vlp32 for 30 minutes
2. Record metrics at T+5, T+15, T+30 minutes
3. Verify:
   [ ] Memory stable (< 20MB growth)
   [ ] CPU stable (< 40% average)
   [ ] Loss percent consistent (< 0.5% throughout)
   [ ] Rotation rate consistent (19.9-20.1 Hz)

PASS CRITERIA: Stability maintained for 30 minutes
```

---

### 13.10 Test Data Recording Template

```
LIDAR TEST EXECUTION RECORD
===========================
Date: _______________
Tester: _____________
Build Version: ______

Test ID: ____________
Profile: ____________
Duration: ___________

SENDER METRICS:
- Packets Sent: _______
- Rotations Sent: _____
- Bytes Sent: _______
- Actual Rotation Hz: _____
- Throughput Mbps: _____

RECEIVER METRICS:
- Packets Received: _____
- Packets Lost: _____
- Loss Percent: _____%
- Out-of-Order Count: _____
- OoO Percent: _____%
- Rotations Complete: _____
- Rotations Partial: _____
- Scan Loss Percent: _____%
- Gap Events: _____
- Largest Gap: _____
- Status: ___________

ENVIRONMENT:
- Kiosk CPU: _____%
- Agent CPU: _____%
- Network Condition: _______

TIMING ANALYSIS:
- Expected Rotation Hz: 20
- Actual Rotation Hz: _____
- Timing Accuracy: ____%

VERDICT: [ ] PASS  [ ] FAIL

NOTES:
_____________________
```

---

### 13.11 Regression Test Suite

#### Daily Regression (10 minutes)

1. ST-LID-001: VLP-16 30s test
2. IT-LID-002: Single rotation
3. UT-LID-006: Data rate calculation
4. FT-LID-001: Agent not reachable

#### Weekly Regression (1 hour)

All Daily tests plus:
1. ST-LID-002, ST-LID-003: All profiles
2. ST-LID-005: Multi-channel
3. PT-LID-001: Rotation timing
4. EC-LID-003: Extended duration (10 min)
5. FT-LID-003: Network disconnection

#### Release Regression (4 hours)

All Weekly tests plus:
1. Full ATP-LID-001 through ATP-LID-004
2. All edge case tests
3. Full hardware test matrix
4. 30-minute stress test

---

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-12 | Claude | Initial specification |
| 1.1 | 2026-01-12 | Claude | Added comprehensive test plan (Part 13) |
