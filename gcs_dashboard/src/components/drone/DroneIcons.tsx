
import { getDroneTheme } from "../../helper/map/droneTheme";

export interface DroneIconProps {
  className?: string;
  droneId?: string | number;
  accentColor?: string;
  bodyColor?: string;
}

/**
 * Quadcopter icon matching the drone geometry and styling from reference UI and drone.svg.
 * Automatically applies the distinct color assigned to the drone on the map.
 */
export function DroneIcon({
  className = "w-7 h-7",
  droneId,
  accentColor,
  bodyColor = "#0f172a",
}: DroneIconProps) {
  const theme = droneId !== undefined ? getDroneTheme(droneId) : null;
  const resolvedRotorColor = accentColor || theme?.secondary || "#0284c7";

  return (
    <svg
      viewBox="0 0 512 512"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label="Drone"
    >
      {/* Top-right rotor ring */}
      <path
        fill={resolvedRotorColor}
        d="M296.81,161.734c2.532-1.052,5.042-2.166,7.529-3.341c2.334-1.098,4.637-2.257,6.888-3.524
        c-21.114-32.128,15.119-56.904,43.724-60.497c29.016-3.623,68.628,5.714,82.732,34.242
        c14.782,29.901-16.751,51.435-42.678,55.744c-12.556,2.082-25.562,1.587-37.964-1.182
        c-4.654-1.037-5.073-1.32-8.04,2.036c-3.281,3.722-6.24,7.673-8.994,11.793
        c37.384,12.578,96.699,9.832,119.102-28.185c14.386-24.409,0.512-51.237-20.138-66.607
        c-20.931-15.553-47.796-22.686-73.648-22.686c-28.811,0-64.54,9.498-78.804,37.148
        c-7.238,14.036-5.675,30.328,2.357,43.631C291.501,164.725,292.409,163.55,296.81,161.734z"
      />
      {/* Top-left rotor ring */}
      <path
        fill={resolvedRotorColor}
        d="M93.855,199.812c24.714,6.873,51.686,5.447,75.92-2.662c-2.296-3.493-9.306-15.813-13.592-14.608
        c-5.18,1.465-10.511,2.479-15.859,3.067c-12.494,1.38-25.325,0.533-37.4-3.074
        c-12.464-3.837-24.775-10.71-31.534-22.273c-7.544-12.99-4.538-27.98,4.554-39.33
        c18.52-22.51,52.442-30.1,80.276-25.668c27.705,4.409,60.55,28.589,41.557,59.292
        c3.585,1.945,17.079,10.397,20.359,8.581c2.701-1.495,4.638-8.314,5.614-10.923
        c5.889-15.515,2.265-32.198-8.36-44.676c-17.285-20.306-46.629-27.614-72.343-27.552
        c-22.853,0-46.278,5.614-65.913,17.491c-19.68,11.907-37.995,33.181-33.288,57.789
        C48.438,179.294,71.963,193.726,93.855,199.812z"
      />
      {/* Central fuselage and arms */}
      <path
        fill={bodyColor}
        d="M371.587,338.29c7.36,14.706,26.018,21.785,41.542,16.125c24.585-8.97,14.577-37.072-5.332-44.356
        c-10.839-3.257-20.893-5.172-31.106-11.16c-19.566-11.457-36.774-28.269-49.262-47.156
        c-5.476-8.284-11.678-18.551-11.373-28.864c0.298-10.16,5.408-20.13,10.74-28.544
        c11.587-18.292,29.733-35.699,51.374-40.772c7.865-1.632,18.513-3.829,18.841-14.21
        c0.603-19.161-31.732-21.8-42.952-12.845c-2.342,1.861-3.371,3.509-4.447,6.079
        c-2.22,5.302-4.096,9.566-8.414,13.876c-15.866,15.805-39.39,25.21-60.641,30.977
        c-22.694,6.148-43.098,3.57-65.082-4.317c-18.422-6.614-45.462-17.461-54.341-36.538
        c-0.9-1.93-1.037-4.035-2.014-5.934c-3.906-6.996-12.99-9.421-20.451-9.421
        c-10.244-0.03-29.108,6.499-25.919,20.13c1.793,7.658,9.146,10.405,15.919,11.724
        c16.851,3.296,31.077,13.395,42.526,25.928c13.387,14.652,27.849,36.248,19.832,56.644
        c-8.047,20.466-24.73,38.46-41.64,52.046c-12.815,10.298-26.767,17.902-42.785,21.625
        c-14.532,3.379-30.832,17.788-22.701,34.044c4.89,9.778,16.69,13.623,26.98,12.799
        c7.994-0.64,23.868-5.789,26.439-14.806c2.8-9.847,9.61-18.071,16.995-24.92
        c16.704-15.485,37.91-26.508,59.108-34.44c21.496-8.048,41.939-11.701,64.418-5.927
        c22.472,5.774,44.471,15.828,63.548,29.032C354.333,314.08,364.562,324.255,371.587,338.29z"
      />
      {/* Bottom-right rotor ring */}
      <path
        fill={resolvedRotorColor}
        d="M499.812,304.979c-22.77-37.453-68.056-58.178-111.009-58.178c-14.829,0-29.772,2.418-43.655,7.696
        c3.982,5.187,8.376,10.054,13.029,14.654c3.707,3.662,5.263,1.991,10.015,0.778
        c7.566-1.976,15.401-2.876,23.212-2.876c20.504,0,41.182,6.278,58.101,17.888
        c17.964,12.258,32.434,31.724,33.792,53.99c1.244,20.488-9.45,39.314-26.301,50.543
        c-35.882,23.913-88.705,14.752-118.416-14.982c-15.08-15.088-24.554-36.614-19.955-58.078
        c0.503-2.358,1.167-4.684,1.976-6.95c1.213-3.41-0.206-2.96-3.067-4.569
        c-3.951-2.212-7.986-4.272-12.082-6.202c-2.228-1.045-6.743-3.928-8.497-2.952
        c-0.474,0.267-0.672,1.594-1.038,2.029c-20.947,44.898,9.695,92.382,48.91,114.418
        c37.652,21.069,87.248,25.157,125.685,3.685C511.064,393.211,524.038,344.842,499.812,304.979z"
      />
      {/* Bottom-left rotor ring */}
      <path
        fill={resolvedRotorColor}
        d="M191.759,305.269c-3.059,1.701-1.396,2.716-0.251,5.774c1.242,3.31,2.113,6.743,2.67,10.236
        c3.493,22.022-7.186,43.571-23.189,58.201c-30.954,28.299-84.006,35.935-118.743,10.008
        C35.15,376.734,25.89,355.896,29.49,334.675c3.692-21.763,19.177-39.734,37.605-50.94
        c17.941-10.908,39.421-16.133,60.36-14.676c5.385,0.397,10.74,1.205,15.98,2.517
        c4.523,1.13,3.882,0.931,7.147-1.243c5.271-3.516,9.786-10.153,13.677-15.058
        c-13.15-4.584-27.018-6.788-40.939-6.788c-43.503,0-89.407,21.152-111.917,59.506
        c-24.836,42.311-7.468,92.343,36.202,113.152c40.489,19.298,91.07,12.922,128.004-11.427
        c37.102-24.448,62.115-72.922,38.064-115.121C206.153,297.686,198.861,301.318,191.759,305.269z"
      />
    </svg>
  );
}

