import shutil
import subprocess
from uuid import uuid4
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, Form
from sqlalchemy.orm import Session

from ..config import RECORDINGS_DIR
from ..database import get_db
from ..models import Song, PracticeSession
from ..schemas import SessionOut, SessionDetailOut, PitchPoint
from ..services.pitch import extract_pitch, save_pitch_json, load_pitch_json
from ..services.scoring import compute_score

router = APIRouter()


def _convert_to_wav(input_path: Path) -> Path:
    """Convert webm/other format to wav using ffmpeg."""
    wav_path = input_path.with_suffix(".wav")
    if input_path.suffix == ".wav":
        return input_path
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(input_path), "-ar", "22050", "-ac", "1", str(wav_path)],
        check=True,
        capture_output=True,
    )
    input_path.unlink()  # Remove original
    return wav_path


@router.post("", response_model=SessionDetailOut)
async def create_session(
    recording: UploadFile,
    song_id: str = Form(...),
    playback_offset_ms: float = Form(0.0),
    db: Session = Depends(get_db),
):
    song = db.get(Song, song_id)
    if not song or song.status != "ready":
        raise HTTPException(400, "Song not found or not ready")

    session_id = str(uuid4())

    # Save recording
    ext = (recording.filename or "rec.webm").rsplit(".", 1)[-1]
    rec_path = RECORDINGS_DIR / f"{session_id}.{ext}"
    with open(rec_path, "wb") as f:
        shutil.copyfileobj(recording.file, f)

    # Convert to wav if needed
    wav_path = _convert_to_wav(rec_path)

    # Extract pitch from user recording
    user_pitch = extract_pitch(str(wav_path))
    user_pitch_path = str(wav_path).replace(".wav", "_pitch.json")
    save_pitch_json(user_pitch, user_pitch_path)

    # Load reference pitch
    ref_pitch = load_pitch_json(song.pitch_data_path)

    # Compute score
    offset_s = playback_offset_ms / 1000.0
    metrics = compute_score(ref_pitch, user_pitch, offset_s=offset_s)

    # Save session
    practice = PracticeSession(
        id=session_id,
        song_id=song_id,
        recording_path=str(wav_path),
        pitch_data_path=user_pitch_path,
        score_percent=metrics["score_percent"],
        avg_cent_deviation=metrics["avg_cent_deviation"],
        median_cent_deviation=metrics["median_cent_deviation"],
    )
    db.add(practice)
    db.commit()
    db.refresh(practice)

    return SessionDetailOut(
        id=practice.id,
        song_id=practice.song_id,
        score_percent=practice.score_percent,
        avg_cent_deviation=practice.avg_cent_deviation,
        median_cent_deviation=practice.median_cent_deviation,
        created_at=practice.created_at,
        reference_pitch=[PitchPoint(**p) for p in ref_pitch],
        user_pitch=[PitchPoint(**p) for p in user_pitch],
    )


@router.get("/{session_id}", response_model=SessionDetailOut)
def get_session(session_id: str, db: Session = Depends(get_db)):
    practice = db.get(PracticeSession, session_id)
    if not practice:
        raise HTTPException(404, "Session not found")

    song = db.get(Song, practice.song_id)
    ref_pitch = load_pitch_json(song.pitch_data_path) if song and song.pitch_data_path else []
    user_pitch = load_pitch_json(practice.pitch_data_path) if practice.pitch_data_path else []

    return SessionDetailOut(
        id=practice.id,
        song_id=practice.song_id,
        score_percent=practice.score_percent,
        avg_cent_deviation=practice.avg_cent_deviation,
        median_cent_deviation=practice.median_cent_deviation,
        created_at=practice.created_at,
        reference_pitch=[PitchPoint(**p) for p in ref_pitch],
        user_pitch=[PitchPoint(**p) for p in user_pitch],
    )
