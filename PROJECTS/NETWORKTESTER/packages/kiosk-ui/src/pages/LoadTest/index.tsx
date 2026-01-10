// SOW-029: Load Test Page - Using Shared TestPageLayout

import { useState, useCallback, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus, useProfiles } from '../../hooks';
import {
  TestPageLayout,
  LOAD_TEST_CONFIG,
  useTestEngine,
  type TimelineEvent,
  type StressTestPlan,
  type ChannelConfig,
  type TestPresetConfig,
} from '../../components/TestPage';
import {
  TimelineEditorPopup,
  ProfileSettingsPanel,
  CHANNELS,
} from '../../components/LoadTest';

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

  const isAgentConnected = agentStatus?.status === 'connected';

  // Track profile ID to avoid resetting state on auto-save
  const profileIdRef = useRef<string | null>(null);

  // Test engine
  const testEngine = useTestEngine({
    mode: 'load',
    channelConfigs,
    channelCount,
    plan,
  });

  // Load profile data into state when profile changes
  useEffect(() => {
    if (currentProfile) {
      if (profileIdRef.current === currentProfile.id) {
        return;
      }
      profileIdRef.current = currentProfile.id;

      const configs = CHANNELS.map((ch) => {
        const profileChannel = currentProfile.channels?.find((c) => c.channel === ch);
        return {
          channel: ch,
          trafficType: profileChannel?.trafficType || 'off',
        } as ChannelConfig;
      });

      setChannelConfigs(configs);

      // Load events from profile settings
      const savedEvents = currentProfile.settings?.loadTestEvents || [];
      const events: TimelineEvent[] = savedEvents.map((e) => ({
        time: e.time,
        name: e.name,
        channelConfigs: e.channelConfigs.map((c) => ({
          channel: c.channel,
          trafficType: c.trafficType,
        })) as ChannelConfig[],
      }));

      setPlan({
        duration: currentProfile.settings?.duration || 300,
        events,
      });
    }
  }, [currentProfile]);

  // Auto-save profile when configs or events change
  useEffect(() => {
    if (currentProfile) {
      const channels = channelConfigs.map((config) => ({
        channel: config.channel as 'CH 1' | 'CH 2' | 'CH 3' | 'CH 4' | 'CH 5',
        trafficType: config.trafficType,
      }));

      // Convert events to storage format
      const loadTestEvents = plan.events.map((e) => ({
        time: e.time,
        name: e.name,
        channelConfigs: e.channelConfigs.map((c) => ({
          channel: c.channel,
          trafficType: c.trafficType,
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
  }, [channelConfigs, plan.duration, plan.events, currentProfile, updateProfile]);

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

  // Navigation
  const handleViewResults = useCallback(() => {
    navigate('/results', {
      state: {
        testType: 'load',
        channelConfigs,
        plan,
        elapsed: testEngine.elapsed,
      },
    });
  }, [navigate, channelConfigs, plan, testEngine.elapsed]);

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

  return (
    <>
      <TestPageLayout
        config={LOAD_TEST_CONFIG}
        profile={currentProfile}
        onProfileChange={handleProfileChange}
        profiles={profiles}
        testState={testEngine.testState}
        onStartTest={testEngine.startTest}
        onStopTest={testEngine.stopTest}
        onNewTest={handleNewTest}
        onViewResults={handleViewResults}
        channelConfigs={channelConfigs}
        channelMetrics={testEngine.channelMetrics}
        channelCount={channelCount}
        onChannelCountChange={setChannelCount}
        plan={plan}
        elapsed={testEngine.elapsed}
        logEntries={testEngine.logEntries}
        onEditPlan={() => setIsTimelineEditorOpen(true)}
        onCreateProfile={handleCreateProfile}
        onOpenProfileSettings={() => setIsProfileSettingsOpen(true)}
        onUpdateProfileName={handleUpdateProfileName}
        onSetProductionProfile={handleSetProductionProfile}
        isAgentConnected={isAgentConnected}
        onSelectPreset={handleSelectPreset}
      />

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
    </>
  );
}
