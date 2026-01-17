export interface AnalyticsMetrics {
  totalTests: number;
  riskScore: number;
  anomaliesDetected: number;
  modelsActive: number;
  predictionAccuracy: number;
}

export interface PredictiveInsight {
  id: string;
  testSuiteId: string;
  testSuiteName: string;
  prediction: 'high_risk' | 'medium_risk' | 'low_risk';
  probability: number;
  factors: string[];
  timestamp: Date;
  confidence: number;
}

export interface TestRiskItem {
  testId: string;
  testName: string;
  riskScore: number;
  category: string;
  lastExecution: Date;
  failureCount: number;
  complexity: number;
}

export interface Anomaly {
  id: string;
  type: 'performance' | 'failure_pattern' | 'execution_time';
  severity: 'low' | 'medium' | 'high' | 'critical';
  description: string;
  timestamp: Date;
  affected: string[];
  status: 'new' | 'investigating' | 'resolved';
  metadata: Record<string, any>;
}

export interface MLModel {
  id: string;
  name: string;
  type: string;
  status: 'training' | 'active' | 'inactive' | 'error';
  accuracy: number;
  lastTrained: Date;
  version: string;
  performance: {
    precision: number;
    recall: number;
    f1Score: number;
  };
}