/**
 * Signal Bars (1-4 bars) indicating connection / GPS reception strength
 */
export function SignalBars({
  count = 4,
  max = 4,
  className = "",
  color,
}: {
  count?: number;
  max?: number;
  className?: string;
  color?: string;
}) {
  const bars = Array.from({ length: max }, (_, i) => i + 1);

  const activeColor =
    color ||
    (count >= 3
      ? "bg-emerald-500"
      : count === 2
      ? "bg-amber-500"
      : count === 1
      ? "bg-red-500"
      : "bg-slate-300");

  return (
    <div className={`flex items-end gap-0.5 h-4.5 ${className}`}>
      {bars.map((bar) => {
        const heights = ["h-1.5", "h-2.5", "h-3.5", "h-4.5"];
        const active = bar <= count;
        return (
          <span
            key={bar}
            className={`w-1 rounded-2xs transition-colors duration-200 ${
              heights[bar - 1] || "h-2"
            } ${active ? activeColor : "bg-slate-200"}`}
          />
        );
      })}
    </div>
  );
}

/**
 * Battery vertical icon matching reference UI
 */
export function BatteryIcon({ className = "w-4.5 h-4.5 text-slate-500" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path d="M9 2h6v2H9V2z" />
      <path d="M6 5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2H6zm2 4h8v8H8V9z" />
    </svg>
  );
}

