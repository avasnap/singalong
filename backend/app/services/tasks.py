import logging

from ..database import SessionLocal
from ..models import Song
from .separation import separate_vocals
from .pitch import extract_pitch, save_pitch_json, get_audio_duration

logger = logging.getLogger(__name__)


def process_song(song_id: str) -> None:
    """Background task: separate vocals, extract pitch, update DB."""
    logger.info("Processing song %s", song_id)
    db = SessionLocal()
    try:
        song = db.get(Song, song_id)
        if song is None:
            logger.warning("Song %s not found in DB", song_id)
            return

        # Step 1: Separate vocals from instrumental
        logger.info("Step 1/3: Separating vocals...")
        instrumental_path, vocals_path = separate_vocals(song.upload_path, song_id)

        # Step 2: Extract pitch from vocals
        logger.info("Step 2/3: Extracting pitch data...")
        pitch_data = extract_pitch(vocals_path)
        pitch_path = vocals_path.replace(".wav", "_pitch.json")
        save_pitch_json(pitch_data, pitch_path)

        # Step 3: Get duration
        logger.info("Step 3/3: Getting audio duration...")
        duration = get_audio_duration(song.upload_path)

        # Update song record
        song.instrumental_path = instrumental_path
        song.vocals_path = vocals_path
        song.pitch_data_path = pitch_path
        song.duration_seconds = duration
        song.status = "ready"
        db.commit()
        logger.info("Song %s processed successfully!", song_id)

    except Exception as e:
        logger.error("Error processing song %s: %s", song_id, e, exc_info=True)
        db.rollback()
        song = db.get(Song, song_id)
        if song:
            song.status = "error"
            song.error_message = str(e)
            db.commit()
    finally:
        db.close()
