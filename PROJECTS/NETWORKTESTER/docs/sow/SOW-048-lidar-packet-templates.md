# SOW-048: Lidar Packet Template Pre-allocation

## Overview

This specification continues the throughput optimization from SOW-047. While SOW-047 eliminated per-packet sleeps and improved rotation timing to target (19.5Hz), the OS1-64 profile still only achieves 56% of target packet rate due to per-packet construction overhead.

## Problem Analysis

### 1.1 Current Performance Gap

| Profile | Target pps | Achieved pps | Gap |
|---------|-----------|--------------|-----|
| VLP-16 | 800 | 772 | 96% ✓ |
| VLP-32 | 1,600 | 1,528 | 95% ✓ |
| OS1-64 | 4,000 | 2,260 | **56%** ✗ |

### 1.2 Per-Packet Overhead Analysis

Current `_build_packet()` performs these operations **for every packet**:

```python
# 1. Import statement (Python import cache lookup)
import struct

# 2. Timestamp calculation
timestamp_us = time.time_ns() // 1000

# 3. Azimuth calculation (division + multiplication + modulo)
degrees_per_packet = 360.0 / packets_per_rotation
azimuth_start = int(packet_index * degrees_per_packet * 100) % 36000
azimuth_end = int((packet_index + 1) * degrees_per_packet * 100) % 36000

# 4. Header struct packing (creates new bytes object)
header = struct.pack(">HIIHQHH", ...)

# 5. Payload allocation (creates 1200+ byte array)
payload = bytes([packet_index & 0xFF] * payload_size)

# 6. Concatenation (creates new bytes object)
data = header + payload

# 7. CRC calculation (iterates all bytes)
crc = self._calculate_crc16(data)

# 8. Final concatenation
return data + struct.pack(">H", crc)
```

For OS1-64 at 4000 pps, this creates **~16,000 temporary objects per second**.

### 1.3 Optimization Opportunity

Most packet content is **static per packet_index**:
- Magic number: constant
- Packet index: fixed per template
- Azimuth start/end: fixed per template
- Payload: fixed per template (just `packet_index` repeated)

Only **3 fields change** per packet:
- Sequence number (4 bytes)
- Rotation ID (4 bytes)
- Timestamp (8 bytes)

**Solution**: Pre-build packet templates with placeholders, then do in-place updates.

---

## Part 1: Packet Template System

### 1.1 Template Structure

Pre-allocate one `bytearray` per packet_index in each profile:

```python
class PacketTemplates:
    """Pre-allocated packet templates for fast packet generation."""

    def __init__(self, profile: str):
        profile_info = LIDAR_PROFILES[profile]
        self.packet_size = profile_info["packet_size_bytes"]
        self.packets_per_rotation = profile_info["packets_per_rotation"]

        # Pre-compute azimuth values
        degrees_per_packet = 360.0 / self.packets_per_rotation
        self.azimuth_values = []
        for i in range(self.packets_per_rotation):
            az_start = int(i * degrees_per_packet * 100) % 36000
            az_end = int((i + 1) * degrees_per_packet * 100) % 36000
            self.azimuth_values.append((az_start, az_end))

        # Pre-build templates (one per packet_index)
        self.templates: List[bytearray] = []
        for packet_index in range(self.packets_per_rotation):
            template = self._build_template(packet_index)
            self.templates.append(template)

        # Pre-compute CRC for static portions
        self.payload_crcs: List[int] = []
        for packet_index in range(self.packets_per_rotation):
            # CRC of payload portion (static)
            payload_start = HEADER_SIZE
            payload_end = self.packet_size - CRC_SIZE
            payload_crc = self._partial_crc(self.templates[packet_index][payload_start:payload_end])
            self.payload_crcs.append(payload_crc)
```

### 1.2 Template Layout

```
Offset  Size  Field           Static?
------  ----  -------------   -------
0       2     MAGIC           Yes (pre-filled)
2       4     SEQUENCE        No (update in-place)
6       4     ROTATION_ID     No (update in-place)
10      2     PKT_INDEX       Yes (pre-filled)
12      8     TIMESTAMP       No (update in-place)
20      2     AZ_START        Yes (pre-filled)
22      2     AZ_END          Yes (pre-filled)
24      N     PAYLOAD         Yes (pre-filled)
24+N    2     CRC16           No (recalculate)
```

### 1.3 In-Place Update Method

