import { useState, useRef } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { uploadSong } from "../api/client";

export function SongUpload() {
  const [title, setTitle] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: (file: File) => uploadSong(file, title || undefined),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["songs"] });
      setTitle("");
      if (fileRef.current) fileRef.current.value = "";
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const file = fileRef.current?.files?.[0];
    if (!file) return;
    mutation.mutate(file);
  };

  return (
    <form onSubmit={handleSubmit} className="upload-form">
      <input
        ref={fileRef}
        type="file"
        accept="audio/mpeg,audio/wav,audio/mp3,.mp3,.wav"
        required
      />
      <input
        type="text"
        placeholder="Song title (optional)"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
      />
      <button type="submit" disabled={mutation.isPending}>
        {mutation.isPending ? "Uploading..." : "Upload Song"}
      </button>
      {mutation.isError && (
        <p className="error">Upload failed: {mutation.error.message}</p>
      )}
    </form>
  );
}
