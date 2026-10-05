export interface GeoPoint {
  latitude: number;
  longitude: number;
}

export interface Waypoint {
  latitude: number;
  longitude: number;
  altitude: number;
}

export interface Drone {
  id: string;
  current_location: Waypoint;
  base_location: Waypoint;
}

export interface DroneMissionPlan {
  drone_id: string;
  drone_namespace: string;
  boundary: {
    points: GeoPoint[];
  };
  waypoints: Waypoint[];
  home_location: Waypoint;
}

export interface PlanFleetMissionRequest {
  boundary: GeoPoint[];
  drones: Drone[];
  fov?: number;
}

export interface PlanFleetMissionResponse {
  drone_plans: DroneMissionPlan[];
  success: boolean;
  message: string;
}

export interface Stage1Feedback {
  type: string;
  started_time: string;
  elapsed_time: string;
  estimated_time_left: string;
  waypoints_completed: number;
  total_waypoints: number;
  total_distance_km: number;
  progress_percentage: number;
}

export interface Stage2Feedback {
  type: string;
  started_time: string;
  elapsed_time: string;
  estimated_time_left: string;
  survivors_found: number;
  packages_required: number;
  packages_delivered: number;
  packages_pending: number;
  progress_percentage: number;
}

export interface MissionFeedback {
  mission_id: string;
  overall_status: string;
  completion_percentage: number;
  current_stage: number;
  stage1: Stage1Feedback;
  stage2: Stage2Feedback;
}

export interface MissionResult {
  success: boolean;
  message: string;
  total_elapsed_time: number;
  total_survivors_rescued: number;
}

export interface MissionGoal {
  mission_id: string;
  drone_plans: DroneMissionPlan[];
}

export interface MissionCallbacks {
  onFeedback?: (feedback: MissionFeedback) => void;
  onResult?: (result: MissionResult) => void;
  onError?: (error: Error) => void;
}
