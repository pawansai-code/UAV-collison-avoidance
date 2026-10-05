import { useState, useEffect, useCallback } from "react";
import type * as maplibregl from "maplibre-gl";
import { MissionStage } from "../../types/stage";

interface ModeSwitcherProps {
  currentStage: MissionStage;
  activeMode: "map" | "survivor";
  onModeChange: (mode: "map" | "survivor") => void;
}

export function ModeSwitcher({
  currentStage,
  activeMode,
  onModeChange,
}: ModeSwitcherProps) {
  if (currentStage === MissionStage.PREVIEW) {
    return null;
  }

  const showSurvivor = true;

  return (
    <div className="absolute top-4 left-4 z-10 flex flex-col gap-1.5 p-1.5 bg-slate-900/85 backdrop-blur-md border border-slate-700/60 rounded-xl shadow-xl">
      {/* Map Mode Button */}
      <button
        type="button"
        onClick={() => onModeChange("map")}
        title="Map View"
        className={`flex flex-col items-center justify-center w-12 h-12 rounded-lg transition-all cursor-pointer ${
          activeMode === "map"
            ? "bg-blue-600 text-white shadow-md shadow-blue-500/30"
            : "text-slate-400 hover:text-white hover:bg-slate-800/80"
        }`}
      >
        <svg
          xmlns="http://www.w3.org/2000/svg"
          className="w-5 h-5 mb-0.5"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M3.055 11H5a2 2 0 012 2v1a2 2 0 002 2 2 2 0 012 2v2.945M8 3.935V5.5A2.5 2.5 0 0010.5 8h.5a2 2 0 012 2 2 2 0 104 0 2 2 0 012-2h1.064M15 20.488V18a2 2 0 012-2h3.064M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
        <span className="text-[10px] font-semibold leading-tight tracking-tight">Map</span>
      </button>

      {/* Survivor Mode Button - Only shown in Stages 1–3 */}
      {showSurvivor && (
        <button
          type="button"
          onClick={() => onModeChange("survivor")}
          title="Survivor Detection View"
          className={`flex flex-col items-center justify-center w-12 h-12 rounded-lg transition-all cursor-pointer ${
            activeMode === "survivor"
              ? "bg-blue-600 text-white shadow-md shadow-blue-500/30"
              : "text-slate-400 hover:text-white hover:bg-slate-800/80"
          }`}
        >
          <svg
            xmlns="http://www.w3.org/2000/svg"
            className="w-5 h-5 mb-0.5"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"
            />
          </svg>
          <span className="text-[9px] font-semibold leading-tight tracking-tight">Survivor</span>
        </button>
      )}
    </div>
  );
}

interface CompassRoseProps {
  bearing: number;
  onResetNorth: () => void;
}

export function CompassRose({ bearing, onResetNorth }: CompassRoseProps) {
  return (
    <button
      type="button"
      onClick={onResetNorth}
      title="Reset North orientation"
      className="absolute top-4 right-4 z-10 w-14 h-14 bg-slate-900/85 backdrop-blur-md border border-slate-700/60 rounded-full shadow-xl flex items-center justify-center cursor-pointer transition-transform hover:scale-105 active:scale-95"
    >
      <div
        className="relative w-12 h-12 flex items-center justify-center transition-transform duration-200"
        style={{ transform: `rotate(${-bearing}deg)` }}
      >
        {/* Outer Ring & Cardinal Ticks */}
        <div className="absolute inset-0 rounded-full border border-slate-600/40" />

        {/* N / S / E / W letters */}
        <span className="absolute top-0.5 text-[9px] font-black text-red-500 select-none">
          N
        </span>
        <span className="absolute bottom-0.5 text-[8px] font-bold text-slate-400 select-none">
          S
        </span>
        <span className="absolute right-0.5 text-[8px] font-bold text-slate-400 select-none">
          E
        </span>
        <span className="absolute left-0.5 text-[8px] font-bold text-slate-400 select-none">
          W
        </span>

        {/* Compass Needle */}
        <svg
          viewBox="0 0 24 24"
          className="w-7 h-7 drop-shadow-[0_0_4px_rgba(239,68,68,0.5)]"
        >
          {/* North needle tip (red) */}
          <polygon points="12,2 15.5,12 12,10 8.5,12" fill="#EF4444" />
          {/* South needle tip (white/slate) */}
          <polygon points="12,22 15.5,12 12,10 8.5,12" fill="#E2E8F0" opacity={0.8} />
          {/* Center pivot circle */}
          <circle cx="12" cy="12" r="1.8" fill="#1E293B" stroke="#F8FAFC" strokeWidth="1" />
        </svg>
      </div>
    </button>
  );
}

