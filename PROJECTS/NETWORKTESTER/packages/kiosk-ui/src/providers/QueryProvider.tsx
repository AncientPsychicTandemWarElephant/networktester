/**
 * SOW-101: React Query provider configuration.
 *
 * Provides centralized data fetching with caching, deduplication,
 * and automatic refetching.
 */

import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';
import type { ReactNode } from 'react';

/**
 * Global query client with optimized defaults.
 */
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5000, // 5 seconds before data is considered stale
      gcTime: 300000, // 5 minutes garbage collection (was cacheTime)
      retry: 2, // Retry failed queries twice
      refetchOnWindowFocus: true, // Refetch when window regains focus
      refetchOnReconnect: true, // Refetch on network reconnect
    },
    mutations: {
      retry: 1, // Retry failed mutations once
    },
  },
});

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
