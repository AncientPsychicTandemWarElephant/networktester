export interface LoadingSpinnerProps {
  message?: string;
}

export function LoadingSpinner({ message = 'Loading...' }: LoadingSpinnerProps) {
  return (
    <div
      className="flex flex-col items-center justify-center min-h-screen bg-background"
      role="status"
      aria-label={message}
      data-testid="loading-spinner"
    >
      <div
        className="w-16 h-16 border-4 border-blue-500 border-t-transparent rounded-full spinner"
        aria-hidden="true"
      />
      <h1 className="mt-8 text-3xl font-bold">NETWORK TESTER</h1>
      <p className="mt-4 text-gray-400">{message}</p>
      <span className="sr-only">{message}</span>
    </div>
  );
}
