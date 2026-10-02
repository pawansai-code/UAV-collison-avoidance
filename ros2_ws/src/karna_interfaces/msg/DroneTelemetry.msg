# Hardware & Battery
float32 battery_percentage
float32 battery_voltage
uint64 gps_satellites
float64 latitude
float64 longitude
float64 altitude
float32 speed_mps

# Primary Flight Display HUD
float32 roll
float32 pitch
float32 yaw

# Flight Control Unit (FCU)
bool armed
string flight_mode
bool fcu_connected

# Mission & Payload
uint8 survival_kits_remaining
uint32 current_waypoint_index
uint32 total_waypoints
float32 telemetry_hz

# Base & Locations
Waypoint home_location
Waypoint current_location
