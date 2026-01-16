/**
 * SOW-101: Centralized error handling for React Query.
 *
 * Provides consistent error handling across all queries and mutations.
 */

import { QueryClient, MutationCache, QueryCache } from '@tanstack/react-query';

/**
 * Error handler for query failures.
 */
function handleQueryError(error: Error): void {
  console.error('Query error:', error.message);

  // Could integrate with toast notifications here
  // Example: toast.error(`Failed to fetch data: ${error.message}`);
}

/**
 * Error handler for mutation failures.
 */
function handleMutationError(error: Error): void {
  console.error('Mutation error:', error.message);

  // Could integrate with toast notifications here
  // Example: toast.error(`Operation failed: ${error.message}`);
}

/**
 * Create a QueryClient with centralized error handling.
 *
 * This factory function creates a QueryClient with:
 * - Global error handlers for queries and mutations
 * - Optimized default options for caching and retries
 * - Consistent error logging
 */
export function createQueryClient(): QueryClient {
  return new QueryClient({
    queryCache: new QueryCache({
      onError: (error) => {
        handleQueryError(error as Error);
      },
    }),
    mutationCache: new MutationCache({
      onError: (error) => {
        handleMutationError(error as Error);
      },
    }),
    defaultOptions: {
      queries: {
        staleTime: 5000, // 5 seconds
        gcTime: 300000, // 5 minutes (was cacheTime)
        retry: 2,
        refetchOnWindowFocus: true,
        refetchOnReconnect: true,
      },
      mutations: {
        retry: 1,
      },
    },
  });
}

/**
 * Type for API error responses.
 */
export interface ApiError {
  message: string;
  status?: number;
  code?: string;
}

/**
 * Extract a user-friendly error message from an error object.
 */
export function getErrorMessage(error: unknown): string {
  if (error instanceof Error) {
    return error.message;
  }
  if (typeof error === 'object' && error !== null && 'message' in error) {
    return String((error as ApiError).message);
  }
  return 'An unexpected error occurred';
}

/**
 * Check if an error is a network error.
 */
export function isNetworkError(error: unknown): boolean {
  if (error instanceof Error) {
    return (
      error.message.includes('Network') ||
      error.message.includes('Failed to fetch') ||
      error.message.includes('ECONNREFUSED')
    );
  }
  return false;
}

/**
 * Check if an error is an authentication error.
 */
export function isAuthError(error: unknown): boolean {
  if (typeof error === 'object' && error !== null && 'status' in error) {
    const status = (error as ApiError).status;
    return status === 401 || status === 403;
  }
  return false;
}
