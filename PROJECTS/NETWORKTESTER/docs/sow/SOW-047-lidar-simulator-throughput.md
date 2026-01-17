# SOW-047: Lidar Simulator Throughput Optimization

## Overview

This specification addresses critical throughput issues in the Lidar simulator that cause validation test failures. The simulator is only achieving ~1/3 of expected packet rates due to Python/asyncio overhead compounding across per-packet operations.

## Problem Analysis

### 1.1 Observed Behavior

Test results show severe throughput degradation:

| Profile | Expected Packets (10s) | Actual Packets | Rate Achieved |
|---------|------------------------|----------------|---------------|
| VLP-16 | 8,000 | 2,720 | 34% |
| VLP-32 | 16,000 | 2,720 | 17% |
| OS1-64 | 40,000 | 2,600 | 6.5% |

Rotation timing:
- **Expected**: 20 Hz (50ms per rotation)
- **Actual**: 6.6-6.8 Hz (~147ms per rotation)

### 1.2 Root Causes

#### 1.2.1 Per-Packet asyncio.sleep() Overhead

The current implementation calls `asyncio.sleep()` after every packet:

```python
# Current code (lidar_simulator.py:259-260)
if packet_index < packets_per_rotation - 1:
    await asyncio.sleep(inter_packet_time * 0.9)
```

For VLP-16 (40 packets/rotation):
- `inter_packet_time = 40ms / 40 = 1ms`
- Each `asyncio.sleep()` has ~1-3ms overhead on Raspberry Pi
- 40 sleep calls × 2ms overhead = **80ms overhead per rotation** (vs 40ms burst target)

#### 1.2.2 CRC16 Calculation Overhead

The CRC16 is calculated byte-by-byte for each packet:

```python
# Current code (lidar_simulator.py:346-364)
def _calculate_crc16(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:  # 1200+ bytes per packet!
        crc ^= byte
        for _ in range(8):
            ...
```

For VLP-16 (1248 bytes/packet):
- ~1248 iterations × 8 bit ops = ~10,000 operations per packet
- 40 packets/rotation = **400,000 operations per rotation**

#### 1.2.3 Packet Building Overhead

Each packet is built from scratch with `struct.pack()` and byte array creation:
- Memory allocation for each packet
- No buffer reuse

### 1.3 Impact

- **LID-1, LID-2, LID-3**: FAIL (insufficient packets)
- **LIDM-2**: FAIL (rotation timing outside ±10%)
- **LIDS-1, LIDS-3**: FAIL (throughput too low)

---

## Objectives

1. Achieve ≥95% of target packet rate for all Lidar profiles
2. Maintain rotation timing within ±10% of target (18-22 Hz for 20Hz profile)
3. Pass all 11 Lidar validation tests

---

## Part 1: Burst-Based Sending (Eliminate Per-Packet Sleeps)

### 1.1 New Approach

Send entire rotation burst without inter-packet sleeps, then wait for next rotation:

```python
async def _run_simulation(self, session_id: str) -> None:
    """Optimized burst-based Lidar simulation."""
    # ... setup ...

    rotation_period = 1.0 / rotation_hz  # 50ms

    while session.status == "sending":
        rotation_start = time.perf_counter()

        # Send all packets in rotation as fast as possible (no sleeps)
        for packet_index in range(packets_per_rotation):
            packet = self._get_packet(rotation_id, sequence, packet_index)
            await loop.sock_sendto(session.sock, packet, target)
            session.packets_sent += 1
            sequence += 1

        session.rotations_sent += 1
        rotation_id += 1

        # Calculate remaining time until next rotation
        elapsed = time.perf_counter() - rotation_start
        wait_time = rotation_period - elapsed
        if wait_time > 0:
            await asyncio.sleep(wait_time)
```

### 1.2 Benefit

- Eliminates 39+ `asyncio.sleep()` calls per rotation
- Reduces from ~80ms overhead to ~2ms overhead per rotation
- Allows burst to complete in ~5-10ms instead of ~150ms

---

## Part 2: Pre-computed CRC Table

### 2.1 CRC16 Lookup Table

Replace byte-by-byte calculation with table-based lookup:

