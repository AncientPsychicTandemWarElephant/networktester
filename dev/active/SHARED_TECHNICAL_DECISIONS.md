# Shared Technical Decisions - FMEASTUDIO

This document contains cross-cutting technical decisions that apply to multiple features. All feature-specific docs reference this for consistency.

**Last Updated:** 2025-11-07
**Maintained By:** Development Team
**Status:** Living Document

---

## 🔗 API Contracts Reference

**⚠️ IMPORTANT**: All TypeScript types, interfaces, and constants referenced in this document are formally defined in:

**[Shared Types Contract](../../PROJECTS/FMEASTUDIO/CONTRACTS/shared-types-contract.md)**

This contract is the **single source of truth** for:
- All shared TypeScript types (`@fmeastudio/shared` package)
- RPN calculation functions
- FMEA enums (FMEACategory, RiskLevel, MitigationType, etc.)
- API response/error types

**All agents MUST import types from `@fmeastudio/shared`, not redefine them.**

Example:
```typescript
// ✅ CORRECT - Import from shared package
import {
  Severity,
  Occurrence,
  Detection,
  RPN,
  RiskLevel,
  calculateRPN,
  getRiskLevel
} from '@fmeastudio/shared';

// ❌ WRONG - Don't redefine types locally
type Severity = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10;  // NO!
```

**See Also**:
- [Error Handling Contract](../../PROJECTS/FMEASTUDIO/CONTRACTS/error-handling-contract.md) - Standard error patterns
- [CONTRACTS/INDEX.md](../../PROJECTS/FMEASTUDIO/CONTRACTS/INDEX.md) - Full contract overview

---

## RPN Calculation Logic

### Base Formula

```typescript
RPN = Severity × Occurrence × Detection
```

Where:
- **Severity (S):** Impact of the failure (1-10 scale)
- **Occurrence (O):** Likelihood of the failure happening (1-10 scale)
- **Detection (D):** Likelihood of NOT detecting the failure before impact (1-10 scale)

### State-Based RPN Calculation

```typescript
// For a given failure in a specific state:
function calculateRPN(failure: Failure, stateId?: string): number {
  if (stateId) {
    // Check if state-specific override exists
    const override = failure.stateRiskOverrides.find(
      sro => sro.stateId === stateId
    );

    if (override) {
      return override.severity * override.occurrence * override.detection;
    }
  }

  // Fall back to base RPN
  return failure.baseSeverity * failure.baseOccurrence * failure.baseDetection;
}

// Get maximum RPN across all states
function getMaxRPN(failure: Failure): { maxRPN: number; maxRPNState: string | null } {
  const baseRPN = failure.baseSeverity * failure.baseOccurrence * failure.baseDetection;

  let maxRPN = baseRPN;
  let maxRPNState: string | null = null;

  for (const override of failure.stateRiskOverrides) {
    const stateRPN = override.severity * override.occurrence * override.detection;
    if (stateRPN > maxRPN) {
      maxRPN = stateRPN;
      maxRPNState = override.state.name;
    }
  }

  return { maxRPN, maxRPNState };
}
```

### RPN Severity Classifications

```typescript
enum RPNSeverity {
  CRITICAL = 'Critical',  // RPN > 200
  HIGH = 'High',          // 100 ≤ RPN ≤ 200
  MEDIUM = 'Medium',      // 40 ≤ RPN < 100
  LOW = 'Low'             // RPN < 40
}

function getRPNSeverity(rpn: number): RPNSeverity {
  if (rpn > 200) return RPNSeverity.CRITICAL;
  if (rpn >= 100) return RPNSeverity.HIGH;
  if (rpn >= 40) return RPNSeverity.MEDIUM;
  return RPNSeverity.LOW;
}

function getRPNColor(rpn: number): string {
  if (rpn > 200) return '#DC2626'; // Red
  if (rpn >= 100) return '#EA580C'; // Orange
  if (rpn >= 40) return '#F59E0B'; // Yellow
  return '#22C55E'; // Green
}
```

### Component Severity Override Interaction

When both ComponentEffect.severityOverride AND StateRiskOverride exist:

