# FMEASTUDIO Implementation Patterns

**Purpose**: Code examples and patterns from existing codebase for consistent implementation
**Last Updated**: 2025-11-07
**Audience**: Developers implementing new features

---

## 🔗 Using API Contracts (CRITICAL)

**⚠️ ALL agents MUST implement features according to API contracts.**

### Contract-Driven Development Workflow

1. **Read the contract** for your feature (e.g., `system-states-api-contract.md`)
2. **Import types** from `@fmeastudio/shared` package (defined in `shared-types-contract.md`)
3. **Implement exactly** as specified in the contract
4. **Follow error handling** from `error-handling-contract.md`

### Example: Implementing System States Endpoint

**Step 1**: Read the contract
```markdown
# From: CONTRACTS/system-states-api-contract.md

POST /api/system-states
Body: CreateSystemStateRequest
Response (201): { success: true, data: SystemStateResponse }
Response (422): { success: false, error: string, details: {...} }
```

**Step 2**: Import shared types (backend)
```typescript
// packages/backend/src/services/SystemStatesService.ts

import { PrismaClient } from '@prisma/client';
import type {
  CreateSystemStateRequest,
  SystemStateResponse,
  ApiResponse,
  ApiError
} from '@fmeastudio/shared';  // ← Import from shared package

export class SystemStatesService {
  constructor(private prisma: PrismaClient) {}

  async create(data: CreateSystemStateRequest): Promise<SystemStateResponse> {
    // Implementation follows contract exactly
  }
}
```

**Step 3**: Import shared types (frontend)
```typescript
// packages/frontend/src/hooks/useSystemStates.ts

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/api/apiClient';
import type {
  CreateSystemStateRequest,
  SystemStateResponse,
  ApiResponse
} from '@fmeastudio/shared';  // ← Same types on frontend

export function useCreateSystemState() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: CreateSystemStateRequest) => {
      const { data: response } = await apiClient.post<ApiResponse<SystemStateResponse>>(
        '/api/system-states',
        data
      );
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['systemStates'] });
    }
  });
}
```

**Step 4**: Follow error handling contract
```typescript
// packages/backend/src/routes/system-states.routes.ts

import { Request, Response } from 'express';
import type { ApiResponse, ApiError } from '@fmeastudio/shared';

router.post('/system-states', async (req: Request, res: Response) => {
  try {
    const state = await systemStatesService.create(req.body);

    // ✅ Success response follows contract
    res.status(201).json({
      success: true,
      data: state
    } as ApiResponse<SystemStateResponse>);

  } catch (error) {
    // ✅ Error response follows contract
    if (error.name === 'ValidationError') {
      res.status(422).json({
        success: false,
        error: 'Validation failed',
        details: error.details
      } as ApiError);
    }
  }
});
```

### Contract References by Feature

| Feature | Agent | Contract File |
|---------|-------|---------------|
| System States | Agent-1-States | `system-states-api-contract.md` |
| Cause & Effect | Agent-3-Risk | `cause-effect-api-contract.md` |
| User Stories | Agent-5-Stories | `user-stories-api-contract.md` |
| Dashboard | Agent-6-Dashboard | `risk-assessment-api-contract.md` |
| Visualizations | Agent-7-Viz-P1 | `visualizations-api-contract.md` |

**Location**: `/home/nicktrevean/PROJECTS/FMEASTUDIO/CONTRACTS/`

---

## 📁 Project Structure

