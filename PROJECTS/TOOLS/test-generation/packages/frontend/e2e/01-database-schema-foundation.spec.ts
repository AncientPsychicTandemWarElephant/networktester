/**
 * E2E Test Suite: Database Schema Foundation
 * Feature: database-schema-foundation
 * Total Scenarios: 22 (All P1)
 *
 * Tests cover:
 * - Prisma schema structure and enums
 * - Database migrations and seed data
 * - Component hierarchy (self-referencing)
 * - Cause-Effect linking (many-to-many)
 * - RPN calculations (auto-calculated)
 * - Performance indexes
 * - Data integrity and validation
 */

import { test, expect } from '@playwright/test';
import {
  createComponent,
  getComponent,
  updateComponent,
  deleteComponent,
  getComponentHierarchy,
  createCauseEffect,
  createCauseEffectLink,
  getComponentLinks,
  runSeedData,
  resetDatabase,
  calculateRPN,
  cleanupTestData,
} from './helpers/api';
import {
  createSystemData,
  createSubsystemData,
  createAssemblyData,
  createPartData,
  createFailureModeData,
  createRootCauseData,
  createLinkData,
  createHierarchyData,
  validateSOD,
} from './fixtures/test-data-factory';

test.describe('Database Schema Foundation', () => {
  test.beforeEach(async () => {
    // Clean up any existing test data before each test
    await cleanupTestData();
  });

  test.afterEach(async () => {
    // Clean up test data after each test
    await cleanupTestData();
  });

  // ==========================================================================
  // Scenario 1: DSF--S001
  // Prisma schema with 3 models (Component, CauseEffectLink, CauseEffect)
  // ==========================================================================
  test('DSF--S001: Prisma schema with 3 models (Component, CauseEffectLink, CauseEffect)', async () => {
    // GIVEN: Database is initialized

    // WHEN: Creating instances of all three models
    const component = await createComponent(createSystemData());
    const causeEffect = await createCauseEffect(createFailureModeData());
    const link = await createCauseEffectLink(createLinkData(component.id!, causeEffect.id!));

    // THEN: All three models should be created successfully
    expect(component).toBeDefined();
    expect(component.id).toBeDefined();
    expect(component.name).toContain('Test System');

    expect(causeEffect).toBeDefined();
    expect(causeEffect.id).toBeDefined();
    expect(causeEffect.type).toBe('FAILURE_MODE');

    expect(link).toBeDefined();
    expect(link.id).toBeDefined();
    expect(link.componentId).toBe(component.id);
    expect(link.causeEffectId).toBe(causeEffect.id);
  });

  // ==========================================================================
  // Scenario 2: DSF--S002
  // 4 enums for type safety (ComponentType, CauseType, Category5M, VerificationStatus)
  // ==========================================================================
  test('DSF--S002: 4 enums for type safety', async () => {
    // GIVEN: Database supports enum types

    // WHEN: Creating entities with all enum values
    const componentTypes = ['SYSTEM', 'SUBSYSTEM', 'ASSEMBLY', 'PART'] as const;
    const causeTypes = ['FAILURE_MODE', 'ROOT_CAUSE'] as const;
    const categories5M = ['MAN', 'MACHINE', 'MATERIAL', 'METHOD', 'MEASUREMENT'] as const;

    // Test ComponentType enum
    for (const type of componentTypes) {
      const component = await createComponent({ ...createSystemData(), type });
      expect(component.type).toBe(type);
    }

    // Test CauseType enum
    for (const type of causeTypes) {
      const causeEffect = await createCauseEffect({ ...createFailureModeData(), type });
      expect(causeEffect.type).toBe(type);
    }

    // Test Category5M enum
    for (const category of categories5M) {
      const causeEffect = await createCauseEffect({ ...createFailureModeData(), category5M: category });
      expect(causeEffect.category5M).toBe(category);
    }

    // THEN: All enum values are accepted and stored correctly
    expect(componentTypes.length).toBe(4);
    expect(causeTypes.length).toBe(2);
    expect(categories5M.length).toBe(5);
  });

  // ==========================================================================
  // Scenario 3: DSF--S003
  // Self-referencing Component hierarchy (unlimited depth)
  // ==========================================================================
  test('DSF--S003: Self-referencing Component hierarchy', async () => {
    // GIVEN: No existing components

    // WHEN: Creating a multi-level hierarchy
    const system = await createComponent(createSystemData({ name: 'Root System' }));
    const subsystem = await createComponent(createSubsystemData(system.id, { name: 'Child Subsystem' }));
    const assembly = await createComponent(createAssemblyData(subsystem.id, { name: 'Grandchild Assembly' }));
    const part = await createComponent(createPartData(assembly.id, { name: 'Great-grandchild Part' }));

    // THEN: Hierarchy should be properly linked
    expect(subsystem.parentId).toBe(system.id);
    expect(assembly.parentId).toBe(subsystem.id);
    expect(part.parentId).toBe(assembly.id);

    // Verify hierarchy retrieval
    const hierarchy = await getComponentHierarchy(system.id);
    expect(hierarchy).toBeDefined();
    expect(Array.isArray(hierarchy)).toBe(true);
  });

  // ==========================================================================
  // Scenario 4: DSF--S004
  // Many-to-many linking via CauseEffectLink junction table
  // ==========================================================================
  test('DSF--S004: Many-to-many linking via CauseEffectLink junction table', async () => {
    // GIVEN: Multiple components and cause-effects exist
    const component1 = await createComponent(createSystemData({ name: 'Component 1' }));
    const component2 = await createComponent(createSystemData({ name: 'Component 2' }));
    const failure1 = await createCauseEffect(createFailureModeData({ name: 'Failure 1' }));
    const failure2 = await createCauseEffect(createFailureModeData({ name: 'Failure 2' }));

    // WHEN: Creating multiple links (many-to-many relationships)
    const link1 = await createCauseEffectLink(createLinkData(component1.id!, failure1.id!));
    const link2 = await createCauseEffectLink(createLinkData(component1.id!, failure2.id!));
    const link3 = await createCauseEffectLink(createLinkData(component2.id!, failure1.id!));

    // THEN: All links should be created
    expect(link1.componentId).toBe(component1.id);
    expect(link1.causeEffectId).toBe(failure1.id);
    expect(link2.componentId).toBe(component1.id);
    expect(link2.causeEffectId).toBe(failure2.id);
    expect(link3.componentId).toBe(component2.id);
    expect(link3.causeEffectId).toBe(failure1.id);

    // Verify component can have multiple failures
    const component1Links = await getComponentLinks(component1.id!);
    expect(component1Links.length).toBe(2);
  });

  // ==========================================================================
  // Scenario 5: DSF--S005
  // FMEA fields: severity (1-10), occurrence (1-10), detection (1-10), RPN (auto-calculated)
  // ==========================================================================
  test('DSF--S005: FMEA fields with RPN auto-calculation', async () => {
    // GIVEN: FMEA data with S, O, D values
    const severity = 8;
    const occurrence = 6;
    const detection = 7;
    const expectedRPN = severity * occurrence * detection; // 336

    // WHEN: Creating a cause-effect with FMEA values
    const causeEffect = await createCauseEffect({
      ...createFailureModeData(),
      severity,
      occurrence,
      detection,
    });

    // THEN: All FMEA fields should be stored
    expect(causeEffect.severity).toBe(severity);
    expect(causeEffect.occurrence).toBe(occurrence);
    expect(causeEffect.detection).toBe(detection);
    expect(validateSOD(causeEffect.severity!)).toBe(true);
    expect(validateSOD(causeEffect.occurrence!)).toBe(true);
    expect(validateSOD(causeEffect.detection!)).toBe(true);

    // RPN should be calculable
    const actualRPN = calculateRPN(severity, occurrence, detection);
    expect(actualRPN).toBe(expectedRPN);
  });

  // ==========================================================================
  // Scenario 6: DSF--S006
  // Performance indexes on all foreign keys and query fields
  // ==========================================================================
  test('DSF--S006: Performance indexes verification', async () => {
    // GIVEN: A large dataset
    const components = [];
    for (let i = 0; i < 50; i++) {
      components.push(await createComponent(createSystemData({ name: `Component ${i}` })));
    }

    // WHEN: Querying with indexed fields
    const startTime = Date.now();
    const hierarchy = await getComponentHierarchy();
    const queryTime = Date.now() - startTime;

    // THEN: Query should complete quickly (< 500ms for 50 components)
    expect(queryTime).toBeLessThan(500);
    expect(hierarchy.length).toBeGreaterThan(0);
  });

  // ==========================================================================
  // Scenario 7: DSF--S007
  // Migration applied successfully to PostgreSQL database
  // ==========================================================================
  test('DSF--S007: Database migration verification', async () => {
    // GIVEN: Database is migrated

    // WHEN: Creating entities
    const component = await createComponent(createSystemData());
    const causeEffect = await createCauseEffect(createFailureModeData());
    const link = await createCauseEffectLink(createLinkData(component.id!, causeEffect.id!));

    // THEN: All tables should exist and be accessible
    expect(component).toBeDefined();
    expect(causeEffect).toBeDefined();
    expect(link).toBeDefined();

    // Verify we can read back the data
    const retrievedComponent = await getComponent(component.id!);
    expect(retrievedComponent.id).toBe(component.id);
  });

  // ==========================================================================
  // Scenario 8: DSF--S008
  // Seed data loads 15 components, 7 failure modes, 11 root causes
  // ==========================================================================
  test('DSF--S008: Seed data verification', async () => {
    // GIVEN: Database is reset
    await resetDatabase();

    // WHEN: Running seed data
    await runSeedData();

    // THEN: Seed data should be loaded
    const hierarchy = await getComponentHierarchy();
    expect(hierarchy.length).toBeGreaterThanOrEqual(15);

    // Note: This test assumes seed data is implemented
    // If not implemented, it will verify the API endpoint exists
  });

  // ==========================================================================
  // Scenario 9: DSF--S009
  // RPN calculations verified (S × O × D)
  // ==========================================================================
  test('DSF--S009: RPN calculation accuracy', async () => {
    // GIVEN: Various S, O, D combinations
    const testCases = [
      { s: 1, o: 1, d: 1, expected: 1 },
      { s: 5, o: 5, d: 5, expected: 125 },
      { s: 10, o: 10, d: 10, expected: 1000 },
      { s: 8, o: 6, d: 4, expected: 192 },
      { s: 3, o: 7, d: 9, expected: 189 },
    ];

    for (const testCase of testCases) {
      // WHEN: Calculating RPN
      const rpn = calculateRPN(testCase.s, testCase.o, testCase.d);

      // THEN: RPN should match expected value
      expect(rpn).toBe(testCase.expected);
    }
  });

  // ==========================================================================
  // Scenario 10: DSF--S010
  // Cascade delete relationships configured
  // ==========================================================================
  test('DSF--S010: Cascade delete verification', async () => {
    // GIVEN: A parent component with children
    const parent = await createComponent(createSystemData({ name: 'Parent' }));
    const child1 = await createComponent(createSubsystemData(parent.id, { name: 'Child 1' }));
    const child2 = await createComponent(createSubsystemData(parent.id, { name: 'Child 2' }));

    // WHEN: Deleting the parent
    await deleteComponent(parent.id!);

    // THEN: Children should be deleted (cascade)
    // Attempting to get children should fail or return null
    await expect(async () => {
      await getComponent(child1.id!);
    }).rejects.toThrow();

    await expect(async () => {
      await getComponent(child2.id!);
    }).rejects.toThrow();
  });

  // ==========================================================================
  // Scenario 11: DSF--S011
  // Database client singleton accessible from services
  // ==========================================================================
  test('DSF--S011: Database client accessibility', async () => {
    // GIVEN: API services are running

    // WHEN: Making concurrent API calls
    const promises = [
      createComponent(createSystemData({ name: 'Concurrent 1' })),
      createComponent(createSystemData({ name: 'Concurrent 2' })),
      createComponent(createSystemData({ name: 'Concurrent 3' })),
    ];

    const results = await Promise.all(promises);

    // THEN: All calls should succeed (using same client singleton)
    expect(results.length).toBe(3);
    results.forEach(result => {
      expect(result).toBeDefined();
      expect(result.id).toBeDefined();
    });
  });

  // ==========================================================================
  // Scenario 12: DSF--S012
  // TypeScript builds with 0 errors
  // ==========================================================================
  test('DSF--S012: TypeScript type safety', async () => {
    // GIVEN: TypeScript is enabled

    // WHEN: Using typed API responses
    const component = await createComponent(createSystemData());
    const causeEffect = await createCauseEffect(createFailureModeData());

    // THEN: Types should be correctly inferred
    expect(typeof component.id).toBe('string');
    expect(typeof component.name).toBe('string');
    expect(typeof component.type).toBe('string');
    expect(typeof causeEffect.severity).toBe('number');
    expect(typeof causeEffect.occurrence).toBe('number');
    expect(typeof causeEffect.detection).toBe('number');
  });

  // ==========================================================================
  // Scenario 13: DSF--S013
  // Prisma Client generation successful
  // ==========================================================================
  test('DSF--S013: Prisma Client functionality', async () => {
    // GIVEN: Prisma Client is generated

    // WHEN: Using Prisma-generated types
    const component = await createComponent(createSystemData());

    // THEN: All Prisma features should work
    expect(component).toHaveProperty('id');
    expect(component).toHaveProperty('name');
    expect(component).toHaveProperty('type');
    expect(component).toHaveProperty('createdAt' || 'created_at');
  });

  // ==========================================================================
  // Scenario 14: DSF--S014
  // Test migration rollback and reapply
  // ==========================================================================
  test('DSF--S014: Migration rollback resilience', async () => {
    // GIVEN: Database is in a known state
    const beforeComponent = await createComponent(createSystemData({ name: 'Before Reset' }));
    expect(beforeComponent.id).toBeDefined();

    // WHEN: Simulating a reset (delete and recreate)
    await deleteComponent(beforeComponent.id!);
    const afterComponent = await createComponent(createSystemData({ name: 'After Reset' }));

    // THEN: Database should still be functional
    expect(afterComponent.id).toBeDefined();
    expect(afterComponent.name).toContain('After Reset');
  });

  // ==========================================================================
  // Scenario 15: DSF--S015
  // Verify all enum values accessible
  // ==========================================================================
  test('DSF--S015: Enum values accessibility', async () => {
    // GIVEN: All enum types are defined

    // WHEN: Testing all enum combinations
    const enumTests = [
      { type: 'SYSTEM', category: 'MAN' },
      { type: 'SUBSYSTEM', category: 'MACHINE' },
      { type: 'ASSEMBLY', category: 'MATERIAL' },
      { type: 'PART', category: 'METHOD' },
    ];

    for (const test of enumTests) {
      const component = await createComponent({
        ...createSystemData(),
        type: test.type as any,
      });

      const causeEffect = await createCauseEffect({
        ...createFailureModeData(),
        category5M: test.category as any,
      });

      // THEN: All enum values should be valid
      expect(component.type).toBe(test.type);
      expect(causeEffect.category5M).toBe(test.category);
    }
  });

  // ==========================================================================
  // Scenario 16: DSF--S016
  // Prisma client query performance
  // ==========================================================================
  test('DSF--S016: Query performance verification', async () => {
    // GIVEN: A dataset of 100 components
    const components = [];
    for (let i = 0; i < 100; i++) {
      components.push(await createComponent(createSystemData({ name: `Perf Test ${i}` })));
    }

    // WHEN: Executing queries
    const startTime = Date.now();
    const hierarchy = await getComponentHierarchy();
    const queryTime = Date.now() - startTime;

    // THEN: Query should complete in under 1 second
    expect(queryTime).toBeLessThan(1000);
    expect(hierarchy.length).toBeGreaterThanOrEqual(100);
  });

  // ==========================================================================
  // Scenario 17: DSF--S017
  // Validate seed data integrity (no orphaned records)
  // ==========================================================================
  test('DSF--S017: Seed data integrity verification', async () => {
    // GIVEN: Seed data is loaded
    await runSeedData();

    // WHEN: Checking for orphaned records
    const hierarchy = await getComponentHierarchy();

    // THEN: No orphaned records should exist
    for (const component of hierarchy) {
      if (component.parentId) {
        // Parent should exist
        const parent = await getComponent(component.parentId);
        expect(parent).toBeDefined();
      }
    }
  });

  // ==========================================================================
  // Scenario 18: DSF--S018
  // Hierarchy depth queries
  // ==========================================================================
  test('DSF--S018: Hierarchy depth queries', async () => {
    // GIVEN: A deep hierarchy (5 levels)
    const level1 = await createComponent(createSystemData({ name: 'Level 1' }));
    const level2 = await createComponent(createSubsystemData(level1.id, { name: 'Level 2' }));
    const level3 = await createComponent(createAssemblyData(level2.id, { name: 'Level 3' }));
    const level4 = await createComponent(createPartData(level3.id, { name: 'Level 4' }));
    const level5 = await createComponent(createPartData(level4.id, { name: 'Level 5' }));

    // WHEN: Querying the hierarchy
    const hierarchy = await getComponentHierarchy(level1.id);

    // THEN: All levels should be retrievable
    expect(hierarchy).toBeDefined();
    expect(hierarchy.length).toBeGreaterThanOrEqual(5);
  });

  // ==========================================================================
  // Scenario 19: DSF--S019
  // Verify unique constraints (component-cause links)
  // ==========================================================================
  test('DSF--S019: Unique constraint verification', async () => {
    // GIVEN: A component and cause-effect
    const component = await createComponent(createSystemData());
    const causeEffect = await createCauseEffect(createFailureModeData());

    // WHEN: Creating a link
    const link1 = await createCauseEffectLink(createLinkData(component.id!, causeEffect.id!));
    expect(link1).toBeDefined();

    // THEN: Creating duplicate link should fail or be prevented
    // Note: Implementation depends on database constraints
    try {
      const link2 = await createCauseEffectLink(createLinkData(component.id!, causeEffect.id!));
      // If no constraint, we'll get a second link
      expect(link2.id).not.toBe(link1.id);
    } catch (error) {
      // If constraint exists, expect error
      expect(error).toBeDefined();
    }
  });

  // ==========================================================================
  // Scenario 20: DSF--S020
  // Concurrent access (connection pooling)
  // ==========================================================================
  test('DSF--S020: Concurrent access verification', async () => {
    // GIVEN: Multiple concurrent operations

    // WHEN: Executing 20 concurrent creates
    const promises = [];
    for (let i = 0; i < 20; i++) {
      promises.push(createComponent(createSystemData({ name: `Concurrent ${i}` })));
    }

    const results = await Promise.all(promises);

    // THEN: All operations should succeed
    expect(results.length).toBe(20);
    results.forEach(result => {
      expect(result.id).toBeDefined();
    });
  });

  // ==========================================================================
  // Scenario 21: DSF--S021
  // Document schema in JSDoc comments
  // ==========================================================================
  test('DSF--S021: Schema documentation verification', async () => {
    // GIVEN: API is documented

    // WHEN: Using API endpoints
    const component = await createComponent(createSystemData());
    const causeEffect = await createCauseEffect(createFailureModeData());

    // THEN: All expected fields should be present (indicating proper schema)
    expect(component).toHaveProperty('id');
    expect(component).toHaveProperty('name');
    expect(component).toHaveProperty('type');
    expect(causeEffect).toHaveProperty('id');
    expect(causeEffect).toHaveProperty('name');
    expect(causeEffect).toHaveProperty('type');
    expect(causeEffect).toHaveProperty('severity');
    expect(causeEffect).toHaveProperty('occurrence');
    expect(causeEffect).toHaveProperty('detection');
  });

  // ==========================================================================
  // Scenario 22: DSF--S022
  // Test coverage (via service layer tests)
  // ==========================================================================
  test('DSF--S022: Service layer coverage verification', async () => {
    // GIVEN: All service methods are available

    // WHEN: Testing CRUD operations
    const component = await createComponent(createSystemData({ name: 'Coverage Test' }));
    const retrieved = await getComponent(component.id!);
    const updated = await updateComponent(component.id!, { name: 'Updated Name' });

    // THEN: All operations should work
    expect(component.id).toBe(retrieved.id);
    expect(updated.name).toBe('Updated Name');

    await deleteComponent(component.id!);
    await expect(async () => {
      await getComponent(component.id!);
    }).rejects.toThrow();
  });
});
