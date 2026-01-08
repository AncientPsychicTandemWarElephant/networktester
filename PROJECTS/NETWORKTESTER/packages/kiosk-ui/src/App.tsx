import { Suspense, lazy, useEffect } from 'react';
import { Routes, Route } from 'react-router-dom';
import MainMenu from './pages/MainMenu';
import { TestStateProvider, useTestState } from './contexts/TestStateContext';
import { ThemeProvider } from './contexts/ThemeContext';
import { EmergencyStop } from './components/EmergencyStop';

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

// Lazy load non-critical routes for faster initial load
const ProductionTest = lazy(() => import('./pages/ProductionTest'));
const NetworkScan = lazy(() => import('./pages/NetworkScan'));
const LoadTest = lazy(() => import('./pages/LoadTest'));
const InterferenceTest = lazy(() => import('./pages/InterferenceTest'));
const Settings = lazy(() => import('./pages/Settings'));
const TestResults = lazy(() => import('./pages/TestResults'));
const ProductionTestResults = lazy(() => import('./pages/ProductionTestResults'));

function PageLoader() {
  return (
    <div className="min-h-screen bg-background flex items-center justify-center">
      <div className="text-xl text-gray-400">Loading...</div>
    </div>
  );
}

function AppContent() {
  const { isTestRunning, triggerEmergencyStop } = useTestState();

  // Apply brightness on mount
  useEffect(() => {
    applyInitialBrightness();
  }, []);

  return (
    <div className="min-h-screen bg-background" style={{ color: 'var(--color-text)' }}>
      <Suspense fallback={<PageLoader />}>
        <Routes>
          <Route path="/" element={<MainMenu />} />
          <Route path="/production-test" element={<ProductionTest />} />
          <Route path="/network-scan" element={<NetworkScan />} />
          <Route path="/load-test" element={<LoadTest />} />
          <Route path="/interference-test" element={<InterferenceTest />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/results" element={<TestResults />} />
          <Route path="/production-results" element={<ProductionTestResults />} />
        </Routes>
      </Suspense>

      {/* Global Emergency Stop Button - visible during all active tests */}
      <EmergencyStop
        isTestRunning={isTestRunning}
        onStop={triggerEmergencyStop}
      />
    </div>
  );
}

function App() {
  return (
    <ThemeProvider>
      <TestStateProvider>
        <AppContent />
      </TestStateProvider>
    </ThemeProvider>
  );
}

export default App;
