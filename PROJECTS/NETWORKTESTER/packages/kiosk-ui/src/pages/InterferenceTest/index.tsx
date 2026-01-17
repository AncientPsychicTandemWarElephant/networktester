// SOW-075: Interference Test Page Revamp
// Three states: Config, Running, Results (matching Load Test architecture)
// Uses profile selection for traffic configuration
// SOW-105: Uses deployment config for systems under test

import { useState, useCallback, useMemo, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus } from '../../hooks/useAgentStatus';
import { useProfiles } from '../../hooks/useProfiles';
import { useDeploymentConfig } from '../../hooks/useDeploymentConfig';
import { FALLBACK_SYSTEMS } from '../../constants/fallbacks';
import { PageLayout } from '../../components/layout/PageLayout';
import { ConfirmDialog } from '../../components/shared';
import { ThroughputPlot, type FeedbackMarker, type ThroughputDataPoint } from '../../components/LoadTest/ThroughputPlot';
import { ChannelStatusTable } from '../../components/LoadTest/ChannelStatusTable';
import type { ChannelConfig, ChannelMetrics, TimelineEvent } from '../../components/LoadTest/types';
import type { TrafficProfile, LoadTestEvent } from '../../types/profiles';
import {
  SystemSelector,
  FeedbackPanel,
  InterferenceResults,
  generateFeedbackCSV,
  WarningBanner,
  type SystemUnderTest,
  type FeedbackType,
  type InterferenceFeedbackEntry,
  FEEDBACK_BUTTONS,
} from '../../components/InterferenceTest';

type PageState = 'config' | 'running' | 'results';