/**
 * Voltage / Lightning Bolt Icon for Battery Voltage
 */
export function VoltageIcon({ className = "w-4.5 h-4.5 text-slate-500" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" fill="currentColor" fillOpacity="0.15" />
    </svg>
  );
}

/**
 * Medical Kit / First Aid Briefcase Icon with Cross
 */
export function MedicalKitIcon({ className = "w-4.5 h-4.5 text-slate-500" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      {/* Handle */}
      <path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" />
      {/* Briefcase */}
      <rect x="3" y="6" width="18" height="15" rx="2.5" fill="currentColor" fillOpacity="0.12" />
      {/* Medical Cross */}
      <line x1="12" y1="10" x2="12" y2="17" stroke="currentColor" strokeWidth="2.4" />
      <line x1="8.5" y1="13.5" x2="15.5" y2="13.5" stroke="currentColor" strokeWidth="2.4" />
    </svg>
  );
}

/**
 * Waypoint / Navigation Route Target Pin Icon
 */
export function WaypointIcon({ className = "w-4.5 h-4.5 text-slate-500" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <path
        d="M12 2a7 7 0 0 0-7 7c0 5.25 7 13 7 13s7-7.75 7-13a7 7 0 0 0-7-7z"
        fill="currentColor"
        fillOpacity="0.15"
      />
      <circle cx="12" cy="9" r="2.5" fill="currentColor" />
    </svg>
  );
}

/**
 * GPS / Satellite dish or vehicle icon matching reference UI
 */
export function SatelliteIcon({ className = "w-4.5 h-4.5 text-slate-500" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <path d="M13 7 9 3 5 7l4 4" />
      <path d="m17 11 4 4-4 4-4-4" />
      <path d="m8 12 4 4 6-6-4-4Z" />
      <path d="m16 8 3-3" />
      <path d="M9 21a6 6 0 0 0-6-6" />
    </svg>
  );
}

/**
 * Ground Station / Base transmission dish icon
 */
export function GroundStationIcon({ className = "w-4 h-4 text-slate-500" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <path d="M4 9a8 8 0 0 1 16 0" />
      <path d="M7 12a5 5 0 0 1 10 0" />
      <path d="M10 15a2 2 0 0 1 4 0" />
      <line x1="12" y1="17" x2="12" y2="21" />
      <line x1="8" y1="21" x2="16" y2="21" />
    </svg>
  );
}

/**
 * Airborne Drone icon for RF transceiver status
 */
export function DroneAirIcon({ className = "w-4 h-4 text-slate-500" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <rect x="9" y="9" width="6" height="6" rx="1" fill="currentColor" fillOpacity="0.2" />
      <line x1="5" y1="5" x2="9" y2="9" />
      <line x1="19" y1="5" x2="15" y2="9" />
      <line x1="5" y1="19" x2="9" y2="15" />
      <line x1="19" y1="19" x2="15" y2="15" />
      <circle cx="4" cy="4" r="2.5" />
      <circle cx="20" cy="4" r="2.5" />
      <circle cx="4" cy="20" r="2.5" />
      <circle cx="20" cy="20" r="2.5" />
    </svg>
  );
}

