// SOW-029: Load Test Page - Using Shared TestPageLayout
// SOW-100: Uses context providers for prop drilling elimination
// SOW-107 REQ-15: Added Test Suites tab with CategoryTestPanel

import { useState, useCallback, useEffect, useRef, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus, useProfiles, useDebouncedEffect } from '../../hooks';
import { DEBOUNCE_CONFIG } from '../../constants/polling';
import { api } from '../../api/kiosk-backend';
import {
  TestPageLayout,
  LOAD_TEST_CONFIG,
  useTestEngine,
  type TimelineEvent,
  type StressTestPlan,
  type ChannelConfig,
  type TestPresetConfig,
} from '../../components/TestPage';
import type {
  TestResultsState,
  ChannelActivityData,
  ActivitySegment,
  ResultEvent,
  TestSummary,
} from '../../components/TestResults/types';
import {
  TimelineEditorPopup,
  ProfileSettingsPanel,
  CHANNELS,
} from '../../components/LoadTest';
// SOW-100: Import context providers
import {
  TestConfigProvider,
  TestPageStateProvider,
  TestActionsProvider,
  SystemStatusProvider,
} from '../../contexts';
// SOW-107 REQ-15: Category Test Panel
import { CategoryTestPanel } from '../../components/Category';

// Create default channel configs
function createDefaultChannelConfigs(): ChannelConfig[] {
  return CHANNELS.map((ch) => ({
    channel: ch,
    trafficType: 'off',
  }));
}

// Create default plan
function createDefaultPlan(): StressTestPlan {
  return {
    duration: 300,
    events: [],
  };
}