```python
def get_packet(self, packet_index: int, sequence: int, rotation_id: int) -> bytes:
    """Get packet with dynamic fields updated in-place."""
    template = self.templates[packet_index]

    # Update dynamic fields using struct.pack_into (no allocation)
    timestamp_us = time.time_ns() // 1000
    struct.pack_into(">I", template, 2, sequence)      # offset 2
    struct.pack_into(">I", template, 6, rotation_id)   # offset 6
    struct.pack_into(">Q", template, 12, timestamp_us) # offset 12

    # Calculate CRC only over header (24 bytes) - payload CRC is pre-computed
    header_crc = self._header_crc(template[:HEADER_SIZE])
    final_crc = self._combine_crc(header_crc, self.payload_crcs[packet_index])
    struct.pack_into(">H", template, self.packet_size - 2, final_crc)

    return bytes(template)
```

---

## Part 2: Incremental CRC Optimization

### 2.1 Problem

CRC16 over 1456 bytes (OS1-64) requires 1456 iterations per packet.

### 2.2 Solution: Split CRC

Since payload is static, pre-compute payload CRC. Only compute header CRC (24 bytes) per packet, then combine.

```python
# CRC combination for CRC-16/MODBUS
def _combine_crc(self, crc1: int, crc2: int, len2: int) -> int:
    """Combine two CRC values."""
    # For MODBUS CRC, we need to continue CRC1 over zeros of len2
    # then XOR with CRC2
    crc = crc1
    for _ in range(len2):
        crc = (crc >> 8) ^ CRC16_TABLE[(crc ^ 0) & 0xFF]
    return crc ^ crc2
```

Actually, for simplicity, we can just compute CRC over the full packet since the template is already in memory. The bigger win is eliminating object allocations.

### 2.3 Simplified Approach

Since we're using `bytearray` templates that are modified in-place, we can compute CRC over the entire buffer efficiently:

```python
def get_packet(self, packet_index: int, sequence: int, rotation_id: int) -> memoryview:
    """Get packet as memoryview (zero-copy)."""
    template = self.templates[packet_index]

    # Update dynamic fields in-place
    timestamp_us = time.time_ns() // 1000
    struct.pack_into(">I", template, 2, sequence)
    struct.pack_into(">I", template, 6, rotation_id)
    struct.pack_into(">Q", template, 12, timestamp_us)

    # Compute CRC over header + payload
    crc = self._calculate_crc16(memoryview(template)[:-2])
    struct.pack_into(">H", template, self.packet_size - 2, crc)

    # Return memoryview for zero-copy send
    return memoryview(template)
```

---

## Part 3: Implementation

### 3.1 Add PacketTemplates Class

**File**: `packages/kiosk-backend/src/services/lidar_simulator.py`

```python
import struct  # Move to module level

class PacketTemplates:
    """Pre-allocated packet templates for high-throughput packet generation (SOW-048)."""

    def __init__(self, profile: str):
        """Initialize templates for a Lidar profile.

        Args:
            profile: Lidar profile name
        """
        profile_info = LIDAR_PROFILES.get(profile, LIDAR_PROFILES["lidar-vlp16"])
        self.packet_size = profile_info["packet_size_bytes"]
        self.packets_per_rotation = profile_info["packets_per_rotation"]
        payload_size = self.packet_size - HEADER_SIZE - CRC_SIZE

        # Pre-compute azimuth values for each packet index
        degrees_per_packet = 360.0 / self.packets_per_rotation

        # Pre-build templates (one per packet_index)
        self.templates: List[bytearray] = []
        for packet_index in range(self.packets_per_rotation):
            template = bytearray(self.packet_size)

            # Fill static header fields
            az_start = int(packet_index * degrees_per_packet * 100) % 36000
            az_end = int((packet_index + 1) * degrees_per_packet * 100) % 36000

            struct.pack_into(">H", template, 0, LIDAR_MAGIC)      # Magic
            # Sequence at offset 2 - updated per packet
            # Rotation at offset 6 - updated per packet
            struct.pack_into(">H", template, 10, packet_index)    # Packet index
            # Timestamp at offset 12 - updated per packet
            struct.pack_into(">H", template, 20, az_start)        # Azimuth start
            struct.pack_into(">H", template, 22, az_end)          # Azimuth end

            # Fill payload with pattern
            payload_byte = packet_index & 0xFF
            for i in range(HEADER_SIZE, HEADER_SIZE + payload_size):
                template[i] = payload_byte

            self.templates.append(template)

    def get_packet(self, packet_index: int, sequence: int, rotation_id: int) -> memoryview:
        """Get packet with dynamic fields updated.

        Args:
            packet_index: Index within rotation (0 to packets_per_rotation-1)
            sequence: Global sequence number
            rotation_id: Current rotation number

        Returns:
            memoryview: Packet data ready for sending
        """
        template = self.templates[packet_index]

        # Update dynamic fields in-place (no allocation)
        timestamp_us = time.time_ns() // 1000
        struct.pack_into(">I", template, 2, sequence)
        struct.pack_into(">I", template, 6, rotation_id)
        struct.pack_into(">Q", template, 12, timestamp_us)

        # Calculate CRC over header + payload
        crc = 0xFFFF
        for i in range(self.packet_size - CRC_SIZE):
            crc = (crc >> 8) ^ CRC16_TABLE[(crc ^ template[i]) & 0xFF]
        struct.pack_into(">H", template, self.packet_size - 2, crc)

        return memoryview(template)
```

