"""
Pitch detection optimizer - test multiple configs and find optimal settings.
Identifies regions of disagreement between approaches to guide manual evaluation.
"""
import json
import logging
from pathlib import Path
from typing import List, Dict, Tuple
import numpy as np
import librosa
from ..config import SR, HOP_LENGTH, PYIN_FMIN, PYIN_FMAX

logger = logging.getLogger(__name__)


class PitchConfig:
    """Configuration for a pitch detection approach."""
    def __init__(self, name: str, separation_model: str, voicing_threshold: float):
        self.name = name
        self.separation_model = separation_model
        self.voicing_threshold = voicing_threshold

    def __repr__(self):
        return f"{self.name} (model={self.separation_model}, threshold={self.voicing_threshold})"


def extract_pitch_with_config(audio_path: str, voicing_threshold: float) -> List[Dict]:
    """Extract pitch using pyin with specified voicing threshold."""
    y, sr = librosa.load(audio_path, sr=SR)

    f0, voiced_flag, voiced_probs = librosa.pyin(
        y, fmin=PYIN_FMIN, fmax=PYIN_FMAX, sr=sr, hop_length=HOP_LENGTH
    )

    times = librosa.times_like(f0, sr=sr, hop_length=HOP_LENGTH)

    pitch_data = []
    for t, freq, voiced, prob in zip(times, f0, voiced_flag, voiced_probs):
        if voiced and prob >= voicing_threshold and not np.isnan(freq):
            pitch_data.append({
                "time_s": round(float(t), 4),
                "frequency_hz": round(float(freq), 2),
            })
        else:
            pitch_data.append({
                "time_s": round(float(t), 4),
                "frequency_hz": None,
            })

    return pitch_data


def find_disagreement_regions(
    configs_and_pitches: List[Tuple[PitchConfig, List[Dict]]],
    window_size: float = 1.0
) -> List[Dict]:
    """
    Find time regions where configs disagree most about vocal presence.

    Returns list of disagreement zones sorted by variance, each containing:
    - time_start, time_end
    - disagreement_score (0-1, higher = more disagreement)
    - config_results (what each config detected in this zone)
    """
    if not configs_and_pitches:
        return []

    # Get total duration
    last_time = max(
        pitches[-1]["time_s"]
        for _, pitches in configs_and_pitches
    )

    # Create time windows
    num_windows = int(np.ceil(last_time / window_size))
    disagreement_zones = []

    for window_idx in range(num_windows):
        t_start = window_idx * window_size
        t_end = (window_idx + 1) * window_size

        # For each config, check if there's voiced pitch in this window
        voiced_scores = []
        config_results = {}

        for config, pitches in configs_and_pitches:
            window_pitches = [
                p for p in pitches
                if t_start <= p["time_s"] < t_end and p["frequency_hz"] is not None
            ]

            # Score: what % of frames in window have pitch?
            window_frames = [
                p for p in pitches
                if t_start <= p["time_s"] < t_end
            ]

            if window_frames:
                voiced_ratio = len(window_pitches) / len(window_frames)
            else:
                voiced_ratio = 0.0

            voiced_scores.append(voiced_ratio)
            config_results[config.name] = {
                "voiced_ratio": round(voiced_ratio, 3),
                "pitch_count": len(window_pitches),
                "total_frames": len(window_frames),
                "sample_freqs": [p["frequency_hz"] for p in window_pitches[:3]]  # First 3 pitches
            }

        # Calculate disagreement as variance in voiced_scores
        if len(voiced_scores) > 1:
            disagreement = float(np.var(voiced_scores))
        else:
            disagreement = 0.0

        if disagreement > 0.01:  # Only include meaningful disagreement
            disagreement_zones.append({
                "time_start": round(t_start, 2),
                "time_end": round(t_end, 2),
                "disagreement_score": round(disagreement, 4),
                "voiced_scores": {
                    configs_and_pitches[i][0].name: round(s, 3)
                    for i, s in enumerate(voiced_scores)
                },
                "config_results": config_results,
            })

    # Sort by disagreement score (highest first)
    disagreement_zones.sort(key=lambda z: z["disagreement_score"], reverse=True)
    return disagreement_zones


def generate_test_report(
    song_id: str,
    configs: List[PitchConfig],
    vocals_path: str,
    output_path: str = None
) -> Dict:
    """
    Run all configs on a song and generate comparison report.

    Returns report dict with disagreement zones and config metadata.
    """
    logger.info(f"Testing {len(configs)} configs on {song_id}...")

    # Extract pitch for each config
    configs_and_pitches = []
    for config in configs:
        logger.info(f"  Testing {config.name}...")
        pitches = extract_pitch_with_config(vocals_path, config.voicing_threshold)
        configs_and_pitches.append((config, pitches))

    # Find disagreement regions
    disagreement_zones = find_disagreement_regions(configs_and_pitches)

    # Build report
    report = {
        "song_id": song_id,
        "num_configs": len(configs),
        "configs": [
            {
                "name": c.name,
                "separation_model": c.separation_model,
                "voicing_threshold": c.voicing_threshold,
            }
            for c in configs
        ],
        "disagreement_zones": disagreement_zones,
        "summary": {
            "total_zones_tested": len(disagreement_zones),
            "highest_disagreement": (
                disagreement_zones[0]["disagreement_score"]
                if disagreement_zones else 0
            ),
            "top_problem_zones": disagreement_zones[:10],  # Top 10 zones
        }
    }

    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(report, f, indent=2)
        logger.info(f"Report saved to {output_path}")

    return report


def print_report(report: Dict) -> None:
    """Pretty-print a test report."""
    print(f"\n{'='*80}")
    print(f"PITCH DETECTION TEST REPORT - {report['song_id']}")
    print(f"{'='*80}\n")

    print(f"Tested {report['num_configs']} configurations:")
    for config in report['configs']:
        print(f"  • {config['name']}")
        print(f"    - Model: {config['separation_model']}")
        print(f"    - Voicing threshold: {config['voicing_threshold']}")

    print(f"\n{'='*80}")
    print(f"TOP DISAGREEMENT ZONES (where you should focus)")
    print(f"{'='*80}\n")

    for i, zone in enumerate(report['summary']['top_problem_zones'][:5], 1):
        print(f"{i}. Time {zone['time_start']:.1f}s - {zone['time_end']:.1f}s")
        print(f"   Disagreement score: {zone['disagreement_score']:.4f}")
        print(f"   Config voicing ratios:")
        for config_name, ratio in zone['voiced_scores'].items():
            print(f"     - {config_name}: {ratio:.1%} voiced")
        print()
