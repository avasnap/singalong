"""
Spike: Compare Demucs vs Mel-Band-Roformer vocal separation.

Separates a test audio file with both models, extracts pitch from both,
and compares the results to determine which model is better for the app.

Usage:
    python compare_separation_models.py <audio_file>
"""

import json
import logging
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import torch

# Import pitch extraction from the app
from app.services.pitch import extract_pitch

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OUTPUT_DIR = Path("comparison_results")
OUTPUT_DIR.mkdir(exist_ok=True)


def separate_with_demucs(audio_path: str) -> tuple[np.ndarray, np.ndarray, int]:
    """Separate vocals with Demucs."""
    logger.info("=== DEMUCS Separation ===")

    audio_np, sr = librosa.load(audio_path, sr=44100, mono=False)

    # Ensure stereo
    if audio_np.ndim == 1:
        audio_np = np.stack([audio_np, audio_np])
    elif audio_np.shape[0] > 2:
        audio_np = audio_np[:2]

    wav = torch.from_numpy(audio_np).float()

    from demucs.pretrained import get_model
    from demucs.apply import apply_model

    model = get_model("htdemucs")
    model.eval()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)

    wav_input = wav.unsqueeze(0).to(device)

    logger.info("Running Demucs separation...")
    with torch.no_grad():
        sources = apply_model(model, wav_input, device=device)

    sources = sources.squeeze(0).cpu().numpy()
    source_names = model.sources
    vocals_idx = source_names.index("vocals")

    vocals = sources[vocals_idx]
    return vocals, audio_np, sr


def separate_with_hpss(audio_path: str) -> tuple[np.ndarray, np.ndarray, int]:
    """Separate vocals with librosa's HPSS (Harmonic-Percussive) as a lightweight baseline."""
    logger.info("=== Librosa HPSS Separation (Lightweight Baseline) ===")

    # Load audio
    audio_np, sr = librosa.load(audio_path, sr=44100, mono=False)

    # Ensure stereo
    if audio_np.ndim == 1:
        audio_np = np.stack([audio_np, audio_np])
    elif audio_np.shape[0] > 2:
        audio_np = audio_np[:2]

    # Apply HPSS to each channel separately
    logger.info("Running HPSS separation...")
    harmonic_channels = []
    for ch in range(audio_np.shape[0]):
        # Compute STFT
        D = librosa.stft(audio_np[ch])
        # Separate harmonic (vocal-like) from percussive (drums)
        H, P = librosa.decompose.hpss(D, margin=2.0)
        # Convert back to waveform
        harmonic = librosa.istft(H)
        harmonic_channels.append(harmonic)

    # Pad/trim to same length
    max_len = max(len(h) for h in harmonic_channels)
    harmonic_channels = [
        np.pad(h, (0, max_len - len(h))) if len(h) < max_len else h[:max_len]
        for h in harmonic_channels
    ]
    vocals = np.stack(harmonic_channels)

    return vocals, audio_np, sr


