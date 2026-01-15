// SOW-062: Redesigned Results Page
// Supports both navigation state and URL param fetch

import { useEffect, useState, useCallback } from 'react';
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { PageLayout } from '../../components/layout/PageLayout';
import {
  PassFailBanner,
  HeaderInfo,
  MetricsCards,
  PortDetailsTable,
  ThroughputPlot,
  PacketLossPlot,
  LatencyPlot,
  LatencyHistogram,
  ChannelActivityChart,
  EventLogPanel,
  FailureAnalysisPanel,
  HeadroomAnalysisPanel,
  BidirectionalAnalysisPanel,
  type TestResultsState,
  type MetricsSample,
  type PortResult,
  type PortFailure,
} from '../../components/TestResults';
import { PrintHeader } from '../../components/TestResults/PrintHeader';
import {
  VideoMetrics,
  LidarMetrics,
  Rs485Metrics,
  DiagnosticVerdicts,
} from '../../components/Results';

// API base URL - must use port 3001 (backend), not relative URL (which goes to serve.py on 3000)
const getBackendUrl = () => {
  const host = window.location.hostname || 'localhost';
  return `http://${host}:3001`;
};
const API_BASE = `${getBackendUrl()}/api/v1`;

// Full test result from API
interface TestResultData {
  id: number;
  test_type: string;
  started_at: string;
  completed_at?: string;
  status: string;
  overall_result: string;
  config: {
    test_duration_seconds?: number;
    throughput_threshold_mbps?: number;
    ports_to_test?: string[];
  };
  port_results: PortResult[];
  asset_id?: string;
  device_type?: string;
  notes?: string;
  metrics_history?: MetricsSample[];
  events?: Array<{
    timestamp_ms: number;
    type: string;
    channel?: string;
    message: string;
  }>;
}

