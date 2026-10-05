export interface ReturnToHomeGoal {
  drone_id?: string;
  return_altitude?: number;
  home_latitude?: number;
  home_longitude?: number;
  home_altitude?: number;
  land_on_arrival?: boolean;
}

export interface ReturnToHomeFeedback {
  current_status: string;
  distance_to_home: number;
  current_altitude: number;
  progress_percentage: number;
}

export interface ReturnToHomeResult {
  success: boolean;
  message: string;
  elapsed_time?: number;
}

export interface ReturnToHomeCallbacks {
  onFeedback?: (feedback: ReturnToHomeFeedback) => void;
  onResult?: (result: ReturnToHomeResult) => void;
  onError?: (error: Error) => void;
}
