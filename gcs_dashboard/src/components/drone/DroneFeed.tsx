import { useEffect, useState } from "react";
import { useCameraFeed } from "../../hooks/useCameraFeed";
import { useFleetStore } from "../../stores/useFleetStore";
import type { Detection } from "../../types/detection";

interface DroneFeedProps {
  namespace: string;
  placeholderSrc?: string;
  droneName?: string;
  className?: string;
}

/**
 * Minimal inline fallback when the warning image cannot load
 */
function MinimalNoFeedFallback({ droneName }: { droneName?: string }) {
  return (
    <div
      className="w-full h-full flex flex-col items-center justify-center bg-slate-900 select-none p-4"
      aria-label={`${droneName} no video feed`}
    >
      <div className="w-12 h-12 rounded-full bg-slate-800/90 border border-slate-700/60 flex items-center justify-center mb-2.5">
        <svg
          className="w-6 h-6 text-slate-400"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z" />
          <circle cx="12" cy="13" r="3" />
          <line x1="3" y1="3" x2="21" y2="21" stroke="#f59e0b" strokeWidth="2.2" />
        </svg>
      </div>

      <div className="flex items-center gap-1.5 mb-1">
        <span className="w-1.5 h-1.5 rounded-full bg-amber-500 animate-pulse" />
        <span className="text-xs font-semibold text-slate-200 tracking-wider">
          NO VIDEO FEED
        </span>
      </div>

      <span className="text-[10px] font-mono text-slate-500">
        SIGNAL OFFLINE
      </span>
    </div>
  );
}

/**
 * Classic old-school bounding box component (OpenCV / classic YOLO style)
 */
function DetectionBox({
  detection,
  index,
}: {
  detection: Detection;
  index: number;
}) {
  const left = Math.max(0, Math.min(98, detection.x * 100));
  const top = Math.max(0, Math.min(98, detection.y * 100));
  const width = Math.max(2, Math.min(100 - left, detection.width * 100));
  const height = Math.max(2, Math.min(100 - top, detection.height * 100));
  const confidencePct = Math.round(detection.confidence * 100);

  const isSurvivor = detection.class_name.toLowerCase().includes("survivor");
  const borderColor = isSurvivor ? "border-green-500" : "border-amber-400";
  const badgeColor = isSurvivor ? "bg-green-600 text-white" : "bg-amber-500 text-black";

  const isNearTop = top < 4;
  const labelPlacement = isNearTop
    ? "top-0 -left-[2px]"
    : "bottom-full -left-[2px]";

  return (
    <div
      className={`absolute border-2 pointer-events-none transition-all duration-100 ease-linear ${borderColor}`}
      style={{
        left: `${left}%`,
        top: `${top}%`,
        width: `${width}%`,
        height: `${height}%`,
      }}
    >
      {/* Old-school label tag flush directly on top of box with detection number */}
      <span
        className={`absolute ${labelPlacement} px-1.5 py-0.5 text-[10px] font-mono font-bold leading-none uppercase whitespace-nowrap select-none ${badgeColor}`}
      >
        #{index + 1} {detection.class_name} {confidencePct}%
      </span>
    </div>
  );
}

/**
 * Live Camera Feed with classic old-school detection plotting.
 */
export default function DroneFeed({
  namespace,
  placeholderSrc = "/no-feed-warning.svg",
  droneName = "Drone",
  className = "",
}: DroneFeedProps) {
  const { imageRef, receiving } = useCameraFeed(namespace);
  const [imgError, setImgError] = useState(false);

  // Subscribe to detections from FleetStore
  const drone = useFleetStore((state) => state.drones[namespace]);
  const detections = drone?.detections || [];

  useEffect(() => {
    setImgError(false);
  }, [placeholderSrc, receiving]);

  return (
    <div
      className={`relative w-full aspect-16/10 min-h-\[170px\] rounded-none overflow-hidden bg-slate-900 select-none shadow-xs border border-slate-200/80 ${className}`}
    >
      {/* Live Camera Feed Image (or Minimal Placeholder Warning Image) */}
      {receiving ? (
        <img
          ref={imageRef}
          alt={`${droneName} live camera stream`}
          className="w-full h-full object-cover"
        />
      ) : !imgError && placeholderSrc ? (
        <img
          src={placeholderSrc}
          alt={`${droneName} no video feed warning`}
          onError={() => setImgError(true)}
          className="w-full h-full object-cover"
        />
      ) : (
        <MinimalNoFeedFallback droneName={droneName} />
      )}

      {/* Total Detection Count Badge (consistent with dashboard theme) */}
      {detections.length > 0 && (
        <div className="absolute top-2 left-2 z-10 flex items-center gap-1.5 px-2 py-0.5 bg-slate-900/90 backdrop-blur-xs border border-slate-700/80 shadow-xs select-none pointer-events-none">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
          <span className="text-[10px] font-mono font-medium text-slate-300 tracking-wider">
            DET: <strong className="text-white font-bold">{detections.length}</strong>
          </span>
        </div>
      )}

      {/* Plotted Detection Bounding Boxes Overlay */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden">
        {detections.map((det, index) => (
          <DetectionBox
            key={`${det.class_name}-${index}`}
            detection={det}
            index={index}
          />
        ))}
      </div>
    </div>
  );
}




