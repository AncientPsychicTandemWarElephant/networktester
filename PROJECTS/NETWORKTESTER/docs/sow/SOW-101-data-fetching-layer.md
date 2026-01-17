# SOW-101: Data Fetching Layer with React Query

## Overview
Implement a proper data fetching abstraction layer using TanStack Query (React Query) to replace scattered direct API calls across 9+ files.

## Problem Statement
Current data fetching pattern has issues:

1. **Scattered API calls** - Direct `api.get/post` in 9 files
2. **No caching** - Same data fetched multiple times
3. **Inconsistent error handling** - Each component handles errors differently
4. **No request deduplication** - Concurrent requests for same data
5. **Manual loading/error states** - Boilerplate in every component
6. **No automatic refetching** - Stale data on tab focus

### Current API Call Locations
| File | Calls | Purpose |
|------|-------|---------|
| `useTestEngine.ts` | 8 | Metrics, sessions, health |
| `useSettings.ts` | 2 | Settings fetch |
| `usePingWatcher.ts` | 1 | Ping operations |
| `NetworkScan/index.tsx` | 3 | Device scanning |
| `LoadTest/index.tsx` | 2 | Profile loading |
| `Settings/NetworkSection.tsx` | 2 | Network config |
| `EmergencyStop.tsx` | 1 | Emergency stop |
| `BootLoader/useInitialization.ts` | 1 | Initialization |

## Requirements

### R1: Install TanStack Query
```bash
npm install @tanstack/react-query @tanstack/react-query-devtools
```

### R2: Create Query Client Provider
```typescript
// src/providers/QueryProvider.tsx
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5000,       // 5 seconds
      gcTime: 300000,        // 5 minutes (was cacheTime)
      retry: 2,
      refetchOnWindowFocus: true,
      refetchOnReconnect: true,
    },
    mutations: {
      retry: 1,
    },
  },
});

export function QueryProvider({ children }: { children: React.ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      {children}
      {process.env.NODE_ENV === 'development' && <ReactQueryDevtools />}
    </QueryClientProvider>
  );
}
```

### R3: Create Query Keys Factory
```typescript
// src/api/queryKeys.ts
export const queryKeys = {
  // Health & Status
  health: ['health'] as const,
  agentStatus: ['agent', 'status'] as const,
  systemStatus: ['system', 'status'] as const,

  // Config
  config: ['config'] as const,
  interfaces: ['interfaces'] as const,
  settings: ['settings'] as const,

  // Devices
  devices: ['devices'] as const,
  device: (ip: string) => ['devices', ip] as const,

  // Profiles
  profiles: ['profiles'] as const,
  profile: (id: string) => ['profiles', id] as const,

  // Sessions
  sessions: ['sessions'] as const,
  session: (id: string) => ['sessions', id] as const,
  sessionMetrics: (id: string) => ['sessions', id, 'metrics'] as const,

  // Test Results
  results: ['results'] as const,
  result: (id: string) => ['results', id] as const,
};
```

### R4: Create API Query Hooks
```typescript
// src/api/queries/health.ts
import { useQuery, useMutation } from '@tanstack/react-query';
import { api } from '../kiosk-backend';
import { queryKeys } from '../queryKeys';

export function useHealth() {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: async () => {
      const { data } = await api.get('/health');
      return data;
    },
    refetchInterval: 5000, // Poll every 5s
  });
}

export function useAgentStatus() {
  return useQuery({
    queryKey: queryKeys.agentStatus,
    queryFn: async () => {
      const { data } = await api.get('/agent/status');
      return data;
    },
    staleTime: 2000,
  });
}

export function useSystemReset() {
  return useMutation({
    mutationFn: async () => {
      const { data } = await api.post('/system/reset');
      return data;
    },
    onSuccess: () => {
      // Invalidate all system-related queries
      queryClient.invalidateQueries({ queryKey: queryKeys.health });
      queryClient.invalidateQueries({ queryKey: queryKeys.agentStatus });
    },
  });
}
```

```typescript
// src/api/queries/devices.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';

export function useDevices() {
  return useQuery({
    queryKey: queryKeys.devices,
    queryFn: async () => {
      const { data } = await api.get('/devices');
      return data;
    },
  });
}

export function useScanDevice() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (ip: string) => {
      const { data } = await api.post(`/devices/scan/${ip}`);
      return data;
    },
    onSuccess: (data, ip) => {
      // Update single device in cache
      queryClient.setQueryData(queryKeys.device(ip), data);
      // Invalidate devices list
      queryClient.invalidateQueries({ queryKey: queryKeys.devices });
    },
  });
}
```

