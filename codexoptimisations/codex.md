# Codex Workflow Notes

## Roles
- **Planner (you)** – Maintains `codexoptimisations/plan.md`, writes/updates SOW markdown files, tracks completion/archival.
- **Coding Agent (Claude)** – Reads `codexoptimisations/plan.md`, executes the listed SOWs, updates individual SOW files with completion notes.

## Workflow
1. Update `codexoptimisations/plan.md` with the active SOW numbers and one-line summaries.
2. Create/update the corresponding SOW markdown files (`codexoptimisations/sow-XXX-*.md`) with detailed instructions.
3. Confirm the plan and SOW files are actually written to disk. (Do not rely on cached or virtual edits.)
4. Notify the coding agent to read the plan and execute the tasks.
5. After each SOW is completed, have the coding agent document completion in the SOW file and archive it (e.g., move to `codexoptimisations/archive/`).

## Lessons & Nuances
- Always write the updated plan to disk so the coding agent sees the correct task list.
- Legacy SOWs from the old `codexoptimisation/` folder now reside under `codexoptimisations/legacy/`.
- The coding agent only needs `codexoptimisations/plan.md`, so keep it concise and current.

## Next Steps
- Add additional lessons, tips, or standards here as the workflow evolves.
