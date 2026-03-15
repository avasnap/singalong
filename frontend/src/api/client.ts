import axios from "axios";
import type {
  Song,
  SongStatus,
  PitchPoint,
  SessionDetail,
  ProgressEntry,
  GlobalStats,
} from "../types";

const api = axios.create({ baseURL: "http://localhost:8001/api" });

// Songs
export async function uploadSong(file: File, title?: string): Promise<Song> {
  const form = new FormData();
  form.append("file", file);
  if (title) form.append("title", title);
  const { data } = await api.post<Song>("/songs/upload", form);
  return data;
}

export async function listSongs(): Promise<Song[]> {
  const { data } = await api.get<Song[]>("/songs");
  return data;
}

export async function getSong(id: string): Promise<Song> {
  const { data } = await api.get<Song>(`/songs/${id}`);
  return data;
}

export async function getSongStatus(id: string): Promise<SongStatus> {
  const { data } = await api.get<SongStatus>(`/songs/${id}/status`);
  return data;
}

export function getInstrumentalUrl(id: string): string {
  return `http://localhost:8001/api/songs/${id}/instrumental`;
}

export function getVocalsUrl(id: string): string {
  return `http://localhost:8001/api/songs/${id}/vocals`;
}

export async function getSongPitch(id: string): Promise<PitchPoint[]> {
  const { data } = await api.get<PitchPoint[]>(`/songs/${id}/pitch`);
  return data;
}

// Sessions
export async function createSession(
  songId: string,
  recording: Blob,
  playbackOffsetMs: number
): Promise<SessionDetail> {
  const form = new FormData();
  form.append("recording", recording, "recording.webm");
  form.append("song_id", songId);
  form.append("playback_offset_ms", String(playbackOffsetMs));
  const { data } = await api.post<SessionDetail>("/sessions", form);
  return data;
}

export async function getSession(id: string): Promise<SessionDetail> {
  const { data } = await api.get<SessionDetail>(`/sessions/${id}`);
  return data;
}

// Progress
export async function getSongProgress(songId: string): Promise<ProgressEntry[]> {
  const { data } = await api.get<ProgressEntry[]>(`/progress/${songId}`);
  return data;
}

export async function getGlobalStats(): Promise<GlobalStats> {
  const { data } = await api.get<GlobalStats>("/progress");
  return data;
}