export default function TestResults() {
  const location = useLocation();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  // State
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [testData, setTestData] = useState<TestResultData | null>(null);

  // SOW-077 REQ-15: USB Export state
  const [usbDrives, setUsbDrives] = useState<Array<{mount_point: string; label: string; free_gb?: number}>>([]);
  const [showUsbMenu, setShowUsbMenu] = useState(false);
  const [exporting, setExporting] = useState(false);

  // Get test ID from URL param
  const testIdParam = searchParams.get('id');

  // Legacy state from navigation
  const legacyState = location.state as TestResultsState | null;

  // Fetch test data by ID
  const fetchTestData = useCallback(async (testId: string) => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE}/history/${testId}`);
      if (response.status === 404) {
        setError(`Test ${testId} not found`);
        return;
      }
      if (!response.ok) {
        throw new Error(`Failed to fetch test: ${response.statusText}`);
      }
      const data = await response.json();
      setTestData(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load test results');
    } finally {
      setLoading(false);
    }
  }, []);

  // Update asset info via PATCH
  const updateAssetInfo = useCallback(async (
    field: 'asset_id' | 'device_type' | 'notes',
    value: string
  ) => {
    if (!testData?.id) return;
    try {
      const response = await fetch(`${API_BASE}/history/${testData.id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ [field]: value }),
      });
      if (response.ok) {
        // Update local state
        setTestData((prev) => prev ? { ...prev, [field]: value } : null);
      }
    } catch (err) {
      console.error('Failed to update asset info:', err);
    }
  }, [testData?.id]);

  // Fetch on mount if test ID provided
  useEffect(() => {
    if (testIdParam) {
      fetchTestData(testIdParam);
    }
  }, [testIdParam, fetchTestData]);

  // SOW-077 REQ-15: USB Export handlers
  const handleUsbExport = async () => {
    try {
      const response = await fetch(`${API_BASE}/export/usb/drives`);
      const data = await response.json();
      setUsbDrives(data.drives || []);
      setShowUsbMenu(true);
    } catch (err) {
      alert('Failed to detect USB drives');
    }
  };

  const exportToUsb = async (usbPath: string) => {
    if (!testData?.id) return;
    setExporting(true);
    try {
      const response = await fetch(`${API_BASE}/history/${testData.id}/export-usb`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ usb_path: usbPath }),
      });
      const data = await response.json();
      if (data.success) {
        alert(`Exported to ${data.filename}`);
      } else {
        alert('Export failed');
      }
    } catch (err) {
      alert('Export failed: ' + (err instanceof Error ? err.message : 'Unknown error'));
    } finally {
      setExporting(false);
      setShowUsbMenu(false);
    }
  };

  // Determine data source and test info
  const isLegacyMode = !testIdParam && !!legacyState;
  const testType = testData?.test_type || legacyState?.testType || 'load';
  const overallResult = testData?.overall_result || (legacyState ? 'pass' : 'unknown');
  const duration = testData?.config?.test_duration_seconds || legacyState?.duration || 0;

  // Extract channels from metrics history or legacy data
  const channels = testData?.metrics_history?.[0]?.channels
    ? Object.keys(testData.metrics_history[0].channels)
    : legacyState?.channelActivity?.map((c) => c.channel) || [];

  // Handle loading state
  if (loading) {
    return (
      <PageLayout title="Test Results - Loading">
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center">
            <div className="animate-spin w-12 h-12 border-4 border-blue-500 border-t-transparent rounded-full mx-auto mb-4" />
            <p className="text-gray-400">Loading test results...</p>
          </div>
        </div>
      </PageLayout>
    );
  }

  // Handle error state
  if (error) {
    return (
      <PageLayout title="Test Results - Error">
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center bg-red-900/20 border border-red-500/50 rounded-lg p-8 max-w-md" data-testid="error-state">
            <h2 className="text-xl font-bold text-red-400 mb-4">Unable to Load Results</h2>
            <p className="text-gray-300 mb-6">{error}</p>
            <div className="flex gap-4 justify-center">
              {testIdParam && (
                <button
                  type="button"
                  onClick={() => fetchTestData(testIdParam)}
                  className="px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-bold"
                >
                  Retry
                </button>
              )}
              <button
                type="button"
                onClick={() => navigate('/results')}
                className="px-6 py-3 bg-gray-600 hover:bg-gray-700 rounded-lg font-bold"
              >
                Back to Results
              </button>
              <button
                type="button"
                onClick={() => navigate('/')}
                className="px-6 py-3 bg-gray-700 hover:bg-gray-600 rounded-lg font-bold"
              >
                Back to Menu
              </button>
            </div>
          </div>
        </div>
      </PageLayout>
    );
  }

  // Handle no data state
  if (!testData && !legacyState) {
    return (
      <PageLayout title="Test Results">
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center" data-testid="no-data-state">
            <p className="text-gray-400 mb-4">No test results available</p>
            <button
              type="button"
              onClick={() => navigate('/')}
              className="px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-bold"
            >
              Return to Menu
            </button>
          </div>
        </div>
      </PageLayout>
    );
  }

  // Calculate metrics for cards
  const portResults = testData?.port_results || [];
  const aggregateMbps = portResults.reduce((sum, p) => sum + (p.throughput_mbps || 0), 0);
  const peakMbps = Math.max(...portResults.map((p) => p.throughput_mbps || 0), 0);
  const avgPacketLoss = portResults.length > 0
    ? portResults.reduce((sum, p) => sum + (p.packet_loss_percent || 0), 0) / portResults.length
    : 0;

  // Build failures list for FailureAnalysisPanel
  const failures: PortFailure[] = portResults
    .filter((p) => p.result === 'fail')
    .map((p) => ({
      port_name: p.port_name,
      expected: `≥${testData?.config?.throughput_threshold_mbps || 900} Mbps, <0.1% loss`,
      actual: `${(p.throughput_mbps || 0).toFixed(1)} Mbps, ${(p.packet_loss_percent || 0).toFixed(3)}% loss`,
      issue: (p.packet_loss_percent || 0) > 0.1 ? 'High packet loss' : 'Low throughput',
    }));

  // Convert events to ResultEvent format for EventLogPanel
  // SOW-077 REQ-10: Added defensive check for timestamp_ms
  const events = testData?.events?.map((e) => ({
    time: typeof e.timestamp_ms === 'number' ? e.timestamp_ms / 1000 : 0,
    type: e.type === 'start' || e.type === 'end' ? 'plan_event' : 'config_change',
    icon: e.type === 'start' ? '●' : e.type === 'end' ? '○' : e.type === 'warning' ? '⚠' : e.type === 'error' ? '✗' : '●',
    label: e.message,
    severity: e.type === 'error' ? 'critical' : e.type === 'warning' ? 'warning' : 'info',
    context: e.channel,
  })) || legacyState?.events || [];

  // Legacy mode: use legacy state for channel activity
  const channelActivity = isLegacyMode && legacyState ? legacyState.channelActivity : [];
  const legacySummary = legacyState?.summary;

  const handleBack = () => {
    if (testIdParam) {
      navigate('/results');
    } else if (testType === 'interference') {
      navigate('/interference-test');
    } else {
      navigate('/load-test');
    }
  };

  const handleDone = () => {
    navigate('/');
  };

  // SOW-063: Export PDF via browser print
  const handleExportPdf = () => {
    const originalTitle = document.title;
    const assetIdForFile = testData?.asset_id || 'Report';
    const dateStr = new Date().toISOString().split('T')[0];
    const filename = `NetworkTester_${assetIdForFile}_${dateStr}`;
    document.title = filename;
    window.print();
    // Restore title after print dialog closes
    setTimeout(() => {
      document.title = originalTitle;
    }, 100);
  };

  return (
    <PageLayout title="Test Results - Network Tester">
      {/* SOW-063: Print Header (only visible when printing) */}
      <PrintHeader
        assetId={testData?.asset_id}
        deviceType={testData?.device_type}
        testType={testType}
      />

      {/* SOW-062: Scrollable content area */}
      <main className="flex-1 min-h-0 overflow-auto">
        {/* SOW-062 REQ-1: Pass/Fail Banner */}
        <PassFailBanner result={overallResult === 'pass' ? 'pass' : 'fail'} />

        <div className="p-4 space-y-4">
          {/* SOW-062 REQ-2: Header Info with Asset Identification */}
          <HeaderInfo
            testType={testType as 'load' | 'interference'}
            startedAt={testData?.started_at || new Date().toISOString()}
            completedAt={testData?.completed_at}
            duration={duration}
            assetId={testData?.asset_id}
            deviceType={testData?.device_type}
            notes={testData?.notes}
            onAssetUpdate={testData ? updateAssetInfo : undefined}
            readOnly={isLegacyMode}
          />

          {/* SOW-062 REQ-3: Key Metrics Cards */}
          <MetricsCards
            testType={testType as 'load' | 'interference'}
            aggregateMbps={aggregateMbps}
            peakMbps={peakMbps}
            packetLossPercent={avgPacketLoss}
            duration={duration}
            headroomPercent={legacySummary?.headroomPercent}
            breakingPoint={legacySummary?.firstWarningLevel}
            feedbackCount={
              (legacySummary?.feedbackCounts?.good || 0) +
              (legacySummary?.feedbackCounts?.warning || 0) +
              (legacySummary?.feedbackCounts?.critical || 0)
            }
          />

          {/* SOW-062 REQ-4: Event Timeline / Channel Activity */}
          {(channelActivity.length > 0 || testData?.metrics_history) && (
            <ChannelActivityChart
              duration={duration}
              channels={channelActivity}
              events={events as Parameters<typeof ChannelActivityChart>[0]['events']}
              testType={testType as 'load' | 'interference'}
            />
          )}

          {/* Headroom Analysis for interference tests */}
          {testType === 'interference' && legacySummary?.headroomPercent !== undefined && (
            <HeadroomAnalysisPanel summary={legacySummary} />
          )}

          {/* SOW-062 REQ-5: Throughput Over Time Plot */}
          {testData?.metrics_history && testData.metrics_history.length > 0 && (
            <ThroughputPlot data={testData.metrics_history} channels={channels} />
          )}

          {/* SOW-062 REQ-6: Port Details Table */}
          {portResults.length > 0 && <PortDetailsTable ports={portResults} />}

          {/* SOW-062 REQ-5: Packet Loss Plot */}
          {testData?.metrics_history && testData.metrics_history.length > 0 && (
            <PacketLossPlot data={testData.metrics_history} channels={channels} />
          )}

          {/* SOW-062 REQ-5: Latency Plot */}
          {testData?.metrics_history && testData.metrics_history.length > 0 && (
            <LatencyPlot data={testData.metrics_history} channels={channels} />
          )}

          {/* SOW-062 REQ-5: Latency Histogram */}
          {testData?.metrics_history && testData.metrics_history.length > 0 && (
            <LatencyHistogram data={testData.metrics_history} />
          )}

          {/* Bidirectional Analysis */}
          {legacyState?.bidirectionalData && legacyState.bidirectionalData.length > 0 && (
            <BidirectionalAnalysisPanel channelComparisons={legacyState.bidirectionalData} />
          )}

          {/* Specialized Traffic Metrics */}
          {(legacyState?.videoMetrics?.length || legacyState?.lidarMetrics?.length || legacyState?.rs485Metrics?.length) && (
            <div className="space-y-4">
              <h2 className="text-lg font-bold text-gray-300">Traffic-Specific Analysis</h2>

              {legacyState?.videoMetrics && legacyState.videoMetrics.length > 0 && (
                <div className="space-y-3">
                  <h3 className="text-sm font-medium text-gray-400 uppercase">Video Streams</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {legacyState.videoMetrics.map((data) => (
                      <VideoMetrics key={data.channel} data={data} />
                    ))}
                  </div>
                </div>
              )}

              {legacyState?.lidarMetrics && legacyState.lidarMetrics.length > 0 && (
                <div className="space-y-3">
                  <h3 className="text-sm font-medium text-gray-400 uppercase">LiDAR Sensors</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {legacyState.lidarMetrics.map((data) => (
                      <LidarMetrics key={data.channel} data={data} />
                    ))}
                  </div>
                </div>
              )}

              {legacyState?.rs485Metrics && legacyState.rs485Metrics.length > 0 && (
                <div className="space-y-3">
                  <h3 className="text-sm font-medium text-gray-400 uppercase">RS485 Serial</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {legacyState.rs485Metrics.map((data) => (
                      <Rs485Metrics key={data.channel} data={data} targetRttMs={10} />
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Diagnostic Verdicts */}
          {legacyState?.diagnosticVerdicts && legacyState.diagnosticVerdicts.length > 0 && (
            <div className="space-y-3">
              <h2 className="text-lg font-bold text-gray-300">Diagnostic Analysis</h2>
              <DiagnosticVerdicts verdicts={legacyState.diagnosticVerdicts} />
            </div>
          )}

          {/* SOW-062 REQ-7: Failure Analysis (only on FAIL) */}
          {overallResult === 'fail' && failures.length > 0 && (
            <FailureAnalysisPanel
              failures={failures}
              possibleCauses={[
                'Network cable quality or connection issues',
                'Switch port configuration or duplex mismatch',
                'Network congestion from other traffic',
                'Hardware malfunction in the device under test',
              ]}
            />
          )}

          {/* SOW-062 REQ-8: Event Log */}
          {events.length > 0 && (
            <EventLogPanel events={events as Parameters<typeof EventLogPanel>[0]['events']} />
          )}
        </div>
      </main>

      {/* Footer - hidden during print */}
      <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-end gap-4" data-print-hide>
        <button
          type="button"
          onClick={handleBack}
          className="w-[160px] h-[60px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 btn-press"
          data-testid="back-button"
        >
          BACK
        </button>
        {/* SOW-063: Export PDF button - icon only */}
        <button
          type="button"
          onClick={handleExportPdf}
          className="w-[60px] h-[60px] rounded-xl font-bold text-2xl bg-gray-600 hover:bg-gray-500 btn-press flex items-center justify-center"
          data-testid="export-pdf-button"
          title="Export PDF"
        >
          🖨️
        </button>
        {/* SOW-077 REQ-15: USB Export button */}
        <button
          type="button"
          onClick={handleUsbExport}
          disabled={!testData?.id}
          className="w-[60px] h-[60px] rounded-xl font-bold text-2xl bg-gray-600 hover:bg-gray-500 btn-press flex items-center justify-center disabled:opacity-50"
          data-testid="export-usb-button"
          title="Export to USB"
        >
          💾
        </button>
        <button
          type="button"
          onClick={handleDone}
          className="w-[160px] h-[60px] rounded-xl font-bold text-lg bg-blue-600 hover:bg-blue-700 btn-press"
          data-testid="done-button"
        >
          DONE
        </button>
      </footer>

      {/* SOW-077 REQ-15: USB Drive Selection Popup */}
      {showUsbMenu && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70">
          <div className="bg-card border border-card-border rounded-lg p-6 min-w-[300px]">
            <h3 className="font-bold text-lg mb-4">Select USB Drive</h3>
            {usbDrives.length === 0 ? (
              <p className="text-gray-400 mb-4">No USB drives detected</p>
            ) : (
              <div className="space-y-2 mb-4">
                {usbDrives.map((drive) => (
                  <button
                    key={drive.mount_point}
                    type="button"
                    onClick={() => exportToUsb(drive.mount_point)}
                    disabled={exporting}
                    className="w-full p-3 bg-gray-700 hover:bg-gray-600 rounded-lg text-left"
                  >
                    <div className="font-medium">{drive.label}</div>
                    <div className="text-sm text-gray-400">
                      {drive.free_gb ? `${drive.free_gb} GB free` : drive.mount_point}
                    </div>
                  </button>
                ))}
              </div>
            )}
            <button
              type="button"
              onClick={() => setShowUsbMenu(false)}
              className="w-full py-2 bg-gray-600 hover:bg-gray-500 rounded-lg"
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </PageLayout>
  );
}
