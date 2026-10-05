# Hardware & Battery
float32 battery_percentage
float32 battery_voltage
uint64 gps_satellites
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

# Telemetry Radio & Signal Quality
float32 link_quality
float32 link_health
int16 rssi
int16 remrssi
int16 noise
int16 remnoise
float32 snr
float32 rssi_dbm
float32 remrssi_dbm
float32 packet_loss_pct
float32 txbuf
bool radio_status_available

# Base & Locations
Waypoint home_location
Waypoint current_location
