from datetime import datetime
from pydantic import BaseModel


class LyricOut(BaseModel):
    time_s: float
    text: str

    model_config = {"from_attributes": True}


class SongOut(BaseModel):
    id: str
    title: str
    original_filename: str
    status: str
    error_message: str | None = None
    duration_seconds: float | None = None
    lyrics: list[LyricOut] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SongStatusOut(BaseModel):
    id: str
    status: str
    error_message: str | None = None


class PitchPoint(BaseModel):
    time_s: float
    frequency_hz: float | None


class SessionCreate(BaseModel):
    song_id: str
    playback_offset_ms: float = 0.0


class SessionOut(BaseModel):
    id: str
    song_id: str
    score_percent: float | None = None
    avg_cent_deviation: float | None = None
    median_cent_deviation: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class SessionDetailOut(SessionOut):
    reference_pitch: list[PitchPoint]
    user_pitch: list[PitchPoint]


class ProgressEntry(BaseModel):
    session_id: str
    score_percent: float | None
    avg_cent_deviation: float | None
    created_at: datetime


class GlobalStats(BaseModel):
    total_songs: int
    total_sessions: int
    average_score: float | None
    songs: list[SongOut]