```
FMEASTUDIO/
├── packages/
│   ├── backend/
│   │   ├── src/
│   │   │   ├── index.ts                      # Main server entry point
│   │   │   ├── routes/                       # API route handlers
│   │   │   │   ├── *.routes.ts               # Express router files
│   │   │   ├── services/                     # Business logic layer
│   │   │   │   ├── *.service.ts              # Service classes
│   │   │   ├── middleware/                   # Express middleware
│   │   │   │   ├── errorHandler.ts
│   │   │   │   ├── validation.ts
│   │   │   ├── utils/                        # Utility functions
│   │   │   └── validators/                   # Validation schemas
│   │   └── prisma/
│   │       └── schema.prisma                 # Database schema
│   ├── frontend/
│   │   ├── src/
│   │   │   ├── App.tsx                       # Main app component
│   │   │   ├── api/                          # API client
│   │   │   │   └── client.ts                 # Axios instance
│   │   │   ├── pages/                        # Route pages
│   │   │   ├── components/                   # Reusable components
│   │   │   ├── hooks/                        # Custom React hooks
│   │   │   ├── constants/                    # Frontend constants
│   │   │   └── utils/                        # Frontend utilities
│   │   └── vite.config.ts
│   └── shared/
│       └── src/
│           ├── types/                        # Shared TypeScript types
│           ├── constants/                    # Shared constants
│           └── index.ts                      # Package exports
```

---

## 🔧 Backend Patterns

### 1. Service Layer Pattern

**Location**: `/packages/backend/src/services/ComponentsService.ts` (example)

```typescript
// Service class structure
import { PrismaClient } from '@prisma/client';

export class ComponentsService {
  private prisma: PrismaClient;

  constructor(prisma: PrismaClient) {
    this.prisma = prisma;
  }

  // Example: Get all components
  async findAll(filters?: { includeDeleted?: boolean }) {
    return this.prisma.component.findMany({
      where: {
        deletedAt: filters?.includeDeleted ? undefined : null
      },
      orderBy: { componentName: 'asc' }
    });
  }

  // Example: Get single component
  async findById(id: string) {
    const component = await this.prisma.component.findUnique({
      where: { id }
    });

    if (!component) {
      throw new Error(`Component with id ${id} not found`);
    }

    return component;
  }

  // Example: Create with validation
  async create(data: { componentName: string; description?: string; parentId?: string }) {
    // Check for duplicate name
    const existing = await this.prisma.component.findFirst({
      where: {
        componentName: { equals: data.componentName, mode: 'insensitive' },
        deletedAt: null
      }
    });

    if (existing) {
      throw new Error(`Component '${data.componentName}' already exists`);
    }

    return this.prisma.component.create({ data });
  }

  // Example: Update
  async update(id: string, data: Partial<{ componentName: string; description: string }>) {
    await this.findById(id); // Verify exists

    return this.prisma.component.update({
      where: { id },
      data
    });
  }

  // Example: Soft delete
  async delete(id: string, force: boolean = false) {
    await this.findById(id); // Verify exists

    if (force) {
      return this.prisma.component.delete({ where: { id } });
    }

    return this.prisma.component.update({
      where: { id },
      data: { deletedAt: new Date() }
    });
  }
}

// Singleton instance
const prisma = new PrismaClient();
export const componentsService = new ComponentsService(prisma);
```

**Pattern Summary**:
- Service class takes PrismaClient in constructor
- Methods throw errors (handled by route/middleware layer)
- Soft delete pattern: Update `deletedAt` timestamp
- Case-insensitive uniqueness checks using `mode: 'insensitive'`
- Export singleton instance at bottom of file

---

### 2. Route Handler Pattern

**Location**: `/packages/backend/src/routes/components.routes.ts` (example)

