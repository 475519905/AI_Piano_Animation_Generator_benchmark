# Scope and License

`AI_Piano_Animation_Generator_benchmark` (`ai-piano-evaluation`, `v0.2.0`) is a standalone, model-independent offline evaluation toolkit for 3D piano performance animation.

## Included in this repository

- **Core evaluator (`piano_eval`)**: reference position, rotation (with per-joint `p95`/`max` localization), fingering, and onset timing metrics; reference-assigned (`assigned_contact`) and fingering-agnostic (`any_finger_contact`, `note_event_contact`) key-contact metrics; hand geometry (`hand_geometry`) and dorsal palm-orientation (`palm_orientation`) diagnostics; time-normalized motion derivatives; micro/macro multi-performance aggregation; and split-manifest validation.
- **CLI & synthetic fixtures**: `piano-eval` command-line interface, deterministic synthetic fixture generator (`examples/generate_synthetic.py`), example split manifest, and automated unit/integration tests.
- **Documentation**: bilingual protocol and metric specifications (`English` and `简体中文`), data contract, DCC adapter checklist, and verification notes.

## License

All files in this repository are licensed under the [MIT License](../LICENSE). Runtime dependency `numpy` remains under its upstream license.
