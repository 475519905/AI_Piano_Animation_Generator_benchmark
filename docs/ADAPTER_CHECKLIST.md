# Blender / C4D / DCC Adapter Checklist

Follow this checklist when writing an exporter from Blender, Cinema 4D, or another DCC tool into the canonical NPZ + metadata format.

1. Freeze the scene, rig, keyboard geometry, unit scale, and coordinate transforms, and record a calibration identifier (`coordinate_calibration_id`).
2. Iterate the declared frame times using the same start-time convention as the reference MIDI. Evaluate animation, deformers, and constraints through the host's evaluation pipeline before reading positions.
3. Export evaluated fingertip landmarks (`fingertips_m`) and optional dorsal outward palm normals (`palm_normals` for `[right_hand, left_hand]`) rather than unevaluated controller targets. Export named joint/marker positions and rotations with a shared ID order, and record whether positions represent bones, skin points, or custom markers.
4. Transform both reference and prediction into the fixed right-handed keyboard frame (`keyboard_x_right_y_away_z_up`: `+X` low-to-high pitch, `+Y` away from the pianist, `+Z` up) in **meters**, applying the same fixed transform across all clips. When flipping or rotating axes, reorder AABB min/max bounds so `min_xyz <= max_xyz`. Convert quaternions with a documented convention and export `xyzw`.
5. For contact metrics, derive expected finger/key contacts (`contact_mask`, `contact_key`) and/or physical note-hold windows (`event_start_s`, `event_end_s`, `event_key`) from the reference annotation. Export per-frame key bounds when keys animate, and distinguish MIDI pedaled sustain duration from physical key-hold release.
6. Report both reference-assigned contact (`assigned_contact`) and fingering-agnostic contact (`any_finger_contact` / `note_event_contact`) when evaluating end-to-end systems that predict their own fingering.
7. Export numeric and Unicode arrays in `.npz` alongside a separate `metadata.json` (no pickled objects).
8. Verify the adapter against known perturbations—1 cm translation, 180° rotation, 1-frame delay, raised fingertip, alternative valid finger choice, adjacent finger crossover, and palm tilt—before running full evaluations.
9. Export both raw (`raw_prediction`) and final evaluated (`final_evaluated`) motion so metrics reflect the rendered skin/joint output.
10. Do not silently fill missing tracks or fabricate absent labels; fail the export if a frame cannot be evaluated.