```typescript
import { Router, Request, Response } from 'express';
import { componentsService } from '../services/ComponentsService';

const router = Router();

// GET /api/components
router.get('/', async (req: Request, res: Response) => {
  try {
    const includeDeleted = req.query.includeDeleted === 'true';
    const components = await componentsService.findAll({ includeDeleted });

    res.json({
      success: true,
      data: components
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: error instanceof Error ? error.message : 'Unknown error'
    });
  }
});

// GET /api/components/:id
router.get('/:id', async (req: Request, res: Response) => {
  try {
    const component = await componentsService.findById(req.params.id);

    res.json({
      success: true,
      data: component
    });
  } catch (error) {
    const status = error.message.includes('not found') ? 404 : 500;
    res.status(status).json({
      success: false,
      error: error instanceof Error ? error.message : 'Unknown error'
    });
  }
});

// POST /api/components
router.post('/', async (req: Request, res: Response) => {
  try {
    const component = await componentsService.create(req.body);

    res.status(201).json({
      success: true,
      data: component
    });
  } catch (error) {
    const status = error.message.includes('already exists') ? 409 : 500;
    res.status(status).json({
      success: false,
      error: error instanceof Error ? error.message : 'Unknown error'
    });
  }
});

// PUT /api/components/:id
router.put('/:id', async (req: Request, res: Response) => {
  try {
    const component = await componentsService.update(req.params.id, req.body);

    res.json({
      success: true,
      data: component
    });
  } catch (error) {
    const status = error.message.includes('not found') ? 404 : 500;
    res.status(status).json({
      success: false,
      error: error instanceof Error ? error.message : 'Unknown error'
    });
  }
});

// DELETE /api/components/:id
router.delete('/:id', async (req: Request, res: Response) => {
  try {
    const force = req.query.force === 'true';
    await componentsService.delete(req.params.id, force);

    res.status(204).send();
  } catch (error) {
    const status = error.message.includes('not found') ? 404 : 500;
    res.status(status).json({
      success: false,
      error: error instanceof Error ? error.message : 'Unknown error'
    });
  }
});

export default router;
```

**Pattern Summary**:
- Standard Express Router with async handlers
- Try-catch in every route handler
- Consistent response format: `{ success: boolean, data?: any, error?: string }`
- HTTP status codes: 200 OK, 201 Created, 204 No Content, 404 Not Found, 409 Conflict, 500 Server Error
- Query params for filters: `?includeDeleted=true`, `?force=true`
- Error message parsing for appropriate status codes

---

### 3. Route Registration

**Location**: `/packages/backend/src/index.ts`

```typescript
import express from 'express';
import cors from 'cors';
import componentsRouter from './routes/components.routes';
import causeEffectRouter from './routes/causeEffect.routes';
// ... import other routers

const app = express();

// Middleware
app.use(cors());
app.use(express.json());

// Route registration
app.use('/api/components', componentsRouter);
app.use('/api/cause-effect', causeEffectRouter);
// Add new routes here:
// app.use('/api/system-states', systemStatesRouter);
// app.use('/api/analytics', analyticsRouter);

// Error handler (should be last)
app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).json({
    success: false,
    error: 'Internal server error'
  });
});

const PORT = process.env.PORT || 8001;
app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
```

**Pattern**: Import router → `app.use('/api/[resource]', router)`

---

## ⚛️ Frontend Patterns

### 1. API Client Pattern

**Location**: `/packages/frontend/src/api/client.ts`

```typescript
import axios from 'axios';

// Auto-detect backend URL
const getBaseURL = () => {
  const hostname = window.location.hostname;
  if (hostname === 'localhost' || hostname === '127.0.0.1') {
    return 'http://localhost:8001/api';
  }
  // Network mode: Use backend on same host different port
  return `http://${hostname}:8001/api`;
};

export const apiClient = axios.create({
  baseURL: getBaseURL(),
  headers: {
    'Content-Type': 'application/json'
  },
  timeout: 10000
});

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      console.error('API Error:', error.response.data);
    } else if (error.request) {
      console.error('Network Error:', error.message);
    }
    return Promise.reject(error);
  }
);
```

**Usage in API modules**:

```typescript
// /packages/frontend/src/api/components.api.ts
import { apiClient } from './client';
import { Component } from '@fmeastudio/shared';

