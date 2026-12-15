"""Generate arithmetic fixtures only: no music, recorded motion, assets or model."""
from pathlib import Path
import argparse, json
import numpy as np


def fixture(fps=30, frames=90):
    t = np.arange(frames, dtype=np.float64) / fps
    tip = np.zeros((frames, 10, 3), dtype=np.float64)
    # Right hand 0..4 (Thumb..Little): increasing +X; Left hand 5..9 (Thumb..Little): decreasing -X
    x_layout = np.array([0.000, 0.025, 0.050, 0.075, 0.100, -0.050, -0.075, -0.100, -0.125, -0.150], dtype=np.float64)
    tip[:, :, 0] = x_layout[None, :]
    tip[:, :, 1] = 0.05
    tip[:, :, 2] = 0.03
    tip[:20, 0, 2] = np.linspace(0.03, 0.0, 20)
    tip[20:60, 0, 2] = 0.0
    tip[60:, 0, 2] = np.linspace(0.0, 0.03, frames - 60)
    mask = np.zeros((frames, 10), bool)
    mask[20:60, 0] = True
    key = np.full((frames, 10), -1, np.int64)
    key[mask] = 0
    bounds = np.array([[[-0.01, 0.0, -0.01], [0.01, 0.1, 0.0]],
                       [[0.015, 0.0, -0.01], [0.035, 0.1, 0.0]]])
    q = np.zeros((frames, 1, 4), dtype=np.float64)
    q[:, :, 3] = 1.0
    normals = np.zeros((frames, 2, 3), dtype=np.float64)
    normals[:, :, 2] = 1.0
    shared = dict(
        time_s=t,
        points_m=tip.copy(),
        point_ids=np.array([f'finger_tip_{i}' for i in range(10)]),
        rotations_xyzw=q,
        rotation_ids=np.array(['synthetic_body']),
        finger_labels=np.array([0], np.int64),
        event_ids=np.array(['synthetic-event-0']),
        event_start_s=np.array([20 / fps], dtype=np.float64),
        palm_normals=normals,
    )
    reference = {
        **shared,
        'contact_mask': mask,
        'contact_key': key,
        'key_bounds_m': bounds,
        'event_end_s': np.array([59 / fps], dtype=np.float64),
        'event_key': np.array([0], np.int64),
    }
    prediction = {**{k: v.copy() for k, v in shared.items()}, 'fingertips_m': tip.copy()}
    metadata = dict(
        schema_version=1,
        sample_id='synthetic-001',
        piece_group='invented-pattern-A',
        performance_id='invented-performance-A',
        coordinate_calibration_id='synthetic-keyboard-v1',
        postprocessing='none',
        position_unit='m',
        coordinate_frame='keyboard_x_right_y_away_z_up',
        finger_order='right_thumb_to_little_then_left_thumb_to_little',
        split='test',
        stage='final_evaluated',
        conditioning='predicted_fingering',
        sampling_unit='full_performance',
        fps=fps,
        contact_tolerance_mm=2.0,
    )
    return prediction, reference, metadata


def main():
    p = argparse.ArgumentParser()
    p.add_argument('output_directory')
    a = p.parse_args()
    out = Path(a.output_directory)
    if out.exists():
        p.error('destination exists; refusing overwrite')
    out.mkdir(parents=True)
    pred, ref, meta = fixture()
    np.savez_compressed(out / 'reference.npz', **ref)
    (out / 'metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    variants = {
        'identical': pred,
        'floating': {k: v.copy() for k, v in pred.items()},
        'jitter': {k: v.copy() for k, v in pred.items()},
        'wrong_hand': {k: v.copy() for k, v in pred.items()},
        'alt_fingering': {k: v.copy() for k, v in pred.items()},
        'finger_crossover': {k: v.copy() for k, v in pred.items()},
        'wrist_roll': {k: v.copy() for k, v in pred.items()},
    }
    for k in ('points_m', 'fingertips_m'):
        variants['floating'][k][..., 2] += 0.010
        variants['jitter'][k][..., 2] += ((-1.0) ** np.arange(len(pred['time_s'])))[:, None] * 0.004
    variants['wrong_hand']['finger_labels'][:] = 5
    # Alternative valid fingering: right index (slot 1) depresses key 0 while right thumb stays raised
    variants['alt_fingering']['finger_labels'][:] = 1
    variants['alt_fingering']['fingertips_m'][:, 0, 0] = -0.020
    variants['alt_fingering']['fingertips_m'][:, 0, 2] = 0.030
    variants['alt_fingering']['fingertips_m'][:, 1, 0] = 0.000
    variants['alt_fingering']['fingertips_m'][20:60, 1, 2] = 0.0
    # Non-thumb adjacent crossover: right index (1) crosses to the right (+X) of right middle (2)
    variants['finger_crossover']['fingertips_m'][20:60, 1, 0] = 0.065
    variants['finger_crossover']['fingertips_m'][20:60, 2, 0] = 0.035
    # Synthetic orientation control: left palm tilted 100 degrees from vertical
    angle = np.radians(100.0)
    variants['wrist_roll']['palm_normals'][:, 1, :] = np.array([np.sin(angle), 0.0, np.cos(angle)])
    for name, data in variants.items():
        np.savez_compressed(out / (name + '.npz'), **data)
    print(out)


if __name__ == '__main__':
    main()
