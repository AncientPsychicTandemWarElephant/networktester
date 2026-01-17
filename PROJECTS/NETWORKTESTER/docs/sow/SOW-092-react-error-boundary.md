# SOW-092: React Error Boundary Implementation

## Overview
Add React Error Boundary components to prevent unhandled errors in child components from crashing the entire application.

## Problem Statement
The React application at `packages/kiosk-ui/src/App.tsx` has no error boundary. Uncaught errors in lazy-loaded components (ProductionTest, LoadTest, InterferenceTest, etc.) cause full app crashes with no recovery option.

## Current Implementation
```tsx
// App.tsx - Lines 163-171
function App() {
  return (
    <ThemeProvider>
      <TestStateProvider>
        <AppContent />
      </TestStateProvider>
    </ThemeProvider>
  );
}
```

## Requirements

### R1: Create ErrorBoundary Component
Create `packages/kiosk-ui/src/components/common/ErrorBoundary.tsx`:

```tsx
import { Component, ErrorInfo, ReactNode } from 'react';

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
  onError?: (error: Error, errorInfo: ErrorInfo) => void;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('ErrorBoundary caught:', error, errorInfo);
    this.props.onError?.(error, errorInfo);
  }

  handleRetry = () => {
    this.setState({ hasError: false, error: null });
  };

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback;
      }
      return <ErrorFallback error={this.state.error} onRetry={this.handleRetry} />;
    }
    return this.props.children;
  }
}
```

### R2: Create ErrorFallback Component
Create a user-friendly error display:

```tsx
interface ErrorFallbackProps {
  error: Error | null;
  onRetry: () => void;
}

export function ErrorFallback({ error, onRetry }: ErrorFallbackProps) {
  return (
    <div className="min-h-screen bg-gray-900 flex items-center justify-center p-4">
      <div className="bg-card border border-red-500 rounded-xl p-8 max-w-lg w-full text-center">
        <div className="text-red-500 text-6xl mb-4">⚠</div>
        <h1 className="text-2xl font-bold mb-4">Something went wrong</h1>
        <p className="text-gray-400 mb-6">
          An unexpected error occurred. Please try again.
        </p>
        {error && (
          <pre className="bg-gray-800 rounded p-4 text-left text-sm text-red-400 mb-6 overflow-auto max-h-32">
            {error.message}
          </pre>
        )}
        <div className="flex gap-4 justify-center">
          <button
            onClick={onRetry}
            className="px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-bold"
          >
            Try Again
          </button>
          <button
            onClick={() => window.location.href = '/'}
            className="px-6 py-3 bg-gray-700 hover:bg-gray-600 rounded-lg font-bold"
          >
            Go Home
          </button>
        </div>
      </div>
    </div>
  );
}
```

### R3: Wrap App with ErrorBoundary
Update `App.tsx`:

```tsx
function App() {
  return (
    <ErrorBoundary>
      <ThemeProvider>
        <TestStateProvider>
          <AppContent />
        </TestStateProvider>
      </ThemeProvider>
    </ErrorBoundary>
  );
}
```

### R4: Add Route-Level Boundaries
Wrap each lazy-loaded route with its own boundary for granular recovery:

```tsx
<Route path="/load-test" element={
  <ErrorBoundary>
    <Suspense fallback={<LoadingScreen />}>
      <LoadTest />
    </Suspense>
  </ErrorBoundary>
} />
```

### R5: Export from common/index.ts
Add export for the new components.

## Files to Modify
| File | Changes |
|------|---------|
| `packages/kiosk-ui/src/components/common/ErrorBoundary.tsx` | Create new file |
| `packages/kiosk-ui/src/components/common/index.ts` | Add export |
| `packages/kiosk-ui/src/App.tsx` | Wrap with ErrorBoundary |

## Acceptance Criteria
- [ ] ErrorBoundary class component created
- [ ] ErrorFallback UI component created
- [ ] App wrapped with top-level ErrorBoundary
- [ ] Lazy routes wrapped with individual boundaries
- [ ] Retry functionality works
- [ ] Exported from common/index.ts

## Severity
**MEDIUM** - Application stability
