# SOW-015: Data Architecture & Schema

## Overview

**Purpose:** Define the database schema, data retention policies, real-time data streaming architecture, and connection loss recovery mechanisms.

**Location:** Kiosk Pi (10.42.0.50) - SQLite database

**Technology:** SQLite 3.x with WAL mode

## Requirements

### Functional Requirements

1. **Database Schema**
   - Normalized schema with proper foreign keys
   - Indexed columns for query performance
   - Type constraints on all columns
   - Timestamps in ISO 8601 format (UTC)

2. **Data Retention**
   - Configurable retention period
   - Automatic cleanup of old data
   - Storage usage monitoring
   - Manual purge capability

3. **Real-time Data Streaming**
   - WebSocket for live metrics during tests
   - Backpressure handling for slow clients
   - Reconnection with state recovery
   - Message buffering during disconnection

4. **Connection Loss Recovery**
   - Local buffering during Agent disconnection
   - Automatic reconnection with backoff
   - State synchronization on reconnect
   - Incomplete test recovery

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Query Response Time | < 50ms | 95th percentile |
| Insert Throughput | > 100 rows/sec | Streaming metrics |
| Database Size Limit | 500MB | With retention policy |
| WAL Checkpoint | 1000 pages | Automatic |
| Retention Period | 30 days | Default, configurable |
| Recovery Time | < 5 seconds | After reconnection |

## Database Schema

### Entity Relationship Diagram

```
┌─────────────────┐       ┌─────────────────┐
│   test_runs     │       │   port_results  │
├─────────────────┤       ├─────────────────┤
│ id (PK)         │──┐    │ id (PK)         │
│ test_type       │  │    │ test_run_id (FK)│──┐
│ started_at      │  └───►│ port_name       │  │
│ completed_at    │       │ link_status     │  │
│ status          │       │ speed_gbps      │  │
│ overall_result  │       │ throughput_mbps │  │
│ config_json     │       │ jitter_ms       │  │
└─────────────────┘       │ packet_loss_pct │  │
                          │ result          │  │
                          │ failure_reason  │  │
┌─────────────────┐       │ tested_at       │  │
│ metrics_stream  │       └─────────────────┘  │
├─────────────────┤                            │
│ id (PK)         │       ┌─────────────────┐  │
│ test_run_id (FK)│◄──────│ device_scans    │  │
│ port_name       │       ├─────────────────┤  │
│ timestamp       │       │ id (PK)         │  │
│ throughput_bps  │       │ scan_started_at │  │
│ retransmits     │       │ scan_completed  │  │
│ jitter_ms       │       │ device_count    │  │
└─────────────────┘       └─────────────────┘  │
                                               │
┌─────────────────┐       ┌─────────────────┐  │
│ device_status   │       │ settings        │  │
├─────────────────┤       ├─────────────────┤  │
│ id (PK)         │       │ key (PK)        │  │
│ scan_id (FK)    │       │ value           │  │
│ ip_address      │       │ updated_at      │  │
│ device_name     │       └─────────────────┘  │
│ device_type     │                            │
│ online          │       ┌─────────────────┐  │
│ ping_ms         │       │ interference_log│  │
│ ports_json      │       ├─────────────────┤  │
└─────────────────┘       │ id (PK)         │  │
                          │ test_run_id (FK)│──┘
                          │ timestamp       │
                          │ level_percent   │
                          │ operator_action │
                          │ notes           │
                          └─────────────────┘
```

### SQL Schema Definition

```sql
-- schema.sql

-- Enable foreign keys and WAL mode
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA wal_autocheckpoint = 1000;

-- Test Runs table
CREATE TABLE IF NOT EXISTS test_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_type TEXT NOT NULL CHECK (test_type IN ('production', 'network_scan', 'load', 'interference')),
    started_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    status TEXT NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'completed', 'failed', 'cancelled')),
    overall_result TEXT CHECK (overall_result IN ('pass', 'fail', NULL)),
    config_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_test_runs_type ON test_runs(test_type);
CREATE INDEX idx_test_runs_started ON test_runs(started_at);
CREATE INDEX idx_test_runs_status ON test_runs(status);

-- Port Results table
CREATE TABLE IF NOT EXISTS port_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_run_id INTEGER NOT NULL REFERENCES test_runs(id) ON DELETE CASCADE,
    port_name TEXT NOT NULL,
    link_status TEXT CHECK (link_status IN ('up', 'down', 'unknown')),
    speed_gbps REAL,
    throughput_mbps REAL,
    jitter_ms REAL,
    packet_loss_pct REAL,
    result TEXT NOT NULL CHECK (result IN ('pass', 'fail', 'pending', 'skipped')),
    failure_reason TEXT,
    tested_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(test_run_id, port_name)
);

CREATE INDEX idx_port_results_run ON port_results(test_run_id);
CREATE INDEX idx_port_results_result ON port_results(result);

-- Metrics Stream table (for time-series data during tests)
CREATE TABLE IF NOT EXISTS metrics_stream (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_run_id INTEGER NOT NULL REFERENCES test_runs(id) ON DELETE CASCADE,
    port_name TEXT NOT NULL,
    timestamp TEXT NOT NULL DEFAULT (datetime('now', 'subsec')),
    throughput_bps INTEGER,
    retransmits INTEGER DEFAULT 0,
    jitter_ms REAL,
    packet_loss_pct REAL
);

CREATE INDEX idx_metrics_run ON metrics_stream(test_run_id);
CREATE INDEX idx_metrics_timestamp ON metrics_stream(timestamp);

-- Device Scans table
CREATE TABLE IF NOT EXISTS device_scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_started_at TEXT NOT NULL DEFAULT (datetime('now')),
    scan_completed_at TEXT,
    device_count INTEGER DEFAULT 0,
    unknown_count INTEGER DEFAULT 0,
    duration_ms INTEGER
);

CREATE INDEX idx_scans_started ON device_scans(scan_started_at);

-- Device Status table (per-scan results)
CREATE TABLE IF NOT EXISTS device_status (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id INTEGER NOT NULL REFERENCES device_scans(id) ON DELETE CASCADE,
    ip_address TEXT NOT NULL,
    device_name TEXT,
    device_type TEXT,
    online INTEGER NOT NULL DEFAULT 0,
    ping_ms REAL,
    ports_json TEXT DEFAULT '[]',
    UNIQUE(scan_id, ip_address)
);

CREATE INDEX idx_device_status_scan ON device_status(scan_id);
CREATE INDEX idx_device_status_ip ON device_status(ip_address);

-- Interference Log table
CREATE TABLE IF NOT EXISTS interference_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_run_id INTEGER NOT NULL REFERENCES test_runs(id) ON DELETE CASCADE,
    timestamp TEXT NOT NULL DEFAULT (datetime('now')),
    level_percent REAL NOT NULL CHECK (level_percent >= 0 AND level_percent <= 100),
    operator_action TEXT CHECK (operator_action IN ('ok', 'issue', 'stop', NULL)),
    notes TEXT
);

CREATE INDEX idx_interference_run ON interference_log(test_run_id);

-- Settings table (key-value store)
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Data retention tracking
CREATE TABLE IF NOT EXISTS retention_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    deleted_at TEXT NOT NULL DEFAULT (datetime('now')),
    table_name TEXT NOT NULL,
    rows_deleted INTEGER NOT NULL,
    oldest_date TEXT,
    newest_date TEXT
);
```

### Default Settings

```sql
-- default_settings.sql

INSERT OR REPLACE INTO settings (key, value) VALUES
    ('retention_days', '30'),
    ('max_db_size_mb', '500'),
    ('auto_cleanup_enabled', 'true'),
    ('cleanup_schedule', '03:00'),  -- Run at 3 AM
    ('throughput_threshold_mbps', '900'),
    ('agent_ip', '10.42.0.51'),
    ('agent_port', '8080');
```

## Data Retention Policy

### Retention Manager

