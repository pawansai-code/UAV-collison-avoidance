import { useTelemetry } from "../../hooks/useTelemetry";
import { getDroneTheme } from "../../helper/map/droneTheme";
import {
  DroneIcon,
  VoltageIcon,
  MedicalKitIcon,
  WaypointIcon,
  FcuConnectionIndicator,
  SignalStrengthIcon,
  Battery4CellIcon,
  HeaderIndicatorItem,
  type FcuStatus,
} from "./DroneIcons";
import DroneFeed from "./DroneFeed";
import { DroneHud } from "@gideon-jacob/react-drone-hud";
import RadioLinkPanel, { type RadioTelemetry } from "./RadioLinkPanel";

interface DroneCardProps {
  namespace: string;
  name: string;
  id: string;
  index: number;
}

export default function DroneCard({
  namespace,
  name,
  id,
  index,
}: DroneCardProps) {
  const { data: telemetry, connected } = useTelemetry(namespace);

  const theme = getDroneTheme(id || index);
  const placeholderFeed = "/no-feed-warning.svg";

  const hasTelemetry = telemetry !== null && telemetry !== undefined;

  // Battery
  const hasBattery = Boolean(hasTelemetry && telemetry.battery_percentage !== undefined && telemetry.battery_percentage !== null);
  const batteryPct = hasBattery ? telemetry!.battery_percentage : undefined;

  // Battery Voltage
  const hasVoltage = Boolean(hasTelemetry && telemetry.battery_voltage !== undefined && telemetry.battery_voltage > 0);
  const resolvedVoltage = hasVoltage ? telemetry!.battery_voltage : null;

  // Medical Kits
  const hasKits = Boolean(hasTelemetry && telemetry.survival_kits_remaining !== undefined && telemetry.survival_kits_remaining !== null);
  const kitsRemaining = hasKits ? telemetry!.survival_kits_remaining : 0;

  // Waypoints
  const hasWaypoints = Boolean(hasTelemetry && telemetry.total_waypoints !== undefined && telemetry.total_waypoints > 0);
  const totalWaypoints = hasWaypoints ? telemetry!.total_waypoints : 0;
  const currentWaypoint = hasWaypoints ? (telemetry!.current_waypoint_index ?? 0) : 0;

  // Flight HUD & Attitude
  const satellites = hasTelemetry ? (telemetry.gps_satellites ?? 0) : 0;
  const mode = telemetry?.flight_mode || (hasTelemetry ? "STANDBY" : "NO DATA");
  const alt = hasTelemetry ? (telemetry.current_location?.altitude ?? 0) : 0;
  const speed = hasTelemetry ? (telemetry.speed_mps ?? 0) : 0;
  const armed = hasTelemetry ? (telemetry.armed ?? false) : false;
  const pitch = hasTelemetry ? (telemetry.pitch ?? 0) : 0;
  const roll = hasTelemetry ? (telemetry.roll ?? 0) : 0;
  const yaw = hasTelemetry ? (telemetry.yaw ?? 0) : 0;

  // Signal & Link quality
  const hasSignal = Boolean(hasTelemetry && telemetry.link_quality !== undefined && telemetry.link_quality !== null);
  const linkQuality = hasSignal ? telemetry!.link_quality! : null;

  // Radio Link Availability
  const radioAvailable = Boolean(hasTelemetry && telemetry.radio_status_available);

  // FCU Connection Status resolution:
  // - ros_disconnected: grey (ROS not connected)
  // - no_data: slate (ROS connected, but no telemetry from drone)
  // - disconnected: red (FCU disconnected)
  // - connected: green (FCU connected)
  let fcuStatus: FcuStatus;
  if (!connected) {
    fcuStatus = "ros_disconnected";
  } else if (!hasTelemetry) {
    fcuStatus = "no_data";
  } else if (telemetry.fcu_connected === false) {
    fcuStatus = "disconnected";
  } else {
    fcuStatus = "connected";
  }

  // Full Radio telemetry object for RadioLinkPanel (only real values passed)
  const radioTelemetry: RadioTelemetry = {
    telemetry_hz: telemetry?.telemetry_hz,
    link_quality: telemetry?.link_quality,
    link_health: telemetry?.link_health,
    rssi: telemetry?.rssi,
    remrssi: telemetry?.remrssi,
    noise: telemetry?.noise,
    remnoise: telemetry?.remnoise,
    snr: telemetry?.snr,
    rssi_dbm: telemetry?.rssi_dbm,
    remrssi_dbm: telemetry?.remrssi_dbm,
    packet_loss_pct: telemetry?.packet_loss_pct,
    txbuf: telemetry?.txbuf,
    radio_status_available: radioAvailable,
  };

  return (
    <div className="bg-white border border-slate-900/40 rounded-none mb-8 shadow-xs flex flex-col transition-all overflow-hidden">
      {/* 1. CARD HEADER (Dark Slate, Inset Accent Stripe, Drone Badge, & High-Contrast Indicators) */}
      <div className="relative bg-slate-900 px-4 py-3 flex items-center justify-between border-b border-slate-800 select-none">
        {/* Inset Left Accent Stripe */}
        <div
          className="absolute left-0 top-0 bottom-0 w-1"
          style={{ backgroundColor: theme.secondary }}
        />

        {/* Left: Drone Icon + ID */}
        <div className="flex items-center gap-3">
          <DroneIcon
            className="w-7 h-7 shrink-0 drop-shadow-sm"
            droneId={id}
            accentColor={theme.primary}
            bodyColor="#f8fafc"
          />
          <h3 className="text-base font-bold text-white tracking-tight font-mono leading-none">
            {id}
          </h3>
        </div>

        {/* Right: 3 Header Indicators: FCU Connection, Signal Strength, Battery 4-Cell */}
        <div className="flex items-center gap-2.5">
          {/* 1. FCU Connection Indicator */}
          <HeaderIndicatorItem
            propertyName="FCU Connection"
            valueText={
              fcuStatus === "connected"
                ? "Connected"
                : fcuStatus === "disconnected"
                ? "Disconnected"
                : fcuStatus === "no_data"
                ? "No Telemetry"
                : "ROS Not Connected"
            }
            statusColor={
              fcuStatus === "connected"
                ? "text-emerald-400"
                : fcuStatus === "disconnected"
                ? "text-red-400"
                : "text-slate-400"
            }
          >
            <div className="flex items-center justify-center p-1 rounded-xs hover:bg-slate-800 transition-colors">
              <FcuConnectionIndicator status={fcuStatus} className="w-4.5 h-4.5" />
            </div>
          </HeaderIndicatorItem>

          {/* 2. Signal Strength */}
          <HeaderIndicatorItem
            propertyName="Signal Strength"
            valueText={hasSignal ? `${Math.round(linkQuality!)}%` : "--%"}
            statusColor={
              !hasSignal
                ? "text-slate-400"
                : linkQuality! >= 50
                ? "text-emerald-400"
                : linkQuality! >= 25
                ? "text-amber-400"
                : "text-red-400"
            }
          >
            <div className="flex items-center justify-center p-1 rounded-xs hover:bg-slate-800 transition-colors">
              <SignalStrengthIcon
                quality={hasSignal ? linkQuality : null}
                connected={connected && hasSignal}
                className="w-4.5 h-4"
                dark
              />
            </div>
          </HeaderIndicatorItem>

          {/* 3. Battery Icon with 4 Cells + Percentage Number */}
          <HeaderIndicatorItem
            propertyName="Battery"
            valueText={hasBattery ? `${Math.round(batteryPct!)}%` : "--%"}
            statusColor={
              !hasBattery
                ? "text-slate-400"
                : batteryPct! > 45
                ? "text-emerald-400"
                : batteryPct! > 20
                ? "text-amber-400"
                : "text-red-400"
            }
            align="right"
          >
            <div className="flex items-center gap-1.5 py-1 pl-1 pr-0 rounded-xs hover:bg-slate-800 transition-colors">
              <Battery4CellIcon
                percentage={hasBattery ? batteryPct : null}
                className="w-5.5 h-3"
                dark
              />
              <span
                className={`font-mono text-xs font-bold leading-none ${
                  hasBattery ? "text-white" : "text-slate-400"
                }`}
              >
                {hasBattery ? `${Math.round(batteryPct!)}%` : "--%"}
              </span>
            </div>
          </HeaderIndicatorItem>
        </div>
      </div>

      {/* 2-3. TELEMETRY METRICS & DIAGNOSTICS */}
      <div className="px-4 pt-3 pb-1 flex flex-col gap-2.5">
        {/* 2. PRIMARY SPECS (Battery Voltage, Medical Kits, Waypoint Progress) */}
        <div className="flex flex-col gap-2 text-xs py-0.5">
          {/* Row 1: Battery Voltage */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5 text-slate-600 font-medium">
              <VoltageIcon className="w-4 h-4 text-slate-500 shrink-0" />
              <span>Battery Voltage</span>
            </div>
            <span className={`font-mono text-xs font-bold ${hasVoltage ? "text-slate-900" : "text-slate-400"}`}>
              {hasVoltage ? `${resolvedVoltage!.toFixed(1)} V` : "-- V"}
            </span>
          </div>

          {/* Row 2: Medical Kit Remaining (out of 5) */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5 text-slate-600 font-medium">
              <MedicalKitIcon className="w-4 h-4 text-slate-500 shrink-0" />
              <span>Medical Kits</span>
            </div>
            <div className="flex items-center gap-2">
              {/* 5 mini visual kit blocks */}
              <div
                className="flex items-center gap-1"
                title={hasKits ? `${kitsRemaining} of 5 Medical Kits Available` : "No kit telemetry"}
              >
                {Array.from({ length: 5 }, (_, i) => {
                  const isLoaded = hasKits && i < kitsRemaining;
                  return (
                    <span
                      key={i}
                      className={`w-2.5 h-2 rounded-none transition-colors duration-200 ${
                        isLoaded ? "bg-slate-700" : "bg-slate-200"
                      }`}
                    />
                  );
                })}
              </div>
              <span className={`font-mono text-xs font-bold ${hasKits ? "text-slate-900" : "text-slate-400"}`}>
                {hasKits ? `${kitsRemaining} / 5` : "-- / 5"}
              </span>
            </div>
          </div>

          {/* Row 3: Waypoint Progress (current target/total waypoints) */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5 text-slate-600 font-medium">
              <WaypointIcon className="w-4 h-4 text-slate-500 shrink-0" />
              <span>Waypoint Progress</span>
            </div>
            <div className="flex items-center gap-2">
              <span className={`font-mono text-xs font-bold ${hasWaypoints ? "text-slate-900" : "text-slate-400"}`}>
                {hasWaypoints ? `${currentWaypoint} / ${totalWaypoints}` : "-- / --"}
              </span>
              {hasWaypoints && totalWaypoints > 0 ? (
                <div className="w-16 h-1.5 bg-slate-200 rounded-none overflow-hidden">
                  <div
                    className="h-full bg-slate-700 rounded-none transition-all duration-300"
                    style={{
                      width: `${Math.min(100, Math.max(0, (currentWaypoint / totalWaypoints) * 100))}%`,
                    }}
                  />
                </div>
              ) : (
                <div className="w-16 h-1.5 bg-slate-100 rounded-none" />
              )}
            </div>
          </div>
        </div>

        {/* Ruler separating primary specs and Telemetry diagnostics */}
        <div className="border-t border-slate-900/40" />

        {/* 3. TELEMETRY HEALTH DIAGNOSTICS */}
        <div>
          <RadioLinkPanel
            compact={true}
            showHistory={true}
            telemetry={radioTelemetry}
          />
        </div>
      </div>

      {/* Ruler between Telemetry and Camera Feed */}
      <div className="border-t border-slate-900/40" />

      {/* 4. LIVE CAMERA FEED */}
      <DroneFeed
        namespace={namespace}
        placeholderSrc={placeholderFeed}
        droneName={name || id}
        className="rounded-none"
      />

      {/* Ruler separating Camera Feed and HUD */}
      <div className="border-t border-slate-900/40" />

      {/* 5. HUD */}
      <div className="relative">
        <DroneHud
          pitch={pitch}
          roll={roll}
          yaw={yaw}
          speed={speed}
          altitude={alt}
          satellites={satellites}
          flightMode={mode}
          armed={armed}
          className="rounded-none"
        />
        {!hasTelemetry && (
          <div className="absolute inset-0 bg-slate-950/60 backdrop-blur-[1px] flex flex-col items-center justify-center select-none pointer-events-none p-4">
            <div className="flex items-center gap-1.5 px-2.5 py-1 bg-slate-900/90 border border-slate-700/80 shadow-md">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-500 animate-pulse" />
              <span className="font-mono text-xs font-semibold text-slate-200 tracking-wider">
                HUD OFFLINE
              </span>
            </div>
            <span className="text-[10px] font-mono text-slate-400 mt-1">
              Awaiting telemetry stream
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
