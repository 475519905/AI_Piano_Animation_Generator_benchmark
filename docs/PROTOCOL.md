# Piano Animation Evaluation Protocol (v0.2.0)

> Language: **English** | [简体中文](PROTOCOL.zh-CN.md)

## A. Separate the evaluation questions first

Do not collapse distinct evaluation questions into a single "accuracy" headline:

1. **MIDI to hand / finger assignment**: label agreement against a reference fingering annotation.
2. **Reference-conditioned motion generation**: motion error when reference fingering is supplied as input.
3. **End-to-end motion generation**: motion and key contact when a system predicts its own fingering.
4. **Final evaluated DCC output**: the actual animation after rig constraints, retargeting, and curve interpolation.
5. **Visual and musical plausibility**: independent blinded human review and true evaluated-mesh collision audits.

This toolkit implements reproducible numerical measurements for items 1–4; it never equates them automatically with item 5.

## B. Freeze splits and baselines

- **Use data you have the right to evaluate.** Open-sourcing an evaluator does not automatically re-license recordings, weights, character rigs, or piano assets.
- **Group by musical work and recorded performance.** Clips from the same recording, alternate camera angles, tempo-scaled variants, or transpositions must never straddle `train` and `test`. Arrangements of the same work belong in the same `piece_group`; document near-duplicate rules explicitly.
- **Control performer and instrument splits** separately whenever claiming generalization to unseen pianists or pianos—holding out song titles alone is insufficient.
- **Maintain disjoint `train`, `validation`, and `test` sets.** Select parameters on `validation`; report on `test`. Once `test` results guide method changes, that split becomes development data and can no longer be described as "unseen".
- **Declaration checks are necessary, not sufficient.** `piano-eval check-splits` verifies manifest declarations, not recording fingerprints or sealed-test discipline.
- **Keep synthetic negative controls separate.** Synthetic counterexamples verify the scorer's arithmetic and failure exposure; never cite synthetic control runs as real benchmark scores.

## C. Fix coordinates, clocks, and sampling

- Canonical SI units and axes: **meters**, **seconds**, right-handed keyboard frame (`keyboard_x_right_y_away_z_up`: `+X` toward higher pitch/right, `+Y` away from the seated pianist, `+Z` upward), and fixed point/finger/rotation/event IDs.
- Keep MIDI event IDs, tempo maps, note onset/release conventions, reference fingering provenance, and abstention policies traceable.
- Disclose `conditioning` (`predicted_fingering`, `reference_fingering`, or `not_applicable`). Never present reference-conditioned error as end-to-end quality.
- Freeze `fps` and resampling before scoring. Perform resampling in an explicit, versioned adapter step; the scorer rejects mismatched or non-uniform timestamps rather than interpolating silently.
- Evaluate every compared system on the exact same reference archive, timestamps, and full-performance boundaries. Do not fit per-clip time shifts, root translations, or Procrustes alignments behind the scenes.

## D. Measure both raw output and final evaluated animation

Raw outputs isolate direct predictions; final evaluated animations reflect deliverable output. Record `raw_prediction` and `final_evaluated` in separate reports. Postprocessing (kinematic constraints, smoothing, contact projection) can improve key contact while altering orientation or high-frequency jerk—report both stages under a single frozen configuration rather than tuning per test piece.

When exporting final animation from a host application, read **evaluated world-space joints, fingertips, and dorsal palm normals**, not unevaluated controller targets.

## E. Metrics, alternative fingerings, and explicit missingness

Report each metric from [METRICS.md](METRICS.md) with its unit, eligible sample count, `p95` / `max`, and explicit `not_measured` status when inputs are absent.

- **Alternative valid fingerings**: Piano fingering is non-unique, and posture admits stylistic variation. Disagreement with a single reference fingering is not proof of an unplayable choice. Report **fingering-agnostic contact** (`any_finger_contact` and/or `note_event_contact`) alongside `assigned_contact` so systems that press the target key on time with a different valid finger are distinguished from systems that miss the key.
- **Geometric and orientation diagnostics**: Averaging rotation error across many joints can mask localized twist on an individual joint. Inspect per-joint worst rotation (`worst_rotation_id`), dorsal palm-normal upward tilt and angular deviation (`palm_orientation`), and lateral adjacent-finger crossover (`hand_geometry`, separating natural thumb-under crossings from non-thumb inversions during simultaneous holds).
- **Unmeasured modalities stay `not_measured`**: Full skin-to-key mesh collision, self-collision, pedal acoustics, and human blind ratings must never be reported as `0` when unmeasured.
- **No arbitrary universal gate**: This repository deliberately sets `overall_pass: null` and `overall_score: null`. If a project requires acceptance thresholds, preregister them on a validation set with human review before running `test`.

## F. Required negative controls for every scorer and adapter

Verify that the pipeline exposes—rather than rewards—the following failure modes:

- **Stationary hands**: zero jerk, but exposed immediately by contact and pose metrics.
- **Wrong hand, single-finger collapse, or abstention (`-1`)**: exposed by exact accuracy, hand accuracy, and prediction coverage.
- **Valid alternative fingering**: penalized by `assigned_contact` and `fingering`, but credited by `any_finger_contact` and `note_event_contact`.
- **Floating 10 mm above keys, Y-axis overshoot off the key, or deep key penetration**: rejected because XY bounds and Z surface tolerance must hold simultaneously.
- **High-frequency jitter**: increases time-normalized jerk (`mm/s^3`).
- **Adjacent non-thumb finger crossover and excessive palm tilt**: exposed by `hand_geometry` and `palm_orientation`.
- **Time shifts, reordered marker IDs, mismatched event IDs, or mixed stages/conditionings**: rejected outright with an error.

## G. Blinded human review guidelines (methodology specification)

- Freeze stratified clip sampling ahead of time—covering rapid repeated notes, wide chords, leaps, thumb-under crossings, sustained holds, and rests—and retain failure cases.
- Match camera angle, resolution, `fps`, audio loudness, playback speed, and clip duration across systems; randomize presentation order and blind system/version labels.
- Score dimensions separately: key-to-audio correspondence, hand shape & fingering believability, motion continuity, upper-body posture, and overall usability.
- Recruit trained pianists when evaluating performance realism; report rater count, background, raw score distributions, inter-rater agreement, and pairwise preferences—not cherry-picked screenshots.
- Compute confidence intervals by resampling independent performances / `piece_group` clusters, never by treating adjacent video frames as independent samples.

## H. Reproducible publication checklist

Attach to every evaluation report: protocol & tool version, evaluator SHA-256, input schema & units, adapter/calibration ID, anonymized split manifest & near-duplicate rules, input archive SHA-256 digests, system version identifiers, random seeds, postprocessing config, `stage` & `conditioning`, per-performance JSON reports, micro/macro aggregation rules, explicit `not_measured` items, failure examples, and compute cost.