export const componentsApi = {
  async getAll(includeDeleted = false): Promise<Component[]> {
    const response = await apiClient.get('/components', {
      params: { includeDeleted }
    });
    return response.data.data;
  },

  async getById(id: string): Promise<Component> {
    const response = await apiClient.get(`/components/${id}`);
    return response.data.data;
  },

  async create(data: Partial<Component>): Promise<Component> {
    const response = await apiClient.post('/components', data);
    return response.data.data;
  },

  async update(id: string, data: Partial<Component>): Promise<Component> {
    const response = await apiClient.put(`/components/${id}`, data);
    return response.data.data;
  },

  async delete(id: string, force = false): Promise<void> {
    await apiClient.delete(`/components/${id}`, {
      params: { force }
    });
  }
};
```

---

### 2. React Query Hook Pattern

**Location**: `/packages/frontend/src/hooks/useComponents.ts`

```typescript
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { componentsApi } from '../api/components.api';
import { Component } from '@fmeastudio/shared';

// Query key factory
export const componentKeys = {
  all: ['components'] as const,
  lists: () => [...componentKeys.all, 'list'] as const,
  list: (filters: { includeDeleted?: boolean }) =>
    [...componentKeys.lists(), filters] as const,
  details: () => [...componentKeys.all, 'detail'] as const,
  detail: (id: string) => [...componentKeys.details(), id] as const,
};

// Fetch all components
export function useComponents(filters: { includeDeleted?: boolean } = {}) {
  return useQuery({
    queryKey: componentKeys.list(filters),
    queryFn: () => componentsApi.getAll(filters.includeDeleted),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

// Fetch single component
export function useComponent(id: string) {
  return useQuery({
    queryKey: componentKeys.detail(id),
    queryFn: () => componentsApi.getById(id),
    enabled: !!id,
  });
}

// Create component mutation
export function useCreateComponent() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: Partial<Component>) => componentsApi.create(data),
    onSuccess: () => {
      // Invalidate and refetch
      queryClient.invalidateQueries({ queryKey: componentKeys.lists() });
    },
  });
}

// Update component mutation
export function useUpdateComponent() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Component> }) =>
      componentsApi.update(id, data),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: componentKeys.detail(variables.id) });
      queryClient.invalidateQueries({ queryKey: componentKeys.lists() });
    },
  });
}

// Delete component mutation
export function useDeleteComponent() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, force }: { id: string; force?: boolean }) =>
      componentsApi.delete(id, force),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: componentKeys.lists() });
    },
  });
}
```

**Pattern Summary**:
- Query key factory for consistent cache keys
- Separate hooks for queries (get) and mutations (create/update/delete)
- Automatic cache invalidation on mutations
- `enabled` flag for conditional queries
- `staleTime` to reduce refetches

---

### 3. Page Component Pattern

**Location**: `/packages/frontend/src/pages/CauseEffectPage.tsx` (example)

```tsx
import React, { useState } from 'react';
import { useComponents } from '../hooks/useComponents';
import './CauseEffectPage.css';

export const CauseEffectPage: React.FC = () => {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const { data: components, isLoading, error } = useComponents();

  if (isLoading) {
    return <div className="loading">Loading...</div>;
  }

  if (error) {
    return <div className="error">Error: {error.message}</div>;
  }

  return (
    <div className="page-container">
      <header className="page-header">
        <h1>Cause & Effect Analysis</h1>
      </header>

      <div className="page-content">
        {/* Split view: List + Detail */}
        <div className="list-section">
          {components?.map(component => (
            <div
              key={component.id}
              className={`list-item ${selectedId === component.id ? 'selected' : ''}`}
              onClick={() => setSelectedId(component.id)}
            >
              {component.componentName}
            </div>
          ))}
        </div>

        <div className="detail-section">
          {selectedId ? (
            <div>Detail view for {selectedId}</div>
          ) : (
            <div className="empty-state">Select an item to view details</div>
          )}
        </div>
      </div>
    </div>
  );
};
```

**CSS Pattern** (`CauseEffectPage.css`):
```css
.page-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.page-header {
  padding: 1rem 2rem;
  border-bottom: 1px solid #e0e0e0;
}

.page-content {
  flex: 1;
  display: grid;
  grid-template-columns: 300px 1fr;
  overflow: hidden;
}