```typescript
// Priority: StateRiskOverride > ComponentEffect.severityOverride > Base values
function calculateComponentRPN(
  failure: Failure,
  componentId: string,
  stateId?: string
): number {
  // 1. Check for state-specific override (highest priority)
  if (stateId) {
    const stateOverride = failure.stateRiskOverrides.find(
      sro => sro.stateId === stateId
    );
    if (stateOverride) {
      return stateOverride.severity * stateOverride.occurrence * stateOverride.detection;
    }
  }

  // 2. Check for component-specific severity override (medium priority)
  const componentEffect = failure.componentEffects.find(
    ce => ce.componentId === componentId
  );

  if (componentEffect?.severityOverride) {
    return componentEffect.severityOverride * failure.baseOccurrence * failure.baseDetection;
  }

  // 3. Fall back to base values (lowest priority)
  return failure.baseSeverity * failure.baseOccurrence * failure.baseDetection;
}
```

---

## Chart Library Selection

### Decision: Recharts

**Selected Library:** Recharts v2.x
**Alternative Considered:** Chart.js v4.x

### Comparison Matrix

| Feature | Recharts | Chart.js |
|---------|----------|----------|
| Bundle Size | ~150KB | ~200KB |
| React Integration | Native (declarative) | Wrapper needed (imperative) |
| TypeScript Support | Excellent | Good |
| Chart Types | 8 core types | 15+ types |
| Customization | High (React components) | Very High (plugins) |
| Community | Growing | Very Large |
| Maintenance | Active | Active |
| Learning Curve | Easy for React devs | Moderate |

### Rationale

1. **React-Native API:** Recharts uses declarative React components, making it more intuitive for React developers
2. **Bundle Size:** 25% smaller than Chart.js matters for application load time
3. **TypeScript:** Better type definitions out-of-box
4. **Sufficient Chart Types:** Covers all FMEASTUDIO needs (bar, line, scatter, pie, heatmap)
5. **Composability:** Easy to combine multiple chart types (e.g., Pareto = bar + line)

### Installation

```bash
npm install recharts
npm install --save-dev @types/recharts
```

### Usage Example

```tsx
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';

<BarChart width={600} height={300} data={data}>
  <CartesianGrid strokeDasharray="3 3" />
  <XAxis dataKey="name" />
  <YAxis />
  <Tooltip />
  <Legend />
  <Bar dataKey="rpn" fill="#DC2626" />
</BarChart>
```

---

## Drag-and-Drop Library Selection

### Decision: @dnd-kit/core

**Selected Library:** @dnd-kit/core v6.x + @dnd-kit/sortable
**Alternative Considered:** react-beautiful-dnd (deprecated)

### Comparison

| Feature | @dnd-kit | react-beautiful-dnd |
|---------|----------|---------------------|
| Maintenance | ✅ Active | ❌ Deprecated (no updates since 2021) |
| Bundle Size | ~40KB | ~60KB |
| TypeScript | Excellent | Good |
| Accessibility | Built-in ARIA | Manual setup needed |
| Performance | Better (virtual lists) | Good |
| API Complexity | Moderate | Simple |

### Installation

```bash
npm install @dnd-kit/core @dnd-kit/sortable
```

### Implementation Pattern

```tsx
import { DndContext, closestCenter } from '@dnd-kit/core';
import { SortableContext, verticalListSortingStrategy, useSortable } from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';

function SortableList({ items, onReorder }) {
  const handleDragEnd = (event) => {
    const { active, over } = event;
    if (active.id !== over.id) {
      const oldIndex = items.findIndex(i => i.id === active.id);
      const newIndex = items.findIndex(i => i.id === over.id);
      onReorder(oldIndex, newIndex);
    }
  };

  return (
    <DndContext collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
      <SortableContext items={items} strategy={verticalListSortingStrategy}>
        {items.map(item => <SortableItem key={item.id} item={item} />)}
      </SortableContext>
    </DndContext>
  );
}

function SortableItem({ item }) {
  const { attributes, listeners, setNodeRef, transform, transition } = useSortable({ id: item.id });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition
  };

  return (
    <div ref={setNodeRef} style={style} {...attributes} {...listeners}>
      {item.name}
    </div>
  );
}
```

---

## Search Ranking Algorithm

### PostgreSQL Full-Text Search Strategy

