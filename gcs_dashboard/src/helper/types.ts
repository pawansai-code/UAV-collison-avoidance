import type {
  Feature,
  Polygon,
  MultiPolygon,
} from "geojson";

export type MissionBoundary = Feature<Polygon | MultiPolygon>;