.list-section {
  border-right: 1px solid #e0e0e0;
  overflow-y: auto;
}

.detail-section {
  padding: 2rem;
  overflow-y: auto;
}

.list-item {
  padding: 0.75rem 1rem;
  cursor: pointer;
  border-bottom: 1px solid #f0f0f0;
}

.list-item:hover {
  background-color: #f5f5f5;
}

.list-item.selected {
  background-color: #1976d2;
  color: white;
}
```

---

### 4. App Routing Pattern

**Location**: `/packages/frontend/src/App.tsx`

```tsx
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Navigation } from './components/Navigation';
import { CauseEffectPage } from './pages/CauseEffectPage';
import { ComponentHierarchyPage } from './pages/ComponentHierarchyPage';
// Import other pages...

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="app">
          <Navigation />
          <main className="app-main">
            <Routes>
              <Route path="/" element={<CauseEffectPage />} />
              <Route path="/components" element={<ComponentHierarchyPage />} />
              {/* Add new routes here */}
              <Route path="*" element={<div>404 Not Found</div>} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
```

---

## 🧪 Testing Patterns

### Backend Service Test

```typescript
// packages/backend/src/services/__tests__/ComponentsService.test.ts
import { PrismaClient } from '@prisma/client';
import { ComponentsService } from '../ComponentsService';

const prisma = new PrismaClient();
const service = new ComponentsService(prisma);

describe('ComponentsService', () => {
  beforeAll(async () => {
    // Setup test database
  });

  afterAll(async () => {
    await prisma.$disconnect();
  });

  it('should create component', async () => {
    const data = {
      componentName: 'Test Component',
      description: 'Test description'
    };

    const component = await service.create(data);

    expect(component.componentName).toBe(data.componentName);
    expect(component.id).toBeDefined();
  });

  it('should throw error for duplicate name', async () => {
    const data = { componentName: 'Duplicate' };

    await service.create(data);

    await expect(service.create(data)).rejects.toThrow('already exists');
  });
});
```

---

## 📚 Shared Types Pattern

**Location**: `/packages/shared/src/types/component.types.ts`

```typescript
export interface Component {
  id: string;
  componentName: string;
  description?: string;
  parentId?: string;
  createdAt: Date;
  updatedAt: Date;
  deletedAt?: Date;
}

export interface CreateComponentInput {
  componentName: string;
  description?: string;
  parentId?: string;
}

export interface UpdateComponentInput {
  componentName?: string;
  description?: string;
}
```

**Export from shared package** (`/packages/shared/src/index.ts`):
```typescript
export * from './types/component.types';
export * from './types/causeEffect.types';
// ... other exports
```

---

## 🎯 Quick Reference Checklist

When implementing a new feature:

- [ ] Create service class in `/packages/backend/src/services/[Feature]Service.ts`
- [ ] Create route handler in `/packages/backend/src/routes/[feature].routes.ts`
- [ ] Register route in `/packages/backend/src/index.ts`
- [ ] Create API module in `/packages/frontend/src/api/[feature].api.ts`
- [ ] Create React Query hooks in `/packages/frontend/src/hooks/use[Feature].ts`
- [ ] Create page component in `/packages/frontend/src/pages/[Feature]Page.tsx`
- [ ] Add route to `/packages/frontend/src/App.tsx`
- [ ] Create shared types in `/packages/shared/src/types/[feature].types.ts`
- [ ] Export types from `/packages/shared/src/index.ts`
- [ ] Write tests in `__tests__/` subdirectories

---

## 🔗 See Also

- [SCHEMA_MAPPING.md](./SCHEMA_MAPPING.md) - Database schema reference
- [SHARED_TECHNICAL_DECISIONS.md](./SHARED_TECHNICAL_DECISIONS.md) - RPN calculations and standards
- [MISSING_SCHEMA_TABLES.prisma](./MISSING_SCHEMA_TABLES.prisma) - New table definitions
