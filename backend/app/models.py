from datetime import datetime, timezone
from sqlalchemy import String, Float, Text, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Song(Base):
    __tablename__ = "songs"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    original_filename: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="processing")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    upload_path: Mapped[str] = mapped_column(String, nullable=False)
    instrumental_path: Mapped[str | None] = mapped_column(String, nullable=True)
    vocals_path: Mapped[str | None] = mapped_column(String, nullable=True)
    pitch_data_path: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class Lyric(Base):
    __tablename__ = "lyrics"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    song_id: Mapped[str] = mapped_column(String, ForeignKey("songs.id"), nullable=False)
    time_s: Mapped[float] = mapped_column(Float, nullable=False)
    text: Mapped[str] = mapped_column(String, nullable=False)


class PracticeSession(Base):
    __tablename__ = "practice_sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    song_id: Mapped[str] = mapped_column(String, ForeignKey("songs.id"), nullable=False)
    recording_path: Mapped[str] = mapped_column(String, nullable=False)
    score_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_cent_deviation: Mapped[float | None] = mapped_column(Float, nullable=True)
    median_cent_deviation: Mapped[float | None] = mapped_column(Float, nullable=True)
    pitch_data_path: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
