# SOW-057: Unsaved Changes Prompt in Event Editor

## Overview

**Status**: BACKLOG
**Priority**: LOW
**Estimated Complexity**: Low
**Affected Components**: Frontend (TimelineEditorPopup, ProfileEditor)
**Dependencies**: None

## Problem Statement

When editing timeline events in the Profile Editor or Timeline Editor, users can accidentally lose changes by:
- Clicking on a different event without saving
- Closing the editor popup without saving
- Navigating away from the editor

There is no confirmation prompt to warn users about unsaved changes.

## User Story

As a test operator, I want to be warned when I'm about to lose unsaved changes in the event editor, so that I don't accidentally discard my configuration changes.

## Proposed Solution

### 1. Track Dirty State

Track whether the current event has unsaved changes:

```typescript
const [isDirty, setIsDirty] = useState(false);
const [originalEvent, setOriginalEvent] = useState<TimelineEvent | null>(null);

// On event selection, store original and reset dirty flag
useEffect(() => {
  setOriginalEvent(structuredClone(selectedEvent));
  setIsDirty(false);
}, [selectedEventIndex]);

// On any change, mark as dirty
const handleConfigChange = (newConfig) => {
  setIsDirty(true);
  // ... existing logic
};
```

### 2. Confirmation on Event Switch

When user clicks a different event:

```typescript
const handleEventSelect = (index: number) => {
  if (isDirty) {
    const confirmed = window.confirm(
      'You have unsaved changes. Discard and switch events?'
    );
    if (!confirmed) return;
  }
  setSelectedEventIndex(index);
};
```

### 3. Confirmation on Close

When user closes the editor without saving:

```typescript
const handleClose = () => {
  if (isDirty) {
    const confirmed = window.confirm(
      'You have unsaved changes. Discard and close?'
    );
    if (!confirmed) return;
  }
  onClose();
};
```

### 4. Visual Indicator (Optional)

Show a visual indicator when changes are unsaved:
- Asterisk (*) next to event name in sidebar
- "Unsaved changes" badge near Update button
- Update button could pulse or change color

## Acceptance Criteria

1. [ ] Switching events with unsaved changes shows confirmation prompt
2. [ ] Closing editor with unsaved changes shows confirmation prompt
3. [ ] Saving changes clears the dirty flag
4. [ ] Discarding changes (via prompt) allows navigation
5. [ ] No prompt shown when no changes have been made

## Files to Modify

| File | Changes |
|------|---------|
| `TimelineEditorPopup.tsx` | Add dirty state tracking, confirmation prompts |
| `ProfileEditor/TimelineTab.tsx` | Add dirty state tracking for profile editing |

## Estimated Effort

- Implementation: 1-2 hours
- Testing: 30 minutes
- Total: ~2 hours

## Notes

- Consider using a custom modal instead of `window.confirm()` for better UX
- Could extend to warn on browser back button / page refresh (beforeunload event)
- May want "Save & Switch" option in addition to "Discard"