```sql
-- Add text search columns
ALTER TABLE Component ADD COLUMN search_vector tsvector;
ALTER TABLE Failure ADD COLUMN search_vector tsvector;
ALTER TABLE SystemState ADD COLUMN search_vector tsvector;
ALTER TABLE UserStory ADD COLUMN search_vector tsvector;

-- Create indexes
CREATE INDEX idx_component_search ON Component USING GIN(search_vector);
CREATE INDEX idx_failure_search ON Failure USING GIN(search_vector);
CREATE INDEX idx_state_search ON SystemState USING GIN(search_vector);
CREATE INDEX idx_story_search ON UserStory USING GIN(search_vector);

-- Update triggers to maintain search vectors
CREATE TRIGGER component_search_update BEFORE INSERT OR UPDATE
  ON Component FOR EACH ROW EXECUTE FUNCTION
  tsvector_update_trigger(search_vector, 'pg_catalog.english', name, description);
```

### Ranking Formula

```typescript
// Search result relevance scoring
interface SearchResult {
  id: string;
  name: string;
  type: 'component' | 'failure' | 'state' | 'story';
  score: number;
}

function calculateSearchScore(query: string, result: any): number {
  const lowerQuery = query.toLowerCase();
  const lowerName = result.name.toLowerCase();
  const lowerDesc = result.description?.toLowerCase() || '';

  // Exact match
  if (lowerName === lowerQuery) return 100;

  // Name starts with query
  if (lowerName.startsWith(lowerQuery)) return 80;

  // Name contains query
  if (lowerName.includes(lowerQuery)) return 60;

  // Description contains query
  if (lowerDesc.includes(lowerQuery)) return 40;

  // PostgreSQL full-text search rank (0-1 scale)
  return result.ts_rank * 20; // Scale to 0-20
}

// Sort results by score descending, then by recency
function sortSearchResults(results: SearchResult[]): SearchResult[] {
  return results.sort((a, b) => {
    if (b.score !== a.score) return b.score - a.score;
    return b.createdAt - a.createdAt; // Tie-breaker
  });
}
```

---

## Mitigation Effectiveness Formula

### Likelihood Reduction Calculation

```typescript
interface MitigationLayer {
  type: 'PREVENTIVE' | 'DETECTIVE' | 'CORRECTIVE';
  effectiveness: number; // 1-10 scale
  implemented: boolean;
}

interface OffRamp {
  likelihood: number; // 1-10 scale (before mitigation)
  mitigationLayers: MitigationLayer[];
}

function calculateReducedLikelihood(offRamp: OffRamp): number {
  // Only count implemented mitigations
  const implementedMitigations = offRamp.mitigationLayers.filter(m => m.implemented);

  if (implementedMitigations.length === 0) {
    return offRamp.likelihood; // No reduction
  }

  // Average effectiveness of all implemented mitigations
  const avgEffectiveness = implementedMitigations.reduce(
    (sum, m) => sum + m.effectiveness, 0
  ) / implementedMitigations.length;

  // Reduction factor: 0% (effectiveness=0) to 100% (effectiveness=10)
  const reductionFactor = avgEffectiveness / 10;

  // Apply reduction
  const reducedLikelihood = offRamp.likelihood * (1 - reductionFactor);

  // Round to 1 decimal place, minimum 0.1
  return Math.max(0.1, Math.round(reducedLikelihood * 10) / 10);
}

// Example:
// Original likelihood: 8
// Mitigations: [
//   { type: 'PREVENTIVE', effectiveness: 7, implemented: true },
//   { type: 'DETECTIVE', effectiveness: 9, implemented: true },
//   { type: 'CORRECTIVE', effectiveness: 5, implemented: false }
// ]
// avgEffectiveness = (7 + 9) / 2 = 8
// reducedLikelihood = 8 * (1 - 8/10) = 8 * 0.2 = 1.6
```

### Mitigation Coverage Percentage

```typescript
function calculateMitigationCoverage(allOffRamps: OffRamp[]): number {
  const totalOffRamps = allOffRamps.length;

  if (totalOffRamps === 0) return 0;

  // Count off-ramps with at least one implemented mitigation
  const mitigatedOffRamps = allOffRamps.filter(
    offRamp => offRamp.mitigationLayers.some(m => m.implemented)
  );

  return (mitigatedOffRamps.length / totalOffRamps) * 100;
}
```

