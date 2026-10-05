import type { StyleSpecification } from "maplibre-gl";

export function createMissionMapStyle(): StyleSpecification {

  return {
    version: 8,

    sources: {
      satellite: {
        type: "raster",

        tiles: [
          "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        ],

        tileSize: 256,

        // Highest zoom level for which we have
        // real/native tiles.
        maxzoom: 18,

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
  };
}

export const MISSION_MAP_INITIAL_VIEW = {
  center: [80.2707, 13.0827] as [number, number],
  zoom: 15,
};

export const MISSION_MAP_SIZE = {
  width: "100%",
  height: "500px",
};