```python
# retention_manager.py

import sqlite3
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class RetentionManager:
    """Manages automatic data cleanup based on retention policy."""

    def __init__(self, db_path: str):
        self.db_path = db_path

    def get_retention_days(self) -> int:
        """Get retention period from settings."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT value FROM settings WHERE key = 'retention_days'"
            )
            row = cursor.fetchone()
            return int(row[0]) if row else 30

    def cleanup_old_data(self) -> dict:
        """Delete data older than retention period."""
        retention_days = self.get_retention_days()
        cutoff_date = (datetime.utcnow() - timedelta(days=retention_days)).isoformat()

        results = {
            "retention_days": retention_days,
            "cutoff_date": cutoff_date,
            "deleted": {}
        }

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA foreign_keys = ON")

            # Delete old test runs (cascades to port_results, metrics_stream, interference_log)
            cursor = conn.execute(
                "DELETE FROM test_runs WHERE started_at < ?",
                (cutoff_date,)
            )
            results["deleted"]["test_runs"] = cursor.rowcount

            # Delete old device scans (cascades to device_status)
            cursor = conn.execute(
                "DELETE FROM device_scans WHERE scan_started_at < ?",
                (cutoff_date,)
            )
            results["deleted"]["device_scans"] = cursor.rowcount

            # Log the cleanup
            conn.execute("""
                INSERT INTO retention_log (table_name, rows_deleted, oldest_date, newest_date)
                VALUES ('test_runs', ?, ?, ?)
            """, (results["deleted"]["test_runs"], cutoff_date, datetime.utcnow().isoformat()))

            # Vacuum to reclaim space
            conn.execute("VACUUM")

        logger.info(f"Retention cleanup completed: {results}")
        return results

    def get_database_size(self) -> dict:
        """Get current database size and page stats."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("PRAGMA page_count")
            page_count = cursor.fetchone()[0]

            cursor = conn.execute("PRAGMA page_size")
            page_size = cursor.fetchone()[0]

            size_bytes = page_count * page_size
            size_mb = size_bytes / (1024 * 1024)

            cursor = conn.execute("SELECT value FROM settings WHERE key = 'max_db_size_mb'")
            max_size = int(cursor.fetchone()[0])

            return {
                "size_bytes": size_bytes,
                "size_mb": round(size_mb, 2),
                "max_size_mb": max_size,
                "usage_percent": round((size_mb / max_size) * 100, 1),
                "page_count": page_count,
                "page_size": page_size
            }

    def should_cleanup(self) -> bool:
        """Check if cleanup should run based on size."""
        stats = self.get_database_size()
        return stats["usage_percent"] > 80  # Cleanup if > 80% full
```

### Scheduled Cleanup

```python
# scheduler.py

import asyncio
from datetime import datetime, time
from retention_manager import RetentionManager

async def run_scheduled_cleanup(db_path: str):
    """Run cleanup at scheduled time daily."""
    manager = RetentionManager(db_path)

    while True:
        now = datetime.now()
        scheduled_time = time(3, 0)  # 3:00 AM

        # Calculate next run
        next_run = datetime.combine(now.date(), scheduled_time)
        if now.time() > scheduled_time:
            next_run += timedelta(days=1)

        wait_seconds = (next_run - now).total_seconds()
        await asyncio.sleep(wait_seconds)

        # Run cleanup
        try:
            result = manager.cleanup_old_data()
            logger.info(f"Scheduled cleanup completed: {result}")
        except Exception as e:
            logger.error(f"Scheduled cleanup failed: {e}")
```

## Real-time Data Streaming

### WebSocket Server

```python
# websocket_server.py

from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, Set
import asyncio
import json

class MetricsStreamManager:
    """Manages WebSocket connections for real-time metrics streaming."""

    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self.message_buffer: Dict[str, list] = {}
        self.buffer_size = 100  # Max buffered messages per session

    async def connect(self, websocket: WebSocket, session_id: str):
        """Accept new WebSocket connection."""
        await websocket.accept()

        if session_id not in self.active_connections:
            self.active_connections[session_id] = set()
            self.message_buffer[session_id] = []

        self.active_connections[session_id].add(websocket)

        # Send buffered messages on reconnect
        for msg in self.message_buffer[session_id]:
            try:
                await websocket.send_json(msg)
            except:
                break

    def disconnect(self, websocket: WebSocket, session_id: str):
        """Handle WebSocket disconnection."""
        if session_id in self.active_connections:
            self.active_connections[session_id].discard(websocket)

    async def broadcast(self, session_id: str, message: dict):
        """Broadcast message to all connected clients for a session."""
        # Buffer message
        if session_id in self.message_buffer:
            self.message_buffer[session_id].append(message)
            # Trim buffer if too large
            if len(self.message_buffer[session_id]) > self.buffer_size:
                self.message_buffer[session_id] = self.message_buffer[session_id][-self.buffer_size:]

        # Send to connected clients
        if session_id in self.active_connections:
            dead_connections = set()
            for websocket in self.active_connections[session_id]:
                try:
                    await asyncio.wait_for(
                        websocket.send_json(message),
                        timeout=1.0  # Backpressure: drop if client too slow
                    )
                except:
                    dead_connections.add(websocket)

            # Clean up dead connections
            self.active_connections[session_id] -= dead_connections

    def clear_session(self, session_id: str):
        """Clear session data when test completes."""
        self.active_connections.pop(session_id, None)
        self.message_buffer.pop(session_id, None)


# FastAPI WebSocket endpoint
metrics_manager = MetricsStreamManager()

@app.websocket("/ws/metrics/{session_id}")
async def websocket_metrics(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time metrics."""
    await metrics_manager.connect(websocket, session_id)
    try:
        while True:
            # Keep connection alive, handle client messages
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        metrics_manager.disconnect(websocket, session_id)
```

