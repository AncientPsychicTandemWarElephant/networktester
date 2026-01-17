import axios from 'axios';
import { AnalyticsMetrics, PredictiveInsight, TestRiskItem, Anomaly, MLModel } from '../types/analytics';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

class AnalyticsApi {
  private api = axios.create({
    baseURL: `${API_BASE}/analytics`,
    headers: { 'Content-Type': 'application/json' },
  });

  constructor() {
    this.api.interceptors.request.use((config) => {
      const token = localStorage.getItem('auth_token');
      if (token) config.headers.Authorization = `Bearer ${token}`;
      return config;
    });
  }

  async getMetrics(): Promise<AnalyticsMetrics> {
    const response = await this.api.get('/metrics');
    return response.data;
  }

  async getPredictiveInsights(limit: number = 10): Promise<PredictiveInsight[]> {
    const response = await this.api.get(`/predictions?limit=${limit}`);
    return response.data.map((item: any) => ({
      ...item,
      timestamp: new Date(item.timestamp),
    }));
  }

  async getTestRiskMatrix(category?: string): Promise<TestRiskItem[]> {
    const params = category ? `?category=${category}` : '';
    const response = await this.api.get(`/risk-matrix${params}`);
    return response.data.map((item: any) => ({
      ...item,
      lastExecution: new Date(item.lastExecution),
    }));
  }

  async getAnomalies(status?: string): Promise<Anomaly[]> {
    const params = status ? `?status=${status}` : '';
    const response = await this.api.get(`/anomalies${params}`);
    return response.data.map((item: any) => ({
      ...item,
      timestamp: new Date(item.timestamp),
    }));
  }

  async getMLModels(): Promise<MLModel[]> {
    const response = await this.api.get('/models');
    return response.data.map((item: any) => ({
      ...item,
      lastTrained: new Date(item.lastTrained),
    }));
  }
}

export const analyticsApi = new AnalyticsApi();