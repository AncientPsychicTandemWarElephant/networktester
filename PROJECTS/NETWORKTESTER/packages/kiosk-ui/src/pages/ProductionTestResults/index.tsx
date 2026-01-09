// SOW-021: Production Test Results Page - Pass/Fail Summary

import { useLocation, useNavigate } from 'react-router-dom';
import { PageLayout } from '../../components/layout/PageLayout';
import {
  SummaryBanner,
  PortResultsTable,
  TestInfoBar,
  type ProductionTestResult,
} from '../../components/ProductionTestResults';

interface LocationState {
  results: ProductionTestResult;
}

export default function ProductionTestResults() {
  const location = useLocation();
  const navigate = useNavigate();

  // Get results from navigation state
  const state = location.state as LocationState | null;

  // Handle missing state (direct navigation without data)
  if (!state?.results) {
    return (
      <PageLayout title="Production Test Results">
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center">
            <p className="text-gray-400 mb-4">No test results available</p>
            <button
              type="button"
              onClick={() => navigate('/production-test')}
              className="px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-bold focus-ring"
            >
              Return to Production Test
            </button>
          </div>
        </div>
      </PageLayout>
    );
  }

  const { results } = state;
  const { summary, channels, duration, threshold, profile } = results;

  const handleBack = () => {
    navigate('/production-test');
  };

  const handleExport = () => {
    const exportData = {
      testType: 'production',
      timestamp: results.timestamp,
      duration,
      threshold,
      profile,
      summary,
      channels,
    };

    const blob = new Blob([JSON.stringify(exportData, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `production-test-${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDone = () => {
    navigate('/production-test');
  };

  return (
    <PageLayout title="Production Test Results - Network Tester">
      {/* Header */}
      <header
        className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between"
        data-testid="production-results-page"
      >
        <button
          type="button"
          onClick={handleBack}
          className="min-w-[100px] min-h-[60px] px-4 flex items-center gap-2 hover:bg-white/10 rounded-lg focus-ring"
          aria-label="Back to production test"
          data-testid="back-button"
        >
          <span>◄</span>
          <span>BACK</span>
        </button>

        <h1 className="text-xl font-bold">PRODUCTION TEST RESULTS</h1>

        <div className="w-[100px]" /> {/* Spacer for centering */}
      </header>

      {/* Main Content */}
      <main className="flex-1 min-h-0 p-6 flex flex-col gap-6 overflow-auto">
        {/* Summary Banner */}
        <div className="py-4">
          <SummaryBanner
            allPassed={summary.allPassed}
            passedCount={summary.passedChannels}
            failedCount={summary.failedChannels}
            totalCount={summary.totalChannels}
          />
        </div>

        {/* Channel Results Table */}
        <PortResultsTable ports={channels} threshold={threshold} />

        {/* Test Info Bar */}
        <TestInfoBar duration={duration} threshold={threshold} profile={profile} />
      </main>

      {/* Footer */}
      <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-end gap-4">
        <button
          type="button"
          onClick={handleExport}
          className="w-[160px] h-[60px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
          aria-label="Export test log as JSON"
          data-testid="export-button"
        >
          EXPORT LOG
        </button>
        <button
          type="button"
          onClick={handleDone}
          className="w-[160px] h-[60px] rounded-xl font-bold text-lg bg-blue-600 hover:bg-blue-700 focus-ring btn-press"
          aria-label="Done, return to production test"
          data-testid="done-button"
        >
          DONE
        </button>
      </footer>
    </PageLayout>
  );
}