export default function LoadTest() {
  const navigate = useNavigate();
  const { data: agentStatus } = useAgentStatus();

  // Profile management
  const {
    profiles,
    currentProfile,
    loadProfile,
    createProfile,
    updateProfile,
    deleteProfile,
    duplicateProfile,
    setProductionProfile,
    clearProductionProfile,
  } = useProfiles();

  // Local state
  const [channelConfigs, setChannelConfigs] = useState<ChannelConfig[]>(createDefaultChannelConfigs);
  const [plan, setPlan] = useState<StressTestPlan>(createDefaultPlan);
  const [channelCount, setChannelCount] = useState(4); // Max 4 channels
  const [isTimelineEditorOpen, setIsTimelineEditorOpen] = useState(false);
  const [isProfileSettingsOpen, setIsProfileSettingsOpen] = useState(false);
  const [isAutoDetecting, setIsAutoDetecting] = useState(false);
  // SOW-107 REQ-15: Test Suites panel state
  const [isCategoryPanelOpen, setIsCategoryPanelOpen] = useState(false);

  const isAgentConnected = agentStatus?.status === 'connected';

  // Track profile ID to avoid resetting state on auto-save
  const profileIdRef = useRef<string | null>(null);
  // Track when profile is being loaded to prevent auto-save race condition
  const isLoadingProfileRef = useRef(false);

  // SOW-104 REQ-3.2: Auto-detect handler (defined before useTestEngine so it can be passed)
  // Note: handleAutoDetect is defined later with testEngine.addLogEntry access
  // We use a ref to break the circular dependency
  const autoDetectRef = useRef<() => Promise<number>>(async () => 0);

  // Test engine (with onAutoDetect for Bug 3 fix)
  const testEngine = useTestEngine({
    mode: 'load',
    channelConfigs,
    channelCount,
    plan,
    onAutoDetect: () => autoDetectRef.current(),
  });

  // Load profile data into state when profile changes
  useEffect(() => {
    if (currentProfile) {
      if (profileIdRef.current === currentProfile.id) {
        return;
      }

      // Set loading flag to prevent auto-save race condition
      isLoadingProfileRef.current = true;
      profileIdRef.current = currentProfile.id;

      const configs = CHANNELS.map((ch) => {
        const profileChannel = currentProfile.channels?.find((c) => c.channel === ch);
        return {
          channel: ch,
          trafficType: profileChannel?.trafficType || 'off',
        } as ChannelConfig;
      });

      setChannelConfigs(configs);

      // Load events from profile settings (preserve bandwidthMbps for SOW-067)
      const savedEvents = currentProfile.settings?.loadTestEvents || [];
      const events: TimelineEvent[] = savedEvents.map((e) => ({
        time: e.time,
        name: e.name,
        channelConfigs: e.channelConfigs.map((c) => ({
          channel: c.channel,
          trafficType: c.trafficType,
          ...(c.bandwidthMbps !== undefined && { bandwidthMbps: c.bandwidthMbps }),
        })) as ChannelConfig[],
      }));

      // SOW-104 REQ-4.3: Profile loading validation - warn if no events
      if (events.length === 0) {
        console.warn(`Profile "${currentProfile.name}" has no events - add events before running`);
      } else {
        console.log(`Profile "${currentProfile.name}" loaded with ${events.length} event(s)`);
      }

      setPlan({
        duration: currentProfile.settings?.duration || 300,
        events,
      });

      // Clear loading flag after a small delay to allow React state to update
      // before auto-save effect runs (prevents overwriting loaded profile data)
      setTimeout(() => {
        isLoadingProfileRef.current = false;
      }, 100);
    }
  }, [currentProfile]);

  // SOW-097: Debounced auto-save profile when configs or events change
  // Prevents multiple API calls during rapid edits (e.g., adjusting 4 channels)
  useDebouncedEffect(() => {
    // Skip auto-save while profile is being loaded (prevents race condition)
    if (isLoadingProfileRef.current) {
      return;
    }

    if (currentProfile) {
      // SOW-087: Fixed to match backend VALID_CHANNELS (4 channels)
      const channels = channelConfigs.map((config) => ({
        channel: config.channel as 'CH 1' | 'CH 2' | 'CH 3' | 'CH 4',
        trafficType: config.trafficType,
      }));

      // Convert events to storage format (preserve bandwidthMbps for SOW-067)
      const loadTestEvents = plan.events.map((e) => ({
        time: e.time,
        name: e.name,
        channelConfigs: e.channelConfigs.map((c) => ({
          channel: c.channel,
          trafficType: c.trafficType,
          ...(c.bandwidthMbps !== undefined && { bandwidthMbps: c.bandwidthMbps }),
        })),
      }));

      updateProfile(currentProfile.id, {
        channels,
        settings: {
          ...currentProfile.settings,
          duration: plan.duration,
          loadTestEvents,
        },
      });
    }
  }, [channelConfigs, plan.duration, plan.events, currentProfile, updateProfile], DEBOUNCE_CONFIG.profileSave);

  // Timeline handlers
  const handleUpdateDuration = useCallback((duration: number) => {
    setPlan((prev) => ({ ...prev, duration }));
  }, []);

  const handleAddEvent = useCallback((event: TimelineEvent) => {
    setPlan((prev) => ({
      ...prev,
      events: [...prev.events, event].sort((a, b) => a.time - b.time),
    }));
  }, []);

  const handleUpdateEvent = useCallback((index: number, event: TimelineEvent) => {
    setPlan((prev) => ({
      ...prev,
      events: prev.events.map((e, i) => (i === index ? event : e)),
    }));
  }, []);

  const handleDeleteEvent = useCallback((index: number) => {
    setPlan((prev) => ({
      ...prev,
      events: prev.events.filter((_, i) => i !== index),
    }));
  }, []);

  // Profile handlers
  const handleProfileChange = useCallback(
    (profile: { id: string }) => {
      loadProfile(profile.id);
      testEngine.addLogEntry('Profile loaded', 'info');
    },
    [loadProfile, testEngine]
  );

  const handleCreateProfile = useCallback(() => {
    const newProfile = createProfile();
    testEngine.addLogEntry(`Created new profile: ${newProfile.name}`, 'info');
    setIsProfileSettingsOpen(true);
  }, [createProfile, testEngine]);

  const handleUpdateProfileName = useCallback(
    (name: string) => {
      if (currentProfile) {
        updateProfile(currentProfile.id, { name });
        testEngine.addLogEntry(`Profile renamed to: ${name}`, 'info');
      }
    },
    [currentProfile, updateProfile, testEngine]
  );

  const handleSetProductionProfile = useCallback(
    (isProduction: boolean) => {
      if (currentProfile) {
        if (isProduction) {
          setProductionProfile(currentProfile.id);
          testEngine.addLogEntry('Set as production profile', 'info');
        } else {
          clearProductionProfile();
          testEngine.addLogEntry('Removed production profile designation', 'info');
        }
      }
    },
    [currentProfile, setProductionProfile, clearProductionProfile, testEngine]
  );

  const handleUseAsTemplate = useCallback(() => {
    if (currentProfile) {
      const duplicate = duplicateProfile(currentProfile.id);
      if (duplicate) {
        testEngine.addLogEntry(`Created template copy: ${duplicate.name}`, 'info');
      }
    }
  }, [currentProfile, duplicateProfile, testEngine]);

  const handleDeleteProfile = useCallback(() => {
    if (currentProfile) {
      const name = currentProfile.name;
      deleteProfile(currentProfile.id);
      testEngine.addLogEntry(`Deleted profile: ${name}`, 'warning');
      setIsProfileSettingsOpen(false);
    }
  }, [currentProfile, deleteProfile, testEngine]);

  // Auto-detect connected channels
  // Calls the preflight API to detect which interfaces are up
  // Updates channelConfigs to activate only detected channels
  // SOW-043: Updated interface mapping (matches CLAUDE.md USB-ETH Interface Mapping)
  //   CH 1 = eth2 (TP-Link USB-ETH) @ 10.42.0.50 - Tether to Agent
  //   CH 2 = eth3 (TP-Link USB-ETH) @ 10.42.0.52
  //   CH 3 = eth1 (TP-Link USB-ETH) @ 10.42.0.53
  //   CH 4 = eth4 (Additional adapter) @ 10.42.0.54 (if present)
  // Note: eth0 (Pi onboard ethernet) is no longer used
  // SOW-104 REQ-3.2: handleAutoDetect returns count for use by useTestEngine
  const handleAutoDetect = useCallback(async (): Promise<number> => {
    setIsAutoDetecting(true);
    testEngine.addLogEntry('Auto-detecting connected channels...', 'info');

    try {
      const response = await api.get('/preflight');
      const data = response.data;

      // Get interfaces that are up from the preflight response
      const interfacesUp: string[] = data.checks?.network_interfaces?.details?.up || [];

      // Map interfaces to channel numbers
      // MUST MATCH backend interface_manager.py PORT_INTERFACE_MAP:
      //   port1 (CH 1) = eth3
      //   port2 (CH 2) = eth1
      //   port3 (CH 3) = eth2
      //   port4 (CH 4) = eth4
      const interfaceToChannel: Record<string, number> = {
        'eth3': 1,  // port1 → CH 1 (tether to Agent @ 10.42.0.50)
        'eth1': 2,  // port2 → CH 2 (@ 10.42.0.52)
        'eth2': 3,  // port3 → CH 3 (@ 10.42.0.53)
        'eth4': 4,  // port4 → CH 4 (@ 10.42.0.54)
      };
      const detectedChannels = interfacesUp
        .map((iface: string) => {
          const channelNum = interfaceToChannel[iface];
          if (channelNum) {
            return `CH ${channelNum}`;
          }
          return null;
        })
        .filter((ch): ch is string => ch !== null);

      if (detectedChannels.length === 0) {
        testEngine.addLogEntry('No connected interfaces detected', 'warning');
        setIsAutoDetecting(false);
        return 0;  // SOW-104: Return count
      }

      // Update channel configs - activate detected channels, deactivate others
      const newConfigs = CHANNELS.map((ch) => ({
        channel: ch,
        trafficType: detectedChannels.includes(ch) ? 'bulk-tcp' as const : 'off' as const,
      }));

      setChannelConfigs(newConfigs);

      // Update channel count to match the highest detected channel
      // e.g., if channels 3 and 4 are detected, set count to 4
      const maxDetectedChannel = Math.max(
        ...detectedChannels.map((ch) => parseInt(ch.replace('CH ', ''), 10))
      );
      setChannelCount(Math.min(maxDetectedChannel, 4));

      testEngine.addLogEntry(
        `Detected ${detectedChannels.length} channel(s): ${detectedChannels.join(', ')}`,
        'success'
      );

      setIsAutoDetecting(false);
      return detectedChannels.length;  // SOW-104: Return count
    } catch (error) {
      testEngine.addLogEntry('Failed to auto-detect channels', 'error');
      setIsAutoDetecting(false);
      return 0;  // SOW-104: Return 0 on error
    }
  }, [testEngine]);

  // SOW-104 REQ-3.2: Update the autoDetectRef when handleAutoDetect changes
  useEffect(() => {
    autoDetectRef.current = handleAutoDetect;
  }, [handleAutoDetect]);

  // Navigation - construct proper TestResultsState
  const handleViewResults = useCallback(() => {
    const duration = testEngine.elapsed;

    // Build channelActivity from channelConfigs and final metrics
    const channelActivity: ChannelActivityData[] = channelConfigs
      .slice(0, channelCount)
      .filter((c) => c.trafficType !== 'off')
      .map((config) => {
        const metrics = testEngine.channelMetrics.find((m) => m.channel === config.channel);
        const throughput = metrics?.throughputMbps || 0;

        // Create a single segment spanning the test duration
        const segment: ActivitySegment = {
          startTime: 0,
          endTime: duration,
          level: throughput,
          mode: config.trafficType.toUpperCase(),
        };

        return {
          channel: config.channel,
          segments: [segment],
          summaryValue: throughput > 0 ? `Max: ${Math.round(throughput)} Mbps` : 'Inactive',
        };
      });

    // Convert plan events to ResultEvent format
    const events: ResultEvent[] = plan.events.map((e) => ({
      time: e.time,
      type: 'plan_event' as const,
      icon: '▶',
      label: e.name,
      severity: 'info' as const,
    }));

    // Build summary
    const activeChannels = channelConfigs.slice(0, channelCount).filter((c) => c.trafficType !== 'off').length;
    const throughputs = testEngine.channelMetrics
      .filter((m) => m.throughputMbps > 0)
      .map((m) => m.throughputMbps);
    const totalThroughput = throughputs.reduce((sum, t) => sum + t, 0);

    const summary: TestSummary = {
      duration,
      activeChannels,
      planName: currentProfile?.name,
      avgThroughput: throughputs.length > 0 ? Math.round(totalThroughput / throughputs.length) : 0,
      peakThroughput: throughputs.length > 0 ? Math.round(Math.max(...throughputs)) : 0,
    };

    const resultsState: TestResultsState = {
      testType: 'load',
      duration,
      channelActivity,
      events,
      summary,
    };

    // SOW-062: Navigate to test-results (results is now index page)
    navigate('/test-results', { state: resultsState });
  }, [navigate, channelConfigs, channelCount, plan, testEngine.elapsed, testEngine.channelMetrics, currentProfile]);

  const handleNewTest = useCallback(() => {
    testEngine.resetTest();
  }, [testEngine]);

  // Preset handler - applies preset configs and events respecting current channel count
  const handleSelectPreset = useCallback(
    (preset: TestPresetConfig) => {
      // Map preset channels to current channel configs (respecting channelCount)
      const newConfigs = CHANNELS.map((ch, index) => {
        // If channel is beyond channelCount or not in preset, set to 'off'
        if (index >= channelCount) {
          return { channel: ch, trafficType: 'off' as const };
        }
        // Find the preset config for this channel
        const presetConfig = preset.channels.find((c) => c.channel === ch);
        return {
          channel: ch,
          trafficType: presetConfig?.trafficType || 'off',
        } as ChannelConfig;
      });

      setChannelConfigs(newConfigs);

      // Apply preset events if provided, otherwise keep existing events
      if (preset.events && preset.events.length > 0) {
        // Map preset events to respect current channelCount
        const mappedEvents = preset.events.map((event) => ({
          ...event,
          channelConfigs: CHANNELS.map((ch, index) => {
            if (index >= channelCount) {
              return { channel: ch, trafficType: 'off' as const };
            }
            const eventConfig = event.channelConfigs.find((c) => c.channel === ch);
            return {
              channel: ch,
              trafficType: eventConfig?.trafficType || 'off',
            } as ChannelConfig;
          }),
        }));
        setPlan({
          duration: preset.duration,
          events: mappedEvents,
        });
      } else {
        setPlan((prev) => ({
          ...prev,
          duration: preset.duration,
        }));
      }

      testEngine.addLogEntry(`Loaded preset: ${preset.name}`, 'info');
    },
    [channelCount, testEngine]
  );

  // SOW-100: Build context values
  const configValue = useMemo(() => ({
    config: LOAD_TEST_CONFIG,
    profile: currentProfile,
    profiles,
    channelCount,
    plan,
    channelConfigs,
    threshold: 900,
    onProfileChange: handleProfileChange,
    onChannelCountChange: setChannelCount,
    onSelectPreset: (preset: unknown) => handleSelectPreset(preset as TestPresetConfig),
    onCreateProfile: handleCreateProfile,
    onEditPlan: () => setIsTimelineEditorOpen(true),
    // SOW-107 REQ-15: Test Suites panel opener
    onOpenTestSuites: () => setIsCategoryPanelOpen(true),
  }), [currentProfile, profiles, channelCount, plan, channelConfigs, handleProfileChange, handleSelectPreset, handleCreateProfile]);

  const stateValue = useMemo(() => ({
    testState: testEngine.testState,
    elapsed: testEngine.elapsed,
    channelMetrics: testEngine.channelMetrics,
    channelResults: [],
    currentChannel: null,
    currentEventConfigs: testEngine.currentEventConfigs,
    currentSegmentIndex: testEngine.currentSegmentIndex,
    videoSegmentResults: testEngine.videoSegmentResults,
    enrichedEvents: plan.events,
    logEntries: testEngine.logEntries,
  }), [testEngine.testState, testEngine.elapsed, testEngine.channelMetrics, testEngine.currentEventConfigs, testEngine.currentSegmentIndex, testEngine.videoSegmentResults, plan.events, testEngine.logEntries]);

  const actionsValue = useMemo(() => ({
    onStartTest: testEngine.startTest,
    onStopTest: testEngine.stopTest,
    onNewTest: handleNewTest,
    onViewResults: handleViewResults,
    onAutoDetect: handleAutoDetect,
    onSystemReset: testEngine.handleSystemReset,
  }), [testEngine.startTest, testEngine.stopTest, handleNewTest, handleViewResults, handleAutoDetect, testEngine.handleSystemReset]);

  const statusValue = useMemo(() => ({
    systemReady: testEngine.systemReady,
    isCheckingSystem: testEngine.isCheckingSystem,
    isAgentConnected,
    isAutoDetecting,
    isResetting: testEngine.isResetting,
    resetResult: testEngine.resetResult,
    systemChecks: [],
  }), [testEngine.systemReady, testEngine.isCheckingSystem, isAgentConnected, isAutoDetecting, testEngine.isResetting, testEngine.resetResult]);

  return (
    <>
      {/* SOW-100: Wrap with context providers */}
      <TestConfigProvider {...configValue}>
        <TestPageStateProvider {...stateValue}>
          <TestActionsProvider {...actionsValue}>
            <SystemStatusProvider {...statusValue}>
              <TestPageLayout
                cpuTemp={agentStatus?.cpuTemp}
                cpuPercent={agentStatus?.cpuPercent}
              />
            </SystemStatusProvider>
          </TestActionsProvider>
        </TestPageStateProvider>
      </TestConfigProvider>

      {/* Timeline Editor Popup */}
      <TimelineEditorPopup
        isOpen={isTimelineEditorOpen}
        duration={plan.duration}
        events={plan.events}
        profileName={currentProfile?.name}
        isProductionProfile={currentProfile?.isProductionProfile}
        onUpdateProfileName={handleUpdateProfileName}
        onSetProductionProfile={handleSetProductionProfile}
        onUseAsTemplate={handleUseAsTemplate}
        onDeleteProfile={handleDeleteProfile}
        onUpdateDuration={handleUpdateDuration}
        onAddEvent={handleAddEvent}
        onUpdateEvent={handleUpdateEvent}
        onDeleteEvent={handleDeleteEvent}
        onClose={() => setIsTimelineEditorOpen(false)}
      />

      {/* Profile Settings Panel */}
      {isProfileSettingsOpen && currentProfile && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
          <div className="w-full max-w-md mx-4">
            <ProfileSettingsPanel
              profile={currentProfile}
              onUpdateName={handleUpdateProfileName}
              onSetProductionProfile={handleSetProductionProfile}
              onUseAsTemplate={handleUseAsTemplate}
              onDelete={handleDeleteProfile}
              onClose={() => setIsProfileSettingsOpen(false)}
            />
          </div>
        </div>
      )}

      {/* SOW-107 REQ-15: Category Test Suites Panel */}
      {isCategoryPanelOpen && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
          <div className="w-full max-w-5xl mx-4 max-h-[90vh] overflow-auto">
            <CategoryTestPanel
              onClose={() => setIsCategoryPanelOpen(false)}
            />
          </div>
        </div>
      )}
    </>
  );
}
