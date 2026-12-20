export interface Detection {
  class_name: string;
  confidence: number;
  bbox: number[];
  position: "Left" | "Center" | "Right";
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
}

export interface VideoFrame {
  timestamp_seconds: number;
  detections: Detection[];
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
}

export type AnalysisResult = ImageAnalysis | VideoAnalysis;
