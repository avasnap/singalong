import { useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { getSongProgress, getGlobalStats, getSong } from "../api/client";
import { ProgressChart } from "../components/ProgressChart";

export function ProgressDashboard() {
  const { songId } = useParams<{ songId?: string }>();

  const { data: song } = useQuery({
    queryKey: ["song", songId],
    queryFn: () => getSong(songId!),
    enabled: !!songId,
  });

  const { data: progress } = useQuery({
    queryKey: ["progress", songId],
    queryFn: () => getSongProgress(songId!),
    enabled: !!songId,
  });

  const { data: stats } = useQuery({
    queryKey: ["globalStats"],
    queryFn: getGlobalStats,
    enabled: !songId,
  });

  if (songId) {
    return (
      <div className="page progress-dashboard">
        <Link to={`/practice/${songId}`} className="back-link">&larr; Back to practice</Link>
        <h2>Progress: {song?.title || "..."}</h2>
        <ProgressChart data={progress || []} />

        {progress && progress.length > 0 && (
          <table className="sessions-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Date</th>
                <th>Score</th>
                <th>Avg Deviation</th>
              </tr>
            </thead>
            <tbody>
              {progress.map((entry, i) => (
                <tr key={entry.session_id}>
                  <td>{i + 1}</td>
                  <td>{new Date(entry.created_at).toLocaleString()}</td>
                  <td>{entry.score_percent?.toFixed(1)}%</td>
                  <td>{entry.avg_cent_deviation?.toFixed(0)} cents</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    );
  }

  // Global stats view
  return (
    <div className="page progress-dashboard">
      <Link to="/" className="back-link">&larr; Back to library</Link>
      <h2>Overall Progress</h2>

      {stats && (
        <div className="stats-grid">
          <div className="stat-card">
            <span className="stat-value">{stats.total_songs}</span>
            <span className="stat-label">Songs</span>
          </div>
          <div className="stat-card">
            <span className="stat-value">{stats.total_sessions}</span>
            <span className="stat-label">Sessions</span>
          </div>
          <div className="stat-card">
            <span className="stat-value">
              {stats.average_score ? `${stats.average_score.toFixed(1)}%` : "-"}
            </span>
            <span className="stat-label">Avg Score</span>
          </div>
        </div>
      )}

      <div className="song-grid">
        {stats?.songs.map((song) => (
          <Link key={song.id} to={`/progress/${song.id}`} className="song-card ready">
            <h3>{song.title}</h3>
          </Link>
        ))}
      </div>
    </div>
  );
}
