# SoW-BUGFIX-004: Scenarios Page Complete Implementation

**Priority:** P0 **Time:** 3-4 hours **Created:** 2025-11-23

## Problem
User reports: "The scenarios page doesnt work at all"

**Root Cause:** Frontend has hardcoded empty data, not connected to backend API

**Evidence:**
```typescript
// ScenariosPage.tsx lines 44-45
const scenarios: Scenario[] = [];  // ← HARDCODED!
const isLoading = false;
```

## Implementation Plan

### Phase 1: Connect to Backend API (30 mins)

**Replace hardcoded data with useScenarios hook:**

```typescript
// ScenariosPage.tsx
import { useScenarios } from '../hooks/useScenarios';

export function ScenariosPage() {
  const { activeProject } = useProject();
  
  // BEFORE: const scenarios: Scenario[] = [];
  // AFTER:
  const { data: scenarios = [], isLoading, error } = useScenarios(activeProject?.id || '');
  
  // Rest of component unchanged
}
```

### Phase 2: Add Create Scenario Button & Dialog (90-120 mins)

**Create CreateScenarioDialog component:**

```typescript
// src/components/scenario/CreateScenarioDialog.tsx
interface CreateScenarioDialogProps {
  onClose: () => void;
  projectId: string;
}

export function CreateScenarioDialog({ onClose, projectId }: CreateScenarioDialogProps) {
  const createScenario = useCreateScenario();
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    baselineId: ''  // Select baseline to clone
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await createScenario.mutateAsync({
        projectId,
        data: formData
      });
      onClose();
    } catch (error) {
      console.error('Failed to create scenario:', error);
    }
  };

  return (
    <div className="dialog-overlay" onClick={onClose}>
      <div className="dialog-content" onClick={e => e.stopPropagation()}>
        <h2>Create What-If Scenario</h2>
        <form onSubmit={handleSubmit}>
          <input
            type="text"
            placeholder="Scenario name"
            value={formData.name}
            onChange={e => setFormData({ ...formData, name: e.target.value })}
            required
          />
          <textarea
            placeholder="Description"
            value={formData.description}
            onChange={e => setFormData({ ...formData, description: e.target.value })}
          />
          <select
            value={formData.baselineId}
            onChange={e => setFormData({ ...formData, baselineId: e.target.value })}
            required
          >
            <option value="">Select baseline to clone...</option>
            {/* Fetch baselines from API */}
          </select>
          <div className="dialog-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button type="submit">Create Scenario</button>
          </div>
        </form>
      </div>
    </div>
  );
}
```

**Add button to ScenariosPage:**
```typescript
const [showCreateDialog, setShowCreateDialog] = useState(false);

// In toolbar:
<button onClick={() => setShowCreateDialog(true)}>
  + New Scenario
</button>

{showCreateDialog && (
  <CreateScenarioDialog
    onClose={() => setShowCreateDialog(false)}
    projectId={activeProject.id}
  />
)}
```

### Phase 3: Integrate Scenario Manager (30-45 mins)

**Create ScenarioManager component** (similar to RequirementsManager):

```typescript
// src/components/scenario/ScenarioManager.tsx
export function ScenarioManager() {
  const { activeProject } = useProject();
  const { data: scenarios = [], isLoading } = useScenarios(activeProject?.id || '');
  const [selectedScenario, setSelectedScenario] = useState<Scenario | null>(null);

  return (
    <div className="scenario-manager">
      <div className="scenario-grid">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Status</th>
              <th>Baseline RPN</th>
              <th>Scenario RPN</th>
              <th>Risk Reduction</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {scenarios.map(scenario => (
              <tr key={scenario.id} onClick={() => setSelectedScenario(scenario)}>
                <td>{scenario.name}</td>
                <td><StatusBadge status={scenario.status} /></td>
                <td>{scenario.baselineRPN}</td>
                <td>{scenario.scenarioRPN}</td>
                <td>{scenario.riskReduction}%</td>
                <td>
                  <button onClick={() => handleEdit(scenario)}>Edit</button>
                  <button onClick={() => handleDelete(scenario.id)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selectedScenario && (
        <div className="scenario-detail-panel">
          <RelatedEntitiesPanel
            entityType="scenario"
            entityId={selectedScenario.id}
          />
        </div>
      )}
    </div>
  );
}
```

### Phase 4: Test Backend Integration (30 mins)
- [ ] Test GET /api/scenarios?projectId=prj_01
- [ ] Test POST /api/scenarios
- [ ] Test PATCH /api/scenarios/:id
- [ ] Test DELETE /api/scenarios/:id
- [ ] Verify scenarios.ts route handlers work

### Phase 5: Browser E2E Test (30 mins)
- [ ] Navigate to /scenarios (or /scenario-comparison)
- [ ] Click "+ New Scenario"
- [ ] Fill form, click Create
- [ ] **Verify:** Scenario appears in grid
- [ ] Click scenario row
- [ ] **Verify:** Related Entities Panel shows (after BUGFIX-001)
- [ ] Test edit and delete

## Acceptance Test
```
1. Open http://localhost:4001/scenarios
2. **VERIFY:** Grid shows existing scenarios (not empty)
3. Click "+ New Scenario"
4. Fill form:
   - Name: "Improved Cooling Scenario"
   - Description: "What if we add cooling fins?"
   - Baseline: "Current Design"
5. Click Create
6. **VERIFY:** Scenario appears with status "Draft"
7. **VERIFY:** Baseline RPN shows value
8. Click scenario row
9. **VERIFY:** Related components, failures show (via Related Entities Panel)
10. Click "Promote to Baseline"
11. **VERIFY:** Scenario status changes to "Active"
```

## Success Criteria
- [ ] Scenarios page loads real data from backend
- [ ] Create scenario dialog works
- [ ] Can create, edit, delete scenarios
- [ ] Can select scenario and see details
- [ ] Related Entities Panel shows linked data
- [ ] Can promote scenario to baseline
- [ ] No console errors
- [ ] No hardcoded empty arrays

## Files to Create/Modify
**Create:**
- `/packages/frontend/src/components/scenario/CreateScenarioDialog.tsx` (~150 lines)
- `/packages/frontend/src/components/scenario/ScenarioManager.tsx` (~200 lines)

**Modify:**
- `/packages/frontend/src/pages/ScenariosPage.tsx` - Remove hardcoded data, integrate hooks

**Estimated: 3-4 hours**
