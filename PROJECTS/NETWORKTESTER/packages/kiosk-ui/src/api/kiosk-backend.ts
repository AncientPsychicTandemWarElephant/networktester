import axios from 'axios';

// Use same host as the UI, but port 3001 for the backend API
const getBackendUrl = () => {
  const host = window.location.hostname || 'localhost';
  return `http://${host}:3001`;
};

export const api = axios.create({
  baseURL: `${getBackendUrl()}/api/v1`,
  timeout: 5000,
});

export type AgentStatus = 'connected' | 'connecting' | 'disconnected' | 'error';

export interface AgentStatusResult {
  status: AgentStatus;
  ip?: string;
  pingMs?: number;
  cpuTemp?: number;
  cpuPercent?: number;
  errorMessage?: string;
}

export interface HealthResponse {
  status: string;
  kiosk?: {
    cpu_temp?: number;
    cpu_percent?: number;
  };
  agent?: {
    status: string;
    ip: string;
    ping_ms?: number;  // SOW-076: Actual HTTP round-trip to agent in ms
  };
  version?: string;
}

export async function getHealth(): Promise<HealthResponse> {
  const response = await api.get<HealthResponse>('/health');
  return response.data;
}

// SOW-076: Use backend's agent.ping_ms (actual network latency) instead of
// measuring with performance.now() (which includes browser HTTP overhead)
export async function getAgentStatus(): Promise<AgentStatusResult> {
  try {
    const response = await api.get<HealthResponse>('/health', {
      timeout: 2000,
    });

    const cpuTemp = response.data.kiosk?.cpu_temp;
    const cpuPercent = response.data.kiosk?.cpu_percent;

    if (response.data.agent?.status === 'connected') {
      return {
        status: 'connected',
        ip: response.data.agent.ip,
        pingMs: response.data.agent.ping_ms,  // Use backend's actual ping value
        cpuTemp,
        cpuPercent,
      };
    }
    return { status: 'disconnected', cpuTemp, cpuPercent };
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

// System reset - clears stuck sessions and kills stale iperf3 processes
export interface SystemResetResult {
  success: boolean;
  message: string;
  ready_to_test: boolean;
  details: {
    local_processes_killed: boolean;
    agent_reset: boolean;
    sessions_cleared: boolean;
    system_ready: boolean;
    errors: string[];
  };
}

export async function resetSystem(): Promise<SystemResetResult> {
  const response = await api.post<SystemResetResult>('/system/reset', {}, {
    timeout: 10000, // Longer timeout for reset operation
  });
  return response.data;
}
