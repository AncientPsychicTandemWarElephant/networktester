# Automation Bridge Specification (Draft)

> Placeholder for Phase 2 deliverable. Captures the contract between WinTestLab payloads and the modular tech-tree renderer.

## Legacy Observations

- Current automation relies on globals:
  - `window.TechTreeAutomation` with methods `waitForReady`, `listNodes`, `findFirstNode`, etc.
  - Override stores (`window.__automationOverrides`, `window.__latestEditedNodes`, `window.__clientValueOverrides`).
- Payload entry actions expect DOM selectors such as `[data-node-id="..."]`, `.client-name`, `.client-value`.
- Save flow assumes `window.saveCardData` exists and uses in-DOM input IDs.

## Migration Goals

1. Provide a typed `AutomationBridge` exported by the modular renderer.
2. Maintain backward compatibility for existing payloads until they are updated.
3. Replace global override mutation with explicit API calls (`TechTreeAutomation.applyOverride`, `clearOverride`).
4. Emit lifecycle events (`automation:before-save`, `automation:after-save`) for diagnostics.

## Planned API Surface

```ts
interface AutomationBridge {
  waitForReady(opts?: { timeoutMs?: number }): Promise<void>;
  listNodes(filter?: Partial<AutomationNodeFilter>): AutomationNodeSnapshot[];
  findFirstNode(filter: AutomationNodeFilter | ((node: AutomationNodeSnapshot) => boolean)): AutomationNodeSnapshot | null;
  applyOverride(nodeId: string, override: Partial<AutomationNodeOverride>): void;
  clearOverride(nodeId: string): void;
  reset(): void;
}
```

`AutomationNodeSnapshot` mirrors the data store structure (id, type, title/name, status, value, metadata) and includes DOM-derived properties for parity.

## Compatibility Strategy

- Provide a shim that maps legacy globals to new API during transition.
- Update WinTestLab payloads to detect new API (`if (window.TechTreeAutomation?.version >= 2) ...`).
- Log usage of deprecated globals to ensure we can remove them post-cutover.

## Status

- _Pending_: Specification will be finalized during Phase 2 after aligning with QA on payload requirements.
