import logging
import os
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

from ..config import SEPARATED_DIR

logger = logging.getLogger(__name__)

# Model cache directory
MODEL_CACHE_DIR = Path(__file__).parent.parent.parent / ".model_cache"
MODEL_CACHE_DIR.mkdir(parents=True, exist_ok=True)


def separate_vocals(upload_path: str, song_id: str) -> tuple[str, str]:
    """Separate vocals from instrumental using audio-separator with RoFormer.

    Uses audio-separator library with ONNX model for state-of-the-art
    vocal isolation (Mel-RoFormer architecture, ~12.8 dB SDR).

    Returns (instrumental_path, vocals_path).
    """
    output_dir = SEPARATED_DIR / song_id
    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Loading audio from %s", upload_path)

    # Load audio with librosa (handles mp3 via soundfile/mpg123)
    audio_np, sr = librosa.load(upload_path, sr=44100, mono=False)

    # Ensure stereo
    if audio_np.ndim == 1:
        audio_np = np.stack([audio_np, audio_np])
    elif audio_np.shape[0] > 2:
        audio_np = audio_np[:2]

    logger.info("Audio loaded: shape=%s, sr=%d", audio_np.shape, sr)

    # Create a temp directory for this separation
    temp_dir = output_dir / ".temp_input"
    temp_dir.mkdir(exist_ok=True)

    temp_input = temp_dir / "input.wav"
    sf.write(str(temp_input), audio_np.T, sr)

    try:
        logger.info("Loading audio-separator with BS-RoFormer model...")
        from audio_separator.separator import Separator

        # Initialize separator with output directory
        separator = Separator(output_dir=str(output_dir))
        separator.load_model()

        logger.info("Running vocal separation with BS-RoFormer...")
        output_files = separator.separate(str(temp_input))

        # Find vocal and instrumental files
        vocals_path = None
        instrumental_path = None

        for output_file in output_files:
            # audio-separator returns relative filenames, make them absolute
            output_path = output_dir / Path(output_file).name
            if "vocals" in output_path.name.lower():
                vocals_path = output_path
            elif "instrumental" in output_path.name.lower() or "other" in output_path.name.lower():
                instrumental_path = output_path

        # If files have different naming, look for patterns
        if not vocals_path or not instrumental_path:
            for output_file in output_files:
                output_path = output_dir / Path(output_file).name
                if vocals_path is None and "vocal" in output_path.name.lower():
                    vocals_path = output_path
                elif instrumental_path is None:
                    instrumental_path = output_path

        if not vocals_path or not instrumental_path:
            raise FileNotFoundError(
                f"Could not find separated vocals/instrumental in output: {output_files}"
            )

        # Rename to standard names for consistency
        standard_vocals = output_dir / "vocals.wav"
        standard_instrumental = output_dir / "no_vocals.wav"

        # Remove old files if they exist
        if standard_vocals.exists():
            standard_vocals.unlink()
        if standard_instrumental.exists():
            standard_instrumental.unlink()

        # Rename new files
        if vocals_path.exists():
            vocals_path.rename(standard_vocals)
            vocals_path = standard_vocals
        if instrumental_path.exists():
            instrumental_path.rename(standard_instrumental)
            instrumental_path = standard_instrumental

        logger.info("Separation complete. Vocals: %s, Instrumental: %s",
                    vocals_path, instrumental_path)

        return str(instrumental_path), str(vocals_path)

    except (ImportError, FileNotFoundError) as e:
        logger.warning("audio-separator unavailable (%s), falling back to Demucs", type(e).__name__)
        return _separate_with_demucs(audio_np, sr, output_dir)
    except Exception as e:
        logger.exception("Unexpected error in audio-separator, falling back to Demucs: %s", e)
        return _separate_with_demucs(audio_np, sr, output_dir)
    finally:
        # Clean up temp input
        import shutil
        if temp_dir.exists():
            shutil.rmtree(temp_dir)


def _separate_with_demucs(audio_np: np.ndarray, sr: int, output_dir: Path) -> tuple[str, str]:
    """Fallback: Separate vocals with Demucs."""
    import torch
    from demucs.pretrained import get_model
    from demucs.apply import apply_model

    logger.info("Loading Demucs model as fallback...")

    wav = torch.from_numpy(audio_np).float()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    model = get_model("htdemucs")
    model.eval()
    model = model.to(device)

    wav_input = wav.unsqueeze(0).to(device)
    logger.info("Running Demucs separation...")

    with torch.no_grad():
        sources = apply_model(model, wav_input, device=device)

    sources = sources.squeeze(0).cpu().numpy()
    source_names = model.sources
    vocals_idx = source_names.index("vocals")

    vocals = sources[vocals_idx]
    instrumental = np.sum(
        [sources[i] for i in range(len(source_names)) if i != vocals_idx],
        axis=0,
    )

    vocals_path = output_dir / "vocals.wav"
    instrumental_path = output_dir / "no_vocals.wav"

    sf.write(str(vocals_path), vocals.T, sr)
    sf.write(str(instrumental_path), instrumental.T, sr)

    logger.info("Demucs separation complete. Vocals: %s, Instrumental: %s",
                vocals_path, instrumental_path)

    if not vocals_path.exists() or not instrumental_path.exists():
        raise FileNotFoundError(
            f"Separation output not found in {output_dir}"
        )

    return str(instrumental_path), str(vocals_path)
