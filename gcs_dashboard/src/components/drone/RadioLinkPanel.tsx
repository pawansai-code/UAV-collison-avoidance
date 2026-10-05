import { useState, useEffect, memo } from "react";
import { GroundStationIcon, DroneAirIcon } from "./DroneIcons";

export interface RadioTelemetry {
  telemetry_hz?: number;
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
}

interface RadioLinkPanelProps {
  telemetry?: RadioTelemetry | null;
  compact?: boolean;
  showHistory?: boolean;
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max);
}

function percentFromDbm(dbm: number): number {
  // Typical RF link dynamic range: -100 dBm (0%) to -40 dBm (100%)
  return clamp(((dbm + 100) / 60) * 100, 0, 100);
}

function signalStatus(quality: number): {
  label: string;
  badgeClass: string;
  barColor: string;
} {
  if (quality >= 75) {
    return {
      label: "OPTIMAL",
      badgeClass: "bg-emerald-50 text-emerald-700 border-emerald-200",
      barColor: "bg-emerald-500",
    };
  }
  if (quality >= 45) {
    return {
      label: "GOOD",
      badgeClass: "bg-emerald-50 text-emerald-600 border-emerald-200",
      barColor: "bg-emerald-500",
    };
  }
  if (quality >= 20) {
    return {
      label: "DEGRADED",
      badgeClass: "bg-amber-50 text-amber-700 border-amber-200",
      barColor: "bg-amber-500",
    };
  }
  return {
    label: "CRITICAL",
    badgeClass: "bg-red-50 text-red-700 border-red-200",
    barColor: "bg-red-500",
  };
}

/**
 * Lightweight SVG sparkline showing real-time rolling signal trend (SNR dB)
 * Expanded size with clear scale guidelines and timeline markers for optimal visibility.
 */
