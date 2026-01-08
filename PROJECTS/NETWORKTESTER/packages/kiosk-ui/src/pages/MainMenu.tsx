import { useAgentStatus } from '../hooks/useAgentStatus';
import { useConfig } from '../hooks/useConfig';
import { StatusBar } from '../components/common/StatusBar';
import { Footer } from '../components/common/Footer';
import { TestButton } from '../components/common/TestButton';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { WarningBanner } from '../components/common/WarningBanner';
import { PageLayout } from '../components/layout/PageLayout';

const TEST_MODES = [
  {
    title: 'PRODUCTION TEST',
    descriptionLine1: 'Verify tether & Brix',
    descriptionLine2: 'module ports',
    href: '/production-test',
    requiresAgent: true,
  },
  {
    title: 'NETWORK SCAN',
    descriptionLine1: 'Discover devices',
    descriptionLine2: 'on 10.42.0.x',
    href: '/network-scan',
    requiresAgent: false,
  },
  {
    title: 'LOAD TEST',
    descriptionLine1: 'Max capacity test',
    descriptionLine2: 'All ports simultaneously',
    href: '/load-test',
    requiresAgent: true,
  },
  {
    title: 'INTERFERENCE TEST',
    descriptionLine1: 'Stress test on live',
    descriptionLine2: 'running system',
    href: '/interference-test',
    requiresAgent: true,
  },
];

export default function MainMenu() {
  const { data: agentStatus, isLoading: agentLoading } = useAgentStatus();
  const { data: config } = useConfig();

  if (agentLoading || !agentStatus || !config) {
    return <LoadingSpinner />;
  }

  const isAgentConnected = agentStatus.status === 'connected';

  return (
    <PageLayout title="Main Menu - Network Tester">
      <StatusBar
        status={agentStatus.status}
        ip={agentStatus.ip}
        pingMs={agentStatus.pingMs}
        errorMessage={agentStatus.errorMessage}
      />

      <WarningBanner
        message="Agent not connected. Some tests unavailable."
        visible={!isAgentConnected}
      />

      <main className="flex-1 flex items-center justify-center p-20">
        <div
          className="grid grid-cols-2 gap-10"
          role="navigation"
          aria-label="Test mode selection"
        >
          {TEST_MODES.map((mode) => (
            <TestButton
              key={mode.title}
              title={mode.title}
              descriptionLine1={mode.descriptionLine1}
              descriptionLine2={mode.descriptionLine2}
              href={mode.href}
              disabled={mode.requiresAgent && !isAgentConnected}
              aria-label={`${mode.title}: ${mode.descriptionLine1} ${mode.descriptionLine2}${mode.requiresAgent && !isAgentConnected ? ' (Agent required)' : ''}`}
            />
          ))}
        </div>
      </main>

      <Footer kioskIp={config.kioskIp} version={config.version} />
    </PageLayout>
  );
}
