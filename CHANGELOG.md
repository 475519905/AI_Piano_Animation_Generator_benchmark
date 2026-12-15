# Changelog

## 0.2.0 — 2026-12-15

- **Fingering-agnostic key contact**: added frame-level `any_finger_contact` (including same-hand hit ratio) and note-window `note_event_contact` (`event_end_s`, `event_key`) so valid alternative fingerings can be evaluated alongside reference-assigned contact.
- **Geometric hand & orientation diagnostics**: added `hand_geometry` (separating non-thumb adjacent lateral crossovers and simultaneous-hold inversions from natural thumb-index crossings), `palm_orientation` (dorsal palm-normal upward tilt and reference angular deviation), and per-joint `p95`/`max` rotation error localization (`worst_rotation_id`).
- **Bilingual documentation & naming clarity**: unified primary documentation in English (`docs/PROTOCOL.md`, `docs/METRICS.md`), added Simplified Chinese companion documents (`docs/PROTOCOL.zh-CN.md`, `docs/METRICS.zh-CN.md`), and documented package/module/CLI identifiers (`ai-piano-evaluation` / `piano_eval` / `piano-eval`).

## 0.1.0 — 2026-11-09

Initial public MIT release of the independent piano-animation evaluation protocol.

- Explicit unaligned point/rotation, fingering, onset and reference-assigned key-contact proxy measurements.
- Seconds-based derivative units, strict clocks/IDs, missingness and no universal quality gate.
- Full-performance macro/micro aggregation and split-declaration checks.
- Synthetic generator and 57 tests; no real-model performance claims or private data.
- No inference/training code, models, recordings, rigs, commercial assets or reverse-engineering materials.
