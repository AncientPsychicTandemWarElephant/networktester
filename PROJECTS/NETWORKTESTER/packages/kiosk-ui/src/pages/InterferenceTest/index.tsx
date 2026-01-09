// SOW-019: Interference Test Redesign - Per-channel control with feedback buttons
// SOW-026: Using shared DiagramPanel
import { useState, useCallback, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus } from '../../hooks/useAgentStatus';
import { useChannelInterference } from '../../hooks/useChannelInterference';
import { PageLayout } from '../../components/layout/PageLayout';
import { DiagramPanel } from '../../components/shared/DiagramPanel';
import {
  ChannelStatusTable,
  ChannelControlPopup,
  FeedbackButtons,
  type ChannelMode,
} from '../../components/InterferenceTest';
import { LiveLog } from '../../components/shared/LiveLog';
import { ConfigScreen } from './ConfigScreen';
import type { ChannelDisplayState, TetherStatus } from '../../types/shared';

type Screen = 'test' | 'config';

export default function InterferenceTest() {
  const navigate = useNavigate();
  const { data: agentStatus } = useAgentStatus();
  const [screen, setScreen] = useState<Screen>('test');
  const [isPopupOpen, setIsPopupOpen] = useState(false);

  const {
    testState,
    channels,
    logEntries,
    feedbackLog,
    testDuration,
    startTest,
    stopTest,
    applyMode,
    recordFeedback,
    resetTest,
  } = useChannelInterference();

  const isAgentConnected = agentStatus?.status === 'connected';
  const isActive = testState === 'active';
  const isCompleted = testState === 'completed';
  const hasActiveChannels = channels.some((c) => c.mode !== 'idle');

  // Tether status based on test state
  const tetherStatus: TetherStatus = useMemo(() => {
    if (isActive && hasActiveChannels) return 'active';
    return isAgentConnected ? 'connected' : 'disconnected';
  }, [isActive, hasActiveChannels, isAgentConnected]);

  // SOW-026: Convert channels to ChannelDisplayState for shared DiagramPanel
  const channelDisplayStates: ChannelDisplayState[] = useMemo(
    () =>
      channels.map((ch) => ({
        channel: ch.channel,
        isActive: ch.mode !== 'idle',
        indicator: ch.mode !== 'idle' ? '▲' : '○',
      })),
    [channels]
  );

  const handleBack = () => {
    if (isActive) {
      stopTest();
    }
    navigate('/');
  };

  const handleBrixClick = useCallback(() => {
    setIsPopupOpen(true);
  }, []);

  const handleApplyMode = useCallback(
    (channelNames: string[], mode: ChannelMode, level?: number) => {
      applyMode(channelNames, mode, level);
    },
    [applyMode]
  );

  const handleViewResults = () => {
    // Navigate to results page with test data
    navigate('/results', {
      state: {
        testType: 'interference',
        duration: testDuration,
        channelActivity: channels,
        events: feedbackLog.map((f) => ({
          timestamp: f.timestamp,
          type: 'feedback',
          feedback: f,
        })),
        summary: {
          duration: testDuration,
          activeChannels: channels.filter((c) => c.mode !== 'idle').length,
          feedbackCounts: {
            good: feedbackLog.filter((f) => f.type === 'all_good').length,
            warning: feedbackLog.filter((f) =>
              ['video_choppy', 'ctrl_lag'].includes(f.type)
            ).length,
            critical: feedbackLog.filter((f) => f.type === 'lost_conn').length,
          },
        },
      },
    });
  };

  if (screen === 'config') {
    return (
      <ConfigScreen
        config={{ confirmBeforeStart: true } as never}
        onSave={() => setScreen('test')}
        onCancel={() => setScreen('test')}
      />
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

      {/* Warning Banner - only when injection is active */}
      {isActive && hasActiveChannels && (
        <div
          className="h-[40px] bg-orange-600 flex items-center justify-center gap-2 font-bold"
          role="alert"
          aria-live="assertive"
          data-testid="warning-banner"
        >
          <span className="text-xl">⚠️</span>
          <span>INTERFERENCE INJECTION ACTIVE</span>
        </div>
      )}

      {/* Main Content - Two column layout */}
      <main className="flex-1 min-h-0 p-4 flex flex-col gap-4">
        {/* Top row: Diagram and Channel Status */}
        <div className="grid grid-cols-2 gap-4">
          <DiagramPanel
            channels={channelDisplayStates}
            onBrixClick={handleBrixClick}
            tetherStatus={tetherStatus}
            activeColor="orange"
            statusLabelOverride={isActive && hasActiveChannels ? 'INJECTING' : undefined}
          />
          <ChannelStatusTable channels={channels} />
        </div>

        {/* Bottom row: Feedback Buttons and Live Log */}
        <div className="grid grid-cols-2 gap-4 flex-1 min-h-0">
          <FeedbackButtons
            onFeedback={recordFeedback}
            disabled={!isActive}
          />
          <LiveLog entries={logEntries} maxEntries={100} />
        </div>
      </main>

      {/* Footer Controls */}
      <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-end gap-4">
        {testState === 'idle' && (
          <>
            <button
              type="button"
              onClick={() => setScreen('config')}
              className="w-[160px] h-[60px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
              aria-label="Open configuration"
              data-testid="configure-button"
            >
              CONFIGURE
            </button>
            <button
              type="button"
              onClick={startTest}
              disabled={!isAgentConnected}
              className={`w-[200px] h-[60px] rounded-xl font-bold text-lg transition-all focus-ring btn-press ${
                isAgentConnected
                  ? 'bg-green-600 hover:bg-green-700'
                  : 'bg-gray-700 text-gray-400 cursor-not-allowed'
              }`}
              aria-label="Start injection test"
              data-testid="start-inject-button"
            >
              START INJECT
            </button>
          </>
        )}

        {isActive && (
          <>
            <button
              type="button"
              onClick={handleBrixClick}
              className="w-[160px] h-[60px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
              aria-label="Configure channels"
              data-testid="configure-button"
            >
              CONFIGURE
            </button>
            <button
              type="button"
              onClick={stopTest}
              className="w-[200px] h-[60px] rounded-xl font-bold text-lg bg-red-600 hover:bg-red-700 focus-ring btn-press"
              aria-label="Stop injection"
              data-testid="stop-inject-button"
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
              className="w-[160px] h-[60px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
              aria-label="Run new test"
              data-testid="new-test-button"
            >
              NEW TEST
            </button>
            <button
              type="button"
              onClick={handleViewResults}
              className="w-[200px] h-[60px] rounded-xl font-bold text-lg bg-blue-600 hover:bg-blue-700 focus-ring btn-press"
              aria-label="View results"
              data-testid="view-results-button"
            >
              VIEW RESULTS
            </button>
          </>
        )}
      </footer>

      {/* Channel Control Popup */}
      <ChannelControlPopup
        isOpen={isPopupOpen}
        channels={channels}
        onApplyMode={handleApplyMode}
        onClose={() => setIsPopupOpen(false)}
      />
    </PageLayout>
  );
}
