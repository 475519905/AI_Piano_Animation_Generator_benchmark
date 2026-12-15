# Data Contract v1 (Evaluator v0.2.0)

The CLI reads **prediction.npz**, **reference.npz**, and **metadata.json**. NPZ loading uses `allow_pickle=False` and rejects object arrays. Unknown array or metadata keys are rejected to catch schema typos.

## Canonical conventions

- Positions: meters, keyboard-local **right-handed** coordinates: X toward higher notes/right, Y away from the seated pianist, Z upward (`keyboard_x_right_y_away_z_up`). Freeze the instrument calibration before evaluation.
- Time: seconds in a shared clock, uniformly sampled at explicit `fps`. No automatic offset correction, interpolation, crop, root alignment, scale fit, or dynamic time warping.
- Finger slots and labels: right thumb/index/middle/ring/little = `0..4`, left thumb..little = `5..9`.
- Palm normal slots: `[0, 1]` = `[right_hand, left_hand]` outward dorsal palm normals (pointing toward `+Z` when palms face the keyboard).
- Each sample represents one complete performance under the declared protocol.
- `T` = frames, `J` = chosen matched points, `B` = matched rotations, `N` = aligned note events, `K` = keys. Key index order is fixed by the adapter and reference generator; the scorer does not infer MIDI pitch mapping.

## Arrays

| Key | Prediction | Reference | Type / shape |
|---|---|---|---|
| `time_s` | required | required | finite numeric `(T,)`, nonempty, same values |
| `points_m` | optional | optional | finite numeric `(T,J,3)` |
| `point_ids` | required when point error is measured | same | unique nonempty Unicode strings `(J,)`, same order |
| `rotations_xyzw` | optional | optional | finite numeric `(T,B,4)`, nonzero quaternion |
| `rotation_ids` | required with paired rotations | same | unique nonempty Unicode strings `(B,)`, same order |
| `finger_labels` | optional | optional | integer `(N,)`; prediction `-1..9`, reference `0..9` |
| `event_start_s` | optional | optional | finite numeric `(N,)`, animation event times vs reference MIDI/note start times |
| `event_end_s` | not allowed | optional (v0.2) | finite numeric `(N,)`, `>= event_start_s`, physical key-release end time for `note_event_contact` |
| `event_key` | not allowed | optional (v0.2) | integer `(N,)`, `0..K-1` target key index for `note_event_contact` |
| `event_ids` | required for fingering/timing | same (and validated if present for note events) | unique nonempty Unicode strings `(N,)`, same order |
| `fingertips_m` | optional | optional, not used as a target trajectory by this key | finite numeric `(T,10,3)` |
| `palm_normals` | optional (v0.2) | optional (v0.2) | finite nonzero numeric `(T,2,3)`, `[right_hand, left_hand]` dorsal outward normals |
| `contact_mask` | not allowed | optional | **boolean** `(T,10)`, independently derived expected contact/hold intervals |
| `contact_key` | not allowed | optional | integer `(T,10)`, `-1` inactive, `0..K-1` active |
| `key_bounds_m` | not allowed | optional | numeric `(K,2,3)` or `(T,K,2,3)`, min corner then max corner |

Include fingertip positions in `points_m` with explicit IDs to compute their reference position errors. `fingertips_m` is used for temporal derivatives, `hand_geometry` crossover checks, and key-contact metrics (`assigned_contact`, `any_finger_contact`, `note_event_contact`). Frames or note sets with no eligible reference contacts emit `not_measured`. Point, rotation, palm-normal, and event modalities without the required arrays emit `not_measured`.

Use per-frame `key_bounds_m` `(T, K, 2, 3)` when keys animate; static `(K, 2, 3)` boxes assume fixed key geometry. Derive reference `contact_mask` independently from the reference annotation.

## Metadata

Required fields (see `examples/generate_synthetic.py`):

```json
{
  "schema_version": 1,
  "sample_id": "anonymous-sample-001",
  "piece_group": "work-and-all-arrangements-001",
  "performance_id": "recording-001",
  "coordinate_calibration_id": "frozen-keyboard-calibration-v1",
  "postprocessing": "none",
  "position_unit": "m",
  "coordinate_frame": "keyboard_x_right_y_away_z_up",
  "finger_order": "right_thumb_to_little_then_left_thumb_to_little",
  "split": "test",
  "stage": "final_evaluated",
  "conditioning": "predicted_fingering",
  "sampling_unit": "full_performance",
  "fps": 30,
  "contact_tolerance_mm": 2.0
}
```

- `stage`: `raw_prediction` or `final_evaluated`.
- `conditioning`: `predicted_fingering`, `reference_fingering`, or `not_applicable`.
- `contact_tolerance_mm`: required when measuring any key-contact metric.
- `postprocessing`: identifies a fixed configuration; generate separate reports for different variants.

Reports include input SHA-256 digests, evaluator-source SHA-256, Python/NumPy versions, sample counts, and explicit `not_measured` entries. Input hashes are verified before and after evaluation so mid-run file changes raise an error.

## Batch aggregation

```sh
piano-eval aggregate report-a.json report-b.json --output aggregate.json
```

Aggregate one report per distinct `performance_id` (duplicate `performance_id` entries, such as synthetic variants of the same sequence, are rejected). Pooled reports must share the same tool version, `fps`, `stage`, `conditioning`, `split`, `postprocessing`, and `contact_tolerance_mm`; pose aggregation also requires matching point schemas. Micro results pool numerators and denominators; macro results weight each performance equally while reporting missing counts.

## Split declaration check

Create a list of `{sample_id, piece_group, performance_id, split}` records (optionally including `performer_id`):

```sh
piano-eval check-splits split-manifest.json --output split-check.json
# To enforce disjoint performers across splits:
piano-eval check-splits split-manifest.json --hold-out-performers --output performer-check.json
```

Any `piece_group` or `performance_id` reused across splits is rejected. With `--hold-out-performers`, `performer_id` overlap across splits is also rejected.
