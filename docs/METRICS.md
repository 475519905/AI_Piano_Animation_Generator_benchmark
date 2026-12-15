# Metric Definitions (v0.2.0)

> Language: **English** | [简体中文](METRICS.zh-CN.md)

All metrics are reported per complete independent performance. By design, the scorer emits no composite score, leaderboard rank, or boolean pass/fail verdict (`overall_pass: null`, `overall_score: null`). Canonical position inputs are in **meters** (`keyboard_x_right_y_away_z_up`); `T` is frame count and `J` is matched point/joint count on a shared uniform clock.

## 1. Position error: never conflate coordinate RMSE with 3D point distance

Let `d[t, j, c] = predicted[t, j, c] - reference[t, j, c]` for axis `c in {0, 1, 2}`:

- `coordinate_rmse_mm = 1000 * sqrt(sum(d^2) / (3 * T * J))`
- `mean_point_error_mm = 1000 * sum(norm(d[t, j, :])) / (T * J)`
- `point_distance_mm` additionally reports `mean`, `p50`, `p95`, `max`, and `count` of Euclidean 3D point distances.

When points correspond to named skeletal joints, `mean_point_error_mm` is **unaligned** MPJPE in the frozen keyboard frame—with no root translation removal, scale fit, or Procrustes alignment. If every axis errs by `1 mm`, `coordinate_rmse_mm` is `1 mm` whereas 3D point distance is `sqrt(3) mm`; never report one under the name of the other.

In multi-performance aggregation:
- **Micro RMSE** sums squared coordinate errors and coordinate counts across performances before taking `sqrt`—it is **not** a weighted average of per-song RMSEs.
- **Macro RMSE** weights each complete performance equally.

## 2. Rotation error and worst-joint localization

Quaternions use `(x, y, z, w)` order and are normalized on a copy (input arrays are never mutated):

`theta_deg = degrees(2 * arccos(clip(|dot(q_pred, q_ref)|, 0, 1)))`

The absolute dot product respects quaternion double cover (`q` and `-q` represent the same rotation). Zero or near-zero quaternions (`norm < 1e-12`) are rejected.

Because pooling multiple joints into a single mean can mask localized angular error on an individual joint, v0.2 additionally reports per-joint `p95` and `max` geodesic errors (`per_joint_p95_degrees`, `per_joint_max_degrees`) and identifies `worst_rotation_id`, `worst_joint_p95_degrees`, and `worst_joint_max_degrees` whenever `rotation_ids` are supplied.

## 3. Fingering and onset timing

Canonical finger labels map right thumb..little to `0..4` and left thumb..little to `5..9`. Reference labels must lie in `0..9`; predictions may additionally emit `-1` for explicit abstention. Abstentions count as errors in the denominator while lowering `prediction_coverage`—accuracy cannot be inflated by skipping notes.

- `exact_accuracy`: exact label matches on aligned `event_ids` divided by total reference events.
- `hand_accuracy`: matching hand (`label // 5`) divided by total reference events (abstentions count as wrong).
- `confusion_reference_rows_prediction_columns_0_to_9_then_abstain`: `10 x 11` integer matrix.
- `onset_timing`: `predicted_start_s - reference_start_s` on matched `event_ids`, reporting `signed_mean_ms` plus `mean`, `p50`, `p95`, and `max` absolute error in milliseconds.

This is not an unaligned note-transcription matcher: mismatched or reordered `event_ids` are rejected outright.

## 4. Key-contact proxies: reference-assigned vs. fingering-agnostic (v0.2)

Key geometry `key_bounds_m` provides static `(K, 2, 3)` or dynamic per-frame `(T, K, 2, 3)` axis-aligned `[min_xyz, max_xyz]` boxes in meters. A fingertip `tip = (x, y, z)` achieves surface contact with target key `k` at frame `t` iff:

1. **XY containment**: `min_x <= x <= max_x` and `min_y <= y <= max_y` (X-only alignment never counts as a hit), and
2. **Z surface proximity**: `|z - max_z| <= contact_tolerance_mm / 1000`, where `contact_tolerance_mm` must be explicitly declared in `metadata.json` (the synthetic example's `2.0 mm` is an illustration, not a universal standard).

Three complementary contact scopes are reported:

- **`assigned_contact` (reference-finger conditional)**: checks whether the exact reference-assigned finger `(t, f_ref)` touches `contact_key[t, f_ref]`, plus `target_key_point_penetration_mm` (`max(max_z - z, 0) * 1000` inside XY).
- **`any_finger_contact` (frame-level fingering-agnostic, v0.2)**: deduplicates active reference obligations `(t, k)` from `(contact_mask, contact_key)` and checks whether **any** of the 10 predicted fingertips contacts key `k` at frame `t`. Also reports `same_hand_surface_contact_ratio` (any finger from the reference hand) and `xy_matched_min_vertical_error_mm`. Valid alternative fingerings score low on `assigned_contact` while remaining high on `any_finger_contact`.
- **`note_event_contact` (note-window fingering-agnostic, v0.2)**: requires only `(event_start_s, event_end_s, event_key, key_bounds_m)`—no reference finger labels or per-frame `contact_mask` needed. For each note window overlapping at least one sampled timestamp (`time_s in [start, end]`), reports `event_hit_ratio` (target key contacted on `>= 1` frame in the window), `onset_frame_hit_ratio` (hit on the first sampled frame of the window), `active_window_frame_contact_ratio`, and `unsampled_events`. Note: `event_end_s` should represent physical key release rather than pedaled acoustic decay.

All three are point-to-AABB-top proxies and never certify skin-to-key mesh collision (`full_mesh_collision: not_measured`).

## 5. Temporal derivatives and held-key jerk

With uniform frame step `dt = 1 / fps` and no implicit smoothing:

- `speed = norm(diff(p, n=1)) * 1000 * fps` (`mm/s`)
- `acceleration = norm(diff(p, n=2)) * 1000 * fps^2` (`mm/s^2`)
- `jerk = norm(diff(p, n=3)) * 1000 * fps^3` (`mm/s^3`)

Third differences span 4 consecutive samples. `held_jerk` restricts evaluation strictly to 4-frame windows where `contact_mask` is continuously `True` for that finger; sequences without 4-frame holds report `not_measured`. Time-normalized units remove trivial frame-step scaling but do not make statistics invariant across different sampling rates or interpolation filters. Low jerk alone can merely reflect frozen/stiff hands.

## 6. Geometric hand and palm-orientation diagnostics (v0.2)

- **`hand_geometry` (adjacent-finger lateral X-order crossover)**:
  In `keyboard_x_right_y_away_z_up` with palms facing the keys, anatomical left-to-right (`+X`) finger order is `0, 1, 2, 3, 4` (`Thumb..Little`) on the right hand and `9, 8, 7, 6, 5` (`Little..Thumb`) on the left hand. For each adjacent pair `(left_slot, right_slot)`, lateral crossover depth is `max(0, x[left_slot] - x[right_slot]) * 1000` (`mm`).
  - **Non-thumb adjacent pairs** (`(1,2), (2,3), (3,4), (9,8), (8,7), (7,6)`): reported separately (`non_thumb_crossover_ratio`, `non_thumb_active_crossover_depth_mm`) and, when `contact_mask` is available, conditionally during simultaneous two-finger holds (`simultaneous_contact_non_thumb_crossover`).
  - **Thumb-index pairs** (`(0,1), (6,5)`): reported descriptively (`thumb_index_crossover_ratio`), since thumb-under and finger-over crossings occur naturally in scale and arpeggio passages.
- **`palm_orientation` (dorsal palm-normal upward tilt & angular deviation)**:
  Given optional `palm_normals` `(T, 2, 3)` (`[right_hand, left_hand]` outward dorsal palm normals), measures:
  - `dorsal_tilt_from_up_degrees`: `degrees(arccos(clip(n_hat . +Z, -1, 1)))` (`0°` = level dorsal-up palm, `> 60°` = `sideways_over_60_deg_ratio`, `> 90°` = supinated/inverted palm `inverted_over_90_deg_ratio`).
  - `reference_angular_drift_degrees`: when reference `palm_normals` are also supplied, measures `degrees(arccos(clip(n_pred . n_ref, -1, 1)))` and `drift_over_30_deg_ratio` between predicted and reference palm orientations.

## 7. Missingness, validation failures, and aggregation

- Absent optional inputs emit `{"status": "not_measured", "reason": ...}`—never synthetic zeros.
- Timeline/ID mismatches, `NaN`/`Inf`, zero norms, out-of-range keys, or mixed protocol metadata raise `ValueError` immediately.
- `aggregate` reports both `measured_performances` and `missing_performances` per metric, computes micro metrics from pooled numerators/denominators, computes macro metrics as equal-weight means over complete performances, and never averages percentiles (`p95`).
