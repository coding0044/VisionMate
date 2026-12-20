import { Volume2 } from "lucide-react";
import type { AnalysisResult } from "../types/analysis";
import { getResultUrl, isImageResult } from "../services/api";

interface Props {
  result: AnalysisResult | null;
  onSpeak: () => void;
}

export default function ResultsPanel({ result, onSpeak }: Props) {
  if (!result) {
    return (
      <section className="surface-card flex min-h-[430px] flex-col items-center justify-center p-8 text-center" aria-live="polite">
        <span className="grid size-16 place-items-center rounded-3xl border border-line bg-ink text-mint">
          <span className="text-2xl" aria-hidden="true">✳</span>
        </span>
        <h2 className="mt-5 text-lg font-semibold text-white">Your scene, made clearer</h2>
        <p className="mt-2 max-w-xs text-sm leading-6 text-muted">Choose an image or video and run an analysis. Your results will appear here.</p>
        <div className="mt-7 flex flex-wrap justify-center gap-2">
          {["Object recognition", "Scene positions", "Audio summary"].map((item) => <span key={item} className="rounded-full border border-line px-3 py-1.5 text-xs text-muted">{item}</span>)}
        </div>
      </section>
    );
  }

  const image = isImageResult(result);
  const annotatedUrl = getResultUrl(result.annotated_image_url);

  return (
    <section className="surface-card overflow-hidden" aria-labelledby="results-title" aria-live="polite">
      <div className="flex items-start justify-between gap-3 border-b border-line p-5 sm:p-6">
        <div><p className="section-kicker">ANALYSIS COMPLETE</p><h2 id="results-title" className="mt-1 text-lg font-semibold text-white">What I found</h2></div>
        <button type="button" className="secondary-button" onClick={onSpeak} aria-label="Read analysis summary aloud"><Volume2 size={17} />Listen</button>
      </div>
      {annotatedUrl && <div className="bg-ink p-3 sm:p-4"><img src={annotatedUrl} alt="AI-annotated scene with object bounding boxes and labels" className="max-h-80 w-full rounded-xl object-contain" /></div>}
      <div className="p-5 sm:p-6">
        <p className="rounded-xl border border-mint/20 bg-mint/5 p-4 text-sm leading-6 text-white">{result.summary}</p>
        <div className="mt-5 flex flex-wrap gap-3 text-xs text-muted">
          <span className="stat-chip">{result.detection_count} detections</span>
          {image ? <span className="stat-chip">{result.width} × {result.height}</span> : <><span className="stat-chip">{result.analyzed_frames} frames</span><span className="stat-chip">{result.duration_seconds.toFixed(1)} sec</span></>}
        </div>
        <div className="mt-6">
          <h3 className="mb-3 text-sm font-medium text-white">Objects detected</h3>
          {result.objects.length ? (
            <ul className="space-y-2">
              {result.objects.map((object) => (
                <li key={object.class_name} className="flex items-center justify-between gap-3 rounded-xl border border-line bg-ink/60 px-4 py-3">
                  <span className="min-w-0"><span className="font-medium capitalize text-white">{object.class_name}</span><span className="ml-2 text-xs text-muted">{object.position}</span></span>
                  <span className="shrink-0 text-right text-xs text-muted"><span className="block text-sm font-semibold text-mint">{object.count}×</span>{Math.round(object.average_confidence * 100)}% avg.</span>
                </li>
              ))}
            </ul>
          ) : <p className="rounded-xl border border-line p-4 text-sm text-muted">No supported objects were detected in this scene.</p>}
        </div>
        {!image && result.frames.length > 0 && (
          <details className="mt-5 rounded-xl border border-line">
            <summary className="cursor-pointer px-4 py-3 text-sm font-medium text-white">Frame-by-frame details ({result.frames.length})</summary>
            <ul className="space-y-2 border-t border-line p-3">
              {result.frames.map((frame) => <li key={frame.timestamp_seconds} className="flex justify-between gap-2 px-2 py-1 text-xs"><span className="text-muted">{frame.timestamp_seconds.toFixed(1)}s</span><span className="text-right text-white">{frame.detections.length ? frame.detections.map((d) => `${d.class_name} (${Math.round(d.confidence * 100)}%)`).join(", ") : "No objects detected"}</span></li>)}
            </ul>
          </details>
        )}
      </div>
    </section>
  );
}
