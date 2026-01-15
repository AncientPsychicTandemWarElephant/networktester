/**
 * SOW-069: Boot Loading Screen Types
 */

export type CheckStatus = 'pending' | 'checking' | 'pass' | 'fail' | 'warn' | 'skip';

export interface InitializationCheck {
  id: string;
  name: string;
  status: CheckStatus;
  message?: string;
  value?: string | number;
}

export interface InitializationStatus {
  backendReady: boolean;
  agentReady: boolean;
  adaptersDetected: number;
  adaptersExpected: number;
  interfacesConfigured: boolean;
  overallProgress: number; // 0-100
  currentStep: string;
  error?: string;
  routeInterface?: string;
  routeLatencyMs?: number;
}

export type BootState = 'booting' | 'connecting' | 'detecting' | 'ready' | 'error';

export interface BootLoaderProps {
  onReady?: () => void;
}

export interface ChecklistItemProps {
  id: string;
  name: string;
  status: CheckStatus;
  message?: string;
  value?: string | number;
}

export interface ProgressBarProps {
  progress: number; // 0-100
  animated?: boolean;
}

export interface ErrorScreenProps {
  title: string;
  message: string;
  details?: string[];
  onRetry: () => void;
  onContinue?: () => void;
  showContinue?: boolean;
}
