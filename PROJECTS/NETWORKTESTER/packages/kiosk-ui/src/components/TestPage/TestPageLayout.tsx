// SOW-029: Test Page Unification - Main Layout Component
// SOW-031: Added ThroughputPlot with 50/50 split layout

import { memo, useMemo, useState, useCallback, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { PageLayout } from '../layout/PageLayout';
import { DiagramPanel } from '../shared/DiagramPanel';
import { LiveLog, ConfirmDialog } from '../shared';
import { ChannelStatusTable, TimelinePanel, AggregateDisplay, ThroughputPlot } from '../LoadTest';
import type { ThroughputYAxisState } from '../LoadTest/ThroughputPlot';
import { loadYAxisState } from '../LoadTest/ThroughputPlot';
import { ChannelStatusTable as ProductionChannelStatusTable } from '../ProductionTest';
import { TestPageHeader } from './TestPageHeader';
import { TestPageFooter } from './TestPageFooter';
import type { TestPageLayoutProps, TestPresetConfig } from './types';
import type { ChannelDisplayState, TetherStatus } from '../../types/shared';
import { useThroughputHistory } from '../../hooks/useThroughputHistory';

// No production profile modal
const NoProductionProfileModal = memo(function NoProductionProfileModal({
  onGoToLoadTest,
}: {
  onGoToLoadTest: () => void;
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80">
      <div className="bg-card border border-card-border rounded-2xl p-8 max-w-md text-center">
        <div className="text-4xl mb-4">⚠️</div>
        <h2 className="text-xl font-bold mb-2">No Production Profile Configured</h2>
        <p className="text-gray-400 mb-6">
          Please designate a profile as "Production" in the Load Test page.
        </p>
        <button
          type="button"
          onClick={onGoToLoadTest}
          className="px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-xl font-bold transition-all focus-ring"
        >
          Go to Load Test
        </button>
      </div>
    </div>
  );
});

// Extended props to include preset selection
interface ExtendedTestPageLayoutProps extends TestPageLayoutProps {
  onSelectPreset?: (preset: TestPresetConfig) => void;
}

export const TestPageLayout = memo(function TestPageLayout({
  config,
  profile,
  onProfileChange,
  profiles = [],
  testState,
  onStartTest,
  onStopTest,
  onNewTest,
  onViewResults,
  channelConfigs,
  channelMetrics,
  channelResults,
  channelCount,
  onChannelCountChange,
  plan,
  elapsed,
  logEntries,
  threshold = 900,
  onEditPlan,
  onCreateProfile,
  isAgentConnected,
  onSelectPreset,
}: ExtendedTestPageLayoutProps) {
  const navigate = useNavigate();
  const [isExitConfirmOpen, setIsExitConfirmOpen] = useState(false);

  // SOW-031: Throughput history and Y-axis state for plot
  const { history: throughputHistory, addDataPoint, clearHistory } = useThroughputHistory();
  const [throughputYAxisState, setThroughputYAxisState] = useState<ThroughputYAxisState>(loadYAxisState);

  // Add data point when channelMetrics updates during test
  useEffect(() => {
    if (channelMetrics.length > 0 && testState === 'running') {
      addDataPoint(channelMetrics);
    }
  }, [channelMetrics, testState, addDataPoint]);

  // Clear history when test starts
  const handleStartTestWithClear = useCallback(() => {
    clearHistory();
    onStartTest();
  }, [clearHistory, onStartTest]);

  // Derived state for tether status
  const tetherStatus: TetherStatus = useMemo(() => {
    if (testState === 'running') return 'active';
    return isAgentConnected ? 'connected' : 'disconnected';
  }, [testState, isAgentConnected]);

  // Convert channelConfigs to ChannelDisplayState for DiagramPanel
  // isActive is based on channelCount (which channels are enabled), not traffic type
  const channelDisplayStates: ChannelDisplayState[] = useMemo(
    () =>
      channelConfigs.map((cfg, index) => ({
        channel: cfg.channel,
        isActive: index < channelCount, // Active based on channel count, not traffic type
      })),
    [channelConfigs, channelCount]
  );

  // Production test uses selected channels from results
  const productionChannelDisplayStates: ChannelDisplayState[] = useMemo(() => {
    if (config.mode === 'production' && channelResults) {
      return channelResults.map((r) => ({
        channel: r.channel,
        isActive: r.status !== 'skipped',
      }));
    }
    return channelDisplayStates;
  }, [config.mode, channelResults, channelDisplayStates]);

  // Handle back navigation
  const handleBack = useCallback(() => {
    if (testState === 'running') {
      // Show confirmation dialog
      setIsExitConfirmOpen(true);
    } else {
      navigate('/');
    }
  }, [testState, navigate]);

  // Handle exit confirmation
  const handleConfirmExit = useCallback(() => {
    setIsExitConfirmOpen(false);
    onStopTest();
    navigate('/');
  }, [onStopTest, navigate]);

  const handleCancelExit = useCallback(() => {
    setIsExitConfirmOpen(false);
  }, []);

  // Handle channel count changes (arrow-based control) - max 4 channels
  const handleIncrementChannels = useCallback(() => {
    if (channelCount < 4) {
      onChannelCountChange(channelCount + 1);
    }
  }, [channelCount, onChannelCountChange]);

  const handleDecrementChannels = useCallback(() => {
    if (channelCount > 1) {
      onChannelCountChange(channelCount - 1);
    }
  }, [channelCount, onChannelCountChange]);

  // Profile selection handler
  const handleSelectProfile = useCallback(
    (id: string) => {
      const selectedProfile = profiles.find((p) => p.id === id);
      if (selectedProfile && onProfileChange) {
        onProfileChange(selectedProfile);
      }
    },
    [profiles, onProfileChange]
  );

  // Check if can start test
  const canStartTest = useMemo(() => {
    if (!isAgentConnected) return false;
    if (config.mode === 'production') {
      // Production mode needs a production profile
      return !!profile;
    }
    return true;
  }, [isAgentConnected, config.mode, profile]);

  // Show no production profile modal
  const showNoProductionProfileModal = config.mode === 'production' && !profile;

  return (
    <PageLayout title={`${config.title} - Network Tester`}>
      <TestPageHeader
        title={config.title}
        isAgentConnected={isAgentConnected}
        onBack={handleBack}
      />

      {/* Main Content */}
      <main className="flex-1 min-h-0 p-2 flex flex-col gap-1.5">
        {/* SOW-032: Top Row - Diagram + Channel Status */}
        <div className="flex gap-2 h-[280px] flex-shrink-0">
          {/* Left Column - Diagram */}
          <div className="w-1/2">
            <DiagramPanel
              channels={config.mode === 'production' ? productionChannelDisplayStates : channelDisplayStates}
              tetherStatus={tetherStatus}
              statusLabelOverride={testState === 'running' ? 'TESTING' : undefined}
              showAgent={true}
              agentConnected={isAgentConnected}
              channelCount={channelCount}
              maxChannels={4}
              onIncrementChannels={handleIncrementChannels}
              onDecrementChannels={handleDecrementChannels}
              canEditChannels={testState === 'idle' && config.mode === 'load'}
            />
          </div>

          {/* Right Column - Aggregate + Channel Status Table */}
          <div className="w-1/2 flex flex-col gap-2">
            {/* Aggregate Display (load test during/after test) */}
            {config.mode === 'load' && (testState === 'running' || testState === 'completed') && (
              <AggregateDisplay
                channelMetrics={channelMetrics}
                theoreticalMaxMbps={channelCount * 1000}
                visible={true}
              />
            )}

            {/* Channel Status Table - mode specific */}
            {config.mode === 'load' ? (
              <ChannelStatusTable
                channelConfigs={channelConfigs}
                channelMetrics={channelMetrics}
                channelCount={channelCount}
              />
            ) : (
              <ProductionChannelStatusTable
                channels={channelResults || []}
                threshold={threshold}
              />
            )}
          </div>
        </div>

        {/* SOW-032: Middle Section - Log/Plot (flex to fill space) */}
        <div className="flex gap-2 flex-1 min-h-0">
          {/* Live Log - 50% width for load test, full width for production */}
          <div className={config.mode === 'load' ? 'w-1/2 min-h-0' : 'flex-1 min-h-0'}>
            <LiveLog entries={logEntries} maxEntries={100} />
          </div>

          {/* Throughput Plot - 50% width, load test only */}
          {config.mode === 'load' && (
            <div className="w-1/2 min-h-0">
              <ThroughputPlot
                channelMetrics={channelMetrics}
                history={throughputHistory}
                channelCount={channelCount}
                yAxisState={throughputYAxisState}
                onYAxisChange={setThroughputYAxisState}
              />
            </div>
          )}
        </div>

        {/* SOW-032: Timeline Panel at BOTTOM - with integrated action buttons */}
        {config.showTimelinePanel && (
          <div className="h-[120px] flex-shrink-0 overflow-visible relative z-10">
            <TimelinePanel
              duration={plan.duration}
              elapsed={elapsed}
              events={plan.events}
              isRunning={testState === 'running'}
              onEditPlan={onEditPlan || (() => {})}
              profiles={profiles}
              currentProfileId={profile?.id}
              onSelectProfile={handleSelectProfile}
              onSelectPreset={onSelectPreset}
              onCreateProfile={onCreateProfile}
              testState={testState}
              canStartTest={canStartTest}
              onStartTest={handleStartTestWithClear}
              onStopTest={onStopTest}
              onNewTest={onNewTest}
              onViewResults={onViewResults}
              actionButtonLabel={config.actionButtonLabel}
              resultsButtonLabel={config.resultsButtonLabel}
            />
          </div>
        )}
      </main>

      {/* SOW-032: Footer only for non-timeline modes (Production Test) */}
      {!config.showTimelinePanel && (
        <TestPageFooter
          config={config}
          testState={testState}
          profile={profile}
          isAgentConnected={isAgentConnected}
          canStartTest={canStartTest}
          onStartTest={handleStartTestWithClear}
          onStopTest={onStopTest}
          onNewTest={onNewTest}
          onViewResults={onViewResults}
        />
      )}

      {/* No Production Profile Modal */}
      {showNoProductionProfileModal && (
        <NoProductionProfileModal onGoToLoadTest={() => navigate('/load-test')} />
      )}

      {/* Exit Confirmation Dialog */}
      <ConfirmDialog
        isOpen={isExitConfirmOpen}
        title="Test in Progress"
        message="A test is currently running. Are you sure you want to stop the test and exit?"
        confirmLabel="Stop & Exit"
        cancelLabel="Continue Test"
        onConfirm={handleConfirmExit}
        onCancel={handleCancelExit}
        variant="danger"
      />
    </PageLayout>
  );
});
