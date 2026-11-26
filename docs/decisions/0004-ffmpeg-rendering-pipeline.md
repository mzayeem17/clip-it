# ADR 0004: FFmpeg 7.0 + libass Direct Pipeline

## Status
Accepted

## Context
High-level Python wrappers like MoviePy suffer from severe memory leaks, slow rendering times, and poor typography support. We require production-grade rendering with hardware acceleration and professional kinetic typography.

## Decision
1. Standardize on direct FFmpeg 7.0 subprocess execution with strict parameter sanitization.
2. Render kinetic captions via Advanced SubStation Alpha (`.ass`) and FFmpeg's `libass` filtergraph.
3. Automatically select the fastest available hardware encoder:
   - macOS: `h264_videotoolbox`
   - Linux / Windows with NVIDIA: `h264_nvenc`
   - Fallback: `libx264` (multithreaded CPU with `-preset fast`)
4. Apply EBU R128 audio normalization (`loudnorm`) and ducking via FFmpeg native audio filters.

## Consequences
- Up to 10x faster render speeds compared to MoviePy.
- Pristine typographic styling (outlines, shadows, font weight, per-word karaoke highlights).
- Low RAM footprint during batch rendering.
