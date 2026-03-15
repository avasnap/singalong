import { forwardRef } from "react";

interface Props {
  src: string;
}

export const AudioPlayer = forwardRef<HTMLAudioElement, Props>(
  ({ src }, ref) => {
    return (
      <div className="audio-player">
        <audio ref={ref} src={src} preload="auto" controls />
      </div>
    );
  }
);

AudioPlayer.displayName = "AudioPlayer";
