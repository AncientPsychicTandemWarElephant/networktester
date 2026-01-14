// SOW-062: Pass/Fail Banner Component
// Full-width banner showing test result, visible from distance

interface PassFailBannerProps {
  result: 'pass' | 'fail';
}

export function PassFailBanner({ result }: PassFailBannerProps) {
  const isPass = result === 'pass';

  return (
    <div
      className={`
        h-[150px] w-full flex items-center justify-center
        ${isPass ? 'bg-green-500' : 'bg-red-500'}
        text-white font-extrabold
      `}
      style={{ fontSize: '72px' }}
      data-testid="pass-fail-banner"
      role="status"
      aria-live="polite"
    >
      {isPass ? 'PASS' : 'FAIL'}
    </div>
  );
}

export type { PassFailBannerProps };
