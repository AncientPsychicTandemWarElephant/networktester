// SOW-043: Updated to use centralized network configuration
// SOW-066: Moved warning banner from top to footer
import { useAgentStatus } from '../hooks/useAgentStatus';
import { useConfig } from '../hooks/useConfig';
import { StatusBar } from '../components/common/StatusBar';
import { Footer } from '../components/common/Footer';
import { TestButton } from '../components/common/TestButton';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { PageLayout } from '../components/layout/PageLayout';
import { NETWORK_CONFIG } from '../constants';

// SOW-062: 4 main buttons, Settings moved to footer
const TEST_MODES = [
  {
    title: 'LOAD TEST',
    icon: '⚡',
    descriptionLine1: 'Multi-channel traffic',
    descriptionLine2: 'testing & validation',
    href: '/load-test',
    requiresAgent: true,
  },
  {
    title: 'NETWORK SCAN',
    icon: '◎',
    descriptionLine1: 'Discover devices',
    descriptionLine2: `on ${NETWORK_CONFIG.subnet}.x`,
    href: '/network-scan',
    requiresAgent: false,
  },
  {
    title: 'INTERFERENCE TEST',
    icon: '〰',
    descriptionLine1: 'Stress test on live',
    descriptionLine2: 'running system',
    href: '/interference-test',
    requiresAgent: true,
  },
  // SOW-062 REQ-14: Results button replaces Settings (Settings moved to footer)
  {
    title: 'RESULTS',
    icon: '📊',
    descriptionLine1: 'View test history',
    descriptionLine2: 'and export reports',
    href: '/results',
    requiresAgent: false,
  },
];

export default function MainMenu() {
  const { data: agentStatus, isLoading: agentLoading } = useAgentStatus();
  const { data: config } = useConfig();

  if (agentLoading || !agentStatus || !config) {
    return <LoadingSpinner />;
  }

  const isAgentConnected = agentStatus.status === 'connected';

  // SOW-066: Warning message shown in footer instead of above buttons
  const warningMessage = !isAgentConnected
    ? 'Agent not connected. Some tests unavailable.'
    : undefined;

  return (
    <PageLayout title="Main Menu - Network Tester">
      <StatusBar
        status={agentStatus.status}
        ip={agentStatus.ip}
        pingMs={agentStatus.pingMs}
        cpuTemp={agentStatus.cpuTemp}
        cpuPercent={agentStatus.cpuPercent}
        errorMessage={agentStatus.errorMessage}
      />

      <main className="flex-1 min-h-0 flex items-center justify-center p-6">
        <div
          className="grid grid-cols-2 gap-6"
          role="navigation"
          aria-label="Test mode selection"
        >
          {TEST_MODES.map((mode) => (
            <TestButton
              key={mode.title}
              title={mode.title}
              icon={mode.icon}
              descriptionLine1={mode.descriptionLine1}
              descriptionLine2={mode.descriptionLine2}
              href={mode.href}
              disabled={mode.requiresAgent && !isAgentConnected}
              aria-label={`${mode.title}: ${mode.descriptionLine1} ${mode.descriptionLine2}${mode.requiresAgent && !isAgentConnected ? ' (Agent required)' : ''}`}
            />
          ))}
        </div>
      </main>

      {/* SOW-066: Warning now shown inside footer */}
      <Footer
        kioskIp={config.kioskIp}
        version={config.version}
        warningMessage={warningMessage}
      />
    </PageLayout>
  );
}