/**
 * Flight Mode / Settings Cog icon matching reference UI
 */
export function ModeIcon({ className = "w-4.5 h-4.5 text-slate-500" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z" />
    </svg>
  );
}

/**
 * Altitude / Mountain terrain icon matching reference UI
 */
export function MountainIcon({ className = "w-4.5 h-4.5 text-slate-500" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="currentColor"
      className={className}
    >
      <path d="M14 6l-4 5.5L7 8l-5 9h20L14 6z" />
    </svg>
  );
}

/**
 * Speedometer gauge icon matching reference UI
 */
export function SpeedometerIcon({ className = "w-4.5 h-4.5 text-slate-500" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <path d="M12 14v-4" />
      <path d="M3.34 19a10 10 0 1 1 17.32 0" />
      <circle cx="12" cy="14" r="1.5" fill="currentColor" />
    </svg>
  );
}

/**
 * Viewfinder 4-corner expand icon for camera feed
 */
export function ViewfinderCornersIcon({ className = "w-3.5 h-3.5 text-white" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <path d="M3 8V5a2 2 0 0 1 2-2h3" />
      <path d="M16 3h3a2 2 0 0 1 2 2v3" />
      <path d="M21 16v3a2 2 0 0 1-2 2h-3" />
      <path d="M8 21H5a2 2 0 0 1-2-2v-3" />
    </svg>
  );
}

/**
 * Close / minimize icon
 */
export function CloseIcon({ className = "w-4 h-4 text-white" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <line x1="18" y1="6" x2="6" y2="18" />
      <line x1="6" y1="6" x2="18" y2="18" />
    </svg>
  );
}

/**
 * FCU Connection Status type
 * grey - ros not connected, green - connected, red - disconnected
 */
export type FcuStatus = "connected" | "disconnected" | "ros_disconnected" | "no_data";

/**
 * Flight Control Unit (FCU) Connection Indicator Icon
 * State colors:
 * - ros_disconnected: grey (#94a3b8)
 * - no_data: slate (#94a3b8)
 * - connected: green (#10b981)
 * - disconnected: red (#ef4444)
 */
export function FcuConnectionIndicator({
  status,
  className = "w-4.5 h-4.5",
}: {
  status: FcuStatus;
  className?: string;
}) {
  const isConnected = status === "connected";
  const isDisconnected = status === "disconnected";

  const strokeColor = isConnected
    ? "#10b981"
    : isDisconnected
    ? "#ef4444"
    : "#94a3b8";

  const fillColor = isConnected
    ? "#10b981"
    : isDisconnected
    ? "#ef4444"
    : "#94a3b8";

  return (
    <div className={`relative flex items-center justify-center ${className}`}>
      <svg
        viewBox="0 0 20 20"
        fill="none"
        className="w-full h-full"
        aria-label={`FCU Connection: ${status}`}
      >
        {/* Microcontroller Body (Zero rounded corners) */}
        <rect
          x="4"
          y="4"
          width="12"
          height="12"
          rx="0"
          stroke={strokeColor}
          strokeWidth="1.4"
        />
        {/* Top Pins */}
        <line x1="7" y1="1.5" x2="7" y2="4" stroke={strokeColor} strokeWidth="1.2" strokeLinecap="round" />
        <line x1="13" y1="1.5" x2="13" y2="4" stroke={strokeColor} strokeWidth="1.2" strokeLinecap="round" />
        {/* Bottom Pins */}
        <line x1="7" y1="16" x2="7" y2="18.5" stroke={strokeColor} strokeWidth="1.2" strokeLinecap="round" />
        <line x1="13" y1="16" x2="13" y2="18.5" stroke={strokeColor} strokeWidth="1.2" strokeLinecap="round" />
        {/* Left Pins */}
        <line x1="1.5" y1="7" x2="4" y2="7" stroke={strokeColor} strokeWidth="1.2" strokeLinecap="round" />
        <line x1="1.5" y1="13" x2="4" y2="13" stroke={strokeColor} strokeWidth="1.2" strokeLinecap="round" />
        {/* Right Pins */}
        <line x1="16" y1="7" x2="18.5" y2="7" stroke={strokeColor} strokeWidth="1.2" strokeLinecap="round" />
        <line x1="16" y1="13" x2="18.5" y2="13" stroke={strokeColor} strokeWidth="1.2" strokeLinecap="round" />
        {/* Central Status Indicator LED */}
        <circle cx="10" cy="10" r="2.8" fill={fillColor} />
        {isConnected && (
          <circle
            cx="10"
            cy="10"
            r="4.2"
            stroke="#10b981"
            strokeWidth="0.8"
            fill="none"
            opacity="0.5"
            className="animate-ping"
          />
        )}
      </svg>
    </div>
  );
}

