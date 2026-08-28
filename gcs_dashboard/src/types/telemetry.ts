export interface GPSData {
  latitude: number;
  longitude: number;
  altitude: number;
}

export interface AttitudeData {
  roll: number;
  pitch: number;
  yaw: number;
}

export interface BatteryData {
  voltage: number;
  remaining: number;
}

export interface FlightData {
  armed: boolean;
  mode: string;
}

export interface Telemetry {
  timestamp: number;

  gps: GPSData;
  attitude: AttitudeData;
  battery: BatteryData;
  flight: FlightData;
}