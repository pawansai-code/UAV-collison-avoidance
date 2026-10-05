import { useEffect, useState } from "react";
import { useCameraFeed } from "../../hooks/useCameraFeed";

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
 * Live Camera Feed with minimal fallback placeholder warning image.
 */
export default function DroneFeed({
  namespace,
  placeholderSrc = "/no-feed-warning.svg",
  droneName = "Drone",
  className = "",
}: DroneFeedProps) {
  const { imageRef, receiving } = useCameraFeed(namespace);
  const [imgError, setImgError] = useState(false);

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
    </div>
  );
}


