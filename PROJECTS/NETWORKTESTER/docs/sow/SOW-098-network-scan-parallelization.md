# SOW-098: NetworkScan Parallel Batch Processing

## Overview
Optimize the network scan operation to process devices in parallel batches instead of sequentially, reducing scan time from 40+ seconds to under 10 seconds for 20 devices.

## Problem Statement
The `scanAll` function in `packages/kiosk-ui/src/pages/NetworkScan/index.tsx:116-133` scans devices sequentially:

```typescript
const scanAll = useCallback(async () => {
  for (let i = 0; i < devices.length; i++) {
    const result = await scanDevice(devices[i]);  // Sequential await
    updateDevice(result.ip, result);
    await new Promise((resolve) => setTimeout(resolve, 100));  // 100ms delay
  }
}, [devices, scanDevice, updateDevice]);
```

**Impact:**
- Each scan has 2000ms timeout
- 100ms delay after each scan
- 20 devices × (2000 + 100)ms = 42 seconds worst case

## Requirements

### R1: Implement Batch Processing
Process devices in parallel batches of 5-8:

```typescript
const BATCH_SIZE = 5;
const BATCH_DELAY = 200; // ms between batches

const scanAllParallel = useCallback(async () => {
  setScanState('scanning');
  stopRequestedRef.current = false;

  const batches: Device[][] = [];
  for (let i = 0; i < devices.length; i += BATCH_SIZE) {
    batches.push(devices.slice(i, i + BATCH_SIZE));
  }

  let scanned = 0;
  for (const batch of batches) {
    if (stopRequestedRef.current) break;

    // Scan batch in parallel
    const results = await Promise.all(
      batch.map(device => scanDevice(device))
    );

    // Update all results
    results.forEach(result => {
      updateDevice(result.ip, result);
    });

    scanned += batch.length;
    setScanProgress({ current: scanned, total: devices.length });

    // Small delay between batches
    await new Promise(r => setTimeout(r, BATCH_DELAY));
  }

  setScanState('idle');
}, [devices, scanDevice, updateDevice]);
```

### R2: Add Concurrent Scan Limit
Use a semaphore pattern to limit concurrent scans:

```typescript
const createConcurrencyLimiter = (limit: number) => {
  let active = 0;
  const queue: (() => void)[] = [];

  return async <T>(fn: () => Promise<T>): Promise<T> => {
    while (active >= limit) {
      await new Promise<void>(resolve => queue.push(resolve));
    }
    active++;
    try {
      return await fn();
    } finally {
      active--;
      if (queue.length > 0) {
        queue.shift()!();
      }
    }
  };
};

const limiter = createConcurrencyLimiter(5);

const scanAllWithLimit = useCallback(async () => {
  const results = await Promise.all(
    devices.map(device =>
      limiter(() => scanDevice(device))
    )
  );
  results.forEach(r => updateDevice(r.ip, r));
}, [devices, scanDevice, updateDevice]);
```

### R3: Implement Timeout Per Batch
Add batch-level timeout to prevent stuck scans:

```typescript
const scanBatchWithTimeout = async (
  batch: Device[],
  timeoutMs: number
): Promise<ScanResult[]> => {
  const scanPromises = batch.map(device =>
    scanDevice(device).catch(err => ({
      ip: device.ip,
      status: 'error' as const,
      error: err.message,
    }))
  );

  const timeoutPromise = new Promise<ScanResult[]>((_, reject) =>
    setTimeout(() => reject(new Error('Batch timeout')), timeoutMs)
  );

  try {
    return await Promise.race([
      Promise.all(scanPromises),
      timeoutPromise,
    ]);
  } catch (err) {
    // Return partial results with timeouts marked
    return batch.map(device => ({
      ip: device.ip,
      status: 'timeout' as const,
    }));
  }
};
```

### R4: Add Cancel Support
Implement proper cancellation with AbortController:

```typescript
const abortControllerRef = useRef<AbortController>();

const scanAll = useCallback(async () => {
  // Cancel any in-flight scan
  abortControllerRef.current?.abort();
  abortControllerRef.current = new AbortController();
  const signal = abortControllerRef.current.signal;

  try {
    for (const batch of batches) {
      if (signal.aborted) break;

      await scanBatchWithTimeout(batch, 5000);
    }
  } catch (err) {
    if (err.name !== 'AbortError') throw err;
  }
}, [/* deps */]);

const stopScan = useCallback(() => {
  abortControllerRef.current?.abort();
  setScanState('idle');
}, []);
```

### R5: Implement Progress Streaming
Update progress as each device completes (not just per batch):

```typescript
const scanAllStreaming = useCallback(async () => {
  let completed = 0;
  const total = devices.length;

  const handleResult = (result: ScanResult) => {
    updateDevice(result.ip, result);
    completed++;
    setScanProgress({ current: completed, total });
  };

  // Use Promise.allSettled for streaming updates
  const promises = devices.map(async (device) => {
    const result = await limiter(() => scanDevice(device));
    handleResult(result);
    return result;
  });

  await Promise.allSettled(promises);
}, [devices, scanDevice, updateDevice]);
```

## Time Analysis

| Scenario | Sequential | Parallel (5 batch) |
|----------|------------|-------------------|
| 20 devices, all respond | 42s | 8s |
| 20 devices, 5 timeout | 52s | 10s |
| 20 devices, all timeout | 42s | 8s |

**Speedup: 4-5x faster**

## Files to Modify
| File | Changes |
|------|---------|
| `src/pages/NetworkScan/index.tsx` | Implement parallel scanning |
| `src/utils/concurrency.ts` | Create limiter utility (optional) |

## Acceptance Criteria
- [ ] Devices scanned in parallel batches of 5
- [ ] Batch-level timeout (5000ms) prevents stuck scans
- [ ] Progress updates as each device completes
- [ ] Cancel/stop properly aborts in-flight scans
- [ ] Scan time reduced by 4x+ for 20 devices
- [ ] No race conditions in result updates
- [ ] Error handling for individual device failures

## Severity
**MEDIUM** - User experience improvement
