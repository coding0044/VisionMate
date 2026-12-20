import { Camera, Image, Video } from "lucide-react";

export type Mode = "image" | "video";

interface Props {
  mode: Mode;
  onChange: (mode: Mode) => void;
}

export default function ModeSelector({ mode, onChange }: Props) {
  return (
    <div className="grid grid-cols-3 gap-3" aria-label="Choose analysis type">
      <button className={`mode-card ${mode === "image" ? "mode-active" : ""}`} onClick={() => onChange("image")} aria-pressed={mode === "image"}>
        <Image size={20} aria-hidden="true" /><span>Image</span>
      </button>
      <button className={`mode-card ${mode === "video" ? "mode-active" : ""}`} onClick={() => onChange("video")} aria-pressed={mode === "video"}>
        <Video size={20} aria-hidden="true" /><span>Video</span>
      </button>
      <button className="mode-card cursor-not-allowed opacity-60" disabled title="Live camera analysis is coming soon">
        <Camera size={20} aria-hidden="true" /><span>Camera</span><span className="sr-only">Coming soon</span>
      </button>
    </div>
  );
}
