import { useEffect, useRef } from "react";

import * as maplibregl from "maplibre-gl";

import type { MissionBoundary } from "../mission/types";

import "maplibre-gl/dist/maplibre-gl.css";

interface MissionMapProps {
  boundary: MissionBoundary;
}

export default function MissionMap({ boundary }: MissionMapProps) {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);

  const mapRef = useRef<maplibregl.Map | null>(null);

  useEffect(() => {
    if (!mapContainerRef.current) {
      return;
    }

    const map = new maplibregl.Map({
      container: mapContainerRef.current,

      style: {
        version: 8,

        sources: {
          satellite: {
            type: "raster",
            tiles: [
              "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            ],
            tileSize: 256,
            attribution: "Tiles © Esri",
          },
        },

        layers: [
          {
            id: "satellite",
            type: "raster",
            source: "satellite",
          },
        ],
      },

      center: [80.2707, 13.0827],
      zoom: 15,
    });

    mapRef.current = map;

    map.on("load", () => {
      map.addSource("mission-boundary", {
        type: "geojson",
        data: closeBoundary(boundary),
      });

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

      fitBoundary(map, boundary);
    });

    return () => {
      map.remove();

      mapRef.current = null;
    };
  }, []);

  /*
   * Update boundary when a new KML
   * is selected.
   */
  useEffect(() => {
    const map = mapRef.current;

    if (!map) {
      return;
    }

    const source = map.getSource("mission-boundary") as
      | maplibregl.GeoJSONSource
      | undefined;

    if (!source) {
      return;
    }

    const closedBoundary = closeBoundary(boundary);

    source.setData(closedBoundary);
    fitBoundary(map, closedBoundary);
  }, [boundary]);

  return (
    <div
      ref={mapContainerRef}
      style={{
        width: "100%",
        height: "500px",
      }}
    />
  );
}

function fitBoundary(
  map: maplibregl.Map,
  boundary: MissionBoundary,
): void {
  const bounds = new maplibregl.LngLatBounds();

  const coordinates = boundary.geometry.coordinates;

  if (boundary.geometry.type === "Polygon") {
    for (const ring of coordinates) {
      for (const coordinate of ring) {
        bounds.extend(coordinate as [number, number]);
      }
    }
  } else {
    for (const polygon of coordinates) {
      for (const ring of polygon) {
        for (const coordinate of ring) {
          bounds.extend(coordinate as [number, number]);
        }
      }
    }
  }

  if (!bounds.isEmpty()) {
    map.fitBounds(bounds, {
      padding: 50,
      maxZoom: 18,
      duration: 500,
    });
  }
}

function closeBoundary(boundary: MissionBoundary): MissionBoundary {
  const geometry = boundary.geometry;

  if (geometry.type === "Polygon") {
    return {
      ...boundary,
      geometry: {
        ...geometry,
        coordinates: geometry.coordinates.map((ring) => {
          const first = ring[0];
          const last = ring[ring.length - 1];

          if (first[0] !== last[0] || first[1] !== last[1]) {
            return [...ring, first];
          }

          return ring;
        }),
      },
    };
  }

  return {
    ...boundary,
    geometry: {
      ...geometry,
      coordinates: geometry.coordinates.map((polygon) =>
        polygon.map((ring) => {
          const first = ring[0];
          const last = ring[ring.length - 1];

          if (first[0] !== last[0] || first[1] !== last[1]) {
            return [...ring, first];
          }

          return ring;
        }),
      ),
    },
  };
}