import type {
  MissionBoundary,
} from "../../helper/types";

import {
  useMissionMap,
} from "../../hooks/useMissionMap";

import "maplibre-gl/dist/maplibre-gl.css";

interface MissionMapProps {
  boundary: MissionBoundary;
}

export default function MissionMap({
  boundary,
}: MissionMapProps) {

  const {
    containerRef,
  } = useMissionMap(boundary);

  return (
    <div
      ref={containerRef}
      style={{
        width: "50%",
        height: "500px",
      }}
    />
  );
}