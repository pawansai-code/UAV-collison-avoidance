import type {
  Feature,
  Polygon,
} from "geojson";

export function parseKmlBoundary(
  kml: string
): Feature<Polygon> {

  const parser = new DOMParser();
  const document = parser.parseFromString(kml, "application/xml");
  const parseError = document.querySelector("parsererror");

  if (parseError) {
    throw new Error(
      "Invalid KML file"
    );
  }

  const coordinatesElement =
    document.querySelector(
      "Polygon outerBoundaryIs LinearRing coordinates"
    );

  if (!coordinatesElement) {
    throw new Error(
      "No polygon boundary found in KML"
    );
  }

  const coordinatesText =
    coordinatesElement.textContent?.trim();

  if (!coordinatesText) {
    throw new Error(
      "Polygon contains no coordinates"
    );
  }

  const coordinates =
    coordinatesText
      .split(/\s+/)
      .map(point => {

        const [
          longitude,
          latitude,
        ] = point
          .split(",")
          .map(Number);

        if (
          !Number.isFinite(longitude) ||
          !Number.isFinite(latitude)
        ) {
          throw new Error(
            "Invalid KML coordinate"
          );
        }

        return [
          longitude,
          latitude,
        ];
      });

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