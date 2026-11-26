# ADR 0003: Unified Edit Decision List (EDL) Schema

## Status
Accepted

## Context
Different rendering tools, web timeline editors, and AI agents have divergent representations of cuts, crops, and text overlays. A brittle intermediate format causes timestamp drift, desynchronized audio, and caption clipping.

## Decision
We define a canonical, versioned Pydantic v2 data model:
- `EditDecisionList` (EDL) containing `ProjectMetadata`, `SourceMedia`, `ClipSegment`, `CropKeyframes`, `CaptionTrack`, `AudioTrack`, and `BrandOverlay`.
- All operations (CLI commands, Agent tool calls, Web UI actions) produce and mutate validated EDL JSON instances.
- Precise microsecond timestamp representations (`float` seconds with 3 decimal precision) map strictly between original source media time and output short-form time.

## Consequences
- Complete non-destructive editing.
- Full undo/redo and project portability across machines.
- Machine-readable serialization for Agent validation.
