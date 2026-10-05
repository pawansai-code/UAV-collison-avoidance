export interface Detection {
  class_name: string;
  confidence: number;
  x: number;       // 0.0 - 1.0 normalized
  y: number;       // 0.0 - 1.0 normalized
  width: number;   // 0.0 - 1.0 normalized
  height: number;  // 0.0 - 1.0 normalized
}

export interface DronePose {
  latitude: number;
  longitude: number;
  altitude: number;
  roll: number;
  pitch: number;
  yaw: number;
}

export interface DetectionArray {
  timestamp: number;
  drone_pose?: DronePose;
  detections: Detection[];
}
