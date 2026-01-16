import { Suspense, lazy, useEffect, useState } from 'react';
import { Routes, Route } from 'react-router-dom';
import MainMenu from './pages/MainMenu';
import { TestStateProvider, useTestState } from './contexts/TestStateContext';
import { ThemeProvider } from './contexts/ThemeContext';
import { EmergencyStop } from './components/EmergencyStop';
import { BootLoader } from './components/BootLoader';
// SOW-092: Error boundary for graceful error handling
import { ErrorBoundary } from './components/common';
// SOW-101: React Query provider
import { QueryProvider } from './providers';

// Target kiosk resolution
const KIOSK_WIDTH = 1920;
const KIOSK_HEIGHT = 1080;

// Apply saved brightness on app startup
function applyInitialBrightness() {
  try {
    const stored = localStorage.getItem('networktester_settings');
    if (stored) {
      const settings = JSON.parse(stored);
      const brightness = settings.display?.brightness ?? 100;
      if (brightness < 100) {
        document.documentElement.style.filter = `brightness(${brightness / 100})`;
      }
    }
  } catch {
    // Ignore
  }
}

// Check if fixed viewport mode is enabled (default: true for dev testing)
function isFixedViewportEnabled(): boolean {
  try {
    const stored = localStorage.getItem('networktester_fixed_viewport');
    if (stored !== null) {
      return stored === 'true';
    }
    // Default to true so dev testing matches Pi resolution
    return true;
  } catch {
    return true;
  }
}

// SOW-069: Check if boot loader should be skipped (for development)
function isBootLoaderEnabled(): boolean {
  try {
    const stored = localStorage.getItem('networktester.skipBootLoader');
    return stored !== 'true';
  } catch {
    return true;
  }
}

// Lazy load non-critical routes for faster initial load
const ProductionTest = lazy(() => import('./pages/ProductionTest'));
const NetworkScan = lazy(() => import('./pages/NetworkScan'));
const LoadTest = lazy(() => import('./pages/LoadTest'));
const InterferenceTest = lazy(() => import('./pages/InterferenceTest'));
const Settings = lazy(() => import('./pages/Settings'));
const TestResults = lazy(() => import('./pages/TestResults'));
const ProductionTestResults = lazy(() => import('./pages/ProductionTestResults'));
// SOW-062: Results Index page
const ResultsIndex = lazy(() => import('./pages/ResultsIndex'));

function PageLoader() {
  return (
    <div className="min-h-screen bg-background flex items-center justify-center">
      <div className="text-xl text-gray-400">Loading...</div>
    </div>
  );
}

function AppContent() {
  const { isTestRunning, triggerEmergencyStop } = useTestState();
  const [fixedViewport, setFixedViewport] = useState(isFixedViewportEnabled);
  // SOW-069: Boot loader state
  const [isInitialized, setIsInitialized] = useState(!isBootLoaderEnabled());

  // Apply brightness on mount
  useEffect(() => {
    applyInitialBrightness();
  }, []);

  // Listen for keyboard shortcut to toggle fixed viewport (Ctrl+Shift+V)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.ctrlKey && e.shiftKey && e.key === 'V') {
        e.preventDefault();
        setFixedViewport((prev) => {
          const next = !prev;
          localStorage.setItem('networktester_fixed_viewport', String(next));
          return next;
        });
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  // SOW-092: Helper to wrap lazy routes with individual error boundaries
  const LazyRoute = ({ children }: { children: React.ReactNode }) => (
    <ErrorBoundary>
      <Suspense fallback={<PageLoader />}>{children}</Suspense>
    </ErrorBoundary>
  );

  // Render the app routes with individual error boundaries for lazy routes
  const renderRoutes = () => (
    <Routes>
      <Route path="/" element={<MainMenu />} />
      <Route path="/production-test" element={<LazyRoute><ProductionTest /></LazyRoute>} />
      <Route path="/network-scan" element={<LazyRoute><NetworkScan /></LazyRoute>} />
      <Route path="/load-test" element={<LazyRoute><LoadTest /></LazyRoute>} />
      <Route path="/interference-test" element={<LazyRoute><InterferenceTest /></LazyRoute>} />
      <Route path="/settings" element={<LazyRoute><Settings /></LazyRoute>} />
      {/* SOW-062: Results Index at /results, Test Results at /test-results */}
      <Route path="/results" element={<LazyRoute><ResultsIndex /></LazyRoute>} />
      <Route path="/test-results" element={<LazyRoute><TestResults /></LazyRoute>} />
      <Route path="/production-results" element={<LazyRoute><ProductionTestResults /></LazyRoute>} />
    </Routes>
  );

  // SOW-069: Show boot loader until initialization is complete
  if (!isInitialized) {
    return <BootLoader onReady={() => setIsInitialized(true)} />;
  }

  // If fixed viewport is enabled, wrap in a constrained container with explicit height
  if (fixedViewport) {
    return (
      <div
        className="min-h-screen bg-black flex items-center justify-center"
        style={{ minWidth: '100vw', minHeight: '100vh' }}
      >
        <div
          style={{
            width: KIOSK_WIDTH,
            height: KIOSK_HEIGHT,
            overflow: 'hidden',
            position: 'relative',
            boxShadow: '0 0 40px rgba(0,0,0,0.8)',
          }}
        >
          {/* Use h-full here so children respect the 1080px container, not 100vh */}
          <div className="h-full w-full bg-background" style={{ color: 'var(--color-text)' }}>
            {renderRoutes()}
            <EmergencyStop
              isTestRunning={isTestRunning}
              onStop={triggerEmergencyStop}
            />
          </div>
        </div>
      </div>
    );
  }

  // Normal mode - use min-h-screen for full viewport
  return (
    <div className="min-h-screen bg-background" style={{ color: 'var(--color-text)' }}>
      {renderRoutes()}
      <EmergencyStop
        isTestRunning={isTestRunning}
        onStop={triggerEmergencyStop}
      />
    </div>
  );
}

function App() {
  return (
    <ErrorBoundary
      onError={(error, errorInfo) => {
        // Log error for debugging (could be extended to error tracking service)
        console.error('App Error:', error);
        console.error('Component Stack:', errorInfo.componentStack);
      }}
    >
      {/* SOW-101: QueryProvider for data fetching */}
      <QueryProvider>
        <ThemeProvider>
          <TestStateProvider>
            <AppContent />
          </TestStateProvider>
        </ThemeProvider>
      </QueryProvider>
    </ErrorBoundary>
  );
}

export default App;