const SignalSparkline = memo(function SignalSparkline({
  history,
  currentSnr: _currentSnr,
  radioAvailable = false,
}: {
  history: number[];
  currentSnr?: number | null;
  radioAvailable?: boolean;
}) {
  if (!radioAvailable || history.length < 2) {
    return (
      <div className="h-28 flex flex-col items-center justify-center text-slate-400 bg-slate-50/50 border border-slate-900/20 select-none">
        <span className="font-mono text-xs font-semibold text-slate-400">
          NO SIGNAL DATA
        </span>
        <span className="text-[10px] font-mono text-slate-400 mt-0.5">
          {radioAvailable ? "Acquiring signal stability trend..." : "Awaiting radio link telemetry"}
        </span>
      </div>
    );
  }

  const width = 360;
  const height = 112;
  const padLeft = 36;
  const padRight = 14;
  const padTop = 14;
  const padBottom = 20;

  const minVal = 0;
  const maxVal = Math.max(...history, 45);
  const range = maxVal - minVal || 1;

  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const getY = (val: number) => {
    return (
      padTop +
      plotH -
      ((clamp(val, minVal, maxVal) - minVal) / range) * plotH
    );
  };

  const pointCoords = history.map((val, idx) => {
    const x = padLeft + (idx / (history.length - 1)) * plotW;
    const y = getY(val);
    return { x, y };
  });

  const pathD = `M ${pointCoords.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" L ")}`;
  const areaD = `${pathD} L ${(padLeft + plotW).toFixed(1)},${(padTop + plotH).toFixed(1)} L ${padLeft.toFixed(1)},${(padTop + plotH).toFixed(1)} Z`;

  const lastPoint = pointCoords[pointCoords.length - 1];

  // Grid scale guidelines
  const gridLevels = [
    { val: 40, label: "40 dB", lineClass: "stroke-slate-200" },
    { val: 30, label: "30 dB", lineClass: "stroke-emerald-200/80" },
    { val: 20, label: "20 dB", lineClass: "stroke-slate-200" },
    { val: 10, label: "10 dB", lineClass: "stroke-red-200/70" },
  ];

  return (
    <div className="w-full h-28 bg-white border border-slate-900/20 relative overflow-hidden select-none">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        preserveAspectRatio="none"
        className="w-full h-full block"
      >
        <defs>
          <linearGradient id="rfSparkGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#10b981" stopOpacity="0.30" />
            <stop offset="65%" stopColor="#10b981" stopOpacity="0.08" />
            <stop offset="100%" stopColor="#10b981" stopOpacity="0.0" />
          </linearGradient>
        </defs>

        {/* Horizontal grid lines & Y-axis labels */}
        {gridLevels.map(({ val, label, lineClass }) => {
          const y = getY(val);
          if (y < padTop || y > padTop + plotH) return null;
          return (
            <g key={val}>
              <line
                x1={padLeft}
                y1={y}
                x2={width - padRight}
                y2={y}
                className={lineClass}
                strokeDasharray="2 3"
                strokeWidth="0.8"
              />
              <text
                x={padLeft - 4}
                y={y + 3}
                textAnchor="end"
                className="fill-slate-400 text-[8px] font-mono select-none"
              >
                {label}
              </text>
            </g>
          );
        })}

        {/* Bottom X-axis baseline */}
        <line
          x1={padLeft}
          y1={padTop + plotH}
          x2={width - padRight}
          y2={padTop + plotH}
          stroke="#cbd5e1"
          strokeWidth="1"
        />
        <text
          x={padLeft - 4}
          y={padTop + plotH + 3}
          textAnchor="end"
          className="fill-slate-400 text-[8px] font-mono select-none"
        >
          0 dB
        </text>

        {/* X-axis time marks */}
        <text
          x={padLeft}
          y={height - 5}
          textAnchor="start"
          className="fill-slate-400 text-[8px] font-mono select-none"
        >
          -30s
        </text>
        <text
          x={padLeft + plotW / 2}
          y={height - 5}
          textAnchor="middle"
          className="fill-slate-400 text-[8px] font-mono select-none"
        >
          -15s
        </text>
        <text
          x={width - padRight}
          y={height - 5}
          textAnchor="end"
          className="fill-emerald-600 text-[8px] font-mono font-bold select-none"
        >
          Now
        </text>

        {/* Gradient area */}
        <path d={areaD} fill="url(#rfSparkGrad)" />

        {/* Signal line */}
        <path
          d={pathD}
          fill="none"
          stroke="#10b981"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Live latest point ping */}
        {lastPoint && (
          <g>
            <circle
              cx={lastPoint.x}
              cy={lastPoint.y}
              r="6"
              fill="#10b981"
              opacity="0.35"
              className="animate-ping"
            />
            <circle
              cx={lastPoint.x}
              cy={lastPoint.y}
              r="3.5"
              fill="#059669"
              stroke="#ffffff"
              strokeWidth="1.5"
            />
          </g>
        )}
      </svg>
    </div>
  );
});