```typescript
// src/api/queries/sessions.ts
export function useSessionMetrics(sessionId: string | null) {
  return useQuery({
    queryKey: queryKeys.sessionMetrics(sessionId ?? ''),
    queryFn: async () => {
      const { data } = await api.get(`/sessions/${sessionId}/metrics`);
      return data;
    },
    enabled: !!sessionId,
    refetchInterval: 1000, // Poll every second during test
  });
}

export function useStartSession() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (config: SessionConfig) => {
      const { data } = await api.post('/sessions', config);
      return data;
    },
    onSuccess: (session) => {
      queryClient.setQueryData(queryKeys.session(session.id), session);
    },
  });
}

export function useStopSession() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (sessionId: string) => {
      const { data } = await api.post(`/sessions/${sessionId}/stop`);
      return data;
    },
    onSuccess: (_, sessionId) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.session(sessionId) });
    },
  });
}
```

### R5: Create Centralized Error Handler
```typescript
// src/api/errorHandler.ts
import { QueryClient } from '@tanstack/react-query';

export function createQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        onError: (error) => {
          console.error('Query error:', error);
          // Could integrate with toast notifications
        },
      },
      mutations: {
        onError: (error) => {
          console.error('Mutation error:', error);
          // Could integrate with toast notifications
        },
      },
    },
  });
}
```

### R6: Migrate Components

**Before (useSettings.ts):**
```typescript
const [interfaces, setInterfaces] = useState([]);
const [loading, setLoading] = useState(true);
const [error, setError] = useState(null);

useEffect(() => {
  const fetch = async () => {
    try {
      setLoading(true);
      const { data } = await api.get('/interfaces');
      setInterfaces(data);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  };
  fetch();
}, []);
```

**After:**
```typescript
const { data: interfaces, isLoading, error, refetch } = useInterfaces();
```

## API Hooks Index
```typescript
// src/api/queries/index.ts
export * from './health';
export * from './devices';
export * from './sessions';
export * from './profiles';
export * from './settings';
export * from './interfaces';
```

## Optimistic Updates Example
```typescript
export function useUpdateProfile() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, updates }: { id: string; updates: Partial<Profile> }) => {
      const { data } = await api.patch(`/profiles/${id}`, updates);
      return data;
    },
    onMutate: async ({ id, updates }) => {
      // Cancel any outgoing refetches
      await queryClient.cancelQueries({ queryKey: queryKeys.profile(id) });

      // Snapshot previous value
      const previous = queryClient.getQueryData(queryKeys.profile(id));

      // Optimistically update
      queryClient.setQueryData(queryKeys.profile(id), (old: Profile) => ({
        ...old,
        ...updates,
      }));

      return { previous };
    },
    onError: (err, { id }, context) => {
      // Rollback on error
      queryClient.setQueryData(queryKeys.profile(id), context?.previous);
    },
    onSettled: (_, __, { id }) => {
      // Refetch to ensure server state
      queryClient.invalidateQueries({ queryKey: queryKeys.profile(id) });
    },
  });
}
```

## Files to Create
| File | Purpose |
|------|---------|
| `src/providers/QueryProvider.tsx` | Query client provider |
| `src/api/queryKeys.ts` | Query key factory |
| `src/api/queries/health.ts` | Health queries |
| `src/api/queries/devices.ts` | Device queries |
| `src/api/queries/sessions.ts` | Session queries |
| `src/api/queries/profiles.ts` | Profile queries |
| `src/api/queries/settings.ts` | Settings queries |
| `src/api/queries/index.ts` | Exports |

## Files to Modify
| File | Changes |
|------|---------|
| `src/App.tsx` | Wrap with QueryProvider |
| `src/hooks/useSettings.ts` | Use query hooks |
| `src/pages/NetworkScan/index.tsx` | Use query hooks |
| `src/pages/LoadTest/index.tsx` | Use query hooks |
| `src/components/TestPage/hooks/useTestEngine.ts` | Use query hooks |

## Acceptance Criteria
- [ ] TanStack Query installed and configured
- [ ] QueryProvider wrapping app
- [ ] Query keys factory created
- [ ] All API calls migrated to query hooks
- [ ] Automatic caching working
- [ ] Request deduplication verified
- [ ] Error handling centralized
- [ ] React Query DevTools available in development
- [ ] No duplicate network requests

## Severity
**HIGH** - Architecture improvement
