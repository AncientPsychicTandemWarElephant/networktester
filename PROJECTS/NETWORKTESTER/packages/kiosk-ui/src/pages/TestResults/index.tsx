// SOW-020: Shared Results Page for Interference and Load Tests

import { useLocation, useNavigate } from 'react-router-dom';
import { PageLayout } from '../../components/layout/PageLayout';
import {
  ChannelActivityChart,
  SummaryPanel,
  EventLogPanel,
  BidirectionalAnalysisPanel,
  formatMMSS,
  type TestResultsState,
} from '../../components/TestResults';

export default function TestResults() {
  const location = useLocation();
  const navigate = useNavigate();

  // Get test results from navigation state
  const state = location.state as TestResultsState | null;

  // Handle missing state (direct navigation without data)
  if (!state) {
    return (
      <PageLayout title="Test Results">
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center">
            <p className="text-gray-400 mb-4">No test results available</p>
            <button
              type="button"
              onClick={() => navigate('/')}
              className="px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-bold focus-ring"
            >
              Return to Menu
            </button>
          </div>
        </div>
      </PageLayout>
    );
  }

  const {
    testType,
    duration,
    channelActivity,
    events,
    summary,
    bidirectionalData,
  } = state;

  const handleBack = () => {
    // Navigate back to the test that was run
    if (testType === 'interference') {
      navigate('/interference-test');
    } else {
      navigate('/load-test');
    }
  };

  const handleExport = () => {
    const exportData = {
      testType,
      timestamp: new Date().toISOString(),
      duration,
      channels: channelActivity.map((ch) => ({
        channel: ch.channel,
        segments: ch.segments,
        summaryValue: ch.summaryValue,
      })),
      events,
      summary,
      bidirectionalAnalysis: bidirectionalData
        ? {
            enabled: true,
            channels: bidirectionalData,
          }
        : { enabled: false },
    };

    const blob = new Blob([JSON.stringify(exportData, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${testType}-test-${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDone = () => {
    navigate('/');
  };

  return (
    <PageLayout title="Test Results - Network Tester">
      {/* Header */}
      <header
        className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between"
        data-testid="results-page"
      >
        <button
          type="button"
          onClick={handleBack}
          className="min-w-[100px] min-h-[60px] px-4 flex items-center gap-2 hover:bg-white/10 rounded-lg focus-ring"
          aria-label="Back to test"
          data-testid="back-button"
        >
          <span>◄</span>
          <span>BACK</span>
        </button>

        <h1 className="text-xl font-bold">TEST RESULTS</h1>

        <div className="flex items-center gap-2 min-w-[200px] justify-end">
          <span className="text-gray-400">Duration:</span>
          <span className="font-bold">{formatMMSS(duration)}</span>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 min-h-0 p-4 flex flex-col gap-4 overflow-auto">
        {/* Channel Activity Chart */}
        <ChannelActivityChart
          duration={duration}
          channels={channelActivity}
          events={events}
          testType={testType}
        />

        {/* Bidirectional Analysis (if available) */}
        {bidirectionalData && bidirectionalData.length > 0 && (
          <BidirectionalAnalysisPanel channelComparisons={bidirectionalData} />
        )}

        {/* Bottom row: Summary and Event Log */}
        <div className="grid grid-cols-[45%_55%] gap-4 min-h-[200px]">
          <SummaryPanel testType={testType} summary={summary} />
          <EventLogPanel events={events} />
        </div>
      </main>

      {/* Footer */}
      <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-end gap-4">
        <button
          type="button"
          onClick={handleExport}
          className="w-[160px] h-[56px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
          aria-label="Export test log as JSON"
          data-testid="export-button"
        >
          EXPORT LOG
        </button>
        <button
          type="button"
          onClick={handleDone}
          className="w-[160px] h-[56px] rounded-xl font-bold text-lg bg-blue-600 hover:bg-blue-700 focus-ring btn-press"
          aria-label="Done, return to menu"
          data-testid="done-button"
        >
          DONE
        </button>
      </footer>
    </PageLayout>
  );
}