/**
 * Signal Strength Icon with dynamically varying bars (0 to 4) based on link strength
 */
export function SignalStrengthIcon({
  quality,
  connected = true,
  className = "w-4.5 h-4",
  dark = false,
}: {
  quality?: number | null;
  connected?: boolean;
  className?: string;
  dark?: boolean;
}) {
  const hasQuality = quality !== undefined && quality !== null;
  const count =
    !connected || !hasQuality || quality <= 0
      ? 0
      : quality <= 25
      ? 1
      : quality <= 50
      ? 2
      : quality <= 75
      ? 3
      : 4;

  const activeColor =
    count >= 3
      ? "#10b981"
      : count === 2
      ? "#f59e0b"
      : count === 1
      ? "#ef4444"
      : dark
      ? "#475569"
      : "#cbd5e1";

  const inactiveColor = dark ? "#334155" : "#e2e8f0";

  return (
    <svg
      viewBox="0 0 20 16"
      fill="none"
      className={className}
      aria-label={hasQuality ? `Signal Strength: ${count} of 4 bars (${Math.round(quality)}%)` : "Signal Strength: No Data"}
    >
      {/* Bar 1 (25%) */}
      <rect
        x="1.5"
        y="11"
        width="3"
        height="5"
        rx="0"
        fill={count >= 1 ? activeColor : inactiveColor}
      />
      {/* Bar 2 (50%) */}
      <rect
        x="6"
        y="8"
        width="3"
        height="8"
        rx="0"
        fill={count >= 2 ? activeColor : inactiveColor}
      />
      {/* Bar 3 (75%) */}
      <rect
        x="10.5"
        y="4.5"
        width="3"
        height="11.5"
        rx="0"
        fill={count >= 3 ? activeColor : inactiveColor}
      />
      {/* Bar 4 (100%) */}
      <rect
        x="15"
        y="1"
        width="3"
        height="15"
        rx="0"
        fill={count >= 4 ? activeColor : inactiveColor}
      />
    </svg>
  );
}

/**
 * Battery Icon with 4 discrete cells indicating charge level
 * Displays 0-4 active cells based on percentage
 */
