import { useRef, useState, useEffect, useCallback } from "react";
import { useParams, Link } from "react-router-dom";
import { useQuery, useMutation } from "@tanstack/react-query";
import { getSong, getSongPitch, getInstrumentalUrl, getVocalsUrl, createSession } from "../api/client";
import { AudioPlayer } from "../components/AudioPlayer";
import { PitchVisualizer } from "../components/PitchVisualizer";
import { LyricsDisplay } from "../components/LyricsDisplay";
import { ScoreCard } from "../components/ScoreCard";
import { useAudioRecorder } from "../hooks/useAudioRecorder";
import type { SessionDetail } from "../types";

export function PracticeSession() {
  const { songId } = useParams<{ songId: string }>();
  const audioRef = useRef<HTMLAudioElement>(null);
  const vocalsRef = useRef<HTMLAudioElement>(null);
  const [currentTime, setCurrentTime] = useState(0);
  const [isListening, setIsListening] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [sessionResult, setSessionResult] = useState<SessionDetail | null>(null);
  const { isRecording: hookIsRecording, startRecording, stopRecording } = useAudioRecorder();

  // Log state changes
  useEffect(() => {
    console.log("[state] isListening changed to:", isListening);
  }, [isListening]);

  useEffect(() => {
    console.log("[state] isRecording changed to:", isRecording);
  }, [isRecording]);

  useEffect(() => {
    console.log("[state] currentTime changed to:", currentTime.toFixed(2));
  }, [currentTime]);

  const { data: song } = useQuery({
    queryKey: ["song", songId],
    queryFn: () => getSong(songId!),
    enabled: !!songId,
  });

  const { data: referencePitch } = useQuery({
    queryKey: ["pitch", songId],
    queryFn: () => getSongPitch(songId!),
    enabled: !!songId && song?.status === "ready",
  });

  const submitMutation = useMutation({
    mutationFn: ({
      blob,
      offsetMs,
    }: {
      blob: Blob;
      offsetMs: number;
    }) => createSession(songId!, blob, offsetMs),
    onSuccess: (data) => setSessionResult(data),
  });

  // Update current time during playback
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;
    const handler = () => {
      console.log("[instrumental timeupdate]", audio.currentTime.toFixed(2));
      setCurrentTime(audio.currentTime);
    };
    audio.addEventListener("timeupdate", handler);
    return () => audio.removeEventListener("timeupdate", handler);
  }, []);


  const handleRecord = useCallback(async () => {
    if (!audioRef.current) return;
    setSessionResult(null);
    setIsRecording(true);
    // Reset to beginning and play
    audioRef.current.currentTime = 0;
    setCurrentTime(0);
    try {
      const result = await startRecording(audioRef.current);
      submitMutation.mutate({
        blob: result.blob,
        offsetMs: result.playbackOffsetMs,
      });
    } finally {
      setIsRecording(false);
    }
  }, [startRecording, submitMutation]);

  const handleStop = useCallback(() => {
    if (!audioRef.current) return;
    setIsRecording(false);
    stopRecording(audioRef.current);
  }, [stopRecording]);

  const handleListen = useCallback(async () => {
    console.log("[handleListen] clicked");
    if (!vocalsRef.current) {
      console.error("[handleListen] vocalsRef is null!");
      return;
    }
    console.log("[handleListen] vocalsRef.current:", vocalsRef.current);
    console.log("[handleListen] vocalsRef.current.src:", vocalsRef.current.src);
    vocalsRef.current.currentTime = 0;
    console.log("[handleListen] set currentTime to 0");
    try {
      await vocalsRef.current.play();
      console.log("[handleListen] play() succeeded");
    } catch (err) {
      console.error("[handleListen] play() failed:", err);
      return;
    }
    console.log("[handleListen] calling setIsListening(true)");
    setIsListening(true);
  }, []);

  const handleStopListening = useCallback(() => {
    console.log("[handleStopListening] clicked");
    if (!vocalsRef.current) return;
    vocalsRef.current.pause();
    console.log("[handleStopListening] paused audio");
    setIsListening(false);
  }, []);

  // Poll vocals currentTime while listening
  useEffect(() => {
    console.log("[useEffect isListening]", isListening);
    if (!isListening) {
      console.log("[useEffect isListening] not listening, returning");
      return;
    }

    console.log("[useEffect isListening] setting up polling interval");
    const interval = setInterval(() => {
      if (vocalsRef.current) {
        const ct = vocalsRef.current.currentTime;
        const paused = vocalsRef.current.paused;
        console.log(`[polling] currentTime=${ct.toFixed(2)}, paused=${paused}`);
        setCurrentTime(ct);
      } else {
        console.log("[polling] vocalsRef.current is null");
      }
    }, 50);

    return () => {
      console.log("[useEffect isListening] cleaning up interval");
      clearInterval(interval);
    };
  }, [isListening]);

  if (!song) return <p>Loading...</p>;
  if (song.status !== "ready") return <p>Song is still processing...</p>;

  return (
    <div className="page practice-session">
      <Link to="/" className="back-link">&larr; Back to library</Link>
      <h2>{song.title}</h2>

      <PitchVisualizer
        referencePitch={referencePitch || []}
        userPitch={sessionResult?.user_pitch}
        currentTime={currentTime}
        duration={song.duration_seconds || undefined}
      />

      <LyricsDisplay lyrics={song.lyrics} currentTime={currentTime} />

      {(isRecording || isListening) && (
        <div style={{
          fontSize: "1.2rem",
          fontWeight: "bold",
          color: "#4a9eff",
          margin: "1rem 0",
          textAlign: "center",
          padding: "0.5rem",
          backgroundColor: "#1a1a2e",
          borderRadius: "4px"
        }}>
          {Math.floor(currentTime)}s / {Math.floor(song.duration_seconds || 0)}s
        </div>
      )}

      <div className="controls">
        <AudioPlayer ref={audioRef} src={getInstrumentalUrl(songId!)} />
        <audio ref={vocalsRef} src={getVocalsUrl(songId!)} preload="auto" />

        <div className="record-controls">
          {!isListening ? (
            <>
              {!isRecording ? (
                <button
                  className="btn record-btn"
                  onClick={handleRecord}
                  disabled={submitMutation.isPending}
                >
                  {submitMutation.isPending ? "Analyzing..." : "Record & Play"}
                </button>
              ) : (
                <button className="btn stop-btn" onClick={handleStop}>
                  Stop Recording
                </button>
              )}
              <button
                className="btn listen-btn"
                onClick={handleListen}
                disabled={isRecording}
              >
                Listen to Vocals
              </button>
            </>
          ) : (
            <button className="btn stop-btn" onClick={handleStopListening}>
              Stop Listening
            </button>
          )}
        </div>
      </div>

      {sessionResult && (
        <ScoreCard
          scorePercent={sessionResult.score_percent}
          avgCentDeviation={sessionResult.avg_cent_deviation}
          medianCentDeviation={sessionResult.median_cent_deviation}
        />
      )}

      <Link to={`/progress/${songId}`} className="progress-link">
        View Progress History
      </Link>
    </div>
  );
}