interface ScaleData {
  widthPx: number;
  startLabel: string;
  midLabel: string;
  maxLabel: string;
}

function getRoundDistance(num: number): number {
  if (num < 1) {
    const pow10 = Math.pow(10, Math.floor(Math.log10(num)));
    let d = num / pow10;
    d = d >= 5 ? 5 : d >= 2 ? 2 : 1;
    return Number((pow10 * d).toFixed(2));
  }

  const pow10 = Math.pow(10, `${Math.floor(num)}`.length - 1);
  let d = num / pow10;

  d = d >= 10 ? 10 :
      d >= 5 ? 5 :
      d >= 3 ? 3 :
      d >= 2 ? 2 : 1;

  return pow10 * d;
}

function formatNum(val: number): string {
  if (Number.isInteger(val)) return `${val}`;
  return val.toFixed(1).replace(/\.0$/, "");
}

function calculateScale(map: maplibregl.Map, maxWidth = 120): ScaleData | null {
  const container = map.getContainer();
  if (!container) return null;

  const width = container.clientWidth;
  const height = container.clientHeight;
  if (width <= 0 || height <= 0) return null;

  // Measure ground distance at the scale bar's vertical coordinate near the bottom
  const y = Math.max(10, Math.min(height - 30, height - 10));
  const x = width / 2;

  const p0 = map.unproject([x - maxWidth / 2, y]);
  const p1 = map.unproject([x + maxWidth / 2, y]);
  const maxMeters = p0.distanceTo(p1);

  if (!maxMeters || isNaN(maxMeters) || maxMeters <= 0) return null;

  const distance = getRoundDistance(maxMeters);
  const ratio = distance / maxMeters;
  const widthPx = Math.max(48, Math.round(maxWidth * ratio));

  let startLabel = "0";
  let midLabel = "";
  let maxLabel = "";

  if (distance < 1000) {
    startLabel = "0";
    midLabel = formatNum(distance / 2);
    maxLabel = `${formatNum(distance)} m`;
  } else {
    const km = distance / 1000;
    const midMeters = distance / 2;
    startLabel = "0";
    if (midMeters < 1000) {
      midLabel = `${formatNum(midMeters)} m`;
    } else {
      midLabel = `${formatNum(midMeters / 1000)} km`;
    }
    maxLabel = `${formatNum(km)} km`;
  }

  return { widthPx, startLabel, midLabel, maxLabel };
}

export interface MapScaleBarProps {
  map?: maplibregl.Map | null;
  maxWidth?: number;
}

export function MapScaleBar({ map, maxWidth = 120 }: MapScaleBarProps) {
  const [scale, setScale] = useState<ScaleData>({
    widthPx: 96,
    startLabel: "0",
    midLabel: "50",
    maxLabel: "100 m",
  });

  const update = useCallback(() => {
    if (!map) return;
    const next = calculateScale(map, maxWidth);
    if (next) {
      setScale(next);
    }
  }, [map, maxWidth]);

  useEffect(() => {
    if (!map) return;

    update();

    if (!map.isStyleLoaded()) {
      map.once("load", update);
    }

    map.on("zoom", update);
    map.on("move", update);
    map.on("resize", update);

    return () => {
      map.off("zoom", update);
      map.off("move", update);
      map.off("resize", update);
    };
  }, [map, update]);

  return (
    <div className="absolute bottom-4 right-4 z-10 px-3 py-1.5 bg-slate-900/85 backdrop-blur-md border border-slate-700/60 rounded-md shadow-lg pointer-events-none select-none transition-all duration-75">
      <div
        className="relative text-[9px] font-semibold text-slate-300 font-mono tracking-wider mb-0.5"
        style={{ width: `${scale.widthPx}px`, height: "13px" }}
      >
        <span className="absolute left-0 top-0 whitespace-nowrap">{scale.startLabel}</span>
        <span className="absolute left-1/2 top-0 -translate-x-1/2 whitespace-nowrap">
          {scale.midLabel}
        </span>
        <span className="absolute right-0 top-0 whitespace-nowrap">{scale.maxLabel}</span>
      </div>
      <div
        className="h-1.5 border-b-2 border-l-2 border-r-2 border-white/80 relative"
        style={{ width: `${scale.widthPx}px` }}
      >
        <div className="absolute left-1/2 bottom-0 w-\[1px\] h-1.5 bg-white/80 -translate-x-1/2" />
      </div>
    </div>
  );
}
