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
  FailureAnalysisPanel,
  HeadroomAnalysisPanel,
  BidirectionalAnalysisPanel,
  SegmentResultsPanel,
  ExportMenu,
  EventFailureGrid,
  type TestResultsState,
  type MetricsSample,
  type PortResult,
  type PortFailure,
  type SegmentResult,
  type ChannelResult,
} from '../../components/TestResults';
import { useIsKiosk } from '../../hooks';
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

// SOW-079 REQ-D1: Helper to convert port name to channel
const portToChannel = (port: string): string => {
  const match = port.match(/port(\d+)/i);
  if (match) {
    return `CH ${match[1]}`;
  }
  // Handle "tether" -> "TETHER" or similar
  return port.toUpperCase();
};

// SOW-079 REQ-D1: Convert metrics_history (segments array) to ChannelActivityData[]
interface ActivitySegment {
  startTime: number;
  endTime: number;
  level: number;
}

interface ChannelActivityData {
  channel: string;
  segments: ActivitySegment[];
  summaryValue: string;
}

const convertMetricsHistoryToChannelActivity = (
  metricsHistory: MetricsSample[] | undefined
): ChannelActivityData[] => {
  if (!metricsHistory || metricsHistory.length === 0) return [];

  // Group by channel
  const channelMap = new Map<string, ActivitySegment[]>();

  for (const segment of metricsHistory) {
    const seg = segment as unknown as Record<string, unknown>;

    // Skip non-populated segments
    if (seg.state !== 'populated') continue;

    // Handle array format (segments with channels array inside)
    const channelsArray = (seg.channels as Array<Record<string, unknown>>) || [];

    for (const ch of channelsArray) {
      const channelName = portToChannel(
        (ch.port as string) || (ch.channel as string) || 'unknown'
      );

      if (!channelMap.has(channelName)) {
        channelMap.set(channelName, []);
      }

      channelMap.get(channelName)!.push({
        startTime: (seg.start_time as number) || 0,
        endTime: (seg.end_time as number) || 0,
        level: (ch.throughputMbps as number) ?? 0,
      });
    }
  }

  // Convert to ChannelActivityData[]
  const result: ChannelActivityData[] = [];

  // Sort channel names naturally: CH 1, CH 2, ... CH 10
  const sortedChannels = Array.from(channelMap.keys()).sort((a, b) => {
    const numA = parseInt(a.replace(/\D/g, '')) || 0;
    const numB = parseInt(b.replace(/\D/g, '')) || 0;
    return numA - numB;
  });

  for (const channel of sortedChannels) {
    const segments = channelMap.get(channel)!;
    const maxThroughput = Math.max(...segments.map((s) => s.level), 0);

    result.push({
      channel,
      segments,
      summaryValue: maxThroughput > 0 ? `Max: ${maxThroughput.toFixed(0)} Mbps` : 'Inactive',
    });
  }

  return result;
};

// SOW-079 REQ-E1: Convert stored segments to ThroughputPlot's MetricsSample format
const convertSegmentsToMetricsSamples = (
  segments: MetricsSample[] | undefined
): MetricsSample[] => {
  if (!segments || segments.length === 0) return [];

  const samples: MetricsSample[] = [];

  for (const segment of segments) {
    const seg = segment as unknown as Record<string, unknown>;

    // Skip non-populated segments
    if (seg.state !== 'populated') continue;

    // Convert array of channels to Record<string, {...}>
    // SOW-086: Backend now uses camelCase field names
    const channelsRecord: Record<string, { throughputMbps: number }> = {};

    const channelsArray = (seg.channels as Array<Record<string, unknown>>) || [];
    for (const ch of channelsArray) {
      const channelName = portToChannel(
        (ch.port as string) || (ch.channel as string) || 'unknown'
      );
      channelsRecord[channelName] = {
        throughputMbps: (ch.throughputMbps as number) ?? 0,
      };
    }

    // Create sample at segment start
    // SOW-086: Use camelCase field names from backend
    samples.push({
      timestamp_ms: ((seg.startTime as number) || (seg.start_time as number) || 0) * 1000,
      channels: channelsRecord,
      aggregate: (seg.aggregate as { throughputMbps: number }) || { throughputMbps: 0 },
    } as MetricsSample);

    // Create sample at segment end for step-like visualization
    samples.push({
      timestamp_ms: ((seg.endTime as number) || (seg.end_time as number) || 0) * 1000,
      channels: channelsRecord,
      aggregate: (seg.aggregate as { throughputMbps: number }) || { throughputMbps: 0 },
    } as MetricsSample);
  }

  // Sort by timestamp
  return samples.sort((a, b) => (a.timestamp_ms || 0) - (b.timestamp_ms || 0));
};

