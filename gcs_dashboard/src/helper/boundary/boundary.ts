import type {
  MissionBoundary,
} from "../types";

export interface MissionBoundaryPoint {
  latitude: number;
  longitude: number;
}

export interface DroneBoundary {
  drone_id?: string;
  points: Array<MissionBoundaryPoint>;
}

/**
 * Ensures every polygon ring is explicitly closed.
 */
export function closeBoundary(
  boundary: MissionBoundary
): MissionBoundary {

  const geometry =
    boundary.geometry;

  if (geometry.type === "Polygon") {

    return {
      ...boundary,

      geometry: {
        ...geometry,

        coordinates:
          geometry.coordinates.map(
            closeRing
          ),
      },
    };
  }

  return {
    ...boundary,

    geometry: {
      ...geometry,

      coordinates:
        geometry.coordinates.map(
          polygon =>
            polygon.map(closeRing)
        ),
    },
  };
}


/**
 * Converts a MissionBoundary into the
 * point format expected by the ROS mission action.
 */
export function getBoundaryPoints(
  boundary: MissionBoundary
): MissionBoundaryPoint[] {

  if (boundary.geometry.type === "Polygon") {

    return boundary
      .geometry
      .coordinates[0]
      .map(toMissionPoint);
  }

  return boundary
    .geometry
    .coordinates[0][0]
    .map(toMissionPoint);
}


/**
 * Converts a ROS drone boundary into
 * the GeoJSON MissionBoundary format
 * used by MissionMap.
 */
export function droneBoundaryToMissionBoundary(
  droneBoundary: DroneBoundary
): MissionBoundary {

  const coordinates =
    droneBoundary.points.map(
      point => [
        point.longitude,
        point.latitude,
      ]
    );


  return {
    type: "Feature",

    properties: {},

    geometry: {
      type: "Polygon",

      coordinates: [
        coordinates,
      ],
    },
  };
}


function closeRing(
  ring: number[][]
): number[][] {

  if (ring.length === 0) {
    return ring;
  }


  const first =
    ring[0];

  const last =
    ring[ring.length - 1];


  if (
    first[0] === last[0] &&
    first[1] === last[1]
  ) {
    return ring;
  }


  return [
    ...ring,
    first,
  ];
}


function toMissionPoint(
  coordinate: number[]
): MissionBoundaryPoint {

  const [
    longitude,
    latitude,
  ] = coordinate;


  return {
    latitude,
    longitude,
  };
}