# SOW-085: Mutation Telemetry & Guardrails
**Status:** 📝 Active  
**Priority:** Medium  
**Estimated Effort:** 1.5 days

## Problem Statement
Even after explicit anchor cleanup, ghost elements continue appearing, implying that mutation side-effects or third-party utilities (e.g., automation helpers) are patching the DOM after initial render. We lack visibility into which mutations occur post-render. Comprehensive telemetry is required to identify offenders and prevent regressions.

## Objectives
- Instrument the tech tree to log structured mutation events that touch node groups and anchors.
- Provide developer tooling to replay problematic mutation sequences.
- Enforce guardrails preventing unauthorized DOM mutations in node groups.

## Scope & Deliverables
1. **Mutation Logging Layer**
   - Implement `MutationLogger` with filtering (only track changes within `.node-group`).
   - Log site: `console.debug` + optional `window.mutationLog` array storing timestamp, node id, mutation summary.
   - Include metadata: anchor classes added/removed, attribute diffs, responsible call stack (via `Error().stack` snapshot in dev mode).
2. **Visualization Tools**
   - Create `window.dumpRecentMutations({limit})` to inspect recent anchor-related changes.
   - Provide CLI-like helper `window.watchMutations(nodeId)` to stream events for a specific node (e.g., client cards).
3. **Guardrails**
   - Integrate with MutationObserver to optionally throw (in dev mode) when a forbidden anchor insertion occurs outside `AnchorManager`.
   - Add configuration (env flag/localStorage) to toggle strict mode vs logging-only.
4. **Documentation**
   - Update `docs/tech-tree-debugging.md` with instructions on using mutation telemetry.

## Acceptance Criteria
- Hover reproduction triggers mutation logs pointing to the offending code path.
- MutationLogger can be toggled via `window.enableMutationTelemetry()`.
- Strict mode prevents unauthorized anchor insertions, providing clear error messages.

## Testing & Validation
- Manual reproduction with telemetry enabled to capture before/after logs.
- Automated check: run WinTestLab scenario with telemetry, parse produced log for unauthorized anchors (zero expected).

## Out of Scope
- Resolving the root cause (handled by SOW-083); this SOW provides observability.
- Performance optimizations for MutationObserver beyond basic filtering.
