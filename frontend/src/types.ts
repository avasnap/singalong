export interface LyricLine {
  time_s: number;
  text: string;
}

export interface Song {
  id: string;
  title: string;
  original_filename: string;
  status: "processing" | "ready" | "error";
  error_message: string | null;
  duration_seconds: number | null;
  lyrics?: LyricLine[];
  created_at: string;
  updated_at: string;
}

export interface SongStatus {
  id: string;
  status: "processing" | "ready" | "error";
  error_message: string | null;
}

export interface PitchPoint {
  time_s: number;
  frequency_hz: number | null;
}

export interface Session {
  id: string;
  song_id: string;
  score_percent: number | null;
  avg_cent_deviation: number | null;
  median_cent_deviation: number | null;
  created_at: string;
}

export interface SessionDetail extends Session {
  reference_pitch: PitchPoint[];
  user_pitch: PitchPoint[];
}

export interface ProgressEntry {
  session_id: string;
  score_percent: number | null;
  avg_cent_deviation: number | null;
  created_at: string;
}

export interface GlobalStats {
  total_songs: number;
  total_sessions: number;
  average_score: number | null;
  songs: Song[];
}
