import type { LyricLine } from "../types";
import "./LyricsDisplay.css";

interface Props {
  lyrics?: LyricLine[];
  currentTime: number;
}

export function LyricsDisplay({ lyrics, currentTime }: Props) {
  if (!lyrics || lyrics.length === 0) {
    return null;
  }

  // Find the current lyric line
  const currentLine = lyrics.reduce<LyricLine | null>((prev, curr) => {
    if (curr.time_s <= currentTime) {
      return curr;
    }
    return prev;
  }, null);

  // Find the next few lines for preview
  const nextLines = lyrics.filter((line) => line.time_s > currentTime).slice(0, 2);

  return (
    <div className="lyrics-display">
      {currentLine && (
        <div className="current-lyric">
          {currentLine.text}
        </div>
      )}
      {nextLines.length > 0 && (
        <div className="next-lyrics">
          {nextLines.map((line, idx) => (
            <div key={idx} className="next-lyric">
              {line.text}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