```python
# Pre-compute CRC16 lookup table (once at module load)
CRC16_TABLE = []
for i in range(256):
    crc = i
    for _ in range(8):
        if crc & 0x0001:
            crc = (crc >> 1) ^ 0xA001
        else:
            crc >>= 1
    CRC16_TABLE.append(crc)

@staticmethod
def _calculate_crc16_fast(data: bytes) -> int:
    """Calculate CRC16 using lookup table."""
    crc = 0xFFFF
    for byte in data:
        crc = (crc >> 8) ^ CRC16_TABLE[(crc ^ byte) & 0xFF]
    return crc
```

### 2.2 Benefit

- Reduces from 8 operations per byte to 1 lookup per byte
- ~8x faster CRC calculation

---

## Part 3: Pre-allocated Packet Buffers

### 3.1 Buffer Pool

Pre-allocate packet buffers to avoid per-packet memory allocation:

```python
class LidarSimulatorService:
    def __init__(self):
        self._sessions: Dict[str, SimulatorSession] = {}
        # Pre-allocated packet buffers per profile
        self._packet_buffers: Dict[str, List[bytearray]] = {}

    def _init_packet_buffers(self, profile: str) -> None:
        """Pre-allocate packet buffers for a profile."""
        profile_info = LIDAR_PROFILES.get(profile, {})
        packet_size = profile_info.get("packet_size_bytes", 1248)
        packets_per_rotation = profile_info.get("packets_per_rotation", 40)

        # Allocate one rotation's worth of buffers
        buffers = [bytearray(packet_size) for _ in range(packets_per_rotation)]
        self._packet_buffers[profile] = buffers

    def _get_packet(self, rotation_id: int, sequence: int, packet_index: int) -> bytes:
        """Get pre-allocated and populated packet."""
        buffer = self._packet_buffers[self._current_profile][packet_index]
        self._populate_packet_header(buffer, rotation_id, sequence, packet_index)
        return bytes(buffer)
```

### 3.2 Benefit

- Eliminates per-packet memory allocation
- Reduces GC pressure

---

## Part 4: High-Precision Timing

### 4.1 Use time.perf_counter()

Replace `time.time()` with `time.perf_counter()` for higher precision:

```python
# Current
start_time = time.time()
elapsed = time.time() - start_time

# Optimized
start_time = time.perf_counter()
elapsed = time.perf_counter() - start_time
```

### 4.2 Benefit

- `time.perf_counter()` has microsecond resolution vs millisecond
- More accurate timing for high-frequency operations

---

## Part 5: Implementation Details

### 5.1 File Changes

**File**: `packages/kiosk-backend/src/services/lidar_simulator.py`

#### 5.1.1 Add CRC16 Lookup Table (after line 91)

```python
# Pre-computed CRC16 lookup table for fast calculation
CRC16_TABLE = []
for _i in range(256):
    _crc = _i
    for _ in range(8):
        if _crc & 0x0001:
            _crc = (_crc >> 1) ^ 0xA001
        else:
            _crc >>= 1
    CRC16_TABLE.append(_crc)
```

#### 5.1.2 Replace _calculate_crc16() (lines 346-364)

```python
@staticmethod
def _calculate_crc16(data: bytes) -> int:
    """Calculate CRC16 using pre-computed lookup table.

    Args:
        data: Data to calculate CRC for

    Returns:
        int: CRC16 value
    """
    crc = 0xFFFF
    for byte in data:
        crc = (crc >> 8) ^ CRC16_TABLE[(crc ^ byte) & 0xFF]
    return crc
```

#### 5.1.3 Replace _run_simulation() (lines 197-291)

