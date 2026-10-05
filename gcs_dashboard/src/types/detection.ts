export interface Detection {
  class_name: string;
  confidence: number;
  x: number;       // 0.0 - 1.0 normalized
  y: number;       // 0.0 - 1.0 normalized
  width: number;   // 0.0 - 1.0 normalized
  height: number;  // 0.0 - 1.0 normalized
}

export interface DetectionArray {
  timestamp: number;
  detections: Detection[];
}
