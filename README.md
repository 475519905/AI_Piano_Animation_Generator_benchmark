# AI Piano Animation Generator Benchmark

![Piano motion paths and key contact markers](docs/images/piano-evaluation-banner.svg)

A model-independent, offline NumPy toolkit for evaluating 3D piano performance animation.
Compare kinematics, verify both reference-assigned and fingering-agnostic key contact, check geometric hand/palm plausibility, and generate reproducible per-performance JSON reports.

[Protocol](docs/PROTOCOL.md) ([简体中文](docs/PROTOCOL.zh-CN.md)) · [Metrics](docs/METRICS.md) ([简体中文](docs/METRICS.zh-CN.md)) · [Data Contract](docs/DATA_SPEC.md) · [Releases](https://github.com/475519905/AI_Piano_Animation_Generator_benchmark/releases) · [MIT License](LICENSE)

## What it covers

- **Fingering & onset timing**: exact and hand-level accuracy with explicit abstention (`-1`) tracking and signed/unsigned onset errors
- **Reference-assigned & fingering-agnostic key contact**: distinguishes valid alternative fingerings (`any_finger_contact`, `note_event_contact`) from missed or floating keys (`assigned_contact`)
- **Pose, per-joint rotation & motion derivatives**: unaligned coordinate RMSE vs. 3D point distance (MPJPE), per-joint `p95`/`max` quaternion error localization, and time-normalized speed/acceleration/held-key jerk
- **Geometric hand & palm diagnostics**: adjacent non-thumb vs. thumb-index lateral crossover (`hand_geometry`) and dorsal palm-normal upward tilt & angular deviation (`palm_orientation`)
- **Reproducible reporting**: strict schema validation, explicit `not_measured` status, micro/macro full-performance aggregation, split-declaration checks, and input/evaluator SHA-256 provenance

![Export motion, evaluate, and review reports](docs/images/evaluation-workflow.svg)

## Package & CLI naming

| Role | Identifier |
|---|---|
| Repository | `AI_Piano_Animation_Generator_benchmark` |
| Python distribution (`pip`) | `ai-piano-evaluation` (`v0.2.0`) |
| Python import package | `piano_eval` |
| Command-line entrypoint | `piano-eval` (or `python -m piano_eval`) |

## Get started

Requires Python 3.9+ and `numpy>=1.24,<3`.

```sh
git clone https://github.com/475519905/AI_Piano_Animation_Generator_benchmark.git
cd AI_Piano_Animation_Generator_benchmark
python -m pip install -e .

python examples/generate_synthetic.py .demo
piano-eval evaluate --prediction .demo/identical.npz --reference .demo/reference.npz --metadata .demo/metadata.json --output .demo/identical-report.json
piano-eval evaluate --prediction .demo/alt_fingering.npz --reference .demo/reference.npz --metadata .demo/metadata.json --output .demo/alt-fingering-report.json
piano-eval evaluate --prediction .demo/wrist_roll.npz --reference .demo/reference.npz --metadata .demo/metadata.json --output .demo/wrist-roll-report.json
piano-eval check-splits examples/splits.synthetic.json --hold-out-performers --output .demo/split-check.json
```

[Run an evaluation](docs/DATA_SPEC.md) · [Explore the metrics](docs/METRICS.md) · [Connect your animation workflow](docs/ADAPTER_CHECKLIST.md) · [Verification & negative controls](docs/VALIDATION.md)
