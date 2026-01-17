/**
 * SOW-107 REQ-15: Category Test Panel
 *
 * UI for running test categories and full test suites.
 * Shows category cards with status, duration, prerequisites.
 */

import { useState, useEffect, useCallback } from 'react';
import { api } from '../../api/kiosk-backend';

export interface TestCategory {
  id: string;
  name: string;
  description: string;
  profiles: string[];
  channels: number[];
  estimatedDuration: number;
  prerequisites: string[];
}

export interface CategoryResult {
  categoryId: string;
  passed: boolean;
  profilesRun: number;
  profilesPassed: number;
  durationSeconds: number;
  error?: string;
}

export interface SuiteProgress {
  currentCategory: string | null;
  currentProfile: string | null;
  categoriesCompleted: number;
  totalCategories: number;
  overallProgress: number;
}

export interface CategoryTestPanelProps {
  onClose?: () => void;
  className?: string;
}

type CategoryStatus = 'pending' | 'running' | 'passed' | 'failed' | 'skipped';

/**
 * Category Test Panel Component
 *
 * Displays test categories as cards and allows running individual
 * categories or full test suites.
 */
export function CategoryTestPanel({
  onClose,
  className = '',
}: CategoryTestPanelProps) {
  const [categories, setCategories] = useState<Record<string, TestCategory>>({});
  const [results, setResults] = useState<Record<string, CategoryResult>>({});
  const [progress, setProgress] = useState<SuiteProgress | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Load categories on mount
  useEffect(() => {
    loadCategories();
  }, []);

  // Poll progress while running
  useEffect(() => {
    if (!isRunning) return;

    const interval = setInterval(async () => {
      try {
        const response = await api.get<SuiteProgress>('/test/category/progress');
        setProgress(response.data);

        // Check if suite completed
        if (response.data.currentCategory === null && response.data.categoriesCompleted > 0) {
          setIsRunning(false);
          loadResults();
        }
      } catch (err) {
        console.error('Failed to get progress:', err);
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [isRunning]);

  const loadCategories = async () => {
    try {
      const response = await api.get<{ categories: Record<string, TestCategory> }>('/test/category/list');
      setCategories(response.data.categories);
    } catch (err) {
      setError('Failed to load categories');
      console.error(err);
    }
  };

  const loadResults = async () => {
    try {
      const response = await api.get<{ results: Record<string, CategoryResult> }>('/test/category/results');
      setResults(response.data.results);
    } catch (err) {
      console.error('Failed to load results:', err);
    }
  };

  const runCategory = useCallback(async (categoryId: string) => {
    setError(null);
    setIsRunning(true);

    try {
      await api.post('/test/category/run', { category_id: categoryId });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to start category');
      setIsRunning(false);
    }
  }, []);

  const runAllCategories = useCallback(async () => {
    setError(null);
    setIsRunning(true);
    setResults({});

    try {
      await api.post('/test/category/suite/run', { categories: [] });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to start suite');
      setIsRunning(false);
    }
  }, []);

  const cancelSuite = useCallback(async () => {
    try {
      await api.post('/test/category/cancel');
      setIsRunning(false);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to cancel');
    }
  }, []);

  const resetResults = useCallback(() => {
    setResults({});
    setProgress(null);
    setError(null);
  }, []);

  const getCategoryStatus = (categoryId: string): CategoryStatus => {
    if (progress?.currentCategory === categoryId) return 'running';
    if (results[categoryId]) {
      return results[categoryId].passed ? 'passed' : 'failed';
    }
    // Check if prerequisites failed
    const category = categories[categoryId];
    if (category) {
      for (const prereq of category.prerequisites) {
        if (results[prereq] && !results[prereq].passed) {
          return 'skipped';
        }
      }
    }
    return 'pending';
  };

  const getStatusIcon = (status: CategoryStatus) => {
    switch (status) {
      case 'passed':
        return <span className="text-green-400 text-xl">✓</span>;
      case 'failed':
        return <span className="text-red-400 text-xl">✗</span>;
      case 'running':
        return <span className="text-blue-400 text-xl animate-spin">◌</span>;
      case 'skipped':
        return <span className="text-gray-500 text-xl">─</span>;
      default:
        return <span className="text-gray-400 text-xl">○</span>;
    }
  };

  const getStatusLabel = (status: CategoryStatus) => {
    switch (status) {
      case 'passed':
        return 'PASSED';
      case 'failed':
        return 'FAILED';
      case 'running':
        return 'RUNNING';
      case 'skipped':
        return 'SKIPPED';
      default:
        return 'PENDING';
    }
  };

  const getStatusBg = (status: CategoryStatus) => {
    switch (status) {
      case 'passed':
        return 'bg-green-600';
      case 'failed':
        return 'bg-red-600';
      case 'running':
        return 'bg-blue-600';
      case 'skipped':
        return 'bg-gray-600';
      default:
        return 'bg-gray-700';
    }
  };

  const categoryList = Object.values(categories).sort((a, b) => a.id.localeCompare(b.id));
  const totalEstimated = categoryList.reduce((sum, c) => sum + c.estimatedDuration, 0);

  return (
    <div
      className={`bg-gray-800 rounded-lg ${className}`}
      data-testid="category-test-panel"
    >
      {/* Header */}
      <div className="p-4 border-b border-gray-700 flex items-center justify-between">
        <div>
          <h3 className="text-lg font-medium text-white">Test Suites</h3>
          <p className="text-sm text-gray-400">
            {categoryList.length} categories • ~{totalEstimated} min total
          </p>
        </div>
        <div className="flex items-center gap-3">
          {!isRunning ? (
            <>
              <button
                onClick={resetResults}
                className="px-3 py-1.5 bg-gray-700 hover:bg-gray-600 text-white rounded text-sm"
                data-testid="reset-button"
              >
                RESET
              </button>
              <button
                onClick={runAllCategories}
                className="px-4 py-1.5 bg-blue-600 hover:bg-blue-500 text-white rounded text-sm font-medium"
                data-testid="run-all-button"
              >
                RUN ALL
              </button>
            </>
          ) : (
            <button
              onClick={cancelSuite}
              className="px-4 py-1.5 bg-red-600 hover:bg-red-500 text-white rounded text-sm font-medium"
              data-testid="cancel-button"
            >
              CANCEL
            </button>
          )}
          {onClose && (
            <button
              onClick={onClose}
              className="px-3 py-1.5 bg-gray-700 hover:bg-gray-600 text-white rounded text-sm"
            >
              Close
            </button>
          )}
        </div>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="p-3 bg-red-900/50 border-b border-red-800 text-red-300 text-sm">
          {error}
        </div>
      )}

      {/* Category Grid */}
      <div
        className="p-4 grid grid-cols-3 gap-4"
        role="list"
        aria-label="Test categories"
      >
        {categoryList.map((category) => {
          const status = getCategoryStatus(category.id);
          const result = results[category.id];

          return (
            <div
              key={category.id}
              className={`bg-gray-900 rounded-lg border ${
                status === 'running'
                  ? 'border-blue-500'
                  : status === 'passed'
                  ? 'border-green-500'
                  : status === 'failed'
                  ? 'border-red-500'
                  : 'border-gray-700'
              } overflow-hidden`}
              role="listitem"
              data-testid={`category-card-${category.id}`}
            >
              {/* Card Header */}
              <div className="p-3 flex items-center justify-between border-b border-gray-800">
                <div className="flex items-center gap-2">
                  <span className="text-lg font-bold text-white">Category {category.id}</span>
                  {getStatusIcon(status)}
                </div>
                <span className={`px-2 py-0.5 rounded text-xs font-medium ${getStatusBg(status)} text-white`}>
                  {getStatusLabel(status)}
                </span>
              </div>

              {/* Card Body */}
              <div className="p-3">
                <h4 className="text-white font-medium">{category.name}</h4>
                <p className="text-sm text-gray-400 mt-1">{category.description}</p>

                <div className="mt-3 grid grid-cols-2 gap-2 text-sm">
                  <div>
                    <span className="text-gray-500">Profiles:</span>
                    <span className="text-white ml-1">{category.profiles.length}</span>
                  </div>
                  <div>
                    <span className="text-gray-500">Est:</span>
                    <span className="text-white ml-1">~{category.estimatedDuration} min</span>
                  </div>
                </div>

                {category.prerequisites.length > 0 && (
                  <div className="mt-2 text-xs text-gray-500">
                    Prereqs: {category.prerequisites.join(', ')}
                  </div>
                )}

                {/* Result details */}
                {result && (
                  <div className="mt-2 text-xs">
                    <span className="text-gray-400">
                      {result.profilesPassed}/{result.profilesRun} passed
                    </span>
                    <span className="text-gray-600 mx-1">•</span>
                    <span className="text-gray-400">
                      {Math.round(result.durationSeconds)}s
                    </span>
                  </div>
                )}
              </div>

              {/* Card Footer - Run Button */}
              {!isRunning && status === 'pending' && (
                <div className="p-2 border-t border-gray-800">
                  <button
                    onClick={() => runCategory(category.id)}
                    className="w-full py-1.5 bg-gray-700 hover:bg-gray-600 text-white rounded text-sm"
                    data-testid={`run-category-${category.id}`}
                  >
                    Run Category
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Progress Bar */}
      {progress && isRunning && (
        <div className="p-4 border-t border-gray-700">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-gray-300">
              {progress.currentCategory
                ? `Category ${progress.currentCategory} - ${progress.currentProfile || 'Starting...'}`
                : 'Preparing...'}
            </span>
            <span className="text-sm text-gray-400">
              {progress.categoriesCompleted}/{progress.totalCategories} complete
            </span>
          </div>
          <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
            <div
              className="h-full bg-blue-500 transition-all duration-300"
              style={{ width: `${progress.overallProgress}%` }}
            />
          </div>
        </div>
      )}

      {/* Summary */}
      {Object.keys(results).length > 0 && !isRunning && (
        <div className="p-4 border-t border-gray-700">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4 text-sm">
              <span className="text-green-400">
                ✓ {Object.values(results).filter((r) => r.passed).length} passed
              </span>
              <span className="text-red-400">
                ✗ {Object.values(results).filter((r) => !r.passed).length} failed
              </span>
            </div>
            <div className="text-sm text-gray-400">
              Total: {Math.round(Object.values(results).reduce((sum, r) => sum + r.durationSeconds, 0))}s
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default CategoryTestPanel;