### Frontend WebSocket Client

```typescript
// hooks/useMetricsStream.ts

import { useEffect, useRef, useState, useCallback } from 'react';

interface MetricsMessage {
  port_name: string;
  throughput_bps: number;
  timestamp: string;
  jitter_ms?: number;
  packet_loss_pct?: number;
}

interface UseMetricsStreamOptions {
  sessionId: string;
  onMetrics: (metrics: MetricsMessage) => void;
  onError?: (error: Error) => void;
  reconnectAttempts?: number;
  reconnectDelay?: number;
}

export function useMetricsStream({
  sessionId,
  onMetrics,
  onError,
  reconnectAttempts = 5,
  reconnectDelay = 1000
}: UseMetricsStreamOptions) {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [attempts, setAttempts] = useState(0);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout>();

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(`ws://${window.location.host}/ws/metrics/${sessionId}`);

    ws.onopen = () => {
      setConnected(true);
      setAttempts(0);
      console.log('Metrics stream connected');
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        onMetrics(data);
      } catch (e) {
        console.error('Failed to parse metrics:', e);
      }
    };

    ws.onerror = (event) => {
      console.error('WebSocket error:', event);
      onError?.(new Error('WebSocket connection error'));
    };

    ws.onclose = () => {
      setConnected(false);
      wsRef.current = null;

      // Attempt reconnection with exponential backoff
      if (attempts < reconnectAttempts) {
        const delay = reconnectDelay * Math.pow(2, attempts);
        reconnectTimeoutRef.current = setTimeout(() => {
          setAttempts(a => a + 1);
          connect();
        }, delay);
      }
    };

    wsRef.current = ws;
  }, [sessionId, onMetrics, onError, attempts, reconnectAttempts, reconnectDelay]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setConnected(false);
  }, []);

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  return { connected, attempts, reconnect: connect, disconnect };
}
```

## Connection Loss Recovery

### Agent Connection Monitor

```python
# agent_monitor.py

import asyncio
import aiohttp
from datetime import datetime
from typing import Optional, Callable
import logging

logger = logging.getLogger(__name__)

class AgentConnectionMonitor:
    """Monitor and recover from Agent connection loss."""

    def __init__(
        self,
        agent_url: str,
        check_interval: float = 5.0,
        max_reconnect_attempts: int = 10,
        backoff_base: float = 1.0,
        backoff_max: float = 30.0
    ):
        self.agent_url = agent_url
        self.check_interval = check_interval
        self.max_reconnect_attempts = max_reconnect_attempts
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max

        self.connected = False
        self.last_seen: Optional[datetime] = None
        self.reconnect_attempts = 0
        self.on_connect: Optional[Callable] = None
        self.on_disconnect: Optional[Callable] = None
        self._running = False

    async def start(self):
        """Start connection monitoring."""
        self._running = True
        while self._running:
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(
                        f"{self.agent_url}/api/v1/health",
                        timeout=aiohttp.ClientTimeout(total=3)
                    ) as resp:
                        if resp.status == 200:
                            await self._handle_connected()
                        else:
                            await self._handle_disconnected(f"HTTP {resp.status}")
            except Exception as e:
                await self._handle_disconnected(str(e))

            await asyncio.sleep(self.check_interval)

    def stop(self):
        """Stop monitoring."""
        self._running = False

    async def _handle_connected(self):
        """Handle successful connection."""
        if not self.connected:
            logger.info("Agent connection restored")
            self.connected = True
            self.reconnect_attempts = 0
            if self.on_connect:
                await self.on_connect()
        self.last_seen = datetime.utcnow()

    async def _handle_disconnected(self, reason: str):
        """Handle connection loss."""
        if self.connected:
            logger.warning(f"Agent connection lost: {reason}")
            self.connected = False
            if self.on_disconnect:
                await self.on_disconnect()

        self.reconnect_attempts += 1
        if self.reconnect_attempts <= self.max_reconnect_attempts:
            # Exponential backoff
            delay = min(
                self.backoff_base * (2 ** self.reconnect_attempts),
                self.backoff_max
            )
            logger.info(f"Reconnect attempt {self.reconnect_attempts} in {delay}s")
        else:
            logger.error("Max reconnection attempts reached")