// SOW-079 REQ-G1/H1: Check if packet loss/latency data exists
const hasPacketLossData = (segments: MetricsSample[] | undefined): boolean => {
  if (!segments || segments.length === 0) return false;

  for (const segment of segments) {
    const seg = segment as unknown as Record<string, unknown>;
    const channelsArray = (seg.channels as Array<Record<string, unknown>>) || [];

    for (const ch of channelsArray) {
      const lossPercent = (ch.lossPercent as number) ?? (ch.loss_percent as number) ?? null;
      if (lossPercent !== null && lossPercent !== undefined) {
        return true;
      }
    }
  }

  return false;
};

const hasLatencyData = (segments: MetricsSample[] | undefined): boolean => {
  if (!segments || segments.length === 0) return false;

  for (const segment of segments) {
    const seg = segment as unknown as Record<string, unknown>;
    const channelsArray = (seg.channels as Array<Record<string, unknown>>) || [];

    for (const ch of channelsArray) {
      const latencyMs = (ch.latency_ms as number) ?? (ch.jitterMs as number) ?? (ch.latencyMs as number) ?? null;
      if (latencyMs !== null && latencyMs !== undefined) {
        return true;
      }
    }
  }

  return false;
};

// SOW-079 REQ-F6: Convert metrics_history to SegmentResult[]
const convertToSegmentResults = (
  metricsHistory: MetricsSample[] | undefined
): SegmentResult[] => {
  if (!metricsHistory) return [];

  return metricsHistory
    .filter((seg) => {
      const s = seg as unknown as Record<string, unknown>;
      return s.state === 'populated' || s.state === 'failed';
    })
    .map((seg, idx) => {
      const s = seg as unknown as Record<string, unknown>;
      const channelsArray = (s.channels as Array<Record<string, unknown>>) || [];

      const channels: ChannelResult[] = channelsArray.map((ch) => ({
        channel: portToChannel((ch.port as string) || (ch.channel as string) || 'unknown'),
        trafficType: (ch.trafficType as string) || (ch.traffic_type as string) || 'Bulk TCP',
        throughputMbps: (ch.throughputMbps as number) ?? 0,
        status: (ch.status === 'healthy' || ch.status === 'pass' ? 'pass' : 'fail') as 'pass' | 'fail',
        failureReason: (ch.error as string) || (ch.failureReason as string) || undefined,
      }));

      const passCount = channels.filter((c) => c.status === 'pass').length;
      const failCount = channels.filter((c) => c.status === 'fail').length;
      const aggregateMbps = channels.reduce((sum, c) => sum + c.throughputMbps, 0);

      return {
        index: idx + 1,
        eventName: (s.event_name as string) || `Segment ${idx + 1}`,
        startTime: (s.start_time as number) || 0,
        endTime: (s.end_time as number) || 0,
        channels,
        aggregateMbps,
        passCount,
        failCount,
      };
    });
};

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

  // SOW-079 REQ-E2: Convert metrics data for plots (stored segments → plot format)
  const convertedMetricsData = convertSegmentsToMetricsSamples(testData?.metrics_history);

  // Extract channels from converted metrics data or legacy data
  // SOW-079: Handle both array format (stored) and Record format (live)
  const channels = (() => {
    // First try converted data (which is in Record format)
    if (convertedMetricsData.length > 0 && convertedMetricsData[0].channels) {
      return Object.keys(convertedMetricsData[0].channels);
    }
    // Try raw metrics_history (legacy Record format from live tests)
    if (testData?.metrics_history?.[0]?.channels) {
      const firstSample = testData.metrics_history[0] as unknown as Record<string, unknown>;
      const chans = firstSample.channels;
      // Check if it's already in Record format (not array)
      if (chans && typeof chans === 'object' && !Array.isArray(chans)) {
        return Object.keys(chans as Record<string, unknown>);
      }
    }
    // Fall back to legacy state
    return legacyState?.channelActivity?.map((c) => c.channel) || [];
  })();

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

  // SOW-079 REQ-M4: Calculate Min/Avg/Max throughput metrics (replacing broken Aggregate/Packet Loss)
  const portResults = testData?.port_results || [];
  const throughputValues = portResults
    .map((p) => p.throughput_mbps || 0)
    .filter((v) => v > 0); // Exclude zeros from statistics

  const minMbps = throughputValues.length > 0 ? Math.min(...throughputValues) : 0;
  const maxMbps = throughputValues.length > 0 ? Math.max(...throughputValues) : 0;
  const avgMbps = throughputValues.length > 0
    ? throughputValues.reduce((a, b) => a + b, 0) / throughputValues.length
    : 0;

  // SOW-079 REQ-M3: Calculate ACTUAL duration from timestamps
  const actualDuration = (() => {
    if (testData?.started_at && testData?.completed_at) {
      const start = new Date(testData.started_at).getTime();
      const end = new Date(testData.completed_at).getTime();
      return Math.round((end - start) / 1000);
    }
    return legacyState?.duration || 0;
  })();

  // SOW-079 REQ-M3: Get PLANNED duration from config (check both field names)
  const plannedDuration = (() => {
    const raw = testData?.config as Record<string, unknown> | undefined;
    if (!raw) return null;

    // For load tests with events, calculate from timeline
    const events = (raw as { events?: Array<{ time?: number; duration?: number }> }).events;
    if (events && events.length > 0) {
      return Math.max(
        ...events.map((e) => (e.time || 0) + (e.duration || 0))
      );
    }

    // Otherwise use duration field (check both naming conventions)
    return (
      (raw as { duration_seconds?: number }).duration_seconds ||
      (raw as { test_duration_seconds?: number }).test_duration_seconds ||
      null
    );
  })();

  // SOW-081: Convert metrics history to segment results for EventFailureGrid
  const segmentResults = testData?.metrics_history
    ? convertToSegmentResults(testData.metrics_history)
    : [];

  // SOW-081: Extract unique channel names from all segments
  const channelNames = (() => {
    const names = new Set<string>();
    segmentResults.forEach((seg) => {
      seg.channels.forEach((ch) => names.add(ch.channel));
    });
    return Array.from(names).sort((a, b) => {
      const numA = parseInt(a.replace(/\D/g, '')) || 0;
      const numB = parseInt(b.replace(/\D/g, '')) || 0;
      return numA - numB;
    });
  })();

  // Build failures list for FailureAnalysisPanel (legacy fallback)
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

  // SOW-079 REQ-D2: Use converted data for database results, legacy data for live tests
  const channelActivity = isLegacyMode && legacyState
    ? legacyState.channelActivity
    : convertMetricsHistoryToChannelActivity(testData?.metrics_history);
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

  // SOW-079 REQ-M1: Kiosk detection for showing download options
  const isKiosk = useIsKiosk();

  // SOW-079 REQ-M3: Convert test data to CSV format
  const convertTestDataToCsv = (data: TestResultData): string => {
    const lines: string[] = [];

    // Header info
    lines.push(`Test ID,${data.id}`);
    lines.push(`Test Type,${data.test_type}`);
    lines.push(`Asset ID,${data.asset_id || ''}`);
    lines.push(`Device Type,${data.device_type || ''}`);
    lines.push(`Started,${data.started_at}`);
    lines.push(`Completed,${data.completed_at || ''}`);
    lines.push(`Result,${data.overall_result}`);
    lines.push('');

    // Port results header
    lines.push('Segment,Channel,Traffic Type,Throughput (Mbps),Status,Packet Loss %');

    // Port results data from metrics_history
    for (const segment of (data.metrics_history || [])) {
      const seg = segment as unknown as Record<string, unknown>;
      const channelsArray = (seg.channels as Array<Record<string, unknown>>) || [];
      for (const ch of channelsArray) {
        lines.push([
          (seg.event_name as string) || String((seg.index as number) || ''),
          (ch.port as string) || (ch.channel as string) || '',
          (ch.trafficType as string) || 'Bulk TCP',
          ((ch.throughputMbps as number) ?? 0).toFixed(2),
          (ch.status as string) || 'unknown',
          ((ch.lossPercent as number) || (ch.loss_percent as number) || 0).toFixed(3),
        ].join(','));
      }
    }

    return lines.join('\n');
  };

  // SOW-079 REQ-M2: Browser download handler
  const handleBrowserDownload = (format: 'json' | 'csv') => {
    if (!testData) return;

    const filename = `NetworkTest_${testData.asset_id || testData.id}_${
      new Date().toISOString().split('T')[0]
    }`;

    if (format === 'json') {
      const blob = new Blob([JSON.stringify(testData, null, 2)], {
        type: 'application/json',
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${filename}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } else if (format === 'csv') {
      const csv = convertTestDataToCsv(testData);
      const blob = new Blob([csv], { type: 'text/csv' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${filename}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    }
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
          {/* SOW-079 REQ-M4-M6: Updated to use Min/Avg/Max and Planned/Actual duration */}
          <MetricsCards
            testType={testType as 'load' | 'interference'}
            minMbps={minMbps}
            avgMbps={avgMbps}
            maxMbps={maxMbps}
            actualDuration={actualDuration}
            plannedDuration={plannedDuration}
            headroomPercent={legacySummary?.headroomPercent}
            breakingPoint={legacySummary?.firstWarningLevel}
            feedbackCount={
              (legacySummary?.feedbackCounts?.good || 0) +
              (legacySummary?.feedbackCounts?.warning || 0) +
              (legacySummary?.feedbackCounts?.critical || 0)
            }
          />

          {/* SOW-062 REQ-4: Event Timeline / Channel Activity */}
          {/* SOW-079 REQ-D2: Use converted channel activity data */}
          {channelActivity.length > 0 && (
            <ChannelActivityChart
              duration={actualDuration || plannedDuration || 60}
              channels={channelActivity as Parameters<typeof ChannelActivityChart>[0]['channels']}
              events={events as Parameters<typeof ChannelActivityChart>[0]['events']}
              testType={testType as 'load' | 'interference'}
            />
          )}

          {/* Headroom Analysis for interference tests */}
          {testType === 'interference' && legacySummary?.headroomPercent !== undefined && (
            <HeadroomAnalysisPanel summary={legacySummary} />
          )}

          {/* SOW-062 REQ-5: Throughput Over Time Plot */}
          {/* SOW-079 REQ-E2: Use converted data (segments → Record format) */}
          {convertedMetricsData.length > 0 && (
            <ThroughputPlot data={convertedMetricsData} channels={channels} />
          )}

          {/* SOW-079 REQ-F7: Segment Results Panel for database results */}
          {testData?.metrics_history && testData.metrics_history.length > 0 && (
            <SegmentResultsPanel
              segments={convertToSegmentResults(testData.metrics_history)}
              totalDuration={actualDuration}
            />
          )}

          {/* SOW-062 REQ-6: Port Details Table (legacy fallback) */}
          {!testData?.metrics_history && portResults.length > 0 && (
            <PortDetailsTable ports={portResults} />
          )}

          {/* SOW-062 REQ-5: Packet Loss Plot */}
          {/* SOW-079 REQ-G1: Only show if packet loss data exists */}
          {convertedMetricsData.length > 0 && hasPacketLossData(testData?.metrics_history) && (
            <PacketLossPlot data={convertedMetricsData} channels={channels} />
          )}

          {/* SOW-062 REQ-5: Latency Plot */}
          {/* SOW-079 REQ-H1: Only show if latency data exists */}
          {convertedMetricsData.length > 0 && hasLatencyData(testData?.metrics_history) && (
            <LatencyPlot data={convertedMetricsData} channels={channels} />
          )}

          {/* SOW-062 REQ-5: Latency Histogram */}
          {/* SOW-079 REQ-H1: Only show if latency data exists */}
          {convertedMetricsData.length > 0 && hasLatencyData(testData?.metrics_history) && (
            <LatencyHistogram data={convertedMetricsData} />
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

          {/* SOW-081: Event-based Failure Analysis Grid */}
          {overallResult === 'fail' && segmentResults.length > 0 && (
            <EventFailureGrid
              segments={segmentResults}
              channelNames={channelNames}
            />
          )}

          {/* Fallback for legacy results without segment data */}
          {overallResult === 'fail' && segmentResults.length === 0 && failures.length > 0 && (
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

          {/* SOW-079 REQ-J1: Event Log Panel removed - redundant with SegmentResultsPanel */}
          {/* EventLogPanel kept in codebase but removed from saved results view */}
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
        {/* SOW-079 REQ-M5: Export Menu with download options for remote access */}
        <ExportMenu
          testId={testData?.id || 0}
          assetId={testData?.asset_id}
          onExportPdf={handleExportPdf}
          onExportUsb={handleUsbExport}
          onDownloadJson={!isKiosk ? () => handleBrowserDownload('json') : undefined}
          onDownloadCsv={!isKiosk ? () => handleBrowserDownload('csv') : undefined}
        />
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
