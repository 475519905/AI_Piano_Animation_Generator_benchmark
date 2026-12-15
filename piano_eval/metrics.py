"""Independent, model-free piano animation measurements. SI inputs; no alignment."""
import numpy as np

# Canonical keyboard +X ordering (low-to-high pitch, left-to-right for the seated pianist):
# Right hand slots 0..4 = Thumb..Little; Left hand slots 5..9 = Thumb..Little (so Little..Thumb = 9..5).
NON_THUMB_ADJACENT_PAIRS = ((1, 2), (2, 3), (3, 4), (9, 8), (8, 7), (7, 6))
THUMB_INDEX_PAIRS = ((0, 1), (6, 5))


def numeric(value, name, ndim=None):
    a = np.asarray(value)
    if a.dtype.kind not in 'fiu' or (ndim is not None and a.ndim != ndim):
        raise ValueError(f'{name}: expected a numeric array with ndim={ndim}')
    a = a.astype(np.float64, copy=True)
    if not np.isfinite(a).all():
        raise ValueError(f'{name}: non-finite values')
    return a


def summary(values, unit):
    a = numeric(values, 'values').reshape(-1)
    if not a.size:
        return {'status': 'not_measured', 'count': 0, 'unit': unit, 'reason': 'no eligible samples'}
    return {'status': 'measured', 'count': int(a.size), 'unit': unit,
            'mean': float(a.mean()), 'p50': float(np.percentile(a, 50)),
            'p95': float(np.percentile(a, 95)), 'max': float(a.max())}


def point_errors(prediction, reference):
    p = numeric(prediction, 'prediction', 3)
    r = numeric(reference, 'reference', 3)
    if p.shape != r.shape or p.shape[-1] != 3 or not p.shape[0] or not p.shape[1]:
        raise ValueError('point arrays must share nonempty (T,J,3) shape')
    delta = p - r
    distances = np.linalg.norm(delta, axis=-1)
    sse = float(np.sum(delta * delta))
    return {'status': 'measured', 'alignment': 'none',
            'coordinate_rmse_mm': float(np.sqrt(sse / delta.size) * 1000),
            'mean_point_error_mm': float(distances.mean() * 1000),
            'point_distance_mm': summary(distances * 1000, 'mm'),
            'squared_coordinate_error_sum_m2': sse, 'coordinate_count': int(delta.size),
            'point_distance_sum_m': float(distances.sum()), 'point_count': int(distances.size)}


def rotation_errors(prediction, reference, rotation_ids=None):
    p = numeric(prediction, 'prediction rotations', 3)
    r = numeric(reference, 'reference rotations', 3)
    if p.shape != r.shape or p.shape[-1] != 4 or not p.shape[0] or not p.shape[1]:
        raise ValueError('quaternions must share nonempty (T,J,4) xyzw shape')
    pn, rn = np.linalg.norm(p, axis=-1, keepdims=True), np.linalg.norm(r, axis=-1, keepdims=True)
    if not np.isfinite(pn).all() or not np.isfinite(rn).all() or np.any(pn < 1e-12) or np.any(rn < 1e-12):
        raise ValueError('zero/near-zero quaternion is not a valid rotation')
    dot = np.abs(np.sum((p / pn) * (r / rn), axis=-1))
    angles = np.degrees(2 * np.arccos(np.clip(dot, 0, 1)))
    out = summary(angles, 'degrees')
    if rotation_ids is not None:
        ids = list(rotation_ids)
        if len(ids) != angles.shape[1]:
            raise ValueError('rotation_ids length must match joint axis')
        per_p95 = {ids[j]: float(np.percentile(angles[:, j], 95)) for j in range(len(ids))}
        per_max = {ids[j]: float(angles[:, j].max()) for j in range(len(ids))}
        worst_idx = int(np.argmax([angles[:, j].max() for j in range(len(ids))]))
        worst_id = ids[worst_idx]
        out.update(worst_rotation_id=worst_id,
                   worst_joint_max_degrees=per_max[worst_id],
                   worst_joint_p95_degrees=per_p95[worst_id],
                   per_joint_p95_degrees=per_p95,
                   per_joint_max_degrees=per_max)
    return out


