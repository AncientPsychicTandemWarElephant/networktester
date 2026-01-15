// SOW-062 REQ-13: Results Index Page
// Shows all historical tests with filters and pagination

import { useEffect, useState, useCallback } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { PageLayout } from '../../components/layout/PageLayout';

// API base URL - must use port 3001 (backend), not relative URL
const getBackendUrl = () => {
  const host = window.location.hostname || 'localhost';
  return `http://${host}:3001`;
};
const API_BASE = `${getBackendUrl()}/api/v1`;
const DEFAULT_LIMIT = 20; // SOW-062: Default pagination

interface TestSummary {
  id: number;
  test_type: string;
  started_at: string;
  completed_at?: string;
  status: string;
  overall_result: string;
  duration_seconds?: number;
  ports_tested: number;
  ports_passed: number;
  ports_failed: number;
  asset_id?: string;
}

interface Pagination {
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export default function ResultsIndex() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  // State
  const [tests, setTests] = useState<TestSummary[]>([]);
  const [pagination, setPagination] = useState<Pagination | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters from URL params
  const testTypeFilter = searchParams.get('type') || '';
  const resultFilter = searchParams.get('result') || '';
  const page = parseInt(searchParams.get('page') || '1', 10);
  const limit = parseInt(searchParams.get('limit') || String(DEFAULT_LIMIT), 10);

  // Fetch tests
  const fetchTests = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const offset = (page - 1) * limit;
      const params = new URLSearchParams();
      if (testTypeFilter) params.set('test_type', testTypeFilter);
      if (resultFilter) params.set('result', resultFilter);
      params.set('limit', String(limit));
      params.set('offset', String(offset));

