# SOW-058: Docs Update – Edit Node Status

## Objective
Update the documentation to reflect that the context-menu “Edit Node” action now works.

## Current Gap
`docs/tech-tree-interactions.md` still lists the feature as `❌ TODO | Logs "TODO" currently`, even though SOW-052 wired the action and SOW-055 added automation coverage.

## Tasks
1. Modify the interaction matrix (and any other relevant doc sections) to mark Edit Node as implemented (`✅`) and mention the context menu + TechTreeAutomation helper.
2. Add a short note or changelog entry describing the change (optional but recommended).

## Acceptance Criteria
- Documentation accurately states that the Edit Node context-menu path opens the popup.
- There are no lingering TODO markers for this feature.
