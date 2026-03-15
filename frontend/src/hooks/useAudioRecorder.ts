import { useRef, useState, useCallback } from "react";

interface RecordingResult {
  blob: Blob;
  playbackOffsetMs: number;
}

export function useAudioRecorder() {
  const [isRecording, setIsRecording] = useState(false);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const playbackStartRef = useRef<number>(0);
  const recorderStartRef = useRef<number>(0);
  const resolveRef = useRef<((result: RecordingResult) => void) | null>(null);

  const startRecording = useCallback(
    async (audioElement: HTMLAudioElement): Promise<RecordingResult> => {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

      // Determine best supported mime type
      const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
        ? "audio/webm;codecs=opus"
        : "audio/webm";

      const recorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = recorder;
      chunksRef.current = [];

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      recorder.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunksRef.current, { type: mimeType });
        const offsetMs = playbackStartRef.current - recorderStartRef.current;
        resolveRef.current?.({ blob, playbackOffsetMs: offsetMs });
      };

      return new Promise<RecordingResult>((resolve) => {
        resolveRef.current = resolve;

        // Start recording, then start playback
        recorder.start();
        recorderStartRef.current = performance.now();

        audioElement.currentTime = 0;
        audioElement.play();
        playbackStartRef.current = performance.now();

        setIsRecording(true);
      });
    },
    []
  );

  const stopRecording = useCallback(
    (audioElement: HTMLAudioElement) => {
      audioElement.pause();
      audioElement.currentTime = 0;
      mediaRecorderRef.current?.stop();
      setIsRecording(false);
    },
    []
  );

  return { isRecording, startRecording, stopRecording };
}
