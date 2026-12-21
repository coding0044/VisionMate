import { useCallback, useEffect, useMemo, useState } from "react";
import { Activity, ShieldCheck } from "lucide-react";
import Brand from "./components/Brand";
import ModeSelector, { type Mode } from "./components/ModeSelector";
import ResultsPanel from "./components/ResultsPanel";
import UploadPanel from "./components/UploadPanel";
import { analyzeImage, analyzeVideo, checkBackend, checkDepthModel, getErrorMessage, type DepthModelHealth } from "./services/api";
import type { AnalysisResult } from "./types/analysis";

export default function App() {
  const [mode, setMode] = useState<Mode>("image");
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);
  const [depthHealth, setDepthHealth] = useState<DepthModelHealth | null>(null);
  const previewUrl = useMemo(() => file ? URL.createObjectURL(file) : null, [file]);

  useEffect(() => {
    return () => { if (previewUrl) URL.revokeObjectURL(previewUrl); };
  }, [previewUrl]);

  const refreshHealth = useCallback(async () => {
    try {
      await checkBackend();
      setBackendOnline(true);
    } catch {
      setBackendOnline(false);
    }
    try {
      setDepthHealth(await checkDepthModel());
    } catch {
      setDepthHealth(null);
    }
  }, []);

  useEffect(() => {
    void refreshHealth();
    const timer = window.setInterval(() => void refreshHealth(), 15_000);
    return () => window.clearInterval(timer);
  }, [refreshHealth]);

  function selectMode(nextMode: Mode) {
    if (nextMode !== mode) {
      setMode(nextMode);
      setFile(null);
      setResult(null);
      setError(null);
    }
  }

  function selectFile(nextFile: File | null) {
    setFile(nextFile);
    setResult(null);
    setError(null);
  }

  async function runAnalysis() {
    if (!file) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const analysis = mode === "image" ? await analyzeImage(file) : await analyzeVideo(file);
      setResult(analysis);
      setBackendOnline(true);
    } catch (reason) {
      setError(getErrorMessage(reason));
      setBackendOnline(false);
    } finally {
      setLoading(false);
    }
  }

  function speakResults() {
    if (!result || !("speechSynthesis" in window)) {
      setError("Speech playback is not available in this browser.");
      return;
    }
    window.speechSynthesis.cancel();
    const speech = new SpeechSynthesisUtterance(result.summary);
    speech.rate = 0.95;
    window.speechSynthesis.speak(speech);
  }

  return (
    <div className="min-h-screen bg-ink text-white">
      <header className="border-b border-line/80">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <Brand />
          <div className={`flex items-center gap-2 rounded-full border px-3 py-2 text-xs ${backendOnline ? "border-mint/25 bg-mint/5 text-mint" : backendOnline === false ? "border-rose-400/25 bg-rose-400/5 text-rose-300" : "border-line text-muted"}`} role="status" aria-live="polite">
            <span className={`size-2 rounded-full ${backendOnline ? "bg-mint" : backendOnline === false ? "bg-rose-400" : "animate-pulse bg-amber-300"}`} />
            {backendOnline ? "Backend connected" : backendOnline === false ? "Backend offline" : "Connecting…"}
          </div>
          <div
            className={`hidden items-center gap-2 rounded-full border px-3 py-2 text-xs sm:flex ${depthHealth?.ready ? "border-mint/25 bg-mint/5 text-mint" : depthHealth ? "border-amber-300/25 bg-amber-300/5 text-amber-200" : "border-line text-muted"}`}
            role="status"
            title={depthHealth?.error ?? undefined}
          >
            <span className={`size-2 rounded-full ${depthHealth?.ready ? "bg-mint" : depthHealth ? "bg-amber-300" : "animate-pulse bg-amber-300"}`} />
            {depthHealth?.ready ? `Metric depth · ${depthHealth.device}` : depthHealth ? "Metric depth unavailable" : "Checking depth…"}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 pb-14 pt-9 sm:px-6 sm:pt-12 lg:px-8">
        <section className="mb-9 grid gap-6 md:grid-cols-[1fr_auto] md:items-end">
          <div>
            <p className="mb-3 flex items-center gap-2 text-xs font-semibold tracking-[0.18em] text-mint"><Activity size={15} aria-hidden="true" /> YOUR AI VISUAL COMPANION</p>
            <h1 className="max-w-3xl text-3xl font-semibold leading-tight tracking-tight text-white sm:text-4xl lg:text-5xl">See your world,<br className="hidden sm:block" /> <span className="text-mint">described with care.</span></h1>
            <p className="mt-4 max-w-xl text-sm leading-7 text-muted sm:text-base">Explore images and videos through object descriptions, approximate positions, metric-depth estimates and spoken summaries.</p>
          </div>
          <div className="hidden items-center gap-2 rounded-xl border border-line bg-panel/60 px-4 py-3 text-xs text-muted md:flex"><ShieldCheck size={17} className="text-mint" aria-hidden="true" />Your files are processed locally by this service</div>
        </section>

        <ModeSelector mode={mode} onChange={selectMode} />
        {error && <div className="mt-5 flex items-start justify-between gap-3 rounded-xl border border-rose-400/30 bg-rose-400/10 px-4 py-3 text-sm text-rose-100" role="alert"><span>{error}</span><button className="shrink-0 font-semibold underline underline-offset-2" onClick={() => setError(null)} aria-label="Dismiss error">Dismiss</button></div>}

        <div className="mt-5 grid items-start gap-5 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
          <UploadPanel mode={mode} file={file} previewUrl={previewUrl} loading={loading} onFile={selectFile} onAnalyze={runAnalysis} />
          <ResultsPanel result={result} onSpeak={speakResults} />
        </div>

        <p className="mt-7 text-center text-xs leading-5 text-muted">AI detections and distances are approximate and can be inaccurate. VisionMate is not a certified navigation or collision-avoidance system; do not rely on it for safety-critical decisions.</p>
      </main>
      {loading && <div className="sr-only" role="status" aria-live="assertive">Analyzing your {mode}. Please wait.</div>}
    </div>
  );
}
