# SOW-091: Tech Tree Modularization Plan (ESM Extraction)
**Status:** 📝 Active  
**Priority:** Medium  
**Estimated Effort:** 2.5 days (planning + scaffolding)

## Problem Statement
`tech-tree.html` aggregates rendering, state, link logic, telemetry, tests, and legacy fallbacks into a monolithic 44k+ line script. This structure hides dependencies (e.g., anchor creation) and makes targeted maintenance risky. We need a concrete modularization plan that breaks the file into ES module chunks (even if the final migration happens progressively).

## Objectives
- Produce a migration roadmap for extracting core subsystems into separate modules.
- Implement initial scaffolding (build tooling, import/export boundaries) to enable incremental refactors.
- Ensure the plan accounts for shared globals (`window.*`) and provides strategies to eliminate them.

## Scope & Deliverables
1. **Analysis & Roadmap**
   - Create `docs/tech-tree-modularization-roadmap.md` detailing proposed module boundaries: data layer, rendering, link API, interactions, diagnostics, automation hooks.
   - Identify blockers (e.g., bundler limitations, reliance on inline evaluation) and proposed mitigations.
2. **Tooling Setup**
   - Configure bundler or build step (e.g., Vite/Rollup configuration) to support ES module imports for the public build.
   - Add build scripts to compile ES modules back into `tech-tree.js` (if needed) without altering runtime path yet.
3. **Pilot Extraction**
   - Extract at least one subsystem (e.g., AnchorManager from SOW-084 or LinkAPI) into a separate module imported via ESM.
   - Ensure tree still loads correctly with new import.
4. **Documentation & Guidelines**
   - Provide contributor guide on adding new modules, exporting APIs, and interacting with global state during the migration.

## Acceptance Criteria
- Modularization roadmap approved and committed.
- Build system supports ES module imports in the tech tree without breaking existing functionality.
- One subsystem successfully extracted and imported as a module proof-of-concept.

## Testing & Validation
- Run existing automated/WinTestLab suites to confirm no regressions after modularization scaffolding.
- Manual smoke test covering rendering, anchors, and link creation.

## Out of Scope
- Full migration of all subsystems (future SOWs will execute the roadmap).
