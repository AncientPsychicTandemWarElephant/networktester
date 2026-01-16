// SOW-029: Production Test Page - Using Shared TestPageLayout

import { useState, useCallback, useEffect } from 'react';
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

  return (
    <TestPageLayout
      config={PRODUCTION_TEST_CONFIG}
      profile={productionProfile}
      // No onProfileChange - locked to production profile
      testState={testEngine.testState}
      onStartTest={testEngine.startTest}
      onStopTest={testEngine.stopTest}
      onNewTest={handleNewTest}
      onViewResults={handleViewResults}
      channelConfigs={channelConfigs}
      channelMetrics={testEngine.channelMetrics}
      channelResults={testEngine.channelResults}
      currentTestingChannel={testEngine.currentChannel}
      channelCount={channelCount}
      onChannelCountChange={setChannelCount}
      plan={plan}
      elapsed={testEngine.elapsed}
      logEntries={testEngine.logEntries}
      threshold={threshold}
      // No timeline editing in production mode
      isAgentConnected={isAgentConnected}
    />
  );
}