class TestRecoveryManager:
    """Recover incomplete tests after connection loss."""

    def __init__(self, db_path: str, agent_url: str):
        self.db_path = db_path
        self.agent_url = agent_url

    async def check_incomplete_tests(self) -> list:
        """Find tests that were interrupted."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT id, test_type, started_at, config_json
                FROM test_runs
                WHERE status = 'running'
                ORDER BY started_at DESC
            """)
            return [
                {
                    "id": row[0],
                    "test_type": row[1],
                    "started_at": row[2],
                    "config": json.loads(row[3])
                }
                for row in cursor.fetchall()
            ]

    async def mark_test_failed(self, test_id: int, reason: str):
        """Mark an incomplete test as failed."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE test_runs
                SET status = 'failed',
                    completed_at = datetime('now'),
                    overall_result = 'fail'
                WHERE id = ?
            """, (test_id,))

            # Update pending ports
            conn.execute("""
                UPDATE port_results
                SET result = 'skipped',
                    failure_reason = ?
                WHERE test_run_id = ? AND result = 'pending'
            """, (reason, test_id))

    async def recover_on_reconnect(self):
        """Handle test recovery when Agent reconnects."""
        incomplete = await self.check_incomplete_tests()

        for test in incomplete:
            # Tests older than 5 minutes are considered abandoned
            started = datetime.fromisoformat(test["started_at"])
            if (datetime.utcnow() - started).total_seconds() > 300:
                await self.mark_test_failed(
                    test["id"],
                    "Connection lost during test"
                )
                logger.info(f"Marked test {test['id']} as failed (connection loss)")
```

## API Endpoints

### Data Management Endpoints

```python
# routes/data.py

@app.get("/api/v1/data/stats")
async def get_data_stats():
    """Get database statistics."""
    manager = RetentionManager(DB_PATH)
    size = manager.get_database_size()

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("SELECT COUNT(*) FROM test_runs")
        test_count = cursor.fetchone()[0]

        cursor = conn.execute("SELECT COUNT(*) FROM device_scans")
        scan_count = cursor.fetchone()[0]

    return {
        "database": size,
        "records": {
            "test_runs": test_count,
            "device_scans": scan_count
        },
        "retention_days": manager.get_retention_days()
    }

@app.post("/api/v1/data/cleanup")
async def trigger_cleanup():
    """Manually trigger data cleanup."""
    manager = RetentionManager(DB_PATH)
    result = manager.cleanup_old_data()
    return result

@app.put("/api/v1/data/retention")
async def set_retention(days: int):
    """Update retention period."""
    if days < 1 or days > 365:
        raise HTTPException(400, "Retention must be 1-365 days")

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, datetime('now'))",
            ('retention_days', str(days))
        )
    return {"retention_days": days}
```

## File Structure

```
packages/kiosk-backend/
├── src/
│   ├── database/
│   │   ├── __init__.py
│   │   ├── schema.sql
│   │   ├── migrations/
│   │   │   ├── 001_initial.sql
│   │   │   └── 002_add_retention.sql
│   │   ├── connection.py
│   │   └── queries.py
│   ├── services/
│   │   ├── retention_manager.py
│   │   ├── metrics_stream.py
│   │   └── agent_monitor.py
│   └── routes/
│       └── data.py
└── data/
    └── networktester.db
```

## Acceptance Criteria

### Must Have
- [ ] Schema with proper PKs, FKs, and constraints
- [ ] All indexes defined for query optimization
- [ ] Retention policy with configurable period
- [ ] Automatic cleanup of old data
- [ ] WebSocket streaming for live metrics
- [ ] Connection loss detection

### Should Have
- [ ] Database size monitoring
- [ ] Message buffering during disconnection
- [ ] Exponential backoff reconnection
- [ ] Incomplete test recovery

### Could Have
- [ ] Database backup/restore
- [ ] Export to CSV/JSON
- [ ] Data archiving to external storage

## Estimated Effort

- Schema design and SQL: 2 hours
- Retention manager: 2 hours
- WebSocket streaming: 3 hours
- Connection recovery: 2 hours
- API endpoints: 1 hour
- Testing: 2 hours

**Total: ~12 hours**
