/**
 * SOW-092: React Error Boundary Implementation
 *
 * Catches JavaScript errors in child component tree and displays
 * a fallback UI instead of crashing the entire application.
 */

import { Component, ErrorInfo, ReactNode } from 'react';

/**
 * Props for the ErrorFallback component.
 */
export interface ErrorFallbackProps {
  error: Error | null;
  onRetry: () => void;
}

/**
 * Default fallback UI displayed when an error is caught.
 */
export function ErrorFallback({ error, onRetry }: ErrorFallbackProps) {
  return (
    <div
      className="min-h-screen bg-gray-900 flex items-center justify-center p-4"
      role="alert"
      aria-live="assertive"
    >
      <div className="bg-gray-800 border border-red-500 rounded-xl p-8 max-w-lg w-full text-center">
        <div className="text-red-500 text-6xl mb-4" aria-hidden="true">
          !
        </div>
        <h1 className="text-2xl font-bold mb-4 text-white">Something went wrong</h1>
        <p className="text-gray-400 mb-6">
          An unexpected error occurred. Please try again or return to the home screen.
        </p>
        {error && (
          <pre
            className="bg-gray-900 rounded p-4 text-left text-sm text-red-400 mb-6 overflow-auto max-h-32"
            aria-label="Error details"
          >
            {error.message}
          </pre>
        )}
        <div className="flex gap-4 justify-center">
          <button
            onClick={onRetry}
            className="px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-bold text-white transition-colors focus:outline-none focus:ring-2 focus:ring-blue-400"
            type="button"
          >
            Try Again
          </button>
          <button
            onClick={() => (window.location.href = '/')}
            className="px-6 py-3 bg-gray-700 hover:bg-gray-600 rounded-lg font-bold text-white transition-colors focus:outline-none focus:ring-2 focus:ring-gray-400"
            type="button"
          >
            Go Home
          </button>
        </div>
      </div>
    </div>
  );
}

/**
 * Props for the ErrorBoundary component.
 */
export interface ErrorBoundaryProps {
  children: ReactNode;
  /** Optional custom fallback UI */
  fallback?: ReactNode;
  /** Optional callback when an error is caught */
  onError?: (error: Error, errorInfo: ErrorInfo) => void;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

/**
 * Error boundary component that catches JavaScript errors anywhere in its
 * child component tree, logs those errors, and displays a fallback UI.
 *
 * @example
 * ```tsx
 * <ErrorBoundary onError={(error) => logErrorToService(error)}>
 *   <MyComponent />
 * </ErrorBoundary>
 * ```
 */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    // Update state so the next render shows the fallback UI
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    // Log error to console for debugging
    console.error('ErrorBoundary caught an error:', error, errorInfo);

    // Call optional error callback
    this.props.onError?.(error, errorInfo);
  }

  handleRetry = (): void => {
    // Reset error state to attempt re-render
    this.setState({ hasError: false, error: null });
  };

  render(): ReactNode {
    if (this.state.hasError) {
      // Render custom fallback if provided
      if (this.props.fallback) {
        return this.props.fallback;
      }

      // Render default fallback UI
      return <ErrorFallback error={this.state.error} onRetry={this.handleRetry} />;
    }

    return this.props.children;
  }
}
