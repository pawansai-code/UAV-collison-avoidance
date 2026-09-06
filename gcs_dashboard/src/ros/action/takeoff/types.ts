export interface TakeoffGoal {
  altitude: number;
}

export interface TakeoffFeedback {
  current_altitude: number;
  progress: number;
}

export interface TakeoffResult {
  success: boolean;
  message: string;
}

export interface TakeoffCallbacks {

  onFeedback?: (
    feedback: TakeoffFeedback
  ) => void;

  onResult?: (
    result: TakeoffResult
  ) => void;

  onError?: (
    error: Error
  ) => void;
}