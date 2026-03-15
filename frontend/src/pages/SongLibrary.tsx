import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { listSongs, getSongStatus } from "../api/client";
import { SongUpload } from "../components/SongUpload";
import { useEffect } from "react";
import type { Song } from "../types";

function SongCard({ song }: { song: Song }) {
  const navigate = useNavigate();

  // Poll status for processing songs
  const { data: status } = useQuery({
    queryKey: ["songStatus", song.id],
    queryFn: () => getSongStatus(song.id),
    refetchInterval: (query) =>
      query.state.data?.status === "processing" ? 3000 : false,
    enabled: song.status === "processing",
  });

  const currentStatus = status?.status || song.status;

  return (
    <div
      className={`song-card ${currentStatus}`}
      onClick={() => currentStatus === "ready" && navigate(`/practice/${song.id}`)}
      style={{ cursor: currentStatus === "ready" ? "pointer" : "default" }}
    >
      <h3>{song.title}</h3>
      <div className="song-meta">
        <span className={`status-badge ${currentStatus}`}>
          {currentStatus === "processing" && "Processing..."}
          {currentStatus === "ready" && "Ready"}
          {currentStatus === "error" && "Error"}
        </span>
        {song.duration_seconds && (
          <span>{Math.floor(song.duration_seconds / 60)}:{String(Math.floor(song.duration_seconds % 60)).padStart(2, "0")}</span>
        )}
      </div>
      {currentStatus === "error" && (
        <p className="error">{status?.error_message || song.error_message}</p>
      )}
    </div>
  );
}

export function SongLibrary() {
  const { data: songs, isLoading } = useQuery({
    queryKey: ["songs"],
    queryFn: listSongs,
    refetchInterval: 5000,
  });

  return (
    <div className="page song-library">
      <h1>Singalong</h1>
      <p className="subtitle">Upload a song to practice your pitch</p>
      <SongUpload />
      {isLoading && <p>Loading songs...</p>}
      <div className="song-grid">
        {songs?.map((song) => (
          <SongCard key={song.id} song={song} />
        ))}
      </div>
      {songs && songs.length === 0 && (
        <p className="empty-state">No songs yet. Upload one to get started!</p>
      )}
    </div>
  );
}