// Format duration as MM:SS
function formatDuration(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

// Convert LoadTestEvent to TimelineEvent format
function convertToTimelineEvent(event: LoadTestEvent): TimelineEvent {
  return {
    time: event.time,
    name: event.name,
    channelConfigs: event.channelConfigs.map(c => ({
      channel: c.channel,
      trafficType: c.trafficType,
      bandwidthMbps: c.bandwidthMbps,
      isSelected: false,
    })),
  };
}

export default function InterferenceTest() {
  const navigate = useNavigate();
  const { data: agentStatus } = useAgentStatus();
  const { profiles } = useProfiles();
  const { data: deploymentConfig } = useDeploymentConfig();

  // SOW-105: Use deployment config systems with fallback
  const systemsUnderTest = useMemo(() => {
    const configSystems = deploymentConfig?.systemsUnderTest || [];
    return configSystems.length > 0 ? configSystems : FALLBACK_SYSTEMS;
  }, [deploymentConfig]);

  // Page state
  const [pageState, setPageState] = useState<PageState>('config');
  const [isConfirmOpen, setIsConfirmOpen] = useState(false);

  // Configuration state
  const [selectedProfile, setSelectedProfile] = useState<TrafficProfile | null>(null);
  const [systemUnderTest, setSystemUnderTest] = useState<SystemUnderTest | null>(null);
  const [channelConfigs, setChannelConfigs] = useState<ChannelConfig[]>([]);
  const [channelCount, setChannelCount] = useState(1);

  // Running state
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [totalDuration, setTotalDuration] = useState(0);
  const [events, setEvents] = useState<TimelineEvent[]>([]);
  const [channelMetrics] = useState<ChannelMetrics[]>([]);
  const [throughputHistory, setThroughputHistory] = useState<ThroughputDataPoint[]>([]);
  const [feedback, setFeedback] = useState<InterferenceFeedbackEntry[]>([]);

  // Refs for timers (using useState to avoid stale closures)
  const [elapsedIntervalId, setElapsedIntervalId] = useState<number | null>(null);

  const isAgentConnected = agentStatus?.status === 'connected';
  const canStart = selectedProfile && systemUnderTest && isAgentConnected;

  // SOW-075 REQ-7: Handle feedback button press
  const handleFeedback = useCallback((type: FeedbackType) => {
    const buttonConfig = FEEDBACK_BUTTONS.find(b => b.type === type);
    const severity = buttonConfig?.severity || 'info';

    // Calculate total throughput
    const totalThroughput = channelMetrics.reduce((sum, m) => sum + (m.throughputMbps ?? 0), 0);

    const entry: InterferenceFeedbackEntry = {
      id: crypto.randomUUID(),
      type,
      severity,
      levelAtTime: 0, // Not used in profile-based mode
      timestamp: new Date().toISOString(),
      elapsedSeconds,
      throughputAtTime: totalThroughput,
    };

    setFeedback(prev => [...prev, entry]);
  }, [elapsedSeconds, channelMetrics]);

  // Convert feedback to plot markers
  const feedbackMarkers: FeedbackMarker[] = useMemo(() => {
    return feedback.map(f => {
      const btn = FEEDBACK_BUTTONS.find(b => b.type === f.type);
      return {
        id: f.id,
        elapsedSeconds: f.elapsedSeconds,
        icon: btn?.icon || '?',
        severity: f.severity,
      };
    });
  }, [feedback]);

  // Handle profile selection
  const handleProfileSelect = useCallback((profileId: string) => {
    const profile = profiles.find(p => p.id === profileId);
    setSelectedProfile(profile || null);
  }, [profiles]);

  // Load profile events when profile selected
  useEffect(() => {
    if (selectedProfile) {
      // Get events from loadTestEvents (simpler format) in settings
      const loadTestEvents = selectedProfile.settings?.loadTestEvents || [];
      const profileEvents: TimelineEvent[] = loadTestEvents.map(convertToTimelineEvent);
      setEvents(profileEvents);

      // Get channel configs from profile.channels
      const profileChannels: ChannelConfig[] = (selectedProfile.channels || []).map(c => ({
        channel: c.channel,
        trafficType: c.trafficType,
        bandwidthMbps: c.bandwidthMbps,
        isSelected: false,
      }));
      setChannelConfigs(profileChannels);
      setChannelCount(profileChannels.filter(c => c.trafficType !== 'off').length || 4);

      // Get total duration from profile settings
      const profileDuration = selectedProfile.settings?.duration || 300;
      setTotalDuration(profileDuration);
    }
  }, [selectedProfile]);

  // Start test handler
  const handleStartClick = useCallback(() => {
    setIsConfirmOpen(true);
  }, []);

  const handleConfirmStart = useCallback(() => {
    setIsConfirmOpen(false);
    setPageState('running');
    setElapsedSeconds(0);
    setFeedback([]);
    setThroughputHistory([]);

    // Start elapsed timer
    const startTime = Date.now();
    const duration = totalDuration;

    const intervalId = window.setInterval(() => {
      const elapsed = Math.floor((Date.now() - startTime) / 1000);
      setElapsedSeconds(elapsed);

      // Check if test is complete
      if (elapsed >= duration) {
        clearInterval(intervalId);
        setElapsedIntervalId(null);
        setPageState('results');
      }
    }, 1000);

    setElapsedIntervalId(intervalId);
  }, [totalDuration]);

  const handleCancelStart = useCallback(() => {
    setIsConfirmOpen(false);
  }, []);

  // Stop test
  const handleStop = useCallback(() => {
    if (elapsedIntervalId) {
      clearInterval(elapsedIntervalId);
      setElapsedIntervalId(null);
    }
    setPageState('results');
  }, [elapsedIntervalId]);

  // Reset to config
  const handleRunAgain = useCallback(() => {
    setPageState('config');
    setFeedback([]);
    setElapsedSeconds(0);
    setThroughputHistory([]);
  }, []);

  // Export CSV
  const handleExport = useCallback(() => {
    const csv = generateFeedbackCSV(
      feedback,
      systemUnderTest,
      selectedProfile?.name || '-',
      elapsedSeconds
    );

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `interference-test-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }, [feedback, systemUnderTest, selectedProfile, elapsedSeconds]);

  // Navigate back
  const handleBack = useCallback(() => {
    if (pageState === 'running') {
      handleStop();
    }
    navigate('/');
  }, [pageState, handleStop, navigate]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (elapsedIntervalId) {
        clearInterval(elapsedIntervalId);
      }
    };
  }, [elapsedIntervalId]);

  // ============================================================================
  // RENDER: Config State
  // ============================================================================
  if (pageState === 'config') {
    return (
      <PageLayout title="Interference Test - Network Tester">
        {/* Header */}
        <header
          className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between"
          data-testid="interference-test-page"
        >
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

          <div className="flex items-center gap-4 min-w-[400px] justify-end">
            {/* CPU Stats */}
            {agentStatus?.cpuTemp != null && agentStatus.cpuTemp > 0 && (
              <div className="flex items-center gap-1">
                <span className="text-gray-400">CPU:</span>
                <span className={
                  agentStatus.cpuTemp >= 80 ? 'text-red-500' :
                  agentStatus.cpuTemp >= 70 ? 'text-orange-500' :
                  agentStatus.cpuTemp >= 60 ? 'text-yellow-500' : 'text-green-500'
                }>{agentStatus.cpuTemp}°C</span>
              </div>
            )}
            {agentStatus?.cpuPercent != null && (
              <div className="flex items-center gap-1">
                <span className="text-gray-400">Load:</span>
                <span className={
                  agentStatus.cpuPercent >= 90 ? 'text-red-500' :
                  agentStatus.cpuPercent >= 70 ? 'text-orange-500' :
                  agentStatus.cpuPercent >= 50 ? 'text-yellow-500' : 'text-green-500'
                }>{agentStatus.cpuPercent.toFixed(0)}%</span>
              </div>
            )}

            <div className="flex items-center gap-2">
              <span className="text-gray-400">Agent:</span>
              <span className={isAgentConnected ? 'text-green-500' : 'text-red-500'}>
                ● {isAgentConnected ? 'CONNECTED' : 'DISCONNECTED'}
              </span>
            </div>
          </div>
        </header>

        {/* Main content - two columns */}
        <main className="flex-1 min-h-0 p-4 grid grid-cols-2 gap-4">
          {/* Left column: Profile selection */}
          <div className="bg-card border border-card-border rounded-lg p-4">
            <h3 className="text-sm text-gray-400 font-semibold mb-3">PROFILE</h3>

            {/* Simple profile dropdown */}
            <select
              value={selectedProfile?.id || ''}
              onChange={(e) => handleProfileSelect(e.target.value)}
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white focus:ring-2 focus:ring-blue-500"
              data-testid="profile-selector"
            >
              <option value="">Select profile...</option>
              {profiles.map((profile) => (
                <option key={profile.id} value={profile.id}>
                  {profile.name}
                </option>
              ))}
            </select>

            {selectedProfile && (
              <div className="mt-4 space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-400">Duration:</span>
                  <span className="font-mono">{formatDuration(totalDuration)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">Events:</span>
                  <span>{events.length}</span>
                </div>
                <hr className="border-gray-700 my-3" />
                <h4 className="text-xs text-gray-500 font-semibold">CHANNELS</h4>
                {channelConfigs.slice(0, channelCount).map((config) => (
                  <div key={config.channel} className="flex justify-between text-xs">
                    <span className="text-gray-400">{config.channel}</span>
                    <span>{config.trafficType || '-'}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Right column: System under test (SOW-105: uses deployment config) */}
          <SystemSelector
            value={systemUnderTest}
            onChange={setSystemUnderTest}
            systems={systemsUnderTest}
          />
        </main>

        {/* Footer */}
        <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-end gap-4">
          <button
            type="button"
            onClick={handleStartClick}
            disabled={!canStart}
            className={`w-[200px] h-[60px] rounded-xl font-bold text-lg transition-all focus-ring btn-press ${
              canStart
                ? 'bg-green-600 hover:bg-green-700'
                : 'bg-gray-700 text-gray-400 cursor-not-allowed'
            }`}
            aria-label="Start interference test"
            data-testid="start-test-button"
          >
            START TEST
          </button>
        </footer>

        {/* Pre-start confirmation */}
        <ConfirmDialog
          isOpen={isConfirmOpen}
          title="Start Interference Test?"
          message={`This will run the "${selectedProfile?.name}" profile while monitoring "${systemUnderTest?.label}". Use the feedback buttons to log any issues observed.`}
          confirmLabel="START"
          cancelLabel="CANCEL"
          variant="warning"
          onConfirm={handleConfirmStart}
          onCancel={handleCancelStart}
        />
      </PageLayout>
    );
  }

  // ============================================================================
  // RENDER: Running State
  // ============================================================================
  if (pageState === 'running') {
    // Calculate progress percentage
    const progressPercent = totalDuration > 0 ? Math.min((elapsedSeconds / totalDuration) * 100, 100) : 0;

    return (
      <PageLayout title="Interference Test - Network Tester">
        {/* Header with elapsed time */}
        <header
          className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between"
          data-testid="interference-test-page"
        >
          <h1 className="text-xl font-bold">INTERFERENCE TEST</h1>

          <div className="flex items-center gap-4">
            {/* CPU Stats */}
            {agentStatus?.cpuTemp != null && agentStatus.cpuTemp > 0 && (
              <div className="flex items-center gap-1">
                <span className="text-gray-400">CPU:</span>
                <span className={
                  agentStatus.cpuTemp >= 80 ? 'text-red-500' :
                  agentStatus.cpuTemp >= 70 ? 'text-orange-500' :
                  agentStatus.cpuTemp >= 60 ? 'text-yellow-500' : 'text-green-500'
                }>{agentStatus.cpuTemp}°C</span>
              </div>
            )}
            {agentStatus?.cpuPercent != null && (
              <div className="flex items-center gap-1">
                <span className="text-gray-400">Load:</span>
                <span className={
                  agentStatus.cpuPercent >= 90 ? 'text-red-500' :
                  agentStatus.cpuPercent >= 70 ? 'text-orange-500' :
                  agentStatus.cpuPercent >= 50 ? 'text-yellow-500' : 'text-green-500'
                }>{agentStatus.cpuPercent.toFixed(0)}%</span>
              </div>
            )}

            <span className="font-mono text-lg">
              {formatDuration(elapsedSeconds)} / {formatDuration(totalDuration)}
            </span>
            <button
              type="button"
              onClick={handleStop}
              className="px-4 py-2 rounded-lg font-bold bg-red-600 hover:bg-red-700 focus-ring"
              data-testid="stop-test-button"
            >
              STOP
            </button>
          </div>
        </header>

        {/* Warning banner */}
        <WarningBanner isInjecting />

        {/* Main content */}
        <main className="flex-1 min-h-0 p-4 flex flex-col gap-4">
          {/* Throughput plot with feedback markers */}
          <div className="h-[200px]">
            <ThroughputPlot
              channelMetrics={channelMetrics}
              history={throughputHistory}
              events={events}
              elapsed={elapsedSeconds}
              feedbackMarkers={feedbackMarkers}
              channelCount={channelCount}
            />
          </div>

          {/* Simple progress bar timeline */}
          <div className="h-[40px] bg-card border border-card-border rounded-lg p-2">
            <div className="h-full bg-gray-700 rounded overflow-hidden relative">
              <div
                className="h-full bg-blue-600 transition-all duration-1000"
                style={{ width: `${progressPercent}%` }}
              />
              {/* Event markers */}
              {events.map((event, idx) => {
                const eventPercent = totalDuration > 0 ? (event.time / totalDuration) * 100 : 0;
                const isPast = event.time <= elapsedSeconds;
                return (
                  <div
                    key={`${event.name}-${idx}`}
                    className={`absolute top-0 bottom-0 w-0.5 ${isPast ? 'bg-green-500' : 'bg-gray-400'}`}
                    style={{ left: `${eventPercent}%` }}
                    title={`${event.name} @ ${event.time}s`}
                  />
                );
              })}
            </div>
          </div>

          {/* Bottom row: Channel status + Feedback panel */}
          <div className="flex-1 min-h-0 grid grid-cols-2 gap-4">
            <ChannelStatusTable
              channelConfigs={channelConfigs}
              channelMetrics={channelMetrics}
              channelCount={channelCount}
            />
            <FeedbackPanel
              onFeedback={handleFeedback}
              entries={feedback}
              disabled={false}
            />
          </div>
        </main>

        {/* Footer */}
        <footer className="h-[60px] border-t border-card-border px-6 flex items-center justify-between">
          <div className="text-sm text-gray-400">
            System: {systemUnderTest?.label} ({systemUnderTest?.ip})
          </div>
          <button
            type="button"
            onClick={handleStop}
            className="w-[160px] h-[50px] rounded-xl font-bold text-lg bg-red-600 hover:bg-red-700 focus-ring btn-press"
            aria-label="Stop test"
            data-testid="stop-button"
          >
            STOP
          </button>
        </footer>
      </PageLayout>
    );
  }

  // ============================================================================
  // RENDER: Results State
  // ============================================================================
  return (
    <PageLayout title="Interference Test Results - Network Tester">
      {/* Header */}
      <header
        className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between"
        data-testid="interference-test-page"
      >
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

        <h1 className="text-xl font-bold">INTERFERENCE TEST RESULTS</h1>

        <div className="flex items-center gap-4 min-w-[350px] justify-end">
          {/* CPU Stats */}
          {agentStatus?.cpuTemp != null && agentStatus.cpuTemp > 0 && (
            <div className="flex items-center gap-1">
              <span className="text-gray-400">CPU:</span>
              <span className={
                agentStatus.cpuTemp >= 80 ? 'text-red-500' :
                agentStatus.cpuTemp >= 70 ? 'text-orange-500' :
                agentStatus.cpuTemp >= 60 ? 'text-yellow-500' : 'text-green-500'
              }>{agentStatus.cpuTemp}°C</span>
            </div>
          )}
          {agentStatus?.cpuPercent != null && (
            <div className="flex items-center gap-1">
              <span className="text-gray-400">Load:</span>
              <span className={
                agentStatus.cpuPercent >= 90 ? 'text-red-500' :
                agentStatus.cpuPercent >= 70 ? 'text-orange-500' :
                agentStatus.cpuPercent >= 50 ? 'text-yellow-500' : 'text-green-500'
              }>{agentStatus.cpuPercent.toFixed(0)}%</span>
            </div>
          )}
        </div>
      </header>

      {/* Main content */}
      <main className="flex-1 min-h-0 p-4 flex flex-col gap-4">
        {/* Correlation view - Throughput plot with all feedback markers */}
        <div className="h-[200px]">
          <ThroughputPlot
            channelMetrics={[]}
            history={throughputHistory}
            events={events}
            elapsed={elapsedSeconds}
            feedbackMarkers={feedbackMarkers}
            channelCount={channelCount}
          />
        </div>

        {/* Results summary and feedback log */}
        <div className="flex-1 min-h-0">
          <InterferenceResults
            feedback={feedback}
            systemUnderTest={systemUnderTest}
            profileName={selectedProfile?.name || '-'}
            duration={elapsedSeconds}
            onExport={handleExport}
            onRunAgain={handleRunAgain}
          />
        </div>
      </main>
    </PageLayout>
  );
}
