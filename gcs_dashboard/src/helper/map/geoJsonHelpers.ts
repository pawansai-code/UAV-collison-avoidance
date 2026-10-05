import type { Feature, FeatureCollection, Polygon, LineString, Point, Position } from "geojson";
import type { MissionBoundary } from "../types";
import type { DroneMissionPlan } from "../../types/mission";
import { getDroneTheme } from "./droneTheme";

/**
 * Extracts all vertex coordinates as GeoJSON Point features.
 */
export function extractBoundaryVertices(
  boundary: MissionBoundary
): FeatureCollection<Point> {
  const points: Feature<Point>[] = [];

  const addCoords = (coords: number[][]) => {
    coords.forEach(([lng, lat], idx) => {
      // Skip the last duplicate point in closed rings if length > 1
      if (idx === coords.length - 1 && coords.length > 1) return;
      points.push({
        type: "Feature",
        properties: { id: `vertex-${idx}` },
        geometry: {
          type: "Point",
          coordinates: [lng, lat],
        },
      });
    });
  };

  if (boundary.geometry.type === "Polygon") {
    boundary.geometry.coordinates.forEach(addCoords);
  } else if (boundary.geometry.type === "MultiPolygon") {
    boundary.geometry.coordinates.forEach((poly) => poly.forEach(addCoords));
  }

  return {
    type: "FeatureCollection",
    features: points,
  };
}

/**
 * Converts a DroneMissionPlan's assigned boundary into a GeoJSON Polygon Feature.
 */
export function planToPartitionFeature(
  plan: DroneMissionPlan,
  index: number
): Feature<Polygon> {
  const theme = getDroneTheme(plan.drone_id || index);
  const rawPoints = plan.boundary?.points || [];

  if (rawPoints.length === 0) {
    return {
      type: "Feature",
      properties: {
        drone_id: plan.drone_id,
        drone_namespace: plan.drone_namespace,
        color: theme.primary,
        fillColor: theme.fill,
        index,
      },
      geometry: {
        type: "Polygon",
        coordinates: [[]],
      },
    };
  }

  // Convert to [lng, lat]
  const ring: Position[] = rawPoints.map((p) => [p.longitude, p.latitude]);

  // Ensure closed ring
  const first = ring[0];
  const last = ring[ring.length - 1];
  if (first[0] !== last[0] || first[1] !== last[1]) {
    ring.push([first[0], first[1]]);
  }

  return {
    type: "Feature",
    properties: {
      drone_id: plan.drone_id,
      drone_namespace: plan.drone_namespace,
      color: theme.primary,
      fillColor: theme.fill,
      index,
    },
    geometry: {
      type: "Polygon",
      coordinates: [ring],
    },
  };
}

/**
 * Extracts corner vertices of a drone partition for corner node markers.
 */
export function planToPartitionVertices(
  plan: DroneMissionPlan,
  index: number
): Feature<Point>[] {
  const rawPoints = plan.boundary?.points || [];
  const theme = getDroneTheme(plan.drone_id || index);

  return rawPoints.map((p, pIdx) => ({
    type: "Feature",
    properties: {
      drone_id: plan.drone_id,
      color: theme.primary,
      id: `${plan.drone_id}-vertex-${pIdx}`,
    },
    geometry: {
      type: "Point",
      coordinates: [p.longitude, p.latitude],
    },
  }));
}

/**
 * Converts a DroneMissionPlan's waypoints into a LineString track Feature.
 */
export function planToTrackFeature(
  plan: DroneMissionPlan,
  index: number
): Feature<LineString> {
  const theme = getDroneTheme(plan.drone_id || index);
  const waypoints = plan.waypoints || [];
  const coords: Position[] = waypoints.map((w) => [w.longitude, w.latitude]);

  return {
    type: "Feature",
    properties: {
      drone_id: plan.drone_id,
      drone_namespace: plan.drone_namespace,
      color: theme.path,
      index,
    },
    geometry: {
      type: "LineString",
      coordinates: coords,
    },
  };
}

/**
 * Converts a DroneMissionPlan's waypoints into Point features for waypoint circle nodes.
 */
export function planToWaypointNodes(
  plan: DroneMissionPlan,
  index: number
): Feature<Point>[] {
  const theme = getDroneTheme(plan.drone_id || index);
  const waypoints = plan.waypoints || [];

  return waypoints.map((w, wIdx) => ({
    type: "Feature",
    properties: {
      drone_id: plan.drone_id,
      index: wIdx,
      altitude: w.altitude,
      color: theme.path,
      isStart: wIdx === 0,
      isEnd: wIdx === waypoints.length - 1,
    },
    geometry: {
      type: "Point",
      coordinates: [w.longitude, w.latitude],
    },
  }));
}

/**
 * Computes the bounding coordinates [[minLng, minLat], [maxLng, maxLat]]
 * from either boundary or drone plans.
 */
export function getBoundingBox(
  boundary: MissionBoundary | null,
  plans: DroneMissionPlan[]
): [[number, number], [number, number]] | null {
  let minLng = Infinity;
  let minLat = Infinity;
  let maxLng = -Infinity;
  let maxLat = -Infinity;

  const extend = (lng: number, lat: number) => {
    if (Number.isFinite(lng) && Number.isFinite(lat)) {
      if (lng < minLng) minLng = lng;
      if (lng > maxLng) maxLng = lng;
      if (lat < minLat) minLat = lat;
      if (lat > maxLat) maxLat = lat;
    }
  };

  if (plans && plans.length > 0) {
    for (const plan of plans) {
      plan.boundary?.points?.forEach((p) => extend(p.longitude, p.latitude));
      plan.waypoints?.forEach((w) => extend(w.longitude, w.latitude));
      if (plan.home_location) {
        extend(plan.home_location.longitude, plan.home_location.latitude);
      }
    }
  } else if (boundary?.geometry) {
    if (boundary.geometry.type === "Polygon") {
      (boundary.geometry.coordinates as number[][][]).forEach((ring) =>
        ring.forEach(([lng, lat]) => extend(lng, lat))
      );
    } else if (boundary.geometry.type === "MultiPolygon") {
      (boundary.geometry.coordinates as number[][][][]).forEach((poly) =>
        poly.forEach((ring) => ring.forEach(([lng, lat]) => extend(lng, lat)))
      );
    }
  }

  if (!Number.isFinite(minLng) || !Number.isFinite(minLat)) {
    return null;
  }

  return [
    [minLng, minLat],
    [maxLng, maxLat],
  ];
}