### 3.2 Update SimulatorSession

Add template reference to session:

```python
@dataclass
class SimulatorSession:
    # ... existing fields ...

    # SOW-048: Packet templates
    _templates: Optional[PacketTemplates] = None
```

### 3.3 Update _run_simulation

```python
async def _run_simulation(self, session_id: str) -> None:
    """Optimized Lidar simulation with packet templates (SOW-048)."""
    session = self._sessions.get(session_id)
    if not session or not session.sock:
        return

    profile_info = LIDAR_PROFILES.get(session.profile, {})
    rotation_hz = profile_info.get("rotation_hz", 20)
    packets_per_rotation = profile_info.get("packets_per_rotation", 40)

    rotation_period = 1.0 / rotation_hz
    target = (session.target_ip, session.port)

    # SOW-048: Initialize packet templates
    templates = PacketTemplates(session.profile)

    start_time = time.perf_counter()
    sequence = 0
    rotation_id = 0
    loop = asyncio.get_event_loop()

    try:
        while session.status == "sending":
            elapsed = time.perf_counter() - start_time
            if elapsed >= session.duration:
                break

            rotation_start = time.perf_counter()

            # Send burst using templates
            for packet_index in range(packets_per_rotation):
                if session.status != "sending":
                    break

                # SOW-048: Get pre-built packet (only updates dynamic fields)
                packet = templates.get_packet(packet_index, sequence, rotation_id)

                try:
                    await loop.sock_sendto(session.sock, packet, target)
                    session.packets_sent += 1
                    session.bytes_sent += len(packet)
                    sequence = (sequence + 1) & 0xFFFFFFFF
                except Exception as e:
                    logger.debug(f"Packet send error: {e}")

            session.rotations_sent += 1
            rotation_id = (rotation_id + 1) & 0xFFFFFFFF

            burst_elapsed = time.perf_counter() - rotation_start
            remaining = rotation_period - burst_elapsed
            if remaining > 0.001:
                await asyncio.sleep(remaining)

        session.status = "completed"
        # ... rest of completion logic ...
```

---

## Part 4: Expected Performance

### 4.1 Overhead Reduction

| Operation | Before (per packet) | After (per packet) |
|-----------|--------------------|--------------------|
| struct.pack() calls | 2 | 0 (pack_into) |
| bytes() allocations | 3 | 0 |
| Division operations | 1 | 0 (pre-computed) |
| Multiplication ops | 4 | 0 (pre-computed) |
| Modulo operations | 2 | 0 (pre-computed) |
| Memory allocations | ~4 | 0 |

### 4.2 Expected Results

| Profile | Before SOW-048 | After SOW-048 | Target |
|---------|----------------|---------------|--------|
| VLP-16 | 772 pps | ~800 pps | 800 |
| VLP-32 | 1,528 pps | ~1,600 pps | 1,600 |
| OS1-64 | 2,260 pps | ~3,500+ pps | 4,000 |

### 4.3 Test Expectations

| Test | Before | After |
|------|--------|-------|
| LID-1 (VLP-16) | PASS | PASS |
| LID-2 (VLP-32) | FAIL (0.18% loss) | PASS |
| LID-3 (OS1-64) | FAIL (56%) | PASS (≥80%) |
| LIDM-1 | PASS | PASS |
| LIDM-2 | PASS | PASS |
| LIDA-1a/b | PASS | PASS |
| LIDA-2 | PASS | PASS |
| LIDS-1 | PASS | PASS |
| LIDS-2 | PASS | PASS |
| LIDS-3 (OS1-64 30s) | FAIL | PASS |

**Target**: 11/11 tests passing (was 8/11)

---

## Part 5: Files to Modify

| File | Changes |
|------|---------|
| `packages/kiosk-backend/src/services/lidar_simulator.py` | Add PacketTemplates class, update _run_simulation |

---

## Acceptance Criteria

1. ✅ PacketTemplates class implemented with pre-built templates
2. ✅ struct.pack_into used for zero-allocation updates
3. ✅ memoryview returned for zero-copy sending
4. ✅ Templates initialized once per session
5. ✅ OS1-64 achieves ≥80% of target packet rate (3,200+ pps)
6. ✅ LID-3 test passes
7. ✅ LIDS-3 test passes
8. ✅ Lidar validation: ≥10/11 tests pass
