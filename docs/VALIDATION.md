# v0.2.0 verification

Date: 2026-12-15. This documents verification of the **evaluation implementation**, not a model benchmark.

## Automated checks

- 64 unit and integration tests cover arithmetic metrics, per-joint worst-rotation localization, fingering-agnostic frame and note-window contact (`any_finger_contact`, `note_event_contact`), adjacent-finger lateral crossover (`hand_geometry`), dorsal palm-normal upward tilt & angular deviation (`palm_orientation`), strict input/metadata contracts, and multi-performance micro/macro aggregation.
- CLI smoke tests evaluate `identical`, `floating`, `jitter`, `wrong_hand`, `alt_fingering`, `finger_crossover`, and `wrist_roll` synthetic variants, plus split-manifest validation.
- Input/report schema, overwrite protection, non-finite inputs, pickle refusal, explicit missingness, quaternion sign equivalence, unchanged input arrays, per-second derivative units, and SHA-256 provenance digests are covered by automated assertions.

## Expected negative-control & diagnostic behavior

| Synthetic condition | Expected observation |
|---|---|
| Identical arrays | Zero reference pose/orientation error, 100% assigned & fingering-agnostic contact, 0% finger crossover; **`overall_pass` remains `null`** |
| Floating 10 mm | Both `assigned_contact` and `any_finger_contact` / `note_event_contact` fall to `0` under the example's `2.0 mm` tolerance |
| Alternating 4 mm jitter | Time-normalized derivative jerk strongly increases relative to the reference trajectory |
| Wrong-hand label | `fingering` / `hand_accuracy` exposes the label error even when geometric trajectories match |
| Valid alternative fingering (`alt_fingering`) | `assigned_contact` and `exact_accuracy` drop to `0`, while **`any_finger_contact` (`1.0`), `same_hand_surface_contact_ratio` (`1.0`), and `note_event_contact` (`1.0`)** credit the accurate key press |
| Non-thumb crossover (`finger_crossover`) | `hand_geometry` exposes lateral index-over-middle X inversion (`non_thumb_crossover_count > 0`) |
| Excessive palm tilt (`wrist_roll`) | `palm_orientation` exposes `> 90°` dorsal tilt (`inverted_over_90_deg_count > 0`) and `100°` angular deviation against reference |
| Missing collision or event tracks | `not_measured`, never fabricated zeros |

The synthetic fixture is an invented arithmetic trajectory, not a musical performance or recorded motion. Its numeric scores must not be cited as real system performance. No recordings, model checkpoints, datasets, proprietary assets, or private reports were used in these tests.

## CI and reproducibility

The repository includes a read-only GitHub Actions workflow (`.github/workflows/tests.yml`) running on Python 3.9 (`ubuntu-24.04`) and Python 3.12 (`ubuntu-latest`). Action references are pinned to commit SHAs, and tests require no network access, secrets, or external datasets.