export function Battery4CellIcon({
  percentage,
  className = "w-6 h-3.5",
  dark = false,
}: {
  percentage?: number | null;
  className?: string;
  dark?: boolean;
}) {
  const hasPct = percentage !== undefined && percentage !== null;
  const pct = hasPct ? Math.max(0, Math.min(100, percentage)) : 0;

  // 4 discrete cells: 0-5% = 0, 6-25% = 1, 26-50% = 2, 51-75% = 3, 76-100% = 4
  const activeCells =
    !hasPct || pct <= 5
      ? 0
      : pct <= 25
      ? 1
      : pct <= 50
      ? 2
      : pct <= 75
      ? 3
      : 4;

  const cellColor =
    pct <= 20
      ? "#ef4444"
      : pct <= 45
      ? "#f59e0b"
      : "#10b981";

  const shellColor = !hasPct
    ? dark
      ? "#64748b"
      : "#94a3b8"
    : pct <= 20
    ? "#ef4444"
    : dark
    ? "#94a3b8"
    : "#64748b";
  const inactiveColor = dark ? "#334155" : "#e2e8f0";

  return (
    <svg
      viewBox="0 0 26 14"
      fill="none"
      className={className}
      aria-label={hasPct ? `Battery: ${Math.round(pct)}%` : "Battery: No Data"}
    >
      {/* Battery shell (Zero rounded corners) */}
      <rect
        x="1"
        y="1"
        width="21"
        height="12"
        rx="0"
        stroke={shellColor}
        strokeWidth="1.2"
      />
      {/* Positive terminal cap */}
      <rect
        x="22.5"
        y="4.2"
        width="2"
        height="5.6"
        rx="0"
        fill={shellColor}
      />
      {/* Cell 1 (0-25%) */}
      <rect
        x="2.8"
        y="2.8"
        width="3.5"
        height="8.4"
        rx="0"
        fill={activeCells >= 1 ? cellColor : inactiveColor}
      />
      {/* Cell 2 (26-50%) */}
      <rect
        x="7.1"
        y="2.8"
        width="3.5"
        height="8.4"
        rx="0"
        fill={activeCells >= 2 ? cellColor : inactiveColor}
      />
      {/* Cell 3 (51-75%) */}
      <rect
        x="11.4"
        y="2.8"
        width="3.5"
        height="8.4"
        rx="0"
        fill={activeCells >= 3 ? cellColor : inactiveColor}
      />
      {/* Cell 4 (76-100%) */}
      <rect
        x="15.7"
        y="2.8"
        width="3.5"
        height="8.4"
        rx="0"
        fill={activeCells >= 4 ? cellColor : inactiveColor}
      />
    </svg>
  );
}

/**
 * Header Indicator wrapper that displays the property name when hovered and waited
 */
export function HeaderIndicatorItem({
  propertyName,
  valueText,
  statusColor = "text-emerald-400",
  align = "center",
  children,
}: {
  propertyName: string;
  valueText: string;
  statusColor?: string;
  align?: "center" | "right";
  children: React.ReactNode;
}) {
  const tooltipText = `${propertyName}: ${valueText}`;
  const alignClass =
    align === "right"
      ? "right-0 translate-x-0"
      : "left-1/2 -translate-x-1/2";
  const arrowClass =
    align === "right"
      ? "right-3.5"
      : "left-1/2 -translate-x-1/2";

  return (
    <div
      className="group relative flex items-center cursor-default select-none"
      title={tooltipText}
    >
      {children}
      {/* Custom Floating Tooltip (Bigger preview size, clear typography, and crisp contrast) */}
      <div
        className={`pointer-events-none absolute top-full mt-2 ${alignClass} opacity-0 group-hover:opacity-100 transition-all duration-150 delay-100 z-50 px-3.5 py-1.5 bg-slate-900/98 backdrop-blur-sm text-white text-xs rounded-sm shadow-xl shadow-black/60 whitespace-nowrap flex items-center gap-2 border border-slate-700`}
      >
        <span className="font-semibold text-slate-300 text-xs tracking-tight">{propertyName}:</span>
        <span className={`font-mono font-bold text-xs sm:text-sm ${statusColor}`}>{valueText}</span>
        <div
          className={`absolute -top-1.5 ${arrowClass} w-2.5 h-2.5 bg-slate-900 border-t border-l border-slate-700 rotate-45`}
        />
      </div>
    </div>
  );
}

