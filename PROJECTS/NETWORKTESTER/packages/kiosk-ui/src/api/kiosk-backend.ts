import axios from 'axios';

const KIOSK_BACKEND_URL = 'http://localhost:3001';

export const api = axios.create({
  baseURL: `${KIOSK_BACKEND_URL}/api/v1`,
  timeout: 5000,
});

export type AgentStatus = 'connected' | 'connecting' | 'disconnected' | 'error';

export interface AgentStatusResult {
  status: AgentStatus;
  ip?: string;
  pingMs?: number;
  errorMessage?: string;
}

export interface HealthResponse {
  status: string;
  agent?: {
    status: string;
    ip: string;
  };
  version?: string;
}

export async function getHealth(): Promise<HealthResponse> {
  const response = await api.get<HealthResponse>('/health');
  return response.data;
}

export async function getAgentStatus(): Promise<AgentStatusResult> {
  const start = performance.now();
  try {
    const response = await api.get<HealthResponse>('/health', {
      timeout: 2000,
    });
    const pingMs = performance.now() - start;

    if (response.data.agent?.status === 'connected') {
      return {
        status: 'connected',
        ip: response.data.agent.ip,
        pingMs: Math.round(pingMs),
      };
    }
    return { status: 'disconnected' };
  } catch (error) {
    if (axios.isAxiosError(error)) {
      if (error.code === 'ECONNABORTED') {
        return { status: 'disconnected' };
      }
      return {
        status: 'error',
        errorMessage: error.message,
      };
    }
    return { status: 'error', errorMessage: 'Unknown error' };
  }
}

export interface ConfigResponse {
  kioskIp: string;
  agentIp: string;
  version: string;
}

export async function getConfig(): Promise<ConfigResponse> {
  const response = await api.get<ConfigResponse>('/config');
  return response.data;
}
