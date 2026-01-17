// SOW-029: Production Test Page - Using Shared TestPageLayout
// SOW-100: Uses context providers for prop drilling elimination

import { useState, useCallback, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus, useProfiles } from '../../hooks';
import {
  TestPageLayout,
  PRODUCTION_TEST_CONFIG,
  useTestEngine,
  type StressTestPlan,
} from '../../components/TestPage';
import { CHANNELS } from '../../constants/channels';
import type { ChannelConfig } from '../../types/profiles';
// SOW-100: Import context providers
import {
  TestConfigProvider,
  TestPageStateProvider,
  TestActionsProvider,
  SystemStatusProvider,
} from '../../contexts';

// Default production test settings
const DEFAULT_THRESHOLD = 900;

// Create default channel configs for production
// SOW-087: Fixed to match backend VALID_CHANNELS (4 channels)
function createDefaultChannelConfigs(): ChannelConfig[] {
  return CHANNELS.map((ch) => ({
    channel: ch as 'CH 1' | 'CH 2' | 'CH 3' | 'CH 4',
    trafficType: 'bulk-tcp',
  }));
}

// Create default plan (not used in production mode, but required by TestPageLayout)
function createDefaultPlan(): StressTestPlan {
  return {
    duration: 60,
    events: [],
  };
}

export default function ProductionTest() {
  const navigate = useNavigate();
  const { data: agentStatus } = useAgentStatus();

  // Get production profile from profile manager
  const { productionProfile } = useProfiles();

  // Local state
  const [channelConfigs] = useState<ChannelConfig[]>(createDefaultChannelConfigs);
  const [plan] = useState<StressTestPlan>(createDefaultPlan);
  const [channelCount, setChannelCount] = useState(5);
  const threshold = productionProfile?.settings?.thresholds?.bulkTcp?.minThroughputMbps || DEFAULT_THRESHOLD;

  const isAgentConnected = agentStatus?.status === 'connected';

  // Test engine
  const testEngine = useTestEngine({
    mode: 'production',
    channelConfigs,
    channelCount,
    plan,
    threshold,
  });

  // Load channel count from production profile if available
  useEffect(() => {
    if (productionProfile?.channels) {
      const activeChannels = productionProfile.channels.filter(
        (c) => c.trafficType !== 'off'
      ).length;
      if (activeChannels > 0) {
        setChannelCount(activeChannels);
      }
    }
  }, [productionProfile]);

  // Navigation handlers
  const handleViewResults = useCallback(() => {
    navigate('/production-results', {
      state: {
        results: testEngine.channelResults,
        threshold,
      },
    });
  }, [navigate, testEngine.channelResults, threshold]);

  const handleNewTest = useCallback(() => {
    testEngine.resetTest();
  }, [testEngine]);

  // SOW-100: Build context values
  const configValue = useMemo(() => ({
    config: PRODUCTION_TEST_CONFIG,
    profile: productionProfile,
    profiles: [],
    channelCount,
    plan,
    channelConfigs,
    threshold,
    onProfileChange: () => {}, // Locked to production profile
    onChannelCountChange: setChannelCount,
    onSelectPreset: undefined,
    onCreateProfile: undefined,
    onEditPlan: undefined,
  }), [productionProfile, channelCount, plan, channelConfigs, threshold]);

  const stateValue = useMemo(() => ({
    testState: testEngine.testState,
    elapsed: testEngine.elapsed,
    channelMetrics: testEngine.channelMetrics,
    channelResults: testEngine.channelResults,
    currentChannel: testEngine.currentChannel,
    currentEventConfigs: null,
    currentSegmentIndex: 0,
    videoSegmentResults: [],
    enrichedEvents: [],
    logEntries: testEngine.logEntries,
  }), [testEngine.testState, testEngine.elapsed, testEngine.channelMetrics, testEngine.channelResults, testEngine.currentChannel, testEngine.logEntries]);

  const actionsValue = useMemo(() => ({
    onStartTest: testEngine.startTest,
    onStopTest: testEngine.stopTest,
    onNewTest: handleNewTest,
    onViewResults: handleViewResults,
    onAutoDetect: undefined,
    onSystemReset: undefined,
  }), [testEngine.startTest, testEngine.stopTest, handleNewTest, handleViewResults]);

  const statusValue = useMemo(() => ({
    systemReady: true,
    isCheckingSystem: false,
    isAgentConnected,
    isAutoDetecting: false,
    isResetting: false,
    resetResult: null,
    systemChecks: [],
  }), [isAgentConnected]);

  return (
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
  );
}