---

## Database Indexing Strategy

### System States

```sql
CREATE INDEX idx_system_state_sort_order ON "SystemState"("sortOrder");
CREATE INDEX idx_system_state_deleted_at ON "SystemState"("deletedAt");
CREATE UNIQUE INDEX idx_system_state_name_unique ON "SystemState"(LOWER("name")) WHERE "deletedAt" IS NULL;
```

### Failures (Phase 3)

```sql
CREATE INDEX idx_failure_category ON "Failure"("category");
CREATE INDEX idx_failure_deleted_at ON "Failure"("deletedAt");

-- Computed index for base RPN (PostgreSQL expression index)
CREATE INDEX idx_failure_base_rpn ON "Failure"(("baseSeverity" * "baseOccurrence" * "baseDetection"));

-- Indexes for filtering
CREATE INDEX idx_failure_severity ON "Failure"("baseSeverity");
CREATE INDEX idx_failure_occurrence ON "Failure"("baseOccurrence");
CREATE INDEX idx_failure_detection ON "Failure"("baseDetection");
```

### ComponentEffect (Phase 3)

```sql
CREATE INDEX idx_component_effect_failure ON "ComponentEffect"("failureId");
CREATE INDEX idx_component_effect_component ON "ComponentEffect"("componentId");
CREATE INDEX idx_component_effect_deleted_at ON "ComponentEffect"("deletedAt");

-- Composite index for common query pattern
CREATE INDEX idx_component_effect_composite ON "ComponentEffect"("componentId", "failureId") WHERE "deletedAt" IS NULL;
```

### StateRiskOverride (Phase 3)

```sql
CREATE INDEX idx_state_risk_override_failure ON "StateRiskOverride"("failureId");
CREATE INDEX idx_state_risk_override_state ON "StateRiskOverride"("stateId");
CREATE INDEX idx_state_risk_override_deleted_at ON "StateRiskOverride"("deletedAt");

-- Composite index for RPN lookups
CREATE INDEX idx_state_risk_override_composite ON "StateRiskOverride"("failureId", "stateId") WHERE "deletedAt" IS NULL;
```

### OperationalStep (Phase 4)

```sql
CREATE INDEX idx_operational_step_story ON "OperationalStep"("userStoryId");
CREATE INDEX idx_operational_step_state ON "OperationalStep"("stateId");
CREATE INDEX idx_operational_step_sequence ON "OperationalStep"("userStoryId", "sequenceNumber");
CREATE INDEX idx_operational_step_deleted_at ON "OperationalStep"("deletedAt");
```

### OffRamp (Phase 4)

```sql
CREATE INDEX idx_off_ramp_step ON "OffRamp"("operationalStepId");
CREATE INDEX idx_off_ramp_failure ON "OffRamp"("failureId");
CREATE INDEX idx_off_ramp_deleted_at ON "OffRamp"("deletedAt");
```

### MitigationLayer (Phase 4)

```sql
CREATE INDEX idx_mitigation_layer_off_ramp ON "MitigationLayer"("offRampId");
CREATE INDEX idx_mitigation_layer_type ON "MitigationLayer"("type");
CREATE INDEX idx_mitigation_layer_implemented ON "MitigationLayer"("implemented");
CREATE INDEX idx_mitigation_layer_deleted_at ON "MitigationLayer"("deletedAt");
```

---

## Error Response Standards

### Standard Error Response Format

```typescript
interface ErrorResponse {
  error: string;           // Error category
  message: string;         // Human-readable message
  details?: any;           // Additional context (validation errors, etc.)
  timestamp: string;       // ISO 8601 timestamp
  path?: string;           // API endpoint that failed
}
```

### HTTP Status Code Usage

| Code | Usage | Example |
|------|-------|---------|
| 200 | Success | GET, PUT successful |
| 201 | Created | POST successful |
| 204 | No Content | DELETE successful (no response body) |
| 400 | Bad Request | Invalid input, validation failed |
| 404 | Not Found | Resource doesn't exist |
| 409 | Conflict | Duplicate unique constraint violation |
| 422 | Unprocessable Entity | Business logic validation failed |
| 500 | Internal Server Error | Unexpected server error |