export default function RadioLinkPanel({
  telemetry,
  compact: _compact = false,
  showHistory = true,
}: RadioLinkPanelProps) {
  const radio_available = Boolean(telemetry?.radio_status_available);

  const rawHz = telemetry?.telemetry_hz;
  const telemetry_hz = rawHz !== undefined ? Math.round(rawHz * 10) / 10 : null;
  const link_quality = radio_available && telemetry?.link_quality !== undefined ? telemetry.link_quality : null;
  const rssi_dbm = radio_available && telemetry?.rssi_dbm !== undefined ? telemetry.rssi_dbm : null;
  const remrssi_dbm = radio_available && telemetry?.remrssi_dbm !== undefined ? telemetry.remrssi_dbm : null;
  const noise = radio_available && telemetry?.noise !== undefined ? telemetry.noise : null;
  const remnoise = radio_available && telemetry?.remnoise !== undefined ? telemetry.remnoise : null;
  const snr = radio_available && telemetry?.snr !== undefined ? telemetry.snr : null;
  const packet_loss_pct = radio_available && telemetry?.packet_loss_pct !== undefined ? telemetry.packet_loss_pct : null;
  const txbuf = radio_available && telemetry?.txbuf !== undefined ? telemetry.txbuf : null;

  // Signal history state (only tracks real samples when radio is available)
  const [history, setHistory] = useState<number[]>([]);

  useEffect(() => {
    if (!radio_available || snr === null) {
      setHistory([]);
      return;
    }
    setHistory((prev) => {
      const next = [...prev, snr];
      if (next.length > 30) next.shift();
      return next;
    });
  }, [snr, radio_available]);

  const status = link_quality !== null ? signalStatus(link_quality) : null;
  const groundPct = rssi_dbm !== null ? percentFromDbm(rssi_dbm) : null;
  const airPct = remrssi_dbm !== null ? percentFromDbm(remrssi_dbm) : null;

  return (
    <div className="w-full text-slate-800 text-xs select-none">
      {/* 1. Header: Status & Overall Quality */}
      <div className="flex items-center justify-between pb-1">
        <div className="flex items-center gap-2">
          <span
            className={`w-2 h-2 rounded-none ${
              radio_available ? "bg-emerald-500 animate-pulse" : "bg-slate-300"
            }`}
          />
          <span className="font-bold text-xs text-slate-700 uppercase tracking-wider">
            Radio Telemetry Link
          </span>
          <span
            className={`text-[10px] font-mono font-bold px-1.5 py-0.5 border rounded-none ${
              radio_available && status
                ? status.badgeClass
                : "bg-slate-100 text-slate-400 border-slate-200"
            }`}
          >
            {radio_available && status ? status.label : "NO LINK"}
          </span>
        </div>

        <div className="flex items-baseline gap-1">
          <span
            className={`font-mono font-bold text-xs ${
              link_quality !== null ? "text-slate-900" : "text-slate-400"
            }`}
          >
            {link_quality !== null ? `${Math.round(link_quality)}%` : "--%"}
          </span>
          <span className="text-[10px] text-slate-400 uppercase font-semibold">Quality</span>
        </div>
      </div>

      {/* 2. Side-by-Side: Ground Radio vs Drone Radio */}
      <div className="grid grid-cols-2 gap-2 my-2">
        {/* Ground Station Unit */}
        <div className="border border-slate-900/20 bg-slate-50/40 p-2 rounded-none">
          <div className="flex items-center justify-between mb-1.5">
            <div className="flex items-center gap-1.5">
              <GroundStationIcon className="w-4 h-4 text-slate-500" />
              <span className="text-xs font-bold text-slate-800">Ground Station</span>
            </div>
            <span className="text-[10px] font-mono text-slate-400 uppercase font-semibold">Local</span>
          </div>

          <div className="flex items-baseline justify-between mb-1">
            <span className="text-xs text-slate-600 font-medium">Signal (RSSI)</span>
            <span
              className={`font-mono text-xs font-bold ${
                rssi_dbm !== null ? "text-slate-900" : "text-slate-400"
              }`}
            >
              {rssi_dbm !== null ? `${rssi_dbm.toFixed(0)} dBm` : "-- dBm"}
            </span>
          </div>

          <div className="w-full h-1.5 bg-slate-200 rounded-none overflow-hidden my-1.5">
            {groundPct !== null && (
              <div
                className={`h-full rounded-none transition-all duration-300 ${
                  groundPct >= 50
                    ? "bg-emerald-500"
                    : groundPct >= 25
                    ? "bg-amber-500"
                    : "bg-red-500"
                }`}
                style={{ width: `${groundPct}%` }}
              />
            )}
          </div>

          <div className="flex items-center justify-between text-xs text-slate-600 font-medium">
            <span>Noise Floor</span>
            <span
              className={`font-mono text-xs font-bold ${
                noise !== null ? "text-slate-900" : "text-slate-400"
              }`}
            >
              {noise !== null ? `${noise} dBm` : "-- dBm"}
            </span>
          </div>
        </div>

        {/* Drone (Air) Unit */}
        <div className="border border-slate-900/20 bg-slate-50/40 p-2 rounded-none">
          <div className="flex items-center justify-between mb-1.5">
            <div className="flex items-center gap-1.5">
              <DroneAirIcon className="w-4 h-4 text-slate-500" />
              <span className="text-xs font-bold text-slate-800">Drone (Air)</span>
            </div>
            <span className="text-[10px] font-mono text-slate-400 uppercase font-semibold">Remote</span>
          </div>

          <div className="flex items-baseline justify-between mb-1">
            <span className="text-xs text-slate-600 font-medium">Signal (RSSI)</span>
            <span
              className={`font-mono text-xs font-bold ${
                remrssi_dbm !== null ? "text-slate-900" : "text-slate-400"
              }`}
            >
              {remrssi_dbm !== null ? `${remrssi_dbm.toFixed(0)} dBm` : "-- dBm"}
            </span>
          </div>

          <div className="w-full h-1.5 bg-slate-200 rounded-none overflow-hidden my-1.5">
            {airPct !== null && (
              <div
                className={`h-full rounded-none transition-all duration-300 ${
                  airPct >= 50
                    ? "bg-emerald-500"
                    : airPct >= 25
                    ? "bg-amber-500"
                    : "bg-red-500"
                }`}
                style={{ width: `${airPct}%` }}
              />
            )}
          </div>

          <div className="flex items-center justify-between text-xs text-slate-600 font-medium">
            <span>Noise Floor</span>
            <span
              className={`font-mono text-xs font-bold ${
                remnoise !== null ? "text-slate-900" : "text-slate-400"
              }`}
            >
              {remnoise !== null ? `${remnoise} dBm` : "-- dBm"}
            </span>
          </div>
        </div>
      </div>

      {/* 3. Link Performance Metrics Row (Unified strip) */}
      <div className="grid grid-cols-4 divide-x divide-slate-900/20 border border-slate-900/20 bg-slate-50/40 py-1.5 my-2 text-center rounded-none">
        <div>
          <span className="block text-[10px] uppercase tracking-wider text-slate-500 font-bold">
            Margin
          </span>
          <span
            className={`font-mono text-xs font-bold ${
              snr !== null ? "text-emerald-600" : "text-slate-400"
            }`}
          >
            {snr !== null ? `+${snr.toFixed(0)} dB` : "-- dB"}
          </span>
        </div>

        <div>
          <span className="block text-[10px] uppercase tracking-wider text-slate-500 font-bold">
            Loss
          </span>
          <span
            className={`font-mono text-xs font-bold ${
              packet_loss_pct === null
                ? "text-slate-400"
                : packet_loss_pct > 2
                ? "text-red-500"
                : packet_loss_pct > 0.5
                ? "text-amber-500"
                : "text-slate-900"
            }`}
          >
            {packet_loss_pct !== null ? `${packet_loss_pct.toFixed(1)}%` : "--%"}
          </span>
        </div>

        <div>
          <span className="block text-[10px] uppercase tracking-wider text-slate-500 font-bold">
            Rate
          </span>
          <span
            className={`font-mono text-xs font-bold ${
              telemetry_hz !== null ? "text-slate-900" : "text-slate-400"
            }`}
          >
            {telemetry_hz !== null ? `${telemetry_hz.toFixed(1)} Hz` : "-- Hz"}
          </span>
        </div>

        <div>
          <span className="block text-[10px] uppercase tracking-wider text-slate-500 font-bold">
            Tx Buffer
          </span>
          <span
            className={`font-mono text-xs font-bold ${
              txbuf !== null ? "text-slate-900" : "text-slate-400"
            }`}
          >
            {txbuf !== null ? `${txbuf.toFixed(0)}%` : "--%"}
          </span>
        </div>
      </div>

      {/* 4. Live Stability Trend */}
      {showHistory && (
        <div className="mt-2.5 pt-1.5">
          <div className="flex items-center justify-between text-xs mb-1.5">
            <div className="flex items-center gap-1.5">
              <span className="font-bold uppercase tracking-wider text-slate-700 text-xs">
                Live Signal Stability (SNR)
              </span>
              <span className="text-[10px] text-slate-400 font-mono">(30s Rolling)</span>
            </div>
            <div className="flex items-center gap-1 font-mono text-xs font-bold text-slate-900">
              <span className="text-[10px] font-sans font-normal text-slate-500">Margin:</span>
              <span className={snr !== null ? "text-emerald-600" : "text-slate-400"}>
                {snr !== null ? `+${snr.toFixed(1)} dB` : "-- dB"}
              </span>
            </div>
          </div>
          <SignalSparkline history={history} currentSnr={snr} radioAvailable={radio_available} />
        </div>
      )}
    </div>
  );
}

export { RadioLinkPanel };
