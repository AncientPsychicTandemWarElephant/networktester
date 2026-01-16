/**
 * SOW-101: React Query provider configuration.
 *
 * Provides centralized data fetching with caching, deduplication,
 * automatic refetching, and centralized error handling.
 */

import { QueryClientProvider } from '@tanstack/react-query';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';
import type { ReactNode } from 'react';
import { createQueryClient } from '../api/errorHandler';

/**
 * Global query client with optimized defaults and centralized error handling.
 *
 * SOW-101 R5: Uses createQueryClient from errorHandler for consistent error handling.
 */
export const queryClient = createQueryClient();

export interface QueryProviderProps {
  children: ReactNode;
}

/**
 * Query provider component.
 *
 * Wraps the application with React Query context and provides
 * DevTools in development mode.
 */
export function QueryProvider({ children }: QueryProviderProps) {
  // Only show devtools in development mode
  const isDev = typeof window !== 'undefined' && window.location.hostname === 'localhost';

  return (
    <QueryClientProvider client={queryClient}>
      {children}
      {isDev && <ReactQueryDevtools initialIsOpen={false} />}
    </QueryClientProvider>
  );
}
