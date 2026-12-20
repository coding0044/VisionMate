import { FileImage, FileVideo, Upload, X } from "lucide-react";
import { useRef, type ChangeEvent } from "react";
import type { Mode } from "./ModeSelector";

interface Props {
  mode: Mode;
  file: File | null;
  previewUrl: string | null;
  loading: boolean;
  onFile: (file: File | null) => void;
  onAnalyze: () => void;
}

const acceptByMode = {
  image: ".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp",
  video: ".mp4,.avi,.mov,video/mp4,video/x-msvideo,video/quicktime",
};

export default function UploadPanel({ mode, file, previewUrl, loading, onFile, onAnalyze }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const isImage = mode === "image";

  function chooseFile(event: ChangeEvent<HTMLInputElement>) {
    const selected = event.target.files?.[0] ?? null;
    onFile(selected);
    event.target.value = "";
  }

  return (
    <section className="surface-card p-5 sm:p-6" aria-labelledby="upload-title">
      <div className="mb-5 flex items-center justify-between">
        <div>
          <p className="section-kicker">STEP 01</p>
          <h2 id="upload-title" className="mt-1 text-lg font-semibold text-white">Choose your {mode}</h2>
        </div>
        {file && <button className="icon-button" onClick={() => onFile(null)} aria-label="Remove selected file" disabled={loading}><X size={18} /></button>}
      </div>
      <input ref={inputRef} type="file" accept={acceptByMode[mode]} className="sr-only" onChange={chooseFile} aria-label={`Upload ${mode}`} />
      {!file ? (
        <button
          type="button"
          className="upload-zone group"
          onClick={() => inputRef.current?.click()}
          onDragOver={(event) => event.preventDefault()}
          onDrop={(event) => { event.preventDefault(); const dropped = event.dataTransfer.files[0]; if (dropped) onFile(dropped); }}
          aria-label={`Choose or drop a ${mode} file`}
        >
          <span className="mb-4 grid size-14 place-items-center rounded-2xl bg-panel text-mint transition group-hover:scale-105">
            <Upload size={24} aria-hidden="true" />
          </span>
          <span className="font-medium text-white">Drop a {mode} here, or <span className="text-mint underline underline-offset-4">browse files</span></span>
          <span className="mt-2 text-sm text-muted">{isImage ? "JPG, PNG or WEBP · up to 25 MB" : "MP4, AVI or MOV · up to 25 MB"}</span>
        </button>
      ) : (
        <div className="overflow-hidden rounded-2xl border border-line bg-ink">
          {isImage && previewUrl ? (
            <img src={previewUrl} alt={`Preview of ${file.name}`} className="max-h-72 w-full object-contain" />
          ) : previewUrl ? (
            <video src={previewUrl} controls className="max-h-72 w-full bg-black" aria-label={`Preview of ${file.name}`} />
          ) : (
            <div className="grid h-36 place-items-center text-mint">{isImage ? <FileImage size={38} /> : <FileVideo size={38} />}</div>
          )}
          <div className="flex items-center justify-between gap-3 border-t border-line px-4 py-3">
            <span className="truncate text-sm text-white">{file.name}</span>
            <span className="shrink-0 text-xs text-muted">{(file.size / (1024 * 1024)).toFixed(1)} MB</span>
          </div>
        </div>
      )}
      <button type="button" className="primary-button mt-5 w-full" onClick={onAnalyze} disabled={!file || loading}>
        {loading ? <><span className="spinner" aria-hidden="true" />Analyzing {mode}…</> : <>Analyze {mode}</>}
      </button>
    </section>
  );
}
