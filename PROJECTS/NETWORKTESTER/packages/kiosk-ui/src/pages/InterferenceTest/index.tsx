import { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus } from '../../hooks/useAgentStatus';
import { useInterferenceTest } from '../../hooks/useInterferenceTest';
import { PageLayout } from '../../components/layout/PageLayout';
import {
  WarningBanner,
  InterferenceSlider,
  FeedbackButtons,
  TestLog,
  ResultsTimeline,
  TrafficIndicator,
} from '../../components/InterferenceTest';
import { ConfigScreen } from './ConfigScreen';

type Screen = 'test' | 'config' | 'results';

export default function InterferenceTest() {
  const navigate = useNavigate();
  const { data: agentStatus } = useAgentStatus();
  const [screen, setScreen] = useState<Screen>('test');
  const [showConfirmDialog, setShowConfirmDialog] = useState(false);

  const {
    config,
    setConfig,
    testState,
    level,
    events,
    isAutoRamping,
    startInjection,
    stopInjection,
    changeLevel,
    recordFeedback,
    startAutoRamp,
    stopAutoRamp,
    resetTest,
    getResult,
  } = useInterferenceTest();

  const isAgentConnected = agentStatus?.status === 'connected';
  const isRunning = testState === 'running';
  const isCompleted = testState === 'completed';

  const handleStart = useCallback(() => {
    if (config.confirmBeforeStart) {
      setShowConfirmDialog(true);
    } else {
      startInjection();
    }
  }, [config.confirmBeforeStart, startInjection]);

  const handleConfirmStart = useCallback(() => {
    setShowConfirmDialog(false);
    startInjection();
  }, [startInjection]);

  const handleBack = () => {
    if (isRunning) {
      stopInjection();
    }
    navigate('/');
  };

  const handleViewResults = () => {
    setScreen('results');
  };

  const handleExportLog = () => {
    const result = getResult();
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `interference-test-${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (screen === 'config') {
    return (
      <ConfigScreen
        config={config}
        onSave={(newConfig) => {
          setConfig(newConfig);
          setScreen('test');
        }}
        onCancel={() => setScreen('test')}
      />
    );
  }

  if (screen === 'results') {
    const result = getResult();
    return (
      <PageLayout title="Interference Test - Results">
        <header className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-center">
          <h1 className="text-xl font-bold">INTERFERENCE TEST RESULTS</h1>
        </header>

        <main className="flex-1 min-h-0 p-4 overflow-auto touch-scroll">
          <ResultsTimeline
            events={result.events}
            maxLevel={result.summary.maxLevelReached}
            firstWarningLevel={result.summary.firstWarningLevel}
            headroomPercent={result.summary.headroomPercent}
          />
        </main>

        <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-end gap-4">
          <button
            type="button"
            onClick={handleExportLog}
            className="w-[160px] h-[56px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
            aria-label="Export test log as JSON"
            data-testid="export-button"
          >
            EXPORT LOG
          </button>
          <button
            type="button"
            onClick={() => {
              resetTest();
              setScreen('test');
            }}
            className="w-[200px] h-[56px] rounded-xl font-bold text-lg bg-blue-600 hover:bg-blue-700 focus-ring btn-press"
            aria-label="Return to test screen"
            data-testid="ok-button"
          >
            OK
          </button>
        </footer>
      </PageLayout>
    );
  }

  return (
    <PageLayout title="Interference Test - Network Tester">
      {/* Header */}
      <header className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between">
        <button
          type="button"
          onClick={handleBack}
          className="min-w-[100px] min-h-[60px] px-4 flex items-center gap-2 hover:bg-white/10 rounded-lg focus-ring"
          aria-label="Back to main menu"
          data-testid="back-button"
        >
          <span>◄</span>
          <span>BACK</span>
        </button>

        <h1 className="text-xl font-bold">INTERFERENCE TEST</h1>

        <div className="flex items-center gap-2 min-w-[250px] justify-end">
          <span className="text-gray-400">Agent:</span>
          <span className={isAgentConnected ? 'text-green-500' : 'text-red-500'}>
            ● {isAgentConnected ? 'CONNECTED' : 'DISCONNECTED'}
          </span>
        </div>
      </header>

      {/* Warning Banner */}
      <WarningBanner isInjecting={isRunning} />

      {/* Main Content - compact layout */}
      <main className="flex-1 min-h-0 p-3 flex flex-col gap-2">
        {/* Top row: Slider and Traffic Indicator */}
        <div className="grid grid-cols-2 gap-3">
          <InterferenceSlider
            value={level}
            onChange={changeLevel}
            disabled={!isRunning}
            linkSpeedMbps={config.linkSpeedMbps}
          />
          <TrafficIndicator
            level={level}
            isActive={isRunning}
            linkSpeedMbps={config.linkSpeedMbps}
          />
        </div>

        {/* Bottom row: Feedback and Log */}
        <div className="grid grid-cols-2 gap-3 flex-1 min-h-0">
          <FeedbackButtons
            onFeedback={recordFeedback}
            disabled={!isRunning}
            customOptions={config.customFeedbackOptions}
          />
          <TestLog events={events} />
        </div>
      </main>

      {/* Footer Controls - 80px with buttons right-aligned */}
      <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-end gap-4">
        {testState === 'idle' && (
          <>
            <button
              type="button"
              onClick={() => setScreen('config')}
              className="w-[160px] h-[56px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
              aria-label="Open configuration"
              data-testid="configure-button"
            >
              CONFIGURE
            </button>
            <button
              type="button"
              onClick={handleStart}
              disabled={!isAgentConnected}
              className={`w-[200px] h-[56px] rounded-xl font-bold text-lg transition-all focus-ring btn-press ${
                isAgentConnected
                  ? 'bg-green-600 hover:bg-green-700'
                  : 'bg-gray-700 text-gray-400 cursor-not-allowed'
              }`}
              aria-label="Start injection"
              data-testid="start-button"
            >
              START INJECT
            </button>
          </>
        )}

        {isRunning && (
          <>
            <button
              type="button"
              onClick={isAutoRamping ? stopAutoRamp : startAutoRamp}
              aria-pressed={isAutoRamping}
              className={`w-[160px] h-[56px] rounded-xl font-bold text-lg focus-ring btn-press ${
                isAutoRamping
                  ? 'bg-yellow-600 hover:bg-yellow-700 animate-pulse'
                  : 'bg-purple-600 hover:bg-purple-700'
              }`}
              aria-label={isAutoRamping ? 'Stop auto ramp mode' : 'Start auto ramp mode'}
              data-testid="auto-ramp-button"
            >
              {isAutoRamping ? 'STOP RAMP' : 'AUTO RAMP'}
            </button>
            <button
              type="button"
              onClick={stopInjection}
              className="w-[200px] h-[56px] rounded-xl font-bold text-lg bg-red-600 hover:bg-red-700 focus-ring btn-press"
              aria-label="Stop injection"
              data-testid="stop-button"
            >
              STOP INJECT
            </button>
          </>
        )}

        {isCompleted && (
          <>
            <button
              type="button"
              onClick={resetTest}
              className="w-[160px] h-[56px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
              aria-label="Run new test"
              data-testid="new-test-button"
            >
              NEW TEST
            </button>
            <button
              type="button"
              onClick={handleViewResults}
              className="w-[200px] h-[56px] rounded-xl font-bold text-lg bg-blue-600 hover:bg-blue-700 focus-ring btn-press"
              aria-label="View results"
              data-testid="view-results-button"
            >
              VIEW RESULTS
            </button>
          </>
        )}
      </footer>

      {/* Confirmation Dialog */}
      {showConfirmDialog && (
        <div
          className="fixed inset-0 bg-black/70 flex items-center justify-center z-50"
          role="dialog"
          aria-modal="true"
          aria-labelledby="confirm-title"
        >
          <div className="bg-card border border-card-border rounded-xl p-6 max-w-md">
            <h2 id="confirm-title" className="text-xl font-bold mb-4">
              Confirm Injection Start
            </h2>
            <p className="text-gray-300 mb-6">
              You are about to inject interference traffic into a live system. Ensure the robot operator
              is aware and ready to provide feedback.
            </p>
            <div className="flex gap-4 justify-end">
              <button
                type="button"
                onClick={() => setShowConfirmDialog(false)}
                className="min-w-[100px] min-h-[60px] px-6 py-3 rounded-lg bg-gray-700 hover:bg-gray-600 font-bold focus-ring"
                aria-label="Cancel"
                data-testid="cancel-confirm-button"
              >
                CANCEL
              </button>
              <button
                type="button"
                onClick={handleConfirmStart}
                className="min-w-[100px] min-h-[60px] px-6 py-3 rounded-lg bg-red-600 hover:bg-red-700 font-bold focus-ring"
                aria-label="Confirm and start injection"
                data-testid="confirm-start-button"
              >
                START
              </button>
            </div>
          </div>
        </div>
      )}
    </PageLayout>
  );
}
