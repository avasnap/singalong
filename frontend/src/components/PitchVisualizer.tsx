import { useRef, useEffect, useState } from "react";
import type { PitchPoint } from "../types";

interface Props {
  referencePitch: PitchPoint[];
  userPitch?: PitchPoint[];
  currentTime?: number;
  duration?: number;
}

// Convert Hz to MIDI note number for linear pitch display
function hzToMidi(hz: number): number {
  return 12 * Math.log2(hz / 440) + 69;
}

// Convert MIDI note number to note name
function midiToNoteName(midi: number): string {
  const names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
  const note = Math.round(midi);
  const name = names[((note % 12) + 12) % 12];
  const octave = Math.floor(note / 12) - 1;
  return `${name}${octave}`;
}

export function PitchVisualizer({
  referencePitch,
  userPitch,
  currentTime = 0,
  duration = 0,
}: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [scrollOffset, setScrollOffset] = useState(0);

  // Handle mouse wheel scrolling
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const handleWheel = (e: WheelEvent) => {
      e.preventDefault();
      const delta = e.deltaY > 0 ? 1 : -1; // Scroll right or left
      setScrollOffset((prev) => Math.max(-15, prev + delta));
    };

    canvas.addEventListener("wheel", handleWheel, { passive: false });
    return () => canvas.removeEventListener("wheel", handleWheel);
  }, []);

  // Auto-scroll during playback to keep current time centered
  useEffect(() => {
    if (currentTime > 0) {
      const windowSize = 30;
      const targetStart = currentTime - windowSize / 3; // Keep playhead at 1/3 from left
      const baseWindowStart = Math.max(0, currentTime - windowSize / 2);
      const neededOffset = targetStart - baseWindowStart;
      setScrollOffset(Math.max(-15, Math.min(5, neededOffset)));
    }
  }, [currentTime, referencePitch]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const W = canvas.width;
    const H = canvas.height;
    const PAD_LEFT = 50;
    const PAD_BOTTOM = 30;
    const PAD_TOP = 10;

    ctx.clearRect(0, 0, W, H);

    // Determine pitch range from reference data
    const allFreqs = [
      ...referencePitch.filter((p) => p.frequency_hz).map((p) => p.frequency_hz!),
      ...(userPitch || []).filter((p) => p.frequency_hz).map((p) => p.frequency_hz!),
    ];

    console.log("PitchVisualizer: referencePitch length:", referencePitch.length);
    console.log("PitchVisualizer: allFreqs length:", allFreqs.length);
    console.log("PitchVisualizer: First few reference points:", referencePitch.slice(0, 5));

    if (allFreqs.length === 0) {
      ctx.fillStyle = "#666";
      ctx.font = "16px sans-serif";
      ctx.fillText("No pitch data", W / 2 - 50, H / 2);
      return;
    }

    const midiValues = allFreqs.map(hzToMidi);
    const minMidi = Math.floor(Math.min(...midiValues)) - 2;
    const maxMidi = Math.ceil(Math.max(...midiValues)) + 2;

    const totalDuration = duration || Math.max(
      referencePitch[referencePitch.length - 1]?.time_s || 0,
      userPitch?.[userPitch.length - 1]?.time_s || 0
    );

    // Find first pitch to establish a default window
    const firstPitchTime = referencePitch.find(p => p.frequency_hz)?.time_s ?? 0;

    // Visible window: 30 seconds to fit more content
    // If at the beginning and no pitch, start from first pitch
    const windowSize = 30;
    const effectiveCurrentTime = currentTime === 0 && firstPitchTime > 10 ? firstPitchTime - 5 : currentTime;
    const baseWindowStart = Math.max(0, effectiveCurrentTime - windowSize / 2);
    const windowStart = Math.max(0, baseWindowStart + scrollOffset);
    const windowEnd = Math.min(totalDuration, windowStart + windowSize);

    const toX = (t: number) =>
      PAD_LEFT + ((t - windowStart) / (windowEnd - windowStart)) * (W - PAD_LEFT);
    const toY = (midi: number) =>
      PAD_TOP + ((maxMidi - midi) / (maxMidi - minMidi)) * (H - PAD_TOP - PAD_BOTTOM);

    // Background
    ctx.fillStyle = "#1a1a2e";
    ctx.fillRect(0, 0, W, H);

    // Grid lines (note names)
    ctx.strokeStyle = "#333";
    ctx.fillStyle = "#888";
    ctx.font = "11px monospace";
    for (let midi = minMidi; midi <= maxMidi; midi++) {
      const y = toY(midi);
      ctx.beginPath();
      ctx.moveTo(PAD_LEFT, y);
      ctx.lineTo(W, y);
      ctx.stroke();
      if (midi % 2 === 0) {
        ctx.fillText(midiToNoteName(midi), 2, y + 4);
      }
    }

    // Time labels
    ctx.fillStyle = "#888";
    for (let t = Math.ceil(windowStart); t <= Math.floor(windowEnd); t++) {
      const x = toX(t);
      if (x > PAD_LEFT && x < W) {
        ctx.fillText(`${t}s`, x - 8, H - 5);
      }
    }

    // Draw pitch contour
    function drawPitch(data: PitchPoint[], color: string, lineWidth: number) {
      ctx!.strokeStyle = color;
      ctx!.lineWidth = lineWidth;
      ctx!.beginPath();
      let drawing = false;

      for (const point of data) {
        if (point.time_s < windowStart || point.time_s > windowEnd) continue;
        if (point.frequency_hz === null) {
          drawing = false;
          continue;
        }
        const x = toX(point.time_s);
        const y = toY(hzToMidi(point.frequency_hz));
        if (!drawing) {
          ctx!.moveTo(x, y);
          drawing = true;
        } else {
          ctx!.lineTo(x, y);
        }
      }
      ctx!.stroke();
    }

    // Reference pitch (blue)
    drawPitch(referencePitch, "#4a9eff", 3);

    // User pitch (orange)
    if (userPitch && userPitch.length > 0) {
      drawPitch(userPitch, "#ff8c42", 3);
    }

    // Playback cursor
    const cx = toX(currentTime);
    ctx.strokeStyle = "#ff4444";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(cx, PAD_TOP);
    ctx.lineTo(cx, H - PAD_BOTTOM);
    ctx.stroke();

    // Legend
    ctx.font = "12px sans-serif";
    ctx.fillStyle = "#4a9eff";
    ctx.fillText("Reference", W - 150, 20);
    if (userPitch && userPitch.length > 0) {
      ctx.fillStyle = "#ff8c42";
      ctx.fillText("Your voice", W - 150, 38);
    }
  }, [referencePitch, userPitch, currentTime, duration]);

  return (
    <canvas
      ref={canvasRef}
      width={900}
      height={350}
      className="pitch-canvas"
    />
  );
}
