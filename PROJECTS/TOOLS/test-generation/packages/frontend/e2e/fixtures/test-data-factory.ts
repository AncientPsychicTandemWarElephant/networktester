/**
 * Test Data Factory
 * Provides factory functions to create test data with realistic values
 */

import { generateTestId } from '../helpers/api';

export interface ComponentData {
  name: string;
  type: 'SYSTEM' | 'SUBSYSTEM' | 'ASSEMBLY' | 'PART';
  description?: string;
  parentId?: string | null;
  sortOrder?: number;
}

export interface CauseEffectData {
  type: 'FAILURE_MODE' | 'ROOT_CAUSE';
  name: string;
  description?: string;
  category5M?: 'MAN' | 'MACHINE' | 'MATERIAL' | 'METHOD' | 'MEASUREMENT';
  severity?: number;
  occurrence?: number;
  detection?: number;
}

export interface CauseEffectLinkData {
  componentId: string;
  causeEffectId: string;
  severity?: number;
  occurrence?: number;
  detection?: number;
}

export interface OperationalStoryData {
  title: string;
  description?: string;
}

export interface OperationalStepData {
  storyId: string;
  stepNumber: number;
  description: string;
  state?: string;
}

// ============================================================================
// Component Factories
// ============================================================================

export function createSystemData(overrides?: Partial<ComponentData>): ComponentData {
  return {
    name: `Test System ${generateTestId()}`,
    type: 'SYSTEM',
    description: 'Test system component for E2E testing',
    ...overrides,
  };
}

export function createSubsystemData(parentId?: string, overrides?: Partial<ComponentData>): ComponentData {
  return {
    name: `Test Subsystem ${generateTestId()}`,
    type: 'SUBSYSTEM',
    description: 'Test subsystem component for E2E testing',
    parentId: parentId || null,
    ...overrides,
  };
}

export function createAssemblyData(parentId?: string, overrides?: Partial<ComponentData>): ComponentData {
  return {
    name: `Test Assembly ${generateTestId()}`,
    type: 'ASSEMBLY',
    description: 'Test assembly component for E2E testing',
    parentId: parentId || null,
    ...overrides,
  };
}

export function createPartData(parentId?: string, overrides?: Partial<ComponentData>): ComponentData {
  return {
    name: `Test Part ${generateTestId()}`,
    type: 'PART',
    description: 'Test part component for E2E testing',
    parentId: parentId || null,
    ...overrides,
  };
}

// ============================================================================
// Cause & Effect Factories
// ============================================================================

export function createFailureModeData(overrides?: Partial<CauseEffectData>): CauseEffectData {
  return {
    type: 'FAILURE_MODE',
    name: `Test Failure Mode ${generateTestId()}`,
    description: 'Test failure mode for E2E testing',
    category5M: 'MACHINE',
    severity: 7,
    occurrence: 5,
    detection: 6,
    ...overrides,
  };
}

export function createRootCauseData(overrides?: Partial<CauseEffectData>): CauseEffectData {
  return {
    type: 'ROOT_CAUSE',
    name: `Test Root Cause ${generateTestId()}`,
    description: 'Test root cause for E2E testing',
    category5M: 'METHOD',
    severity: 6,
    occurrence: 4,
    detection: 5,
    ...overrides,
  };
}

// ============================================================================
// Link Factories
// ============================================================================

export function createLinkData(
  componentId: string,
  causeEffectId: string,
  overrides?: Partial<CauseEffectLinkData>
): CauseEffectLinkData {
  return {
    componentId,
    causeEffectId,
    severity: 8,
    occurrence: 6,
    detection: 7,
    ...overrides,
  };
}

// ============================================================================
// Operational Story Factories
// ============================================================================

export function createStoryData(overrides?: Partial<OperationalStoryData>): OperationalStoryData {
  return {
    title: `Test Story ${generateTestId()}`,
    description: 'Test operational story for E2E testing',
    ...overrides,
  };
}

export function createStepData(storyId: string, stepNumber: number, overrides?: Partial<OperationalStepData>): OperationalStepData {
  return {
    storyId,
    stepNumber,
    description: `Test step ${stepNumber} for E2E testing`,
    state: `STATE_${stepNumber}`,
    ...overrides,
  };
}

// ============================================================================
// Complex Test Scenarios
// ============================================================================

/**
 * Create a complete component hierarchy
 * Returns: { system, subsystem, assembly, part }
 */
export function createHierarchyData() {
  const systemId = generateTestId('system');
  const subsystemId = generateTestId('subsystem');
  const assemblyId = generateTestId('assembly');

  return {
    system: createSystemData({ name: `System ${systemId}` }),
    subsystem: createSubsystemData(systemId, { name: `Subsystem ${subsystemId}` }),
    assembly: createAssemblyData(subsystemId, { name: `Assembly ${assemblyId}` }),
    part: createPartData(assemblyId),
  };
}

