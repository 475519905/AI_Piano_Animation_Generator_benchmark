# Piano Animation Evaluation Protocol (v0.2.0)

> Language: **English** | [简体中文](PROTOCOL.zh-CN.md)

## A. Separate the evaluation stages

Evaluate each stage of the pipeline independently rather than collapsing them into a single metric:

1. **MIDI to hand / finger assignment**: label agreement against a reference fingering annotation.
2. **Reference-conditioned motion generation**: motion error when reference fingering is supplied as input.
3. **End-to-end motion generation**: motion and key contact when a system predicts its own fingering.
4. **Final evaluated DCC output**: the actual animation after rig constraints, retargeting, and curve interpolation.
5. **Visual and musical plausibility**: blinded human review and evaluated-mesh collision audits.

This toolkit provides reproducible numerical measurements for items 1–4, complementing visual and mesh-level review in item 5.

## B. Freeze splits and baselines

- **Group by musical work and recorded performance.** Keep clips from the same recording, alternate camera angles, tempo-scaled variants, and transpositions in the same split. Assign arrangements of the same work to a shared `piece_group` and document near-duplicate grouping rules.
- **Control performer and instrument splits** separately when evaluating generalization to unseen pianists or instruments.
- **Maintain disjoint `train`, `validation`, and `test` sets.** Select hyperparameters and thresholds on `validation`, and reserve `test` for final reporting.
- **Validate split manifests.** Run `piano-eval check-splits` to verify that `piece_group`, `performance_id`, and (with `--hold-out-performers`) `performer_id` do not overlap across splits.
- **Keep synthetic controls separate.** Use synthetic fixtures to verify scorer behavior and negative controls rather than pooling them with real performance evaluations.

## C. Fix coordinates, clocks, and sampling

- Canonical SI units and axes: **meters**, **seconds**, right-handed keyboard frame (`keyboard_x_right_y_away_z_up`: `+X` toward higher pitch/right, `+Y` away from the seated pianist, `+Z` upward), and fixed point/finger/rotation/event IDs.
- Keep MIDI event IDs, tempo maps, note onset/release conventions, reference fingering provenance, and abstention policies traceable.
- Record `conditioning` (`predicted_fingering`, `reference_fingering`, or `not_applicable`) so reference-conditioned and end-to-end runs are tracked separately.
- Freeze `fps` and resampling before scoring. Perform resampling in an explicit, versioned adapter step; the scorer rejects mismatched or non-uniform timestamps rather than interpolating implicitly.
- Evaluate every compared system on the same reference archive, timestamps, and full-performance boundaries without per-clip time shifts, root translations, or Procrustes alignments.

## D. Measure both raw output and final evaluated animation

Raw outputs isolate direct predictions; final evaluated animations reflect deliverable output. Record `raw_prediction` and `final_evaluated` in separate reports. Because postprocessing (kinematic constraints, smoothing, contact projection) can improve key contact while altering orientation or high-frequency jerk, report both stages under a single frozen configuration.

When exporting final animation from a host application, read **evaluated world-space joints, fingertips, and dorsal palm normals** rather than unevaluated controller targets.

## E. Metrics, alternative fingerings, and explicit missingness

Report each metric from [METRICS.md](METRICS.md) with its unit, eligible sample count, `p95` / `max`, and explicit `not_measured` status when optional inputs are absent.

- **Alternative valid fingerings**: Because piano fingering is non-unique, report **fingering-agnostic contact** (`any_finger_contact` and/or `note_event_contact`) alongside `assigned_contact` to distinguish valid alternative fingerings from missed keys.
- **Geometric and orientation diagnostics**: Averaging rotation error across many joints can mask localized twist on an individual joint. Inspect per-joint worst rotation (`worst_rotation_id`), dorsal palm-normal upward tilt and angular deviation (`palm_orientation`), and lateral adjacent-finger crossover (`hand_geometry`, separating natural thumb-under crossings from non-thumb inversions during simultaneous holds).
- **Explicit `not_measured` status**: Absent optional inputs emit `not_measured` rather than default zeros.
- **Per-metric reporting**: Metrics are reported individually without a composite score or built-in pass/fail gate; define any project-specific acceptance thresholds on the validation set.

## F. Negative controls for scorers and adapters

Verify that the pipeline exposes the following failure modes:

- **Stationary hands**: zero jerk, exposed by contact and pose metrics.
- **Wrong hand, single-finger collapse, or abstention (`-1`)**: exposed by exact accuracy, hand accuracy, and prediction coverage.
- **Valid alternative fingering**: penalized by `assigned_contact` and `fingering`, credited by `any_finger_contact` and `note_event_contact`.
- **Floating 10 mm above keys, Y-axis overshoot off the key, or deep key penetration**: rejected because XY bounds and Z surface tolerance must hold simultaneously.
- **High-frequency jitter**: increases time-normalized jerk (`mm/s^3`).
- **Adjacent non-thumb finger crossover and excessive palm tilt**: exposed by `hand_geometry` and `palm_orientation`.
- **Time shifts, reordered marker IDs, mismatched event IDs, or mixed stages/conditionings**: rejected with a validation error.

## G. Blinded human review guidelines

- Freeze stratified clip sampling ahead of time—covering rapid repeated notes, wide chords, leaps, thumb-under crossings, sustained holds, and rests—and include failure cases.
- Match camera angle, resolution, `fps`, audio loudness, playback speed, and clip duration across systems; randomize presentation order and blind system/version labels.
- Score dimensions separately: key-to-audio correspondence, hand shape & fingering believability, motion continuity, upper-body posture, and overall usability.
- Recruit trained pianists when evaluating performance realism; report rater count, background, score distributions, inter-rater agreement, and pairwise preferences.
- Compute confidence intervals by resampling independent performances or `piece_group` clusters rather than individual frames.

## H. Reproducible reporting checklist

Attach to every evaluation report: protocol & tool version, evaluator SHA-256, input schema & units, adapter/calibration ID, split manifest & near-duplicate rules, input archive SHA-256 digests, system version identifiers, random seeds, postprocessing config, `stage` & `conditioning`, per-performance JSON reports, micro/macro aggregation rules, `not_measured` items, failure examples, and compute cost.
