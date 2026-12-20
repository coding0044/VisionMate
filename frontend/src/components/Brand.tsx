import { ScanEye } from "lucide-react";

export default function Brand() {
  return (
    <a className="flex items-center gap-3" href="/" aria-label="VisionMate home">
      <span className="grid size-10 place-items-center rounded-2xl bg-mint text-ink shadow-glow">
        <ScanEye size={23} strokeWidth={2.2} aria-hidden="true" />
      </span>
      <span>
        <span className="block text-lg font-bold tracking-tight text-white">VisionMate</span>
        <span className="block text-[11px] tracking-wide text-muted">VISUAL ASSISTANT</span>
      </span>
    </a>
  );
}
