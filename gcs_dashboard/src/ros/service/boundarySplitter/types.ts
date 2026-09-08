export interface BoundaryPoint {
  latitude: number;
  longitude: number;
}

export interface BoundarySplitterRequest {
  drone_count: number;
  boundary: BoundaryPoint[];
}

export interface DroneBoundary {
  points: BoundaryPoint[];
}

export interface BoundarySplitterResponse {
  drone_boundaries: DroneBoundary[];
  success: boolean;
  message: string;
}

export interface BoundarySplitterCallbacks {
  onResult?: (
    result: BoundarySplitterResponse
  ) => void;

  onError?: (
    error: Error
  ) => void;
}