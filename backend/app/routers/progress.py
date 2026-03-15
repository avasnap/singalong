from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Song, PracticeSession
from ..schemas import ProgressEntry, GlobalStats, SongOut

router = APIRouter()


@router.get("/{song_id}", response_model=list[ProgressEntry])
def get_song_progress(song_id: str, db: Session = Depends(get_db)):
    song = db.get(Song, song_id)
    if not song:
        raise HTTPException(404, "Song not found")

    sessions = (
        db.query(PracticeSession)
        .filter(PracticeSession.song_id == song_id)
        .order_by(PracticeSession.created_at)
        .all()
    )

    return [
        ProgressEntry(
            session_id=s.id,
            score_percent=s.score_percent,
            avg_cent_deviation=s.avg_cent_deviation,
            created_at=s.created_at,
        )
        for s in sessions
    ]


@router.get("", response_model=GlobalStats)
def get_global_stats(db: Session = Depends(get_db)):
    total_songs = db.query(func.count(Song.id)).scalar() or 0
    total_sessions = db.query(func.count(PracticeSession.id)).scalar() or 0
    avg_score = db.query(func.avg(PracticeSession.score_percent)).scalar()

    songs = db.query(Song).order_by(Song.created_at.desc()).all()

    return GlobalStats(
        total_songs=total_songs,
        total_sessions=total_sessions,
        average_score=round(avg_score, 1) if avg_score else None,
        songs=[SongOut.model_validate(s) for s in songs],
    )