/**
 * Create test data for FMEA analysis
 * Returns: { component, failureMode, rootCause, link }
 */
export function createFMEAData() {
  return {
    component: createSystemData(),
    failureMode: createFailureModeData({
      name: 'Motor Overheating',
      severity: 9,
      occurrence: 6,
      detection: 4,
    }),
    rootCause: createRootCauseData({
      name: 'Insufficient Cooling',
      severity: 8,
      occurrence: 7,
      detection: 5,
    }),
  };
}

/**
 * Create operational story with steps
 * Returns: { story, steps[] }
 */
export function createStoryWithStepsData(stepCount: number = 5) {
  const storyId = generateTestId('story');
  const story = createStoryData({
    title: `Story ${storyId}`,
  });

  const steps = Array.from({ length: stepCount }, (_, i) =>
    createStepData(storyId, i + 1, {
      description: `Step ${i + 1}: Perform action`,
      state: `STATE_${i + 1}`,
    })
  );

  return { story, steps };
}

/**
 * Create large dataset for performance testing
 */
export function createLargeDataset(componentCount: number = 100) {
  const components: ComponentData[] = [];

  // Create root components
  const rootCount = Math.ceil(componentCount / 10);
  for (let i = 0; i < rootCount; i++) {
    components.push(createSystemData({ name: `System ${i + 1}` }));
  }

  // Create child components
  const remainingCount = componentCount - rootCount;
  for (let i = 0; i < remainingCount; i++) {
    const parentIndex = Math.floor(Math.random() * rootCount);
    components.push(createSubsystemData(generateTestId(`system-${parentIndex}`)));
  }

  return components;
}

// ============================================================================
// State-Based Risk Assessment Data
// ============================================================================

export interface StateOverride {
  state: string;
  severity?: number;
  occurrence?: number;
  detection?: number;
}

export function createStateOverrideData(state: string, overrides?: Partial<StateOverride>): StateOverride {
  return {
    state,
    severity: 8,
    occurrence: 6,
    detection: 5,
    ...overrides,
  };
}

/**
 * Create failure mode with state overrides
 */
export function createStateBasedFailureData() {
  return {
    failureMode: createFailureModeData({
      name: 'Brake System Failure',
      severity: 9,
      occurrence: 3,
      detection: 2,
    }),
    stateOverrides: [
      createStateOverrideData('NORMAL_OPERATION', {
        severity: 6,
        occurrence: 2,
        detection: 3,
      }),
      createStateOverrideData('EMERGENCY_STOP', {
        severity: 10,
        occurrence: 8,
        detection: 1,
      }),
      createStateOverrideData('MAINTENANCE_MODE', {
        severity: 4,
        occurrence: 1,
        detection: 5,
      }),
    ],
  };
}

// ============================================================================
// Dashboard Test Data
// ============================================================================

/**
 * Create dataset for dashboard testing
 */
export function createDashboardData() {
  const components = [
    createSystemData({ name: 'Automotive System' }),
    createSubsystemData(null, { name: 'Brake System' }),
    createSubsystemData(null, { name: 'Engine System' }),
    createSubsystemData(null, { name: 'Electrical System' }),
  ];

  const failureModes = [
    createFailureModeData({ name: 'Brake Fluid Leak', severity: 10, occurrence: 7, detection: 3 }),
    createFailureModeData({ name: 'Engine Misfire', severity: 8, occurrence: 5, detection: 6 }),
    createFailureModeData({ name: 'Battery Drain', severity: 6, occurrence: 8, detection: 4 }),
    createFailureModeData({ name: 'Sensor Malfunction', severity: 7, occurrence: 6, detection: 5 }),
  ];

  const rootCauses = [
    createRootCauseData({ name: 'Worn Seals', severity: 9, occurrence: 6, detection: 4 }),
    createRootCauseData({ name: 'Contaminated Fuel', severity: 7, occurrence: 4, detection: 7 }),
    createRootCauseData({ name: 'Parasitic Draw', severity: 5, occurrence: 7, detection: 5 }),
  ];

  return { components, failureModes, rootCauses };
}

// ============================================================================
// Validation Helpers
// ============================================================================

/**
 * Validate RPN calculation
 */
export function validateRPN(severity: number, occurrence: number, detection: number): boolean {
  const rpn = severity * occurrence * detection;
  return rpn >= 1 && rpn <= 1000;
}

/**
 * Validate severity, occurrence, detection ranges (1-10)
 */
export function validateSOD(value: number): boolean {
  return value >= 1 && value <= 10;
}

/**
 * Generate random SOD values
 */
export function generateRandomSOD(): { severity: number; occurrence: number; detection: number } {
  return {
    severity: Math.floor(Math.random() * 10) + 1,
    occurrence: Math.floor(Math.random() * 10) + 1,
    detection: Math.floor(Math.random() * 10) + 1,
  };
}