### Example Error Responses

```json
// 400 Validation Error
{
  "error": "Validation Failed",
  "message": "One or more fields failed validation",
  "details": {
    "name": ["Name must be between 5-200 characters"],
    "baseSeverity": ["Must be an integer between 1-10"]
  },
  "timestamp": "2025-11-06T18:30:00.000Z",
  "path": "/api/failures"
}

// 404 Not Found
{
  "error": "Not Found",
  "message": "Failure with ID 'abc123' not found",
  "timestamp": "2025-11-06T18:30:00.000Z",
  "path": "/api/failures/abc123"
}

// 409 Duplicate Conflict
{
  "error": "Duplicate Resource",
  "message": "State with name 'GRINDING' already exists",
  "details": {
    "field": "name",
    "value": "GRINDING",
    "constraint": "unique_name"
  },
  "timestamp": "2025-11-06T18:30:00.000Z",
  "path": "/api/system-states"
}

// 422 Business Logic Error
{
  "error": "Cannot Delete",
  "message": "Cannot delete state 'GRINDING' because it is used in 5 operational steps",
  "details": {
    "operationalSteps": 5,
    "stateRiskOverrides": 12,
    "offRamps": 3
  },
  "timestamp": "2025-11-06T18:30:00.000Z",
  "path": "/api/system-states/xyz789"
}
```

---

## URL Parameter Conventions

### Naming Convention

All URL parameters use **camelCase**:
- ✅ `?componentId=123`
- ✅ `?failureId=456&stateId=789`
- ❌ `?component_id=123` (snake_case)
- ❌ `?FailureId=456` (PascalCase)

### Filter Parameter Patterns

```
// Single filter
/cause-effect?componentId=uuid

// Multiple filters (AND logic)
/cause-effect?componentId=uuid&stateId=uuid&minRPN=100

// Boolean flags
/system-states?includeDeleted=true

// Pagination
/failures?page=1&limit=20

// Sorting
/failures?sortBy=rpn&sortOrder=desc

// Search
/search?q=grinding&type=failure&limit=10
```

### Maximum URL Length

Browser limit: **2000 characters**

Mitigation strategies:
1. Use UUIDs instead of full names in URLs
2. For complex filters, consider POST endpoint with filter body
3. Validate URL length on frontend before navigation

### Filter Validation

```typescript
// Validate filter parameters
function validateFilters(params: URLSearchParams): void {
  const componentId = params.get('componentId');
  const stateId = params.get('stateId');
  const minRPN = params.get('minRPN');

  // UUID format validation
  const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

  if (componentId && !uuidRegex.test(componentId)) {
    throw new Error('Invalid componentId format');
  }

  if (stateId && !uuidRegex.test(stateId)) {
    throw new Error('Invalid stateId format');
  }

  // Numeric range validation
  if (minRPN) {
    const rpn = parseInt(minRPN, 10);
    if (isNaN(rpn) || rpn < 1 || rpn > 1000) {
      throw new Error('minRPN must be between 1-1000');
    }
  }
}
```

---

## Performance Targets

### API Response Times

| Endpoint Type | Target | Maximum |
|---------------|--------|---------|
| Simple GET (single record) | < 50ms | 100ms |
| List GET (with filters) | < 200ms | 500ms |
| Aggregation (analytics) | < 500ms | 1000ms |
| POST/PUT/DELETE | < 200ms | 500ms |

### UI Rendering Targets

| Component | Target | Maximum |
|-----------|--------|---------|
| Page load (initial render) | < 1s | 2s |
| Chart rendering | < 300ms | 500ms |
| Visualization (simple) | < 1s | 2s |
| Visualization (complex) | < 2s | 3s |
| Form submission feedback | Instant (optimistic) | 100ms |

### Bundle Size Targets

| Package | Target | Maximum |
|---------|--------|---------|
| Total application | < 500KB (gzipped) | 1MB |
| Vendor chunks | < 300KB | 500KB |
| Application code | < 200KB | 500KB |

---

**Document Version:** 1.0
**Review Cycle:** Update when new cross-cutting decisions made
**Owner:** Architecture Team
