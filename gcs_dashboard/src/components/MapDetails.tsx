import { useEffect, useRef, useState, useMemo } from "react";
import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";

import { useMissionStore } from "../stores/useMissionStore";
import { useFleetStore } from "../stores/useFleetStore";
import { createMissionMapStyle, MISSION_MAP_INITIAL_VIEW } from "../helper/map/mapConfig";
import { closeBoundary } from "../helper/boundary/boundary";
import {
  extractBoundaryVertices,
  planToPartitionFeature,
  planToPartitionVertices,
  planToTrackFeature,
  planToWaypointNodes,
  getBoundingBox,
} from "../helper/map/geoJsonHelpers";
import {
  createDroneMarkerElement,
  createHomeBaseMarkerElement,
  updateDroneMarker,
} from "./map/droneMarkerUtils";
import { ModeSwitcher, CompassRose, MapScaleBar } from "./map/MapControls";
import { getDroneTheme } from "../helper/map/droneTheme";
import type { DroneMissionPlan } from "../types/mission";
import { MissionStage } from "../types/stage";

export default function MapDetails() {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);

  // Markers refs to manage dynamic HTML markers without flickering
  const droneMarkersRef = useRef<Map<string, maplibregl.Marker>>(new Map());
  const homeMarkersRef = useRef<Map<string, maplibregl.Marker>>(new Map());

  // Store subscriptions
  const boundary = useMissionStore((s) => s.boundary);
  const dronePlans = useMissionStore((s) => s.dronePlans);
  const currentStage = useMissionStore((s) => s.stage);
  const fleetDrones = useFleetStore((s) => s.drones);
  const droneCount = useFleetStore((s) => s.droneCount);

  // UI state
  const [activeMode, setActiveMode] = useState<"map" | "survivor">("map");
  const [bearing, setBearing] = useState<number>(0);
  const [mapInstance, setMapInstance] = useState<maplibregl.Map | null>(null);

  const plansArray: DroneMissionPlan[] = useMemo(
    () => Object.values(dronePlans || {}),
    [dronePlans]
  );

  const hasLoadedPlans = plansArray.length > 0;

  // 1. Initialize MapLibre GL map
  useEffect(() => {
    if (!containerRef.current) return;

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: createMissionMapStyle(),
      center: MISSION_MAP_INITIAL_VIEW.center,
      zoom: MISSION_MAP_INITIAL_VIEW.zoom,
      maxZoom: 22,
      attributionControl: false,
    });

    mapRef.current = map;
    setMapInstance(map);

    map.on("rotate", () => {
      setBearing(map.getBearing());
    });

    // Resize map when container dimensions change
    const resizeObserver = new ResizeObserver(() => {
      map.resize();
    });
    if (containerRef.current) {
      resizeObserver.observe(containerRef.current);
    }

    const droneMarkers = droneMarkersRef.current;
    const homeMarkers = homeMarkersRef.current;

    return () => {
      resizeObserver.disconnect();
      // Remove all active markers
      droneMarkers.forEach((m) => m.remove());
      homeMarkers.forEach((m) => m.remove());
      droneMarkers.clear();
      homeMarkers.clear();
      map.remove();
      mapRef.current = null;
      setMapInstance(null);
    };
  }, []);

  // 2. Render Map Layers (Boundary, Partitions, Waypoint Paths)
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const renderLayers = () => {
      if (!map.isStyleLoaded()) return;

      // -------------------------------------------------------------
      // Clean up previous layers and sources
      // -------------------------------------------------------------
      const removeLayerIfExists = (id: string) => {
        if (map.getLayer(id)) map.removeLayer(id);
      };
      const removeSourceIfExists = (id: string) => {
        if (map.getSource(id)) map.removeSource(id);
      };

      // Clean pre-load boundary layers
      removeLayerIfExists("preload-boundary-fill");
      removeLayerIfExists("preload-boundary-line");
      removeLayerIfExists("preload-boundary-vertices");
      removeSourceIfExists("preload-boundary");
      removeSourceIfExists("preload-boundary-vertices");

      // Clean existing partition & track layers
      const style = map.getStyle();
      if (style && style.layers) {
        for (const layer of style.layers) {
          if (
            layer.id.startsWith("partition-") ||
            layer.id.startsWith("track-") ||
            layer.id.startsWith("waypoints-")
          ) {
            map.removeLayer(layer.id);
          }
        }
      }
      if (style && style.sources) {
        for (const sourceId of Object.keys(style.sources)) {
          if (
            sourceId.startsWith("partition-") ||
            sourceId.startsWith("track-") ||
            sourceId.startsWith("waypoints-")
          ) {
            map.removeSource(sourceId);
          }
        }
      }

      // -------------------------------------------------------------
      // CASE A: Post-Loading (Fleet Mission Plans loaded)
      // -------------------------------------------------------------
      if (hasLoadedPlans) {
        plansArray.forEach((plan, idx) => {
          const droneId = plan.drone_id || `drone_${idx}`;
          const theme = getDroneTheme(plan.drone_id || idx);
          const partitionFeature = planToPartitionFeature(plan, idx);
          const partitionVertices = planToPartitionVertices(plan, idx);
          const trackFeature = planToTrackFeature(plan, idx);
          const waypointNodes = planToWaypointNodes(plan, idx);

          // 1. Partition Polygon Fill & Line
          const partSourceId = `partition-source-${droneId}`;
          map.addSource(partSourceId, {
            type: "geojson",
            data: {
              type: "FeatureCollection",
              features: [partitionFeature],
            },
          });

          map.addLayer({
            id: `partition-fill-${droneId}`,
            type: "fill",
            source: partSourceId,
            paint: {
              "fill-color": theme.fill,
              "fill-opacity": 0.85,
            },
          });

          map.addLayer({
            id: `partition-line-${droneId}`,
            type: "line",
            source: partSourceId,
            layout: {
              "line-join": "round",
              "line-cap": "round",
            },
            paint: {
              "line-color": theme.primary,
              "line-width": 3,
            },
          });

          // 2. Partition Vertices (White dots with colored border)
          const partVerticesSourceId = `partition-vertices-source-${droneId}`;
          map.addSource(partVerticesSourceId, {
            type: "geojson",
            data: {
              type: "FeatureCollection",
              features: partitionVertices,
            },
          });

          map.addLayer({
            id: `partition-vertices-${droneId}`,
            type: "circle",
            source: partVerticesSourceId,
            paint: {
              "circle-radius": 4.5,
              "circle-color": "#ffffff",
              "circle-stroke-color": theme.primary,
              "circle-stroke-width": 2,
            },
          });

          // 3. Waypoint Flight Track (dashed or solid colored line)
          const trackSourceId = `track-source-${droneId}`;
          map.addSource(trackSourceId, {
            type: "geojson",
            data: {
              type: "FeatureCollection",
              features: [trackFeature],
            },
          });

          map.addLayer({
            id: `track-line-${droneId}`,
            type: "line",
            source: trackSourceId,
            layout: {
              "line-join": "round",
              "line-cap": "round",
            },
            paint: {
              "line-color": theme.path,
              "line-width": 3.5,
              "line-dasharray": [2, 1],
            },
          });

          // 4. Waypoint Nodes (Circles along survey track)
          const wpSourceId = `waypoints-source-${droneId}`;
          map.addSource(wpSourceId, {
            type: "geojson",
            data: {
              type: "FeatureCollection",
              features: waypointNodes,
            },
          });

          map.addLayer({
            id: `waypoints-circle-${droneId}`,
            type: "circle",
            source: wpSourceId,
            paint: {
              "circle-radius": 4,
              "circle-color": "#ffffff",
              "circle-stroke-color": theme.path,
              "circle-stroke-width": 2.5,
            },
          });
        });
      }

      // -------------------------------------------------------------
      // CASE B: Pre-Loading (Boundary file loaded, before plan)
      // -------------------------------------------------------------
      else if (boundary) {
        const closed = closeBoundary(boundary);
        const vertices = extractBoundaryVertices(boundary);

        map.addSource("preload-boundary", {
          type: "geojson",
          data: closed,
        });

        map.addLayer({
          id: "preload-boundary-fill",
          type: "fill",
          source: "preload-boundary",
          paint: {
            "fill-color": "#00E5FF",
            "fill-opacity": 0.12,
          },
        });

        map.addLayer({
          id: "preload-boundary-line",
          type: "line",
          source: "preload-boundary",
          layout: {
            "line-join": "round",
            "line-cap": "round",
          },
          paint: {
            "line-color": "#00E5FF",
            "line-width": 3,
          },
        });

        // Corner vertex circles (white with cyan outline)
        map.addSource("preload-boundary-vertices", {
          type: "geojson",
          data: vertices,
        });

        map.addLayer({
          id: "preload-boundary-vertices",
          type: "circle",
          source: "preload-boundary-vertices",
          paint: {
            "circle-radius": 4.5,
            "circle-color": "#ffffff",
            "circle-stroke-color": "#00E5FF",
            "circle-stroke-width": 2,
          },
        });
      }

      // Auto-fit bounds
      const bounds = getBoundingBox(boundary, plansArray);
      if (bounds) {
        map.fitBounds(bounds, {
          padding: 60,
          maxZoom: 18,
          duration: 600,
        });
      }
    };

    if (map.isStyleLoaded()) {
      renderLayers();
    } else {
      map.once("load", renderLayers);
    }
  }, [boundary, plansArray, hasLoadedPlans]);

  // 3. Render HTML Markers (Drone Current Positions & Home Bases)
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const droneMarkers = droneMarkersRef.current;
    const homeMarkers = homeMarkersRef.current;

    const activeDronesList = Object.values(fleetDrones).slice(0, droneCount);
    const currentMarkerIds = new Set<string>();

    activeDronesList.forEach((droneState, idx) => {
      const droneId = droneState.info.id || `karna_0${idx + 1}`;
      const plan = plansArray.find(
        (p) => p.drone_id === droneId || p.drone_namespace === droneState.info.namespace
      );

      // Determine Drone Current Location & Heading (from telemetry yaw)
      let currentLng: number | null = null;
      let currentLat: number | null = null;
      const rawYaw = droneState.telemetry?.yaw ?? 0;
      const heading = ((rawYaw % 360) + 360) % 360;
      // Account for map orientation so vehicle icon points accurately in geographic direction
      const vehicleRotation = heading - bearing;

      if (
        droneState.telemetry?.current_location &&
        Number.isFinite(droneState.telemetry.current_location.longitude) &&
        Number.isFinite(droneState.telemetry.current_location.latitude)
      ) {
        currentLng = droneState.telemetry.current_location.longitude;
        currentLat = droneState.telemetry.current_location.latitude;
      } else if (plan?.waypoints && plan.waypoints.length > 0) {
        currentLng = plan.waypoints[0].longitude;
        currentLat = plan.waypoints[0].latitude;
      }

      // Determine Home Base Location
      let homeLng: number | null = null;
      let homeLat: number | null = null;

      if (
        droneState.telemetry?.home_location &&
        Number.isFinite(droneState.telemetry.home_location.longitude) &&
        Number.isFinite(droneState.telemetry.home_location.latitude)
      ) {
        homeLng = droneState.telemetry.home_location.longitude;
        homeLat = droneState.telemetry.home_location.latitude;
      } else if (plan?.home_location) {
        homeLng = plan.home_location.longitude;
        homeLat = plan.home_location.latitude;
      }

      // Fallback positioning if telemetry has not arrived yet: derive from boundary bottom
      if ((currentLng === null || currentLat === null) && boundary) {
        const bounds = getBoundingBox(boundary, []);
        if (bounds) {
          const [[minX, minY], [maxX]] = bounds;
          const step = (maxX - minX) / (droneCount + 1);
          currentLng = minX + step * (idx + 1);
          currentLat = minY + 0.0001;
        }
      }
      if ((homeLng === null || homeLat === null) && boundary) {
        const bounds = getBoundingBox(boundary, []);
        if (bounds) {
          const [[minX, minY], [maxX]] = bounds;
          const step = (maxX - minX) / (droneCount + 1);
          homeLng = minX + step * (idx + 1);
          homeLat = minY;
        }
      }

      currentMarkerIds.add(droneId);

      // -----------------------------------------------------------
      // A. Drone Current Position Marker (navigation.svg vehicle icon)
      // -----------------------------------------------------------
      if (currentLng !== null && currentLat !== null) {
        let marker = droneMarkers.get(droneId);
        if (!marker) {
          const el = createDroneMarkerElement(droneId, idx, vehicleRotation, () => {
            useFleetStore.getState().setActiveDrone(droneState.info.namespace);
          });
          marker = new maplibregl.Marker({ element: el })
            .setLngLat([currentLng, currentLat])
            .addTo(map);
          droneMarkers.set(droneId, marker);
        } else {
          const theme = getDroneTheme(droneId || idx);
          updateDroneMarker(marker, [currentLng, currentLat], vehicleRotation, theme);
        }
      }

      // -----------------------------------------------------------
      // B. Home Base Marker
      // -----------------------------------------------------------
      if (homeLng !== null && homeLat !== null) {
        let homeMarker = homeMarkers.get(droneId);
        if (!homeMarker) {
          const el = createHomeBaseMarkerElement(droneId, idx);
          homeMarker = new maplibregl.Marker({ element: el })
            .setLngLat([homeLng, homeLat])
            .addTo(map);
          homeMarkers.set(droneId, homeMarker);
        } else {
          homeMarker.setLngLat([homeLng, homeLat]);
        }
      }
    });

    // Remove obsolete markers
    droneMarkers.forEach((marker, id) => {
      if (!currentMarkerIds.has(id)) {
        marker.remove();
        droneMarkers.delete(id);
      }
    });
    homeMarkers.forEach((marker, id) => {
      if (!currentMarkerIds.has(id)) {
        marker.remove();
        homeMarkers.delete(id);
      }
    });
  }, [fleetDrones, droneCount, plansArray, boundary, bearing]);

  // Handle Compass Click -> Reset North
  const handleResetNorth = () => {
    mapRef.current?.easeTo({
      bearing: 0,
      pitch: 0,
      duration: 400,
    });
  };

  return (
    <section className="relative w-full h-full overflow-hidden bg-slate-950">
      {/* MapLibre WebGL Canvas Container */}
      <div ref={containerRef} className="w-full h-full select-none" />

      {/* Top-Left: Mode Switcher (Hidden in Stage 0 alone; shown in Stages 1–3) */}
      {currentStage !== MissionStage.PREVIEW && (
        <ModeSwitcher
          currentStage={currentStage}
          activeMode={activeMode}
          onModeChange={setActiveMode}
        />
      )}

      {/* Top-Right: Circular Compass Rose Widget */}
      <CompassRose bearing={bearing} onResetNorth={handleResetNorth} />

      {/* Bottom-Right: Metric Scale Indicator */}
      <MapScaleBar map={mapInstance} />
    </section>
  );
}
