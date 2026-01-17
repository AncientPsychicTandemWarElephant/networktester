# SOW 042 – Fallback Custom Link Sanitiser

## Background
Even after loading fallback data, the console shows repeated warnings from `LinkRegistry` about missing source/target nodes (e.g., `relocalisation → ms-quarterly-inspections`). Runtime diagnostics report 12 invalid custom links, all pointing to generation milestones or quarterly inspections that are missing from `window.allNodes` when fallback data merges with backend results. These warnings spam the console and can mask real issues.

## Goal
Sanitise the fallback custom link dataset so only links whose source/target nodes exist are kept. This should run both when loading fallback data and when merging backend data. We also want better logging so future regressions are easier to spot.

## Scope
- `frontend/public/tech-tree.html` (fallback data handling + LinkRegistry init)
- Optional: shared fixtures if they contain the same stale links

## Deliverables
1. Add a sanitiser function, e.g., `sanitizeCustomLinks(nodes, links)`, that filters out links whose `source` or `target` IDs aren’t present in the provided node set. Log the number removed under `devLog`.
2. Call the sanitiser:
   - Right after fallback data is built in `useFallbackData()`
   - After backend data is transformed (post merging fallback clients)
   - Before the LinkRegistry initialises (as a final check)
3. If any links are removed, optionally persist the cleaned list back into `window.customLinks` / localStorage so subsequent renders don’t reintroduce them.
4. Consider moving the stale fallback links into a `shared/testing` fixture if we still need them for archived examples, but keep the runtime dataset clean.

## Testing & Verification
- `node codexoptimisations/runtime-diagnostic-test.cjs` should no longer print “Missing source or target node for link…” warnings.
- Check the console while loading the app manually to ensure the warnings are gone.
- Confirm the number of custom links after sanitisation matches the valid ones (e.g., no more than the number of existing nodes).

## Guardrails
- Do not remove links at runtime if their nodes exist; only strip invalid ones.
- Ensure the sanitiser handles both string IDs and object references (`{ id }`).
- Keep the sanitiser idempotent so calling it multiple times isn’t harmful.

## Reporting
In the completion note mention:
- How many invalid links were removed during sanitisation.
- Before/after counts from the diagnostic run.
- Confirmation that no valid links were lost.
