// SOW-029: Test Page Unification - Main Layout Component
// SOW-031: Added ThroughputPlot with 50/50 split layout
// SOW-035: Updated to use useMetricsHistory for adaptive plot modes
// SOW-100: Refactored to use context hooks for prop drilling elimination

import { memo, useMemo, useState, useCallback, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { PageLayout } from '../layout/PageLayout';
import { DiagramPanel } from '../shared/DiagramPanel';
import { LiveLog, ConfirmDialog } from '../shared';
import { ChannelStatusTable, TimelinePanel, ThroughputPlot, detectPlotMode } from '../LoadTest';
import type { ThroughputYAxisState } from '../LoadTest/ThroughputPlot';
import { loadYAxisState } from '../LoadTest/ThroughputPlot';
import { ChannelStatusTable as ProductionChannelStatusTable } from '../ProductionTest';
import { TestPageHeader } from './TestPageHeader';
import { TestPageFooter } from './TestPageFooter';
// Types now defined locally via TestPageLayoutMinimalProps
import type { ChannelDisplayState, TetherStatus } from '../../types/shared';
import { useMetricsHistory } from '../../hooks/useMetricsHistory';
import type { ChannelMetricsSnapshot, MetricsDataPoint } from '../../types/plotMetrics';
import { getPreset, type TrafficType } from '../../types/profiles';
// SOW-100: Import context hooks
import {
  useTestConfigOptional,
  useTestPageStateOptional,
  useTestActionsOptional,
  useSystemStatusOptional,
} from '../../contexts';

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

// SOW-052: Video segment result type moved to context

// SOW-100: Minimal props interface - most data comes from context
interface TestPageLayoutMinimalProps {
  cpuTemp?: number;
  cpuPercent?: number;
}

export const TestPageLayout = memo(function TestPageLayout({
  cpuTemp,
  cpuPercent,
}: TestPageLayoutMinimalProps) {
  // SOW-100: Get values from context hooks
  const configCtx = useTestConfigOptional();
  const stateCtx = useTestPageStateOptional();
  const actionsCtx = useTestActionsOptional();
  const statusCtx = useSystemStatusOptional();

  // SOW-100: Extract values from contexts (with defaults for safety)
  const config = configCtx?.config ?? { mode: 'load', title: 'Load Test', showTimelinePanel: true, actionButtonLabel: 'Run Test', resultsButtonLabel: 'View Results' };
  const profile = configCtx?.profile ?? null;
  const profiles = configCtx?.profiles ?? [];
  const channelCount = configCtx?.channelCount ?? 4;
  const plan = configCtx?.plan ?? { duration: 300, events: [] };
  const channelConfigs = configCtx?.channelConfigs ?? [];
  const threshold = configCtx?.threshold ?? 900;
  const onProfileChange = configCtx?.onProfileChange ?? (() => {});
  const onChannelCountChange = configCtx?.onChannelCountChange ?? (() => {});
  const onSelectPreset = configCtx?.onSelectPreset;
  const onCreateProfile = configCtx?.onCreateProfile;
  const onEditPlan = configCtx?.onEditPlan;
  const onOpenTestSuites = configCtx?.onOpenTestSuites;

  const testState = stateCtx?.testState ?? 'idle';
  const elapsed = stateCtx?.elapsed ?? 0;
  const channelMetrics = stateCtx?.channelMetrics ?? [];
  const channelResults = stateCtx?.channelResults ?? [];
  const currentEventConfigs = stateCtx?.currentEventConfigs ?? null;
  const currentSegmentIndex = stateCtx?.currentSegmentIndex ?? 0;
  const videoSegmentResults = stateCtx?.videoSegmentResults ?? [];
  const logEntries = stateCtx?.logEntries ?? [];

  const onStartTest = actionsCtx?.onStartTest ?? (() => {});
  const onStopTest = actionsCtx?.onStopTest ?? (() => {});
  const onNewTest = actionsCtx?.onNewTest ?? (() => {});
  const onViewResults = actionsCtx?.onViewResults ?? (() => {});
  const onAutoDetect = actionsCtx?.onAutoDetect;
  const onSystemReset = actionsCtx?.onSystemReset;

  const systemReady = statusCtx?.systemReady ?? true;
  const isCheckingSystem = statusCtx?.isCheckingSystem ?? false;
  const isAgentConnected = statusCtx?.isAgentConnected ?? false;
  const isAutoDetecting = statusCtx?.isAutoDetecting ?? false;
  const isResetting = statusCtx?.isResetting ?? false;
  const resetResult = statusCtx?.resetResult ?? null;
  const navigate = useNavigate();
  const [isExitConfirmOpen, setIsExitConfirmOpen] = useState(false);

  // SOW-035: Full metrics history for adaptive plot modes
  // SOW-052: Added addHistoricalDataPoints for video per-second metrics
  const {
    history: metricsHistory,
    throughputHistory,
    segmentBoundaries,
    addDataPoint,
    addHistoricalDataPoints,
    clearHistory,
  } = useMetricsHistory();
  const [throughputYAxisState, setThroughputYAxisState] = useState<ThroughputYAxisState>(loadYAxisState);

  // Add data point when channelMetrics updates during test
  // Convert to ChannelMetricsSnapshot format
  // Only include channels with SUCCESSFUL connections (non-zero throughput AND not failed/idle)
  // This filters out disconnected channels that show "testing" but have no actual connectivity
  // SOW-055: Include 'cooldown' state to continue plotting during RX metrics collection
  useEffect(() => {
    const isTestActive = testState === 'running' || testState === 'cooldown';
    if (channelMetrics.length > 0 && isTestActive) {
      const excludedStatuses = ['failed', 'pending', 'idle', 'off', 'error', 'disconnected'];
      const snapshots: ChannelMetricsSnapshot[] = channelMetrics
        .filter(m => m.throughputMbps > 0 && !excludedStatuses.includes(m.status || ''))
        .map(m => {
          // Use unknown cast for extra properties that may exist on extended metrics
          const ext = m as unknown as Record<string, unknown>;
          return {
            channel: m.channel,
            throughputMbps: m.throughputMbps,
            status: m.status || 'idle',
            // Include quality metrics if available (from video/lidar tests)
            lossPercent: typeof ext.lossPercent === 'number' ? ext.lossPercent : undefined,
            jitterMs: typeof ext.jitterMs === 'number' ? ext.jitterMs : undefined,
            frameLossPercent: typeof ext.frameLossPercent === 'number' ? ext.frameLossPercent : undefined,
            outOfOrderPercent: typeof ext.outOfOrderPercent === 'number' ? ext.outOfOrderPercent : undefined,
            // Include latency metrics if available (from RS485 tests)
            rttAvgMs: typeof ext.rttAvgMs === 'number' ? ext.rttAvgMs : undefined,
            rttMinMs: typeof ext.rttMinMs === 'number' ? ext.rttMinMs : undefined,
            rttMaxMs: typeof ext.rttMaxMs === 'number' ? ext.rttMaxMs : undefined,
            rttP95Ms: typeof ext.rttP95Ms === 'number' ? ext.rttP95Ms : undefined,
            successRatePercent: typeof ext.successRatePercent === 'number' ? ext.successRatePercent : undefined,
            // Include traffic type for mode detection
            trafficType: typeof ext.trafficType === 'string' ? ext.trafficType as TrafficType : undefined,
          };
        });
      if (snapshots.length > 0) {
        addDataPoint(snapshots);
      }
    }
  }, [channelMetrics, testState, addDataPoint]);

  // SOW-052: Track which video segments we've already added to history
  const processedVideoSegmentsRef = useRef<Set<string>>(new Set());

  // SOW-052: Add video per-second metrics to history when segments complete
  useEffect(() => {
    if (videoSegmentResults.length === 0) return;

    // Convert video segment results to MetricsDataPoint format
    const newPoints: MetricsDataPoint[] = [];

    videoSegmentResults.forEach(result => {
      // Create unique key for this segment result
      const segmentKey = `${result.segmentIndex}-${result.channel}`;
      if (processedVideoSegmentsRef.current.has(segmentKey)) return;
      processedVideoSegmentsRef.current.add(segmentKey);

      // Convert per-second metrics to MetricsDataPoint format
      result.perSecondMetrics.forEach(metric => {
        const timestamp = result.segmentStartTime + (metric.elapsed_seconds * 1000);
        const channels: Record<string, ChannelMetricsSnapshot> = {
          [result.channel]: {
            channel: result.channel,
            throughputMbps: 0, // Video doesn't have throughput in same sense
            status: metric.frame_loss_percent > 5 ? 'error' : 'active',
            frameLossPercent: metric.frame_loss_percent,
            trafficType: 'video-1080p30', // Default video profile
          },
        };
        newPoints.push({ timestamp, channels });
      });
    });

    if (newPoints.length > 0) {
      addHistoricalDataPoints(newPoints);
    }
  }, [videoSegmentResults, addHistoricalDataPoints]);

  // Clear processed segments when history is cleared
  useEffect(() => {
    if (metricsHistory.length === 0) {
      processedVideoSegmentsRef.current.clear();
    }
  }, [metricsHistory.length]);

  // Clear history when test starts
  const handleStartTestWithClear = useCallback(() => {
    clearHistory();
    onStartTest();
  }, [clearHistory, onStartTest]);

  // Clear history when reset is clicked
  const handleResetWithClear = useCallback(() => {
    clearHistory();
    onSystemReset?.();
  }, [clearHistory, onSystemReset]);

  // Derived state for tether status
  const tetherStatus: TetherStatus = useMemo(() => {
    if (testState === 'running') return 'active';
    return isAgentConnected ? 'connected' : 'disconnected';
  }, [testState, isAgentConnected]);

  // Convert channelConfigs to ChannelDisplayState for DiagramPanel
  // isActive is based on BOTH being within channelCount AND having traffic configured
  const channelDisplayStates: ChannelDisplayState[] = useMemo(
    () =>
      channelConfigs.map((cfg, index) => ({
        channel: cfg.channel,
        // Channel is active only if within channelCount AND has traffic configured (not 'off')
        isActive: index < channelCount && cfg.trafficType !== 'off',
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

  // SOW-088: Calculate target bandwidths from channel configs for plot target lines
  // Uses getPreset to look up bandwidth from traffic type, falls back to bandwidthMbps override
  const targetBandwidths: Record<string, number> = useMemo(() => {
    const targets: Record<string, number> = {};
    channelConfigs.forEach((cfg, index) => {
      if (index >= channelCount || cfg.trafficType === 'off') return;

      // Check for bandwidth override first
      if (cfg.bandwidthMbps && cfg.bandwidthMbps > 0) {
        targets[cfg.channel] = cfg.bandwidthMbps;
        return;
      }

      // Otherwise look up preset bandwidth
      const preset = getPreset(cfg.trafficType);
      if (preset && preset.bandwidthMbps > 0) {
        targets[cfg.channel] = preset.bandwidthMbps;
      }
      // If preset.bandwidthMbps is 0 (MAX), we don't add a target line
    });
    return targets;
  }, [channelConfigs, channelCount]);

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

  // SOW-035: Detect plot mode based on active traffic types
  // SOW-050: Use current event's configs during test for per-event mode switching
  // SOW-066: Fixed to include 'cooldown' state and added debug logging
  const plotMode = useMemo(() => {
    // During test (running or cooldown), use current event's configs if available
    const isTestActive = testState === 'running' || testState === 'cooldown';
    if (isTestActive && currentEventConfigs && currentEventConfigs.length > 0) {
      const mode = detectPlotMode(currentEventConfigs);
      // Debug logging for mode detection
      if (process.env.NODE_ENV === 'development') {
        console.log('[PlotMode] Using currentEventConfigs:', currentEventConfigs);
        console.log('[PlotMode] Detected mode:', mode);
      }
      return mode;
    }
    // Otherwise, use profile's default configs
    const activeConfigs = channelConfigs.slice(0, channelCount);
    const mode = detectPlotMode(activeConfigs);
    if (process.env.NODE_ENV === 'development' && isTestActive) {
      console.log('[PlotMode] No currentEventConfigs, using profile configs:', activeConfigs);
      console.log('[PlotMode] Fallback mode:', mode);
    }
    return mode;
  }, [testState, currentEventConfigs, channelConfigs, channelCount]);

  // Check if can start test
  const canStartTest = useMemo(() => {
    if (!isAgentConnected) return false;
    if (isCheckingSystem) return false; // Block while checking
    if (config.mode === 'load' && !systemReady) return false; // Block if system checks failed
    if (config.mode === 'production') {
      // Production mode needs a production profile
      return !!profile;
    }
    return true;
  }, [isAgentConnected, isCheckingSystem, systemReady, config.mode, profile]);

  // Show no production profile modal
  const showNoProductionProfileModal = config.mode === 'production' && !profile;

  return (
    <PageLayout title={`${config.title} - Network Tester`}>
      <TestPageHeader
        title={config.title}
        isAgentConnected={isAgentConnected}
        cpuTemp={cpuTemp}
        cpuPercent={cpuPercent}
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
              showTester={true}
              testerConnected={isAgentConnected}
              channelCount={channelCount}
              maxChannels={4}
              onIncrementChannels={handleIncrementChannels}
              onDecrementChannels={handleDecrementChannels}
              canEditChannels={testState === 'idle' && config.mode === 'load'}
              onAutoDetect={onAutoDetect}
              isAutoDetecting={isAutoDetecting}
            />
          </div>

          {/* Right Column - Channel Status Table */}
          <div className="w-1/2 flex flex-col gap-2">
            {/* Channel Status Table - mode specific */}
            {config.mode === 'load' ? (
              <ChannelStatusTable
                channelConfigs={channelConfigs}
                channelMetrics={channelMetrics}
                channelCount={channelCount}
                currentSegmentIndex={currentSegmentIndex}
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
                metricsHistory={metricsHistory}
                segmentBoundaries={segmentBoundaries}
                events={plan.events}
                elapsed={elapsed}
                channelCount={channelCount}
                mode={plotMode}
                yAxisState={throughputYAxisState}
                onYAxisChange={setThroughputYAxisState}
                targetBandwidths={targetBandwidths}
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
              onOpenTestSuites={onOpenTestSuites}
              testState={testState}
              canStartTest={canStartTest}
              onStartTest={handleStartTestWithClear}
              onStopTest={onStopTest}
              onNewTest={onNewTest}
              onViewResults={onViewResults}
              actionButtonLabel={config.actionButtonLabel}
              resultsButtonLabel={config.resultsButtonLabel}
              onSystemReset={handleResetWithClear}
              isResetting={isResetting}
              resetResult={resetResult}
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