def compare_pitch_extraction(
    demucs_vocals: np.ndarray,
    hpss_vocals: np.ndarray,
    sr: int,
    audio_file: str,
) -> dict:
    """Extract pitch from both vocal separations and compare."""
    logger.info("Extracting pitch from both separations...")

    # Save separated vocals for analysis
    demucs_path = OUTPUT_DIR / "demucs_vocals.wav"
    hpss_path = OUTPUT_DIR / "hpss_vocals.wav"

    sf.write(str(demucs_path), demucs_vocals.T, sr)
    sf.write(str(hpss_path), hpss_vocals.T, sr)
    logger.info(f"Saved separated vocals: {demucs_path}, {hpss_path}")

    # Extract pitch from both (returns list of dicts with 'frequency_hz')
    demucs_pitch_data = extract_pitch(str(demucs_path))
    hpss_pitch_data = extract_pitch(str(hpss_path))

    # Extract frequency values, filtering out None/NaN
    demucs_freqs = np.array([
        p["frequency_hz"] for p in demucs_pitch_data
        if p.get("frequency_hz") is not None and not np.isnan(float(p.get("frequency_hz", np.nan)))
    ], dtype=float) if demucs_pitch_data else np.array([])

    hpss_freqs = np.array([
        p["frequency_hz"] for p in hpss_pitch_data
        if p.get("frequency_hz") is not None and not np.isnan(float(p.get("frequency_hz", np.nan)))
    ], dtype=float) if hpss_pitch_data else np.array([])

    # Basic comparison metrics
    demucs_voiced = len(demucs_freqs)
    hpss_voiced = len(hpss_freqs)

    # Estimate total frames (assuming 512 hop length at 22050 Hz)
    import scipy.io.wavfile
    _, audio_data = scipy.io.wavfile.read(str(demucs_path))
    if audio_data.ndim > 1:
        audio_data = audio_data[:, 0]
    hop_length = 512
    sr_estimate = 22050
    total_frames = (len(audio_data) - 1) // hop_length + 1

    comparison = {
        "audio_file": str(audio_file),
        "sample_rate": sr,
        "demucs": {
            "detected_frames": int(demucs_voiced),
            "total_frames": total_frames,
            "detection_ratio": float(demucs_voiced / total_frames) if total_frames > 0 else 0,
            "mean_pitch_hz": float(np.mean(demucs_freqs)) if len(demucs_freqs) > 0 else 0,
            "std_pitch_hz": float(np.std(demucs_freqs)) if len(demucs_freqs) > 0 else 0,
            "min_pitch_hz": float(np.min(demucs_freqs)) if len(demucs_freqs) > 0 else 0,
            "max_pitch_hz": float(np.max(demucs_freqs)) if len(demucs_freqs) > 0 else 0,
        },
        "hpss": {
            "detected_frames": int(hpss_voiced),
            "total_frames": total_frames,
            "detection_ratio": float(hpss_voiced / total_frames) if total_frames > 0 else 0,
            "mean_pitch_hz": float(np.mean(hpss_freqs)) if len(hpss_freqs) > 0 else 0,
            "std_pitch_hz": float(np.std(hpss_freqs)) if len(hpss_freqs) > 0 else 0,
            "min_pitch_hz": float(np.min(hpss_freqs)) if len(hpss_freqs) > 0 else 0,
            "max_pitch_hz": float(np.max(hpss_freqs)) if len(hpss_freqs) > 0 else 0,
        },
    }

    return comparison


def main():
    if len(sys.argv) != 2:
        print("Usage: python compare_separation_models.py <audio_file>")
        sys.exit(1)

    audio_file = Path(sys.argv[1])
    if not audio_file.exists():
        print(f"Error: {audio_file} not found")
        sys.exit(1)

    logger.info(f"Testing with: {audio_file}")

    try:
        # Separate with both methods
        demucs_vocals, original_audio, sr = separate_with_demucs(str(audio_file))
        hpss_vocals, _, _ = separate_with_hpss(str(audio_file))

        # Compare pitch extraction
        comparison = compare_pitch_extraction(
            demucs_vocals,
            hpss_vocals,
            sr,
            audio_file,
        )

        # Save results
        results_file = OUTPUT_DIR / "comparison_results.json"
        with open(results_file, "w") as f:
            json.dump(comparison, f, indent=2)

        logger.info(f"Results saved to {results_file}")

        # Print summary
        print("\n" + "=" * 60)
        print("COMPARISON RESULTS")
        print("=" * 60)
        print(f"\nFile: {audio_file}")
        print(f"Sample Rate: {sr} Hz\n")

        print("DEMUCS:")
        print(f"  Pitch frames detected: {comparison['demucs']['detected_frames']}/{comparison['demucs']['total_frames']} ({comparison['demucs']['detection_ratio']:.1%})")
        print(f"  Mean pitch: {comparison['demucs']['mean_pitch_hz']:.1f} Hz")
        print(f"  Std dev: {comparison['demucs']['std_pitch_hz']:.1f} Hz")
        print(f"  Range: {comparison['demucs']['min_pitch_hz']:.1f} - {comparison['demucs']['max_pitch_hz']:.1f} Hz")

        print("\nHPSS (Baseline):")
        print(f"  Pitch frames detected: {comparison['hpss']['detected_frames']}/{comparison['hpss']['total_frames']} ({comparison['hpss']['detection_ratio']:.1%})")
        print(f"  Mean pitch: {comparison['hpss']['mean_pitch_hz']:.1f} Hz")
        print(f"  Std dev: {comparison['hpss']['std_pitch_hz']:.1f} Hz")
        print(f"  Range: {comparison['hpss']['min_pitch_hz']:.1f} - {comparison['hpss']['max_pitch_hz']:.1f} Hz")

        print("\n" + "=" * 60)
        print("Files saved to: comparison_results/")
        print("=" * 60)

    except Exception as e:
        logger.error("Error during comparison", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
