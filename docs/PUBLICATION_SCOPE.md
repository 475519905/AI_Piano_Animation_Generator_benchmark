# Publication scope and provenance

This is a standalone, model-independent evaluator implementation (initial MIT release `v0.1.0` on 2026-11-09; updated to `v0.2.0` on 2026-12-15).
It contains mathematical measurement functions, explicit input validation, bilingual methodology documents (`English` and `简体中文`), and authored synthetic negative controls.
It contains **no** training code, model architecture details, datasets, commit history from internal projects, or DCC assets.

Published:
- reference position, rotation (with per-joint `p95`/`max` localization), fingering, and onset timing comparisons;
- narrowly labeled reference-assigned (`assigned_contact`) and fingering-agnostic (`any_finger_contact`, `note_event_contact`) point-to-key-box proxies;
- descriptive geometric diagnostics for adjacent-finger lateral crossover (`hand_geometry`) and dorsal palm-normal tilt & deviation (`palm_orientation`);
- time-normalized motion derivatives, explicit `not_measured` reporting, and micro/macro aggregation rules;
- split-declaration checks, synthetic negative controls, and automated tests.

Excluded:
- inference, training, solver, or model architecture code, details, and weights;
- datasets, songs, MIDI libraries, recordings, motion-capture corpora, and annotations;
- characters, rigs, bone hierarchies, piano meshes/materials, renders, and commercial deliverables;
- service endpoints, keys, accounts, internal network addresses, and deployment configuration;
- proprietary research files and third-party implementation source.

The MIT license covers the newly authored files in this repository; it does not license any excluded data, models, or third-party assets. NumPy remains under its upstream license.

No model or dataset was benchmarked for this release. Passing automated tests means the covered arithmetic and validation contracts behaved as specified, not that any animation system is accurate, natural, anatomically safe, or ready for production.
