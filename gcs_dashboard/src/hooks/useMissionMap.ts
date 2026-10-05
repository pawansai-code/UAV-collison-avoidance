import {
  useEffect,
  useRef,
} from "react";

import * as maplibregl from "maplibre-gl";

import type {
  MissionBoundary,
} from "../helper/types";

import {
  closeBoundary,
} from "../helper/boundary/boundary";

import {
  createMissionMapStyle,
  MISSION_MAP_INITIAL_VIEW,
} from "../helper/map/mapConfig";

interface UseMissionMapReturn {
  containerRef: React.RefObject<HTMLDivElement | null>;
}

export function useMissionMap(
  boundary: MissionBoundary
): UseMissionMapReturn {

  const containerRef =
    useRef<HTMLDivElement | null>(null);

  const mapRef =
    useRef<maplibregl.Map | null>(null);

  /*
   * Create the map once.
   */
  useEffect(() => {

    if (!containerRef.current) {
      return;
    }

    const map =
      new maplibregl.Map({

        container:
          containerRef.current,

        style:
          createMissionMapStyle(),

        center:
          MISSION_MAP_INITIAL_VIEW.center,

        zoom:
          MISSION_MAP_INITIAL_VIEW.zoom,

        maxZoom: 22,
      });

    mapRef.current = map;

    map.on("load", () => {

      addMissionBoundary(
        map,
        boundary
      );

      fitBoundary(
        map,
        boundary
      );
    });

    return () => {

      map.remove();

      mapRef.current = null;
    };

    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  /*
   * Update the mission boundary
   * whenever the selected mission changes.
   */
  useEffect(() => {

    const map =
      mapRef.current;

    if (!map) {
      return;
    }

    const updateBoundary = () => {

      const source =
        map.getSource(
          "mission-boundary"
        ) as
        | maplibregl.GeoJSONSource
        | undefined;

      if (!source) {
        return;
      }

      const closedBoundary =
        closeBoundary(boundary);

      source.setData(
        closedBoundary
      );

      fitBoundary(
        map,
        closedBoundary
      );
    };

    /*
     * Map may not have finished loading
     * when this effect executes.
     */
    if (map.isStyleLoaded()) {
      updateBoundary();
    } else {
      map.once(
        "load",
        updateBoundary
      );
    }

  }, [boundary]);

  return {
    containerRef,
  };
}

function addMissionBoundary(
  map: maplibregl.Map,
  boundary: MissionBoundary
): void {

  map.addSource(
    "mission-boundary",
    {
      type: "geojson",

      data: closeBoundary(
        boundary
      ),
    }
  );

  map.addLayer({
    id: "mission-boundary-fill",

    type: "fill",

    source: "mission-boundary",

    paint: {
      "fill-opacity": 0.25,
    },
  });

  map.addLayer({
    id: "mission-boundary-line",

    type: "line",

    source: "mission-boundary",

    paint: {
      "line-width": 3,
    },
  });
}

function fitBoundary(
  map: maplibregl.Map,
  boundary: MissionBoundary
): void {

  const bounds =
    new maplibregl.LngLatBounds();

  const coordinates =
    boundary.geometry.coordinates;

  if (
    boundary.geometry.type ===
    "Polygon"
  ) {

    for (
      const ring of coordinates
    ) {

      for (
        const coordinate of ring
      ) {

        bounds.extend(
          coordinate as [number, number]
        );
      }
    }

  } else {

    for (
      const polygon of coordinates
    ) {

      for (
        const ring of polygon
      ) {

        for (
          const coordinate of ring
        ) {

          bounds.extend(
            coordinate as [number, number]
          );
        }
      }
    }
  }

  if (bounds.isEmpty()) {
    return;
  }

  map.fitBounds(
    bounds,
    {
      padding: 50,
      maxZoom: 18,
      duration: 500,
    }
  );
}