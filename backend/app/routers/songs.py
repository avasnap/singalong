import shutil
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, Form
from fastapi.responses import FileResponse, StreamingResponse
from datetime import datetime, timedelta
import io
from sqlalchemy.orm import Session

from ..config import UPLOAD_DIR
from ..database import get_db
from ..models import Song, Lyric
from ..schemas import SongOut, SongStatusOut, PitchPoint
from ..services.pitch import load_pitch_json
from ..services.audio_utils import extract_audio_clip
from ..services.tasks import process_song

router = APIRouter()


@router.post("/upload", response_model=SongOut)
async def upload_song(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    title: str = Form(None),
    db: Session = Depends(get_db),
):
    song_id = str(uuid4())
    filename = file.filename or "unknown.wav"

    # Save uploaded file
    ext = filename.rsplit(".", 1)[-1] if "." in filename else "wav"
    upload_path = UPLOAD_DIR / f"{song_id}.{ext}"
    with open(upload_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    song = Song(
        id=song_id,
        title=title or filename.rsplit(".", 1)[0],
        original_filename=filename,
        upload_path=str(upload_path),
    )
    db.add(song)
    db.commit()
    db.refresh(song)

    background_tasks.add_task(process_song, song_id)
    return song


@router.get("", response_model=list[SongOut])
def list_songs(db: Session = Depends(get_db)):
    return db.query(Song).order_by(Song.created_at.desc()).all()


@router.get("/{song_id}", response_model=SongOut)
def get_song(song_id: str, db: Session = Depends(get_db)):
    song = db.get(Song, song_id)
    if not song:
        raise HTTPException(404, "Song not found")

    # Fetch lyrics
    lyrics = db.query(Lyric).filter(Lyric.song_id == song_id).order_by(Lyric.time_s).all()

    # Convert to dict for response
    song_dict = {
        "id": song.id,
        "title": song.title,
        "original_filename": song.original_filename,
        "status": song.status,
        "error_message": song.error_message,
        "duration_seconds": song.duration_seconds,
        "created_at": song.created_at,
        "updated_at": song.updated_at,
        "lyrics": [{"time_s": lyric.time_s, "text": lyric.text} for lyric in lyrics]
    }
    return SongOut(**song_dict)


@router.get("/{song_id}/status", response_model=SongStatusOut)
def get_song_status(song_id: str, db: Session = Depends(get_db)):
    song = db.get(Song, song_id)
    if not song:
        raise HTTPException(404, "Song not found")
    return SongStatusOut(id=song.id, status=song.status, error_message=song.error_message)


@router.get("/{song_id}/instrumental")
def get_instrumental(song_id: str, db: Session = Depends(get_db)):
    song = db.get(Song, song_id)
    if not song or not song.instrumental_path:
        raise HTTPException(404, "Instrumental not found")
    response = FileResponse(song.instrumental_path, media_type="audio/wav")
    response.headers["Cache-Control"] = "public, max-age=31536000"
    return response


@router.get("/{song_id}/vocals")
def get_vocals(song_id: str, db: Session = Depends(get_db)):
    song = db.get(Song, song_id)
    if not song or not song.vocals_path:
        raise HTTPException(404, "Vocals not found")
    response = FileResponse(song.vocals_path, media_type="audio/wav")
    response.headers["Cache-Control"] = "public, max-age=31536000"
    return response


@router.get("/{song_id}/vocals-clip")
def get_vocals_clip(song_id: str, start_sec: float, duration_sec: float = 1.0, db: Session = Depends(get_db)):
    """Get a 1-second audio clip from the vocals track."""
    song = db.get(Song, song_id)
    if not song or not song.vocals_path:
        raise HTTPException(404, "Vocals not found")

    try:
        audio_bytes = extract_audio_clip(song.vocals_path, start_sec, duration_sec)
        return StreamingResponse(
            iter([audio_bytes]),
            media_type="audio/wav",
            headers={"Content-Disposition": f"inline; filename=clip_{start_sec}.wav"}
        )
    except Exception as e:
        raise HTTPException(500, f"Error extracting clip: {str(e)}")


@router.get("/{song_id}/pitch", response_model=list[PitchPoint])
def get_pitch(song_id: str, db: Session = Depends(get_db)):
    song = db.get(Song, song_id)
    if not song or not song.pitch_data_path:
        raise HTTPException(404, "Pitch data not found")
    data = load_pitch_json(song.pitch_data_path)
    return data


@router.post("/{song_id}/lyrics")
def add_lyrics(song_id: str, lyrics: list[dict], db: Session = Depends(get_db)):
    """Add lyrics to a song. Admin endpoint for development."""
    song = db.get(Song, song_id)
    if not song:
        raise HTTPException(404, "Song not found")

    # Clear existing lyrics
    db.query(Lyric).filter(Lyric.song_id == song_id).delete()

    # Add new lyrics
    for lyric_data in lyrics:
        lyric = Lyric(song_id=song_id, time_s=lyric_data["time_s"], text=lyric_data["text"])
        db.add(lyric)

    db.commit()
    return {"message": f"Added {len(lyrics)} lyrics"}


@router.get("/{song_id}/lyrics")
def get_lyrics(song_id: str, db: Session = Depends(get_db)):
    """Get lyrics for a song."""
    lyrics = db.query(Lyric).filter(Lyric.song_id == song_id).order_by(Lyric.time_s).all()
    return [{"time_s": lyric.time_s, "text": lyric.text} for lyric in lyrics]
