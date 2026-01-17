import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:3000/api';

export interface Platform {
  id: number;
  name: string;
  platform_type: string;
  base_url: string;
  active: boolean;
  created_at: string;
}

export interface Pipeline {
  id: number;
  platform_id: number;
  pipeline_name: string;
  pipeline_id: string;
  project_id: number;
  trigger_events: string[];
  test_suite_ids: number[];
  parallel_execution: boolean;
  max_parallel_jobs: number;
  timeout_minutes: number;
  active: boolean;
}

export interface PipelineExecution {
  id: number;
  pipeline_config_id: number;
  trigger_type: string;
  status: string;
  branch_name: string;
  commit_hash: string;
  commit_message: string;
  started_at?: string;
  completed_at?: string;
  duration_seconds?: number;
  test_results_summary?: any;
}

export interface JobQueueItem {
  id: number;
  job_type: string;
  priority: number;
  status: string;
  scheduled_at: string;
  started_at?: string;
  completed_at?: string;
  error_message?: string;
}

class CICDApi {
  private api = axios.create({
    baseURL: `${API_BASE}/cicd`,
    headers: { 'Content-Type': 'application/json' },
  });

  constructor() {
    this.api.interceptors.request.use((config) => {
      const token = localStorage.getItem('auth_token');
      if (token) config.headers.Authorization = `Bearer ${token}`;
      return config;
    });
  }

  // Platforms
  async getPlatforms(): Promise<Platform[]> {
    const response = await this.api.get('/platforms');
    return response.data;
  }

  async createPlatform(platform: Partial<Platform>): Promise<Platform> {
    const response = await this.api.post('/platforms', platform);
    return response.data;
  }

  // Pipelines
  async getPipelines(): Promise<Pipeline[]> {
    const response = await this.api.get('/pipelines');
    return response.data;
  }

  async createPipeline(pipeline: Partial<Pipeline>): Promise<Pipeline> {
    const response = await this.api.post('/pipelines', pipeline);
    return response.data;
  }

  async triggerPipeline(id: number, data: any): Promise<PipelineExecution> {
    const response = await this.api.post(`/pipelines/${id}/trigger`, data);
    return response.data;
  }

  // Executions
  async getExecutions(pipelineId?: number): Promise<PipelineExecution[]> {
    const params = pipelineId ? `?pipeline_id=${pipelineId}` : '';
    const response = await this.api.get(`/executions${params}`);
    return response.data;
  }

  // Job Queue
  async getJobQueue(): Promise<JobQueueItem[]> {
    const response = await this.api.get('/queue');
    return response.data;
  }

  // Webhook URL
  getWebhookUrl(platform: string): string {
    return `${API_BASE}/cicd/webhooks/${platform}`;
  }
}

export const cicdApi = new CICDApi();