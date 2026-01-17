// Core Types for WinTestLab v7
export interface TestPlan {
  id: string
  name: string
  description: string
  testCases: TestCase[]
  environment: string
  tags: string[]
  createdAt: string
  updatedAt: string
  status: 'draft' | 'active' | 'completed' | 'archived'
}

export interface TestCase {
  id: string
  name: string
  description: string
  priority: 'low' | 'medium' | 'high' | 'critical'
  steps: TestStep[]
  expectedResult: string
  tags: string[]
  estimatedDuration: number
}

export interface TestStep {
  id: string
  action: string
  target: string
  value?: string
  expectedResult: string
  order: number
}

export interface TestExecution {
  id: string
  testPlanId: string
  testCaseId: string
  status: 'pending' | 'running' | 'passed' | 'failed' | 'skipped'
  startTime: string
  endTime?: string
  duration?: number
  browserType: string
  environment: string
  errorMessage?: string
  screenshots: string[]
  logs: string[]
  evidence: Evidence[]
}

export interface Evidence {
  id: string
  type: 'screenshot' | 'video' | 'log' | 'html' | 'network' | 'performance'
  filePath: string
  fileName: string
  fileSize: number
  timestamp: string
  description?: string
}

export interface TestMetrics {
  totalTests: number
  passedTests: number
  failedTests: number
  skippedTests: number
  passRate: number
  totalDuration: number
  avgDuration: number
  flakiness: number
  reliability: number
}

export interface SystemHealth {
  status: 'healthy' | 'warning' | 'critical'
  healthScore: number
  components: {
    database: ComponentStatus
    browser: ComponentStatus
    storage: ComponentStatus
    network: ComponentStatus
  }
  lastCheck: string
}

export interface ComponentStatus {
  status: 'ok' | 'warning' | 'error'
  responseTime?: number
  errorMessage?: string
  lastCheck: string
}

export interface BrowserSession {
  id: string
  browserType: 'chromium' | 'firefox' | 'webkit'
  status: 'idle' | 'busy' | 'crashed' | 'closed'
  startTime: string
  currentUrl?: string
  testExecutionId?: string
}

export interface WebSocketMessage {
  type: 'execution_update' | 'system_health' | 'browser_event' | 'test_complete'
  data: any
  timestamp: string
}

export interface DashboardStats {
  testsToday: number
  passRateToday: number
  avgExecutionTime: number
  activeSessions: number
  systemHealth: SystemHealth
  recentExecutions: TestExecution[]
  topFailures: Array<{
    test: string
    count: number
    lastFailure: string
  }>
}

export interface ReportData {
  id: string
  name: string
  type: 'summary' | 'detailed' | 'executive' | 'technical'
  generatedAt: string
  filePath: string
  fileFormat: 'html' | 'pdf' | 'excel' | 'json'
  fileSize: number
  testExecutions: string[]
}

// API Response types
export interface ApiResponse<T> {
  success: boolean
  data: T
  message?: string
  error?: string
}

export interface PaginatedResponse<T> {
  success: boolean
  data: T[]
  pagination: {
    page: number
    limit: number
    total: number
    totalPages: number
  }
}

// Form types
export interface CreateTestPlanForm {
  name: string
  description: string
  environment: string
  tags: string[]
  testCases: Omit<TestCase, 'id'>[]
}

export interface ExecuteTestForm {
  testPlanId: string
  browserType: 'chromium' | 'firefox' | 'webkit'
  environment: string
  parallelExecutions: number
  retryAttempts: number
  captureScreenshots: boolean
  captureLogs: boolean
}

// Navigation types
export interface NavItem {
  name: string
  href: string
  icon: React.ComponentType<{ className?: string }>
  current?: boolean
  badge?: number
}