/**
 * SOW-098: Concurrency utilities for parallel batch processing.
 *
 * Provides tools for rate-limited parallel execution to prevent
 * overwhelming backend services while maximizing throughput.
 */

/**
 * Creates a concurrency limiter that limits how many tasks run in parallel.
 *
 * @param limit - Maximum concurrent tasks
 * @returns Function that wraps async tasks with concurrency limiting
 *
 * @example
 * const limiter = createConcurrencyLimiter(5);
 *
 * const results = await Promise.all(
 *   items.map(item => limiter(() => fetchItem(item)))
 * );
 */
export function createConcurrencyLimiter(limit: number) {
  let active = 0;
  const queue: (() => void)[] = [];

  return async <T>(fn: () => Promise<T>): Promise<T> => {
    // Wait if we're at the limit
    while (active >= limit) {
      await new Promise<void>(resolve => queue.push(resolve));
    }

    active++;
    try {
      return await fn();
    } finally {
      active--;
      // Wake up next waiting task
      if (queue.length > 0) {
        const next = queue.shift();
        next?.();
      }
    }
  };
}

/**
 * Process items in parallel batches with streaming results.
 *
 * @param items - Array of items to process
 * @param processor - Async function to process each item
 * @param options - Batch processing options
 * @returns Array of results in same order as input
 *
 * @example
 * const results = await processBatch(
 *   devices,
 *   device => scanDevice(device),
 *   { concurrency: 5, onProgress: (current, total) => setProgress({ current, total }) }
 * );
 */
export async function processBatch<T, R>(
  items: T[],
  processor: (item: T) => Promise<R>,
  options: {
    /** Max concurrent tasks (default: 5) */
    concurrency?: number;
    /** Called after each item completes */
    onProgress?: (current: number, total: number) => void;
    /** Called with each result as it completes */
    onResult?: (result: R, index: number) => void;
    /** AbortSignal for cancellation */
    signal?: AbortSignal;
    /** Timeout per item in ms (default: none) */
    itemTimeout?: number;
  } = {}
): Promise<R[]> {
  const {
    concurrency = 5,
    onProgress,
    onResult,
    signal,
    itemTimeout,
  } = options;

  const limiter = createConcurrencyLimiter(concurrency);
  const results: R[] = new Array(items.length);
  let completed = 0;

  const processItem = async (item: T, index: number): Promise<void> => {
    // Check for abort
    if (signal?.aborted) {
      throw new DOMException('Aborted', 'AbortError');
    }

    try {
      let result: R;

      if (itemTimeout) {
        // Race between processing and timeout
        const timeoutPromise = new Promise<never>((_, reject) => {
          setTimeout(() => reject(new Error('Item timeout')), itemTimeout);
        });

        result = await Promise.race([
          limiter(() => processor(item)),
          timeoutPromise,
        ]);
      } else {
        result = await limiter(() => processor(item));
      }

      results[index] = result;
      onResult?.(result, index);
    } catch (error) {
      // Re-throw abort errors
      if (error instanceof DOMException && error.name === 'AbortError') {
        throw error;
      }
      // For other errors, store undefined and continue
      // Caller can check for undefined results
      throw error;
    } finally {
      completed++;
      onProgress?.(completed, items.length);
    }
  };

  // Process all items with concurrency limit
  await Promise.allSettled(
    items.map((item, index) => processItem(item, index))
  );

  return results;
}

/**
 * Chunk an array into batches of a given size.
 *
 * @param array - Array to chunk
 * @param size - Chunk size
 * @returns Array of chunks
 */
export function chunkArray<T>(array: T[], size: number): T[][] {
  const chunks: T[][] = [];
  for (let i = 0; i < array.length; i += size) {
    chunks.push(array.slice(i, i + size));
  }
  return chunks;
}
