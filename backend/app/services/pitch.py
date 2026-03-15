import json
from pathlib import Path

import librosa
import numpy as np

from ..config import SR, HOP_LENGTH, PYIN_FMIN, PYIN_FMAX


def extract_pitch(audio_path: str, voicing_threshold: float = 0.1, energy_threshold: float = 0.02) -> list[dict]:
    """Extract pitch contour from an audio file using pyin.

    Returns list of {time_s, frequency_hz} dicts.
    Filters using BOTH voicing probability AND spectral energy to reject bleed.

    Args:
        audio_path: Path to audio file
        voicing_threshold: Voicing probability threshold (0-1)
        energy_threshold: Relative energy threshold to detect vocal presence
    """
    y, sr = librosa.load(audio_path, sr=SR)

    f0, voiced_flag, voiced_probs = librosa.pyin(
        y, fmin=PYIN_FMIN, fmax=PYIN_FMAX, sr=sr, hop_length=HOP_LENGTH
    )

    times = librosa.times_like(f0, sr=sr, hop_length=HOP_LENGTH)

    # Compute energy (RMS) for each frame
    S = librosa.feature.melspectrogram(y=y, sr=sr, hop_length=HOP_LENGTH)
    energy = librosa.power_to_db(S, ref=np.max)
    # Normalize energy to 0-1 range
    energy_norm = (energy - energy.min()) / (energy.max() - energy.min())
    # Average across mel frequency bins
    energy_per_frame = np.mean(energy_norm, axis=0)

    pitch_data = []
    for i, (t, freq, voiced, prob) in enumerate(zip(times, f0, voiced_flag, voiced_probs)):
        if i >= len(energy_per_frame):
            energy_val = 0
        else:
            energy_val = energy_per_frame[i]

        # Only include frames with BOTH high voicing probability AND high energy
        has_voice = voiced and prob >= voicing_threshold
        has_energy = energy_val >= energy_threshold

        if has_voice and has_energy and not np.isnan(freq):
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


def save_pitch_json(pitch_data: list[dict], path: str) -> None:
    with open(path, "w") as f:
        json.dump(pitch_data, f)


def load_pitch_json(path: str) -> list[dict]:
    with open(path) as f:
        return json.load(f)


def get_audio_duration(audio_path: str) -> float:
    duration = librosa.get_duration(path=audio_path)
    return round(float(duration), 2)
