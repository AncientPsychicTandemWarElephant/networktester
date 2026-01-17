/**
 * API Helper Functions for E2E Tests
 * Provides utilities for test data setup and teardown via API calls
 */

const API_BASE_URL = 'http://localhost:8001';

export interface Component {
  id?: string;
  name: string;
  type: 'SYSTEM' | 'SUBSYSTEM' | 'ASSEMBLY' | 'PART';
  description?: string;
  parentId?: string | null;
  sortOrder?: number;
}

export interface CauseEffect {
  id?: string;
  type: 'FAILURE_MODE' | 'ROOT_CAUSE';
  name: string;
  description?: string;
  category5M?: 'MAN' | 'MACHINE' | 'MATERIAL' | 'METHOD' | 'MEASUREMENT';
  severity?: number;
  occurrence?: number;
  detection?: number;
  rpn?: number;
}

export interface CauseEffectLink {
  id?: string;
  componentId: string;
  causeEffectId: string;
  severity?: number;
  occurrence?: number;
  detection?: number;
}

export interface OperationalStory {
  id?: string;
  title: string;
  description?: string;
}

export interface OperationalStep {
  id?: string;
  storyId: string;
  stepNumber: number;
  description: string;
  state?: string;
}

/**
 * Generic API request helper
 */
async function apiRequest<T>(
  endpoint: string,
  method: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH' = 'GET',
  data?: any
): Promise<T> {
  const options: RequestInit = {
    method,
    headers: {
      'Content-Type': 'application/json',
    },
  };

  if (data && method !== 'GET') {
    options.body = JSON.stringify(data);
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, options);

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`API request failed: ${response.status} ${response.statusText} - ${errorText}`);
  }

  // Handle empty responses
  const text = await response.text();
  return text ? JSON.parse(text) : null;
}

// ============================================================================
// Component Operations
// ============================================================================

export async function createComponent(data: Component): Promise<Component> {
  return apiRequest<Component>('/api/components', 'POST', data);
}

export async function getComponent(id: string): Promise<Component> {
  return apiRequest<Component>(`/api/components/${id}`);
}

export async function updateComponent(id: string, data: Partial<Component>): Promise<Component> {
  return apiRequest<Component>(`/api/components/${id}`, 'PUT', data);
}

export async function deleteComponent(id: string): Promise<void> {
  return apiRequest<void>(`/api/components/${id}`, 'DELETE');
}

export async function getComponentHierarchy(id?: string): Promise<Component[]> {
  const endpoint = id ? `/api/components/hierarchy/${id}` : '/api/components/hierarchy';
  return apiRequest<Component[]>(endpoint);
}

export async function reorderComponents(parentId: string | null, componentIds: string[]): Promise<void> {
  return apiRequest<void>('/api/components/reorder', 'POST', { parentId, componentIds });
}

// ============================================================================
// Cause & Effect Operations
// ============================================================================

export async function createCauseEffect(data: CauseEffect): Promise<CauseEffect> {
  return apiRequest<CauseEffect>('/api/cause-effects', 'POST', data);
}

export async function getCauseEffect(id: string): Promise<CauseEffect> {
  return apiRequest<CauseEffect>(`/api/cause-effects/${id}`);
}

export async function updateCauseEffect(id: string, data: Partial<CauseEffect>): Promise<CauseEffect> {
  return apiRequest<CauseEffect>(`/api/cause-effects/${id}`, 'PUT', data);
}

export async function deleteCauseEffect(id: string): Promise<void> {
  return apiRequest<void>(`/api/cause-effects/${id}`, 'DELETE');
}

export async function listCauseEffects(type?: 'FAILURE_MODE' | 'ROOT_CAUSE'): Promise<CauseEffect[]> {
  const endpoint = type ? `/api/cause-effects?type=${type}` : '/api/cause-effects';
  return apiRequest<CauseEffect[]>(endpoint);
}

// ============================================================================
// Cause-Effect Link Operations
// ============================================================================

export async function createCauseEffectLink(data: CauseEffectLink): Promise<CauseEffectLink> {
  return apiRequest<CauseEffectLink>('/api/cause-effect-links', 'POST', data);
}

