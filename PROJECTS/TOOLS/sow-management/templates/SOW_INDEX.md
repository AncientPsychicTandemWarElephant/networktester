# SoW Index - Master Registry

**Last Updated:** YYYY-MM-DD
**Total SoWs:** 0
**Active SoWs:** 0
**Completed:** 0
**Planned:** 0

---

## Quick Stats

| Phase | SoW Range | Status | Completion |
|-------|-----------|--------|------------|
| Phase 14 | 111-200 | 🟡 Active | 0% |
| Phase 15 | 201-250 | ⏳ Planned | 0% |

---

## Phase 14: [Phase Name] (SoW 111-200)

**Status:** Planning/Active/Complete
**Total Estimated Effort:** X hours
**Progress:** 0/Y SoWs (0%)

### Gap 0: [Gap Name] (SoW 111-114)

**Status:** 🟡 Ready to Start / 🔒 Blocked / ✅ Complete
**Effort:** X-Y hours
**Docs:** `/docs/sow/phase-14/gap-0/`

| ID | Feature ID | Title | Status | Owner | Effort | Started | Completed |
|----|------------|-------|--------|-------|--------|---------|-----------|
| sow-111 | G0-F1 | [Feature Name] | ⏳ Planned | - | 2-3h | - | - |
| sow-112 | G0-F2 | [Feature Name] | ⏳ Planned | - | 2-3h | - | - |
| sow-113 | G0-F3 | [Feature Name] | ⏳ Planned | - | 2-3h | - | - |
| sow-114 | G0-F4 | [Feature Name] | ⏳ Planned | - | 2-3h | - | - |

### Gap 1: [Gap Name] (SoW 115-122)

**Status:** 🔒 Blocked (waiting for Gap 0)
**Effort:** X-Y hours
**Docs:** `/docs/sow/phase-14/gap-1/`

| ID | Feature ID | Title | Status | Owner | Effort | Dependencies |
|----|------------|-------|--------|-------|--------|--------------|
| sow-115 | G1-F1 | [Feature Name] | 🔒 Blocked | - | X-Yh | Gap 0 |
| sow-116 | G1-F2 | [Feature Name] | 🔒 Blocked | - | X-Yh | Gap 0 |

---

## SoW Number Allocation

| Range | Phase | Status | Reserved For |
|-------|-------|--------|--------------|
| 111-114 | Gap 0 | ⏳ Reserved | [Gap Name] |
| 115-122 | Gap 1 | ⏳ Reserved | [Gap Name] |
| 123-200 | - | ⚡ Available | Phase 14 expansion |
| 201-250 | Phase 15 | ⚡ Available | Future |

---

## Status Legend

- ⏳ **Planned** - Design complete, not started
- 🔒 **Blocked** - Waiting on dependencies
- 🟡 **Active** - Currently being worked on
- ✅ **Done** - Completed and merged
- 📦 **Archived** - Moved to long-term storage

---

## How to Use This Registry

### View SoW Details
```bash
# Open specific SoW spec
cat docs/sow/phase-14/gap-0/sow-111-g0-f1-feature-name.md
```

### Start Working on SoW
```bash
# Create dev-docs and worktree
./scripts/start-sow.sh sow-111
```

### Mark SoW Complete
```bash
# Move to completed, cleanup
./scripts/complete-sow.sh sow-111
```

### Search for SoW
```bash
# Find SoWs by keyword
grep -r "keyword" docs/sow/
```

---

## Related Documentation

- **Gap Analysis:** `/docs/sow/phase-14/GAP_INDEX.md`
- **Phase Overview:** `/docs/PHASE_14_EXECUTIVE_SUMMARY.md`

---

**Maintained by:** Product Team
**Update Frequency:** After each SoW state change
**Last Review:** YYYY-MM-DD
