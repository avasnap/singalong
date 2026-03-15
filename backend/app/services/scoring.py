import math

import numpy as np

from ..config import CENT_THRESHOLD


def compute_score(
    reference_pitch: list[dict],
    user_pitch: list[dict],
    offset_s: float = 0.0,
) -> dict:
    """Compare user pitch to reference pitch and compute accuracy metrics.

    Args:
        reference_pitch: [{time_s, frequency_hz}, ...]
        user_pitch: [{time_s, frequency_hz}, ...]
        offset_s: Time offset to apply to user pitch for alignment.

    Returns:
        {score_percent, avg_cent_deviation, median_cent_deviation}
    """
    # Build lookup: time -> freq for user pitch (shifted by offset)
    user_by_time = {}
    for p in user_pitch:
        if p["frequency_hz"] is not None:
            adjusted_time = round(p["time_s"] - offset_s, 4)
            user_by_time[adjusted_time] = p["frequency_hz"]

    # For each reference frame, find closest user frame
    cent_deviations = []
    ref_times = [p["time_s"] for p in reference_pitch if p["frequency_hz"] is not None]
    user_times_sorted = sorted(user_by_time.keys())

    if not user_times_sorted or not ref_times:
        return {
            "score_percent": 0.0,
            "avg_cent_deviation": 0.0,
            "median_cent_deviation": 0.0,
        }

    user_times_arr = np.array(user_times_sorted)

    for rp in reference_pitch:
        if rp["frequency_hz"] is None:
            continue
        ref_freq = rp["frequency_hz"]
        ref_time = rp["time_s"]

        # Find nearest user time
        idx = np.searchsorted(user_times_arr, ref_time)
        candidates = []
        if idx > 0:
            candidates.append(user_times_arr[idx - 1])
        if idx < len(user_times_arr):
            candidates.append(user_times_arr[idx])

        if not candidates:
            continue

        nearest_time = min(candidates, key=lambda t: abs(t - ref_time))
        # Only match if within ~50ms
        if abs(nearest_time - ref_time) > 0.05:
            continue

        user_freq = user_by_time[nearest_time]
        if user_freq <= 0 or ref_freq <= 0:
            continue

        cents = 1200 * math.log2(user_freq / ref_freq)
        cent_deviations.append(abs(cents))

    if not cent_deviations:
        return {
            "score_percent": 0.0,
            "avg_cent_deviation": 0.0,
            "median_cent_deviation": 0.0,
        }

    deviations = np.array(cent_deviations)
    in_tune = np.sum(deviations < CENT_THRESHOLD)
    score = float(in_tune / len(deviations) * 100)

    return {
        "score_percent": round(score, 1),
        "avg_cent_deviation": round(float(np.mean(deviations)), 1),
        "median_cent_deviation": round(float(np.median(deviations)), 1),
    }
