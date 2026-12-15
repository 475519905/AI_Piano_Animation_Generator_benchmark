# Blender / C4D / DCC adapter checklist

This repository **does not ship a validated DCC exporter**. A producer must supply the canonical NPZ arrays.
Do not claim host integration based only on the synthetic examples.

1. Freeze scene, rig, keyboard geometry, unit scale and coordinate transforms. Give the transform a calibration ID (`coordinate_calibration_id`).
2. Iterate the declared frame times, including the same start-time convention as reference MIDI.
   Evaluate animation/deformers/constraints through the host's supported evaluation process before reading positions.
3. Export evaluated fingertip landmarks (`fingertips_m`) and optional dorsal outward palm normals (`palm_normals` for `[right_hand, left_hand]`), not just controller targets. Export named joint/marker positions and rotations with explicit common ID order. Record whether positions represent bones, skin points or artist-defined markers.
4. Transform both reference and prediction into the fixed right-handed keyboard frame (`keyboard_x_right_y_away_z_up`: `+X` low-to-high pitch, `+Y` away from the pianist, `+Z` up) in **meters**. Do not fit the transform to each predicted clip. When flipping or rotating axes, reorder AABB min/max bounds accordingly so `min_xyz <= max_xyz`. Convert quaternions with a documented convention and export `xyzw`.
5. For contact proxies, independently derive expected finger/key contacts (`contact_mask`, `contact_key`) and/or physical note-hold windows (`event_start_s`, `event_end_s`, `event_key`) from the reference annotation.
   Export actual per-frame key bounds if keys move. Distinguish MIDI pedaled sustain duration from physical key-hold release; they are not automatically the same timeline. Declare the annotation policy.
6. Report both reference-assigned contact (`assigned_contact`) and fingering-agnostic contact (`any_finger_contact` / `note_event_contact`) when evaluating end-to-end systems that choose their own fingering.
7. Supply NPZ numeric/Unicode arrays only, and a separate metadata JSON. Avoid pickle, host objects and scene assets.
8. Validate a known 1 cm translation, 180 degree rotation, 1-frame delay, raised fingertip, alternative valid finger choice, adjacent finger crossover, and palm tilt. Check expected errors before running any real evaluation.
9. Compare raw (`raw_prediction`) and final evaluated (`final_evaluated`) motion. Do not measure a controller target and render a different skin result.
10. Point-to-key-box and fingertip-order proxies do not certify full skin/key mesh collision or anatomy. Report true mesh collision audits separately, keeping unmeasured items explicitly `not_measured`.

Adapters must not silently repair missing tracks or fabricate absent labels. If the host cannot evaluate a frame, record an invalid run, not a substituted identity pose. No model, proprietary plugin or DCC binary is required by the scorer itself.