export async function getCauseEffectLink(id: string): Promise<CauseEffectLink> {
  return apiRequest<CauseEffectLink>(`/api/cause-effect-links/${id}`);
}

export async function updateCauseEffectLink(id: string, data: Partial<CauseEffectLink>): Promise<CauseEffectLink> {
  return apiRequest<CauseEffectLink>(`/api/cause-effect-links/${id}`, 'PUT', data);
}

export async function deleteCauseEffectLink(id: string): Promise<void> {
  return apiRequest<void>(`/api/cause-effect-links/${id}`, 'DELETE');
}

export async function getComponentLinks(componentId: string): Promise<CauseEffectLink[]> {
  return apiRequest<CauseEffectLink[]>(`/api/cause-effect-links/component/${componentId}`);
}

// ============================================================================
// Operational Story Operations
// ============================================================================

export async function createOperationalStory(data: OperationalStory): Promise<OperationalStory> {
  return apiRequest<OperationalStory>('/api/operational-stories', 'POST', data);
}

export async function getOperationalStory(id: string): Promise<OperationalStory> {
  return apiRequest<OperationalStory>(`/api/operational-stories/${id}`);
}

export async function updateOperationalStory(id: string, data: Partial<OperationalStory>): Promise<OperationalStory> {
  return apiRequest<OperationalStory>(`/api/operational-stories/${id}`, 'PUT', data);
}

export async function deleteOperationalStory(id: string): Promise<void> {
  return apiRequest<void>(`/api/operational-stories/${id}`, 'DELETE');
}

export async function listOperationalStories(): Promise<OperationalStory[]> {
  return apiRequest<OperationalStory[]>('/api/operational-stories');
}

// ============================================================================
// Operational Step Operations
// ============================================================================

export async function createOperationalStep(data: OperationalStep): Promise<OperationalStep> {
  return apiRequest<OperationalStep>('/api/operational-steps', 'POST', data);
}

export async function updateOperationalStep(id: string, data: Partial<OperationalStep>): Promise<OperationalStep> {
  return apiRequest<OperationalStep>(`/api/operational-steps/${id}`, 'PUT', data);
}

export async function deleteOperationalStep(id: string): Promise<void> {
  return apiRequest<void>(`/api/operational-steps/${id}`, 'DELETE');
}

export async function reorderSteps(storyId: string, stepIds: string[]): Promise<void> {
  return apiRequest<void>('/api/operational-steps/reorder', 'POST', { storyId, stepIds });
}

// ============================================================================
// Database Operations
// ============================================================================

export async function runSeedData(): Promise<void> {
  return apiRequest<void>('/api/seed', 'POST');
}

export async function resetDatabase(): Promise<void> {
  return apiRequest<void>('/api/reset-database', 'POST');
}

// ============================================================================
// Utility Functions
// ============================================================================

/**
 * Calculate RPN (Risk Priority Number)
 */
export function calculateRPN(severity: number, occurrence: number, detection: number): number {
  return severity * occurrence * detection;
}

/**
 * Generate unique test ID
 */
export function generateTestId(prefix: string = 'test'): string {
  return `${prefix}-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
}

/**
 * Wait for API response to settle
 */
export async function waitForApi(delayMs: number = 100): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, delayMs));
}

/**
 * Cleanup test data by deleting all components (cascade will handle the rest)
 */
export async function cleanupTestData(): Promise<void> {
  try {
    const components = await apiRequest<Component[]>('/api/components');

    // Delete root components only (cascade will delete children)
    const rootComponents = components.filter(c => !c.parentId);

    for (const component of rootComponents) {
      if (component.id) {
        await deleteComponent(component.id);
      }
    }

    // Clean up orphaned cause effects
    const causeEffects = await listCauseEffects();
    for (const ce of causeEffects) {
      if (ce.id) {
        await deleteCauseEffect(ce.id);
      }
    }

    // Clean up operational stories
    const stories = await listOperationalStories();
    for (const story of stories) {
      if (story.id) {
        await deleteOperationalStory(story.id);
      }
    }
  } catch (error) {
    console.warn('Cleanup warning:', error);
    // Don't throw - cleanup is best effort
  }
}
