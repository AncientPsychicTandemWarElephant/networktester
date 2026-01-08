// SOW-021: Summary Banner - Pass/Fail status

export interface SummaryBannerProps {
  allPassed: boolean;
  passedCount: number;
  failedCount: number;
  totalCount: number;
}

export function SummaryBanner({ allPassed, passedCount, failedCount, totalCount }: SummaryBannerProps) {
  return (
    <div
      className={`w-[400px] mx-auto p-6 rounded-2xl text-center ${
        allPassed ? 'bg-green-600' : 'bg-red-600'
      }`}
      data-testid="summary-banner"
      role="status"
      aria-live="polite"
    >
      <div
        className="text-5xl mb-2"
        data-testid="summary-icon"
      >
        {allPassed ? '✓' : '✗'}
      </div>
      <h2
        className="text-3xl font-bold mb-1"
        data-testid="summary-title"
      >
        {allPassed ? 'ALL PASSED' : `${failedCount} FAILED`}
      </h2>
      <p className="text-lg opacity-90">
        {allPassed
          ? `${passedCount} of ${totalCount} ports`
          : `of ${totalCount} ports`}
      </p>
    </div>
  );
}