def integers(value, name):
    a = np.asarray(value)
    if a.dtype.kind not in 'iu':
        raise ValueError(f'{name}: integer labels required')
    return a.astype(np.int64, copy=False)


def fingering(prediction, reference):
    p, r = integers(prediction, 'predicted fingering'), integers(reference, 'reference fingering')
    if p.ndim != 1 or p.shape != r.shape:
        raise ValueError('fingering arrays must share (N,) shape')
    if np.any((r < 0) | (r > 9)) or np.any((p < -1) | (p > 9)):
        raise ValueError('reference must be 0..9; prediction may additionally use -1 abstention')
    if not r.size:
        return {'status': 'not_measured', 'reason': 'no reference events', 'events': 0}
    valid = p >= 0
    exact = int(np.count_nonzero(valid & (p == r)))
    hand = int(np.count_nonzero(valid & ((p // 5) == (r // 5))))
    confusion = np.zeros((10, 11), dtype=np.int64)
    np.add.at(confusion, (r, np.where(valid, p, 10)), 1)
    return {'status': 'measured', 'events': int(r.size), 'predicted_events': int(valid.sum()),
            'exact_correct': exact, 'hand_correct': hand, 'exact_accuracy': exact / r.size,
            'hand_accuracy': hand / r.size, 'prediction_coverage': float(valid.mean()),
            'confusion_reference_rows_prediction_columns_0_to_9_then_abstain': confusion.tolist()}


def timing_errors(predicted_start_s, reference_start_s):
    p, r = numeric(predicted_start_s, 'predicted starts', 1), numeric(reference_start_s, 'reference starts', 1)
    if p.shape != r.shape:
        raise ValueError('event times must share shape; match event IDs first')
    delta = (p - r) * 1000
    result = summary(np.abs(delta), 'ms')
    if delta.size:
        result.update(signed_mean_ms=float(delta.mean()), absolute_error_sum_ms=float(np.abs(delta).sum()))
    return result


def temporal_motion(positions_m, fps, held_mask=None):
    p = numeric(positions_m, 'positions', 3)
    if not p.shape[0] or not p.shape[1] or p.shape[-1] != 3:
        raise ValueError('positions must be nonempty (T,J,3)')
    if isinstance(fps, bool) or not np.isfinite(fps) or fps <= 0:
        raise ValueError('fps must be positive and finite')
    out = {'status': 'measured', 'fps': float(fps), 'interpretation': 'descriptive; lower is not always better'}
    for order, name, unit in [(1, 'speed', 'mm/s'), (2, 'acceleration', 'mm/s^2'), (3, 'jerk', 'mm/s^3')]:
        delta = np.diff(p, n=order, axis=0) * (1000 * float(fps) ** order)
        out[name] = summary(np.linalg.norm(delta, axis=-1), unit)
    if held_mask is not None:
        h = np.asarray(held_mask)
        if h.dtype.kind != 'b' or h.shape != p.shape[:2]:
            raise ValueError('held mask must be boolean (T,J)')
        if len(h) < 4:
            out['held_jerk'] = summary(np.empty(0), 'mm/s^3')
            return out
        valid = h[3:].copy()
        for lag in (1, 2, 3):
            valid &= h[3-lag:len(h)-lag]
        jerk = np.linalg.norm(np.diff(p, n=3, axis=0), axis=-1) * (1000 * float(fps) ** 3)
        out['held_jerk'] = summary(jerk[valid], 'mm/s^3')
    else:
        out['held_jerk'] = {'status': 'not_measured', 'reason': 'no independent held-contact reference mask'}
    return out


def _validate_contact_inputs(tips_m, expected_mask, expected_key, key_bounds_m, tolerance_mm):
    tips = numeric(tips_m, 'fingertips', 3)
    mask = np.asarray(expected_mask)
    key = integers(expected_key, 'expected keys')
    bounds = _validate_key_bounds(key_bounds_m, len(tips))
    if tips.shape[1:] != (10, 3) or not tips.shape[0]:
        raise ValueError('fingertips must be nonempty (T,10,3)')
    if mask.dtype.kind != 'b' or mask.shape != tips.shape[:2] or key.shape != mask.shape:
        raise ValueError('reference contact mask/keys must be (T,10)')
    _validate_tolerance(tolerance_mm)
    if np.any(key[~mask] != -1):
        raise ValueError('inactive reference keys must be -1')
    frame, finger = np.nonzero(mask)
    k = key[frame, finger]
    if np.any((k < 0) | (k >= bounds.shape[-3])):
        raise ValueError('invalid active reference key index')
    return tips, bounds, frame, finger, k


def _validate_key_bounds(key_bounds_m, n_frames):
    bounds = numeric(key_bounds_m, 'key bounds')
    if bounds.ndim not in (3, 4) or bounds.shape[-2:] != (2, 3):
        raise ValueError('key bounds must be (K,2,3) or (T,K,2,3)')
    if bounds.ndim == 4 and bounds.shape[0] != n_frames:
        raise ValueError('dynamic key bounds timeline mismatch')
    if not bounds.shape[-3] or np.any(bounds[..., 1, :] < bounds[..., 0, :]):
        raise ValueError('invalid key bounds')
    return bounds


def _validate_tolerance(tolerance_mm):
    if isinstance(tolerance_mm, bool) or not isinstance(tolerance_mm, (int, float)) or not np.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError('contact tolerance must be nonnegative finite millimeters')


def assigned_contact(tips_m, expected_mask, expected_key, key_bounds_m, tolerance_mm):
    """Reference-assigned point-to-key-box proxy, NOT full mesh collision."""
    tips, bounds, frame, finger, k = _validate_contact_inputs(tips_m, expected_mask, expected_key, key_bounds_m, tolerance_mm)
    if not len(k):
        return {'status': 'not_measured', 'reason': 'no reference-assigned contacts', 'eligible_contacts': 0}
    b = bounds[k] if bounds.ndim == 3 else bounds[frame, k]
    active = tips[frame, finger]
    inside_xy = np.all((active[:, :2] >= b[:, 0, :2]) & (active[:, :2] <= b[:, 1, :2]), axis=1)
    signed_mm = (active[:, 2] - b[:, 1, 2]) * 1000
    hit = inside_xy & (np.abs(signed_mm) <= tolerance_mm)
    penetration = np.maximum(-signed_mm[inside_xy], 0)
    return {'status': 'measured', 'proxy': 'reference-assigned point / axis-aligned key box top',
            'key_bounds_mode': 'static' if bounds.ndim == 3 else 'per-frame',
            'eligible_contacts': int(len(k)), 'xy_inside_count': int(inside_xy.sum()),
            'surface_hit_count': int(hit.sum()), 'xy_inside_ratio': float(inside_xy.mean()),
            'surface_contact_ratio': float(hit.mean()), 'tolerance_mm': float(tolerance_mm),
            'absolute_vertical_error_mm': summary(np.abs(signed_mm), 'mm'),
            'target_key_point_penetration_mm': summary(penetration, 'mm'),
            'full_mesh_collision': {'status': 'not_measured', 'reason': 'box-point proxy cannot certify skin/key/self collision'}}


def any_finger_contact(tips_m, expected_mask, expected_key, key_bounds_m, tolerance_mm):
    """Fingering-agnostic point-to-key-box proxy: credits valid alternative fingerings."""
    tips, bounds, frame, finger, k = _validate_contact_inputs(tips_m, expected_mask, expected_key, key_bounds_m, tolerance_mm)
    if not len(k):
        return {'status': 'not_measured', 'reason': 'no reference active key frames', 'eligible_key_frames': 0}
    pairs, inv = np.unique(np.stack([frame, k], axis=1), axis=0, return_inverse=True)
    u_frame, u_key = pairs[:, 0], pairs[:, 1]
    m_count = len(pairs)
    b = bounds[u_key] if bounds.ndim == 3 else bounds[u_frame, u_key]
    cand = tips[u_frame]
    inside_xy = np.all((cand[:, :, :2] >= b[:, None, 0, :2]) & (cand[:, :, :2] <= b[:, None, 1, :2]), axis=-1)
    signed_mm = (cand[:, :, 2] - b[:, None, 1, 2]) * 1000.0
    finger_hit = inside_xy & (np.abs(signed_mm) <= tolerance_mm)
    any_xy = np.any(inside_xy, axis=1)
    any_hit = np.any(finger_hit, axis=1)
    ref_hand = finger // 5
    right_ref = np.zeros(m_count, dtype=bool)
    left_ref = np.zeros(m_count, dtype=bool)
    np.logical_or.at(right_ref, inv, ref_hand == 0)
    np.logical_or.at(left_ref, inv, ref_hand == 1)
    same_hand_allowed = np.where(np.arange(10)[None, :] < 5, right_ref[:, None], left_ref[:, None])
    same_hand_hit = np.any(finger_hit & same_hand_allowed, axis=1)
    if any_xy.any():
        masked_vert = np.where(inside_xy[any_xy], np.abs(signed_mm[any_xy]), np.inf)
        min_vert_xy = np.min(masked_vert, axis=1)
    else:
        min_vert_xy = np.empty(0, dtype=np.float64)
    return {'status': 'measured', 'proxy': 'fingering-agnostic any-fingertip / axis-aligned key box top',
            'key_bounds_mode': 'static' if bounds.ndim == 3 else 'per-frame',
            'eligible_key_frames': int(m_count), 'xy_inside_count': int(any_xy.sum()),
            'surface_hit_count': int(any_hit.sum()),
            'same_hand_surface_hit_count': int(same_hand_hit.sum()),
            'xy_inside_ratio': float(any_xy.mean()),
            'surface_contact_ratio': float(any_hit.mean()),
            'same_hand_surface_contact_ratio': float(same_hand_hit.mean()),
            'tolerance_mm': float(tolerance_mm),
            'xy_matched_min_vertical_error_mm': summary(min_vert_xy, 'mm')}


def note_event_contact(tips_m, time_s, event_start_s, event_end_s, event_key, key_bounds_m, tolerance_mm):
    """Fingering-agnostic note-window key contact proxy requiring no reference finger labels."""
    tips = numeric(tips_m, 'fingertips', 3)
    t = numeric(time_s, 'time_s', 1)
    starts = numeric(event_start_s, 'event_start_s', 1)
    ends = numeric(event_end_s, 'event_end_s', 1)
    keys = integers(event_key, 'event_key')
    if tips.shape[1:] != (10, 3) or not tips.shape[0] or len(t) != len(tips):
        raise ValueError('fingertips (T,10,3) and time_s (T,) must share nonempty timeline')
    if len(t) > 1 and np.any(np.diff(t) <= 0):
        raise ValueError('time_s must be strictly increasing')
    if starts.shape != ends.shape or keys.ndim != 1 or keys.shape != starts.shape:
        raise ValueError('event_start_s, event_end_s, and event_key must share (N,) shape')
    if np.any(ends < starts):
        raise ValueError('event_end_s must be >= event_start_s')
    bounds = _validate_key_bounds(key_bounds_m, len(tips))
    _validate_tolerance(tolerance_mm)
    n_keys = bounds.shape[-3]
    if np.any((keys < 0) | (keys >= n_keys)):
        raise ValueError('event_key out of key_bounds_m range')
    if not len(keys):
        return {'status': 'not_measured', 'reason': 'no reference note events', 'events': 0}
    sampled = 0; unsampled = 0; event_hits = 0; onset_hits = 0
    window_hit_frames = 0; window_total_frames = 0
    for start, end, k_idx in zip(starts, ends, keys):
        idx = np.nonzero((t >= start) & (t <= end))[0]
        if not len(idx):
            unsampled += 1
            continue
        sampled += 1
        b = np.broadcast_to(bounds[k_idx], (len(idx), 2, 3)) if bounds.ndim == 3 else bounds[idx, k_idx]
        cand = tips[idx]
        inside_xy = np.all((cand[:, :, :2] >= b[:, None, 0, :2]) & (cand[:, :, :2] <= b[:, None, 1, :2]), axis=-1)
        signed_mm = (cand[:, :, 2] - b[:, None, 1, 2]) * 1000.0
        frame_hit = np.any(inside_xy & (np.abs(signed_mm) <= tolerance_mm), axis=1)
        if np.any(frame_hit):
            event_hits += 1
        if frame_hit[0]:
            onset_hits += 1
        window_hit_frames += int(frame_hit.sum())
        window_total_frames += len(idx)
    if not sampled:
        return {'status': 'not_measured', 'reason': 'no note windows overlap sampled timestamps',
                'events': int(len(keys)), 'sampled_events': 0, 'unsampled_events': int(unsampled)}
    return {'status': 'measured', 'proxy': 'fingering-agnostic note-window any-fingertip / axis-aligned key box top',
            'key_bounds_mode': 'static' if bounds.ndim == 3 else 'per-frame',
            'events': int(len(keys)), 'sampled_events': int(sampled), 'unsampled_events': int(unsampled),
            'event_hit_count': int(event_hits), 'onset_frame_hit_count': int(onset_hits),
            'event_hit_ratio': float(event_hits / sampled),
            'onset_frame_hit_ratio': float(onset_hits / sampled),
            'active_window_frame_contact_ratio': float(window_hit_frames / window_total_frames),
            'tolerance_mm': float(tolerance_mm),
            'scope_note': 'event_end_s should reflect physical key release rather than pedaled acoustic decay'}


def hand_geometry(tips_m, contact_mask=None):
    """Descriptive lateral fingertip X-order crossover audit in canonical keyboard frame."""
    tips = numeric(tips_m, 'fingertips', 3)
    if tips.shape[1:] != (10, 3) or not tips.shape[0]:
        raise ValueError('fingertips must be nonempty (T,10,3)')
    nt_inv_mm = np.stack([np.maximum(0.0, tips[:, a, 0] - tips[:, b, 0]) for a, b in NON_THUMB_ADJACENT_PAIRS], axis=1) * 1000.0
    nt_crossed = nt_inv_mm > 0.0
    ti_inv_mm = np.stack([np.maximum(0.0, tips[:, a, 0] - tips[:, b, 0]) for a, b in THUMB_INDEX_PAIRS], axis=1) * 1000.0
    ti_crossed = ti_inv_mm > 0.0
    if contact_mask is not None:
        mask = np.asarray(contact_mask)
        if mask.dtype.kind != 'b' or mask.shape != tips.shape[:2]:
            raise ValueError('contact_mask must be boolean (T,10)')
        co_active = np.stack([mask[:, a] & mask[:, b] for a, b in NON_THUMB_ADJACENT_PAIRS], axis=1)
        if np.any(co_active):
            co_crossed = nt_crossed & co_active
            sim_nt = {'status': 'measured',
                      'eligible_pair_frames': int(co_active.sum()),
                      'crossover_count': int(co_crossed.sum()),
                      'crossover_ratio': float(co_crossed.sum() / co_active.sum()),
                      'active_crossover_depth_mm': summary(nt_inv_mm[co_crossed], 'mm')}
        else:
            sim_nt = {'status': 'not_measured', 'reason': 'no simultaneous adjacent non-thumb reference contacts',
                      'eligible_pair_frames': 0}
    else:
        sim_nt = {'status': 'not_measured', 'reason': 'no independent contact_mask supplied'}
    return {'status': 'measured',
            'interpretation': 'descriptive; thumb-index crossings occur in scale/arpeggio passages, whereas non-thumb inversions during simultaneous holds indicate geometric crossover',
            'non_thumb_pair_frames': int(nt_inv_mm.size),
            'non_thumb_crossover_count': int(nt_crossed.sum()),
            'non_thumb_crossover_ratio': float(nt_crossed.mean()),
            'non_thumb_active_crossover_depth_mm': summary(nt_inv_mm[nt_crossed], 'mm'),
            'thumb_index_pair_frames': int(ti_inv_mm.size),
            'thumb_index_crossover_count': int(ti_crossed.sum()),
            'thumb_index_crossover_ratio': float(ti_crossed.mean()),
            'thumb_index_active_crossover_depth_mm': summary(ti_inv_mm[ti_crossed], 'mm'),
            'simultaneous_contact_non_thumb_crossover': sim_nt}


def palm_orientation(pred_normals, ref_normals=None):
    """Dorsal palm-normal upward tilt (+Z) and angular drift against optional reference normals."""
    p = numeric(pred_normals, 'predicted palm_normals', 3)
    if p.shape[1:] != (2, 3) or not p.shape[0]:
        raise ValueError('palm_normals must be nonempty (T,2,3) for [right_hand, left_hand]')
    pn_norm = np.linalg.norm(p, axis=-1, keepdims=True)
    if not np.isfinite(pn_norm).all() or np.any(pn_norm < 1e-12):
        raise ValueError('zero/near-zero palm normal vector is invalid')
    pn = p / pn_norm
    tilt_deg = np.degrees(np.arccos(np.clip(pn[..., 2], -1.0, 1.0)))
    sideways = tilt_deg > 60.0
    inverted = tilt_deg > 90.0
    out = {'status': 'measured',
           'convention': 'dorsal outward palm normal for [right_hand, left_hand] relative to canonical +Z up',
           'hand_frames': int(tilt_deg.size),
           'dorsal_tilt_from_up_degrees': summary(tilt_deg, 'degrees'),
           'right_dorsal_tilt_degrees': summary(tilt_deg[:, 0], 'degrees'),
           'left_dorsal_tilt_degrees': summary(tilt_deg[:, 1], 'degrees'),
           'sideways_over_60_deg_count': int(sideways.sum()),
           'sideways_over_60_deg_ratio': float(sideways.mean()),
           'inverted_over_90_deg_count': int(inverted.sum()),
           'inverted_over_90_deg_ratio': float(inverted.mean())}
    if ref_normals is not None:
        r = numeric(ref_normals, 'reference palm_normals', 3)
        if r.shape != p.shape:
            raise ValueError('reference palm_normals must match prediction (T,2,3) shape')
        rn_norm = np.linalg.norm(r, axis=-1, keepdims=True)
        if not np.isfinite(rn_norm).all() or np.any(rn_norm < 1e-12):
            raise ValueError('zero/near-zero reference palm normal vector is invalid')
        rn = r / rn_norm
        drift_deg = np.degrees(np.arccos(np.clip(np.sum(pn * rn, axis=-1), -1.0, 1.0)))
        over_30 = drift_deg > 30.0
        out['reference_angular_drift_degrees'] = summary(drift_deg, 'degrees')
        out['right_reference_drift_degrees'] = summary(drift_deg[:, 0], 'degrees')
        out['left_reference_drift_degrees'] = summary(drift_deg[:, 1], 'degrees')
        out['drift_over_30_deg_count'] = int(over_30.sum())
        out['drift_over_30_deg_ratio'] = float(over_30.mean())
    else:
        out['reference_angular_drift_degrees'] = {'status': 'not_measured', 'reason': 'reference palm_normals absent'}
    return out
