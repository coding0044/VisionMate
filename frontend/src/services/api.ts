import axios from "axios";
import type { AnalysisResult, ImageAnalysis, VideoAnalysis } from "../types/analysis";

export const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const api = axios.create({ baseURL: apiBaseUrl, timeout: 180_000 });
const videoAnalysisTimeoutMs = 600_000;

export interface DepthModelHealth {
  ready: boolean;
  model_name: string;
  dataset: "indoor" | "outdoor";
  encoder: string;
  device: string | null;
  error: string | null;
}

export async function checkBackend(): Promise<{ status: string; model_ready: boolean }> {
  const { data } = await api.get("/health");
  return data;
}

export async function checkDepthModel(): Promise<DepthModelHealth> {
  const { data } = await api.get<DepthModelHealth>("/health/depth");
  return data;
}

export async function analyzeImage(file: File): Promise<ImageAnalysis> {
  const body = new FormData();
  body.append("file", file);
  const { data } = await api.post<ImageAnalysis>("/api/v1/analyze/image", body);
  return data;
}

export async function analyzeVideo(file: File): Promise<VideoAnalysis> {
  const body = new FormData();
  body.append("file", file);
  const { data } = await api.post<VideoAnalysis>("/api/v1/analyze/video", body, {
    timeout: videoAnalysisTimeoutMs,
  });
  return data;
}

export function getResultUrl(path: string | null): string | null {
  return path ? new URL(path, apiBaseUrl).toString() : null;
}

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    if (error.response?.data?.detail) return error.response.data.detail;
    if (error.code === "ECONNABORTED") return "Video analysis timed out. Try lowering MAX_VIDEO_FRAMES or using a shorter clip.";
    if (!error.response) return "Could not reach VisionMate. Make sure the backend is running.";
  }
  return error instanceof Error ? error.message : "Something went wrong. Please try again.";
}

export function isImageResult(result: AnalysisResult): result is ImageAnalysis {
  return result.media_type === "image";
}
