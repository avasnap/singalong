"""Audio utility functions for extracting clips."""
import librosa
import soundfile as sf
from pathlib import Path
from ..config import SR


def extract_audio_clip(audio_path: str, start_sec: float, duration_sec: float = 1.0) -> bytes:
    """
    Extract a clip from audio and return as WAV bytes.

    Args:
        audio_path: Path to audio file
        start_sec: Start time in seconds
        duration_sec: Duration in seconds (default 1.0)

    Returns:
        WAV audio bytes
    """
    y, sr = librosa.load(audio_path, sr=SR, offset=start_sec, duration=duration_sec)

    # Convert to bytes
    import io
    buffer = io.BytesIO()
    sf.write(buffer, y, sr, format='WAV')
    buffer.seek(0)
    return buffer.read()