```python
async def _run_simulation(self, session_id: str) -> None:
    """Optimized Lidar simulation with burst-based sending.

    SOW-047: Eliminates per-packet sleeps for improved throughput.
    """
    session = self._sessions.get(session_id)
    if not session or not session.sock:
        return

    profile_info = LIDAR_PROFILES.get(session.profile, {})
    rotation_hz = profile_info.get("rotation_hz", 20)
    packets_per_rotation = profile_info.get("packets_per_rotation", 40)
    packet_size = profile_info.get("packet_size_bytes", 1248)

    rotation_period = 1.0 / rotation_hz  # 50ms for 20Hz
    target = (session.target_ip, session.port)

    start_time = time.perf_counter()
    sequence = 0
    rotation_id = 0
    loop = asyncio.get_event_loop()

    try:
        while session.status == "sending":
            # Check duration
            elapsed = time.perf_counter() - start_time
            if elapsed >= session.duration:
                break

            # Track rotation timing
            rotation_start = time.perf_counter()

            # SOW-047: Send entire burst without per-packet sleeps
            for packet_index in range(packets_per_rotation):
                if session.status != "sending":
                    break

                # Build and send packet
                packet = self._build_packet(
                    rotation_id=rotation_id,
                    sequence=sequence,
                    packet_index=packet_index,
                    packet_size=packet_size,
                    packets_per_rotation=packets_per_rotation,
                )

                try:
                    await loop.sock_sendto(session.sock, packet, target)
                    session.packets_sent += 1
                    session.bytes_sent += len(packet)
                    sequence = (sequence + 1) & 0xFFFFFFFF
                except Exception as e:
                    logger.debug(f"Packet send error for {session_id}: {e}")

            session.rotations_sent += 1
            rotation_id = (rotation_id + 1) & 0xFFFFFFFF

            # SOW-047: Single sleep per rotation (not per packet)
            burst_elapsed = time.perf_counter() - rotation_start
            remaining = rotation_period - burst_elapsed
            if remaining > 0.001:  # Only sleep if >1ms remaining
                await asyncio.sleep(remaining)

        # Complete
        session.status = "completed"
        session.actual_duration = time.perf_counter() - start_time
        if session.actual_duration > 0:
            session.actual_rotation_hz = session.rotations_sent / session.actual_duration
        else:
            session.actual_rotation_hz = 0

        logger.info(
            f"Lidar simulator {session_id} completed: "
            f"{session.packets_sent} packets, {session.rotations_sent} rotations, "
            f"{session.actual_rotation_hz:.1f} Hz"
        )

    except Exception as e:
        session.status = "failed"
        session.error_message = str(e)
        logger.error(f"Lidar simulator {session_id} failed: {e}")
    finally:
        if session.sock:
            try:
                session.sock.close()
            except Exception:
                pass
```

---

## Part 6: Expected Results

### 6.1 Performance Improvement

| Metric | Before | After | Improvement |
|--------|--------|-------|-------------|
| VLP-16 packets/10s | 2,720 | ~8,000 | 3x |
| VLP-32 packets/10s | 2,720 | ~16,000 | 6x |
| OS1-64 packets/10s | 2,600 | ~40,000 | 15x |
| Rotation Hz | 6.6 | ~20 | 3x |

### 6.2 Test Expectations

| Test | Before | After |
|------|--------|-------|
| LID-1 (VLP-16) | FAIL | PASS |
| LID-2 (VLP-32) | FAIL | PASS |
| LID-3 (OS1-64) | FAIL | PASS |
| LIDM-1 (metrics) | PASS | PASS |
| LIDM-2 (rotation timing) | FAIL | PASS |
| LIDA-1a/b (validator) | PASS | PASS |
| LIDA-2 (status) | PASS | PASS |
| LIDS-1 (extended) | FAIL | PASS |
| LIDS-2 (all profiles) | PASS | PASS |
| LIDS-3 (high throughput) | FAIL | PASS |

**Target**: 11/11 tests passing (was 5/11)

---

## Part 7: Files to Modify

| File | Changes |
|------|---------|
| `packages/kiosk-backend/src/services/lidar_simulator.py` | Add CRC16 table, optimize _run_simulation(), update _calculate_crc16() |

---

## Part 8: Verification Commands

```bash
# Run Lidar validation tests
./scripts/test-lidar-validation.sh

# Expected results after implementation:
# Lidar: 11 passed, 0 failed
```

---

## Acceptance Criteria

1. ✅ CRC16 lookup table implemented
2. ✅ Per-packet sleeps eliminated (burst-based sending)
3. ✅ time.perf_counter() used for high-precision timing
4. ✅ Single sleep per rotation (not per packet)
5. ✅ VLP-16 achieves ≥7,000 packets in 10s
6. ✅ VLP-32 achieves ≥14,000 packets in 10s
7. ✅ OS1-64 achieves ≥35,000 packets in 10s
8. ✅ Rotation Hz within ±10% of 20Hz target
9. ✅ Lidar validation: ≥10/11 tests pass
