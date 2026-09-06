export interface LandGoal {
  altitude: number;
}

export interface LandFeedback {
  current_altitude: number;
  progress: number;
}

export interface LandResult {
  success: boolean;
  message: string;
}

export interface LandCallbacks {

  onFeedback?: (
    feedback: LandFeedback
  ) => void;

  onResult?: (
    result: LandResult
  ) => void;

  onError?: (
    error: Error
  ) => void;
}