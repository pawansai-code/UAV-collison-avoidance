export interface MissionGoal {
  mission_id: string;

  boundary: {
    latitude: number;
    longitude: number;
  }[];
}

export interface MissionFeedback {
  progress: number;
  state: string;
  current_task: string;
}

export interface MissionResult {
  success: boolean;
  message: string;
}

export interface MissionCallbacks {

  onFeedback?: (
    feedback: MissionFeedback
  ) => void;

  onResult?: (
    result: MissionResult
  ) => void;

  onError?: (
    error: Error
  ) => void;
}