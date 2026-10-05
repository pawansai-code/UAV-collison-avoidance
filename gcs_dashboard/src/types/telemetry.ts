export interface Waypoint {
  latitude: number;
  longitude: number;
  altitude: number;
}

/** Native DroneTelemetry matching karna_interfaces/msg/DroneTelemetry */
export interface DroneTelemetry {
  // Battery & Hardware
  battery_percentage: number;
  battery_voltage: number;
  gps_satellites: number;
  speed_mps: number;

  // Primary Flight Display HUD
  roll: number;
  pitch: number;
  yaw: number;

  // Flight Control Unit (FCU)
  armed: boolean;
  flight_mode: string;
  fcu_connected: boolean;

  // Mission & Payload
  survival_kits_remaining: number;
  current_waypoint_index: number;
  total_waypoints: number;
  telemetry_hz: number;

  // Telemetry Signal & Radio Link
  link_quality?: number;
  link_health?: number;
  rssi?: number;
  remrssi?: number;
  noise?: number;
  remnoise?: number;
  snr?: number;
  rssi_dbm?: number;
  remrssi_dbm?: number;
  packet_loss_pct?: number;
  txbuf?: number;
  radio_status_available?: boolean;

  // Locations
  home_location: Waypoint;
  current_location: Waypoint;
}