      const response = await fetch(`${API_BASE}/history?${params.toString()}`);
      if (!response.ok) {
        throw new Error(`Failed to fetch: ${response.statusText}`);
      }
      const data = await response.json();
      setTests(data.tests || []);
      setPagination(data.pagination || null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load tests');
    } finally {
      setLoading(false);
    }
  }, [testTypeFilter, resultFilter, page, limit]);

  useEffect(() => {
    fetchTests();
  }, [fetchTests]);

  // Filter handlers
  const handleTypeFilter = (type: string) => {
    const params = new URLSearchParams(searchParams);
    if (type) {
      params.set('type', type);
    } else {
      params.delete('type');
    }
    params.set('page', '1'); // Reset to first page
    setSearchParams(params);
  };

  const handleResultFilter = (result: string) => {
    const params = new URLSearchParams(searchParams);
    if (result) {
      params.set('result', result);
    } else {
      params.delete('result');
    }
    params.set('page', '1');
    setSearchParams(params);
  };

  const handlePageChange = (newPage: number) => {
    const params = new URLSearchParams(searchParams);
    params.set('page', String(newPage));
    setSearchParams(params);
  };

  // Navigate to test details
  const handleRowClick = (testId: number) => {
    navigate(`/test-results?id=${testId}`);
  };

  // Format helpers
  const formatDate = (isoString: string) => {
    try {
      const date = new Date(isoString);
      return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } catch {
      return isoString;
    }
  };

  // SOW-077 REQ-1: Compact duration format (no space between m and s)
  const formatDuration = (seconds?: number) => {
    if (!seconds) return '—';
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    if (mins === 0) return `${secs}s`;
    return `${mins}m${secs}s`;
  };

  const getTestTypeIcon = (type: string) => {
    switch (type) {
      case 'load':
        return '📊';
      case 'interference':
        return '📡';
      case 'production':
        return '🔧';
      default:
        return '📋';
    }
  };

  const totalPages = pagination ? Math.ceil(pagination.total / pagination.limit) : 1;

  return (
    <PageLayout title="Results History - Network Tester">
      {/* Header */}
      <header className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between">
        <button
          type="button"
          onClick={() => navigate('/')}
          className="min-w-[100px] min-h-[60px] px-4 flex items-center gap-2 hover:bg-white/10 rounded-lg"
          data-testid="back-button"
        >
          <span>◄</span>
          <span>MENU</span>
        </button>
        <h1 className="text-xl font-bold">RESULTS HISTORY</h1>
        <div className="min-w-[100px]" /> {/* Spacer for centering */}
      </header>

      {/* Filter Bar */}
      <div className="px-6 py-3 bg-card border-b border-card-border flex gap-4 items-center flex-wrap">
        {/* Test Type Filter */}
        <div className="flex gap-2">
          <span className="text-gray-400 text-sm self-center">Type:</span>
          {['', 'load', 'interference'].map((type) => (
            <button
              key={type || 'all'}
              type="button"
              onClick={() => handleTypeFilter(type)}
              className={`
                px-3 py-1 rounded-lg text-sm font-medium
                ${testTypeFilter === type ? 'bg-blue-600 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'}
              `}
            >
              {type || 'All'}
            </button>
          ))}
        </div>

        {/* Result Filter */}
        <div className="flex gap-2">
          <span className="text-gray-400 text-sm self-center">Result:</span>
          {['', 'pass', 'fail'].map((result) => (
            <button
              key={result || 'all'}
              type="button"
              onClick={() => handleResultFilter(result)}
              className={`
                px-3 py-1 rounded-lg text-sm font-medium
                ${resultFilter === result ? 'bg-blue-600 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'}
                ${result === 'pass' && resultFilter === result ? 'bg-green-600' : ''}
                ${result === 'fail' && resultFilter === result ? 'bg-red-600' : ''}
              `}
            >
              {result ? result.toUpperCase() : 'All'}
            </button>
          ))}
        </div>

        {/* Total count */}
        {pagination && (
          <span className="text-gray-400 text-sm ml-auto">
            {pagination.total} test{pagination.total !== 1 ? 's' : ''} found
          </span>
        )}
      </div>

      {/* Main Content */}
      <main className="flex-1 min-h-0 overflow-auto p-4">
        {loading ? (
          <div className="flex items-center justify-center h-full">
            <div className="animate-spin w-12 h-12 border-4 border-blue-500 border-t-transparent rounded-full" />
          </div>
        ) : error ? (
          <div className="flex items-center justify-center h-full">
            <div className="text-center bg-red-900/20 border border-red-500/50 rounded-lg p-8 max-w-md">
              <h2 className="text-xl font-bold text-red-400 mb-4">Error Loading Tests</h2>
              <p className="text-gray-300 mb-4">{error}</p>
              <button
                type="button"
                onClick={fetchTests}
                className="px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-bold"
              >
                Retry
              </button>
            </div>
          </div>
        ) : tests.length === 0 ? (
          <div className="flex items-center justify-center h-full">
            <div className="text-center text-gray-400">
              <p className="text-xl mb-2">No tests found</p>
              <p className="text-sm">Run a test to see results here</p>
            </div>
          </div>
        ) : (
          <div className="space-y-2">
            {tests.map((test) => (
              <button
                key={test.id}
                type="button"
                onClick={() => handleRowClick(test.id)}
                className="w-full h-[60px] bg-card border border-card-border rounded-lg px-4
                         flex items-center gap-4 hover:bg-gray-800/50 transition-colors text-left"
                data-testid={`test-row-${test.id}`}
              >
                {/* Test Type Icon */}
                <span className="text-2xl">{getTestTypeIcon(test.test_type)}</span>

                {/* Date/Time - wider to prevent wrapping */}
                <div className="w-[220px] shrink-0">
                  <div className="font-medium whitespace-nowrap">{formatDate(test.started_at)}</div>
                </div>

                {/* Duration - SOW-077 REQ-1: Wider column with nowrap */}
                <div className="w-[90px] text-center shrink-0">
                  <div className="text-sm text-gray-400">Duration</div>
                  <div className="font-medium whitespace-nowrap">{formatDuration(test.duration_seconds)}</div>
                </div>

                {/* Asset ID - moved after duration */}
                <div className="flex-1 min-w-[100px] truncate">
                  <span className="text-gray-400 text-xs">Asset:</span>{' '}
                  <span className="font-medium">{test.asset_id || '—'}</span>
                </div>

                {/* SOW-077 REQ-2: Renamed Ports to Channels with clear format */}
                <div className="w-[100px] text-center shrink-0">
                  <div className="text-sm text-gray-400">Channels</div>
                  <div className="font-medium">
                    <span className="text-green-400">✓{test.ports_passed}</span>
                    {test.ports_failed > 0 && (
                      <span className="text-red-400 ml-1">✗{test.ports_failed}</span>
                    )}
                  </div>
                </div>

                {/* Result Badge */}
                <div className="w-[80px] shrink-0">
                  <span
                    className={`
                      inline-block px-3 py-1 rounded-lg text-sm font-bold w-full text-center
                      ${test.overall_result === 'pass' ? 'bg-green-500/20 text-green-400' : ''}
                      ${test.overall_result === 'fail' ? 'bg-red-500/20 text-red-400' : ''}
                      ${!['pass', 'fail'].includes(test.overall_result) ? 'bg-gray-500/20 text-gray-400' : ''}
                    `}
                  >
                    {test.overall_result?.toUpperCase() || 'N/A'}
                  </span>
                </div>
              </button>
            ))}
          </div>
        )}
      </main>

      {/* Pagination Footer */}
      {pagination && totalPages > 1 && (
        <footer className="h-[60px] border-t border-card-border px-6 flex items-center justify-center gap-4">
          <button
            type="button"
            onClick={() => handlePageChange(page - 1)}
            disabled={page <= 1}
            className="px-4 py-2 bg-gray-700 hover:bg-gray-600 disabled:opacity-50 disabled:hover:bg-gray-700 rounded-lg font-bold"
          >
            ◄ Previous
          </button>
          <span className="text-gray-400">
            Page {page} of {totalPages}
          </span>
          <button
            type="button"
            onClick={() => handlePageChange(page + 1)}
            disabled={!pagination.has_more}
            className="px-4 py-2 bg-gray-700 hover:bg-gray-600 disabled:opacity-50 disabled:hover:bg-gray-700 rounded-lg font-bold"
          >
            Next ►
          </button>
        </footer>
      )}
    </PageLayout>
  );
}
