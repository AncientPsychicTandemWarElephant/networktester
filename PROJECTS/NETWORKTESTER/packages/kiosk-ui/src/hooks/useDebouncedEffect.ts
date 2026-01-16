/**
 * SOW-097: Debounced effect hook for preventing rapid-fire updates.
 *
 * Usage:
 *   useDebouncedEffect(() => {
 *     saveData(data);
 *   }, [data], 500);
 */

import { useEffect, useRef } from 'react';

/**
 * Custom hook that debounces an effect by a specified delay.
 *
 * @param effect - The effect function to run (can be sync or async)
 * @param deps - Dependency array that triggers the effect
 * @param delay - Debounce delay in milliseconds
 */
export function useDebouncedEffect(
  effect: () => void | (() => void) | Promise<void>,
  deps: unknown[],
  delay: number
): void {
  const timeoutRef = useRef<ReturnType<typeof setTimeout>>();
  const cleanupRef = useRef<(() => void) | void>();
  const effectRef = useRef(effect);

  // Keep effect ref updated
  effectRef.current = effect;

  useEffect(() => {
    // Clear any pending timeout
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    // Run cleanup from previous effect if any
    if (cleanupRef.current) {
      cleanupRef.current();
      cleanupRef.current = undefined;
    }

    // Schedule the effect
    timeoutRef.current = setTimeout(() => {
      const result = effectRef.current();
      // Store cleanup function if effect returns one
      if (typeof result === 'function') {
        cleanupRef.current = result;
      }
    }, delay);

    // Cleanup on unmount or dependency change
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
      if (cleanupRef.current) {
        cleanupRef.current();
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, delay]);
}

export default useDebouncedEffect;
