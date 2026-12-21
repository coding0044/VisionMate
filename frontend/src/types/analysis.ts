export interface Detection {
  class_name: string;
  confidence: number;
  bbox: number[];
  position: "Left" | "Center" | "Right";
  distance_meters: number | null;
  distance_status: "estimated" | "unavailable";
}

export interface ObjectCount {
  class_name: string;
  count: number;
  average_confidence: number;
  position: string;
}

export interface ImageAnalysis {
  media_type: "image";
  filename: string;
  width: number;
  height: number;
  detection_count: number;
  detections: Detection[];
  objects: ObjectCount[];
  summary: string;
  annotated_image_url: string;
  depth_map_url: string | null;
  depth_status: "ready" | "unavailable";
}

export interface VideoFrame {
  timestamp_seconds: number;
  detections: Detection[];
}

export interface VideoDistanceSummary {
  class_name: string;
  observations: number;
  first_timestamp_seconds: number;
  first_distance_meters: number;
  last_timestamp_seconds: number;
  last_distance_meters: number;
  change_meters: number;
}

export interface VideoAnalysis {
  media_type: "video";
  filename: string;
  duration_seconds: number;
  analyzed_frames: number;
  detection_count: number;
  objects: ObjectCount[];
  frames: VideoFrame[];
  summary: string;
  annotated_image_url: string | null;
  depth_map_url: string | null;
  depth_status: "ready" | "unavailable";
  distance_summaries: VideoDistanceSummary[];
}

export type AnalysisResult = ImageAnalysis | VideoAnalysis;
