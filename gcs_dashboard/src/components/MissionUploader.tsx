import { useEffect, useRef, useState, type ChangeEvent } from "react";
import * as maplibregl from "maplibre-gl";
import { type GeoJSONSource } from "maplibre-gl";
import * as GeoJSON from 'geojson';
import * as ROSLIB from "roslib";
import "maplibre-gl/dist/maplibre-gl.css";

interface MissionUploaderProps { 
  ros: ROSLIB.Ros; 
}
interface MissionPreview { 
  featureCollection: GeoJSON.FeatureCollection; 
  waypointCount: number; 
  kml: string; 
}

// Populate public/tiles/{z}/{x}/{y}.jpg with a licensed satellite-tile cache for fully offline imagery.
const OFFLINE_SATELLITE_STYLE: maplibregl.StyleSpecification = { version: 8, name: "Offline satellite mission map", sources: { "offline-satellite": { type: "raster", tiles: ["/tiles/{z}/{x}/{y}.jpg"], tileSize: 256, minzoom: 0, maxzoom: 18, attribution: "Offline satellite tile cache" } }, layers: [{ id: "offline-satellite", type: "raster", source: "offline-satellite", paint: { "raster-saturation": -0.12, "raster-contrast": 0.08 } }] };

function parseKml(kml: string): MissionPreview {
  const document = new DOMParser().parseFromString(kml, "application/xml");
  if (document.querySelector("parsererror")) throw new Error("The selected file is not valid KML.");
  const features: GeoJSON.Feature[] = [];
  let waypointCount = 0;
  document.querySelectorAll("coordinates").forEach((element) => {
    const coordinates = element.textContent?.trim().split(/\s+/).map((value) => value.split(",").slice(0, 2).map(Number)).filter(([longitude, latitude]) => Number.isFinite(longitude) && Number.isFinite(latitude));
    if (!coordinates?.length) return;
    waypointCount += coordinates.length;
    const isPolygon = element.parentElement?.tagName === "LinearRing";
    const geometry: GeoJSON.Geometry = isPolygon ? { type: "Polygon", coordinates: [coordinates] as GeoJSON.Position[][] } : coordinates.length === 1 ? { type: "Point", coordinates: coordinates[0] as GeoJSON.Position } : { type: "LineString", coordinates: coordinates as GeoJSON.Position[] };
    features.push({ type: "Feature", properties: {}, geometry });
  });
  if (!features.length) throw new Error("No placemark coordinates were found in this KML file.");
  return { featureCollection: { type: "FeatureCollection", features }, waypointCount, kml };
}

function MissionMap({ preview }: { preview: MissionPreview | null }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  useEffect(() => {
    if (!containerRef.current) return;
    const map = new maplibregl.Map({ container: containerRef.current, style: OFFLINE_SATELLITE_STYLE, center: [78.9629, 20.5937], zoom: 4, attributionControl: false });
    map.addControl(new maplibregl.NavigationControl(), "top-right"); mapRef.current = map;
    map.on("load", () => {
      map.addSource("mission-preview", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      map.addLayer({ id: "mission-area", type: "fill", source: "mission-preview", filter: ["==", "$type", "Polygon"], paint: { "fill-color": "#01d4c4", "fill-opacity": 0.2 } });
      map.addLayer({ id: "mission-route-shadow", type: "line", source: "mission-preview", filter: ["any", ["==", "$type", "LineString"], ["==", "$type", "Polygon"]], paint: { "line-color": "#001f23", "line-width": 7, "line-opacity": 0.55 } });
      map.addLayer({ id: "mission-route", type: "line", source: "mission-preview", filter: ["any", ["==", "$type", "LineString"], ["==", "$type", "Polygon"]], paint: { "line-color": "#00d5c1", "line-width": 4 } });
      map.addLayer({ id: "mission-waypoints", type: "circle", source: "mission-preview", filter: ["==", "$type", "Point"], paint: { "circle-radius": 7, "circle-color": "#ffc531", "circle-stroke-width": 2, "circle-stroke-color": "#ffffff" } });
    });
    return () => map.remove();
  }, []);
  useEffect(() => {
    const map = mapRef.current; if (!map || !map.isStyleLoaded()) return;
    const source = map.getSource("mission-preview") as GeoJSONSource | undefined; if (!source) return;
    source.setData(preview?.featureCollection ?? { type: "FeatureCollection", features: [] }); if (!preview) return;
    const bounds = new maplibregl.LngLatBounds();
    const collect = (coordinates: GeoJSON.GeoJsonCoordinates) => { if (typeof coordinates[0] === "number") bounds.extend(coordinates as GeoJSON.Position); else (coordinates as GeoJSON.GeoJsonCoordinates[]).forEach(collect); };
    preview.featureCollection.features.forEach((feature) => { if (feature.geometry) collect(feature.geometry.coordinates); });
    if (!bounds.isEmpty()) map.fitBounds(bounds, { padding: 64, maxZoom: 16, duration: 500 });
  }, [preview]);
  return <div ref={containerRef} className="mission-map" aria-label="Offline satellite mission map preview" />;
}

export default function MissionUploader({ ros }: MissionUploaderProps) {
  const [fileName, setFileName] = useState(""); const [preview, setPreview] = useState<MissionPreview | null>(null); const [status, setStatus] = useState("Select a KML file to preview its route."); const [isUploading, setIsUploading] = useState(false);
  const selectMission = async (event: ChangeEvent<HTMLInputElement>) => { const file = event.target.files?.[0]; if (!file) return; if (!file.name.toLowerCase().endsWith(".kml")) { setPreview(null); setStatus("Please select a .kml mission file."); return; } try { const nextPreview = parseKml(await file.text()); setFileName(file.name); setPreview(nextPreview); setStatus(`${nextPreview.waypointCount} coordinate${nextPreview.waypointCount === 1 ? "" : "s"} ready to upload.`); } catch (error) { setPreview(null); setStatus(error instanceof Error ? error.message : "Unable to read the selected KML file."); } };
  const uploadMission = () => { if (!preview) return; setIsUploading(true); setStatus("Sending mission goal to /mission…"); const client = new ROSLIB.ActionClient<{ kml: string }, unknown, { success: boolean; message: string }>({ ros, serverName: "/mission", actionName: "karna_interfaces/MissionAction" }); const goal = new ROSLIB.Goal({ actionClient: client, goalMessage: { kml: preview.kml } }); goal.on("result", (result) => { setIsUploading(false); setStatus(result.success ? (result.message || "Mission uploaded.") : (result.message || "Mission upload was rejected.")); client.dispose(); }); goal.on("timeout", () => { setIsUploading(false); setStatus("Mission action timed out. Check the /mission action server."); client.dispose(); }); goal.send(10000); };
  return (
    <main className="mission-planner">
      <header className="planner-header">
        <div>
          <span className="eyebrow">Ground control station</span>
          <h1>Mission planner</h1>
        </div>
        <span className="offline-badge">Offline satellite</span>
      </header>
      
      <section className="planner-content">
        <aside className="mission-panel">
          <span className="eyebrow">KML mission</span>
          <h2>Select a file</h2>
          <p className="panel-copy">Choose a route, review it on the satellite map, then send it to the drone.</p>
          <label className="file-picker">
            <input type="file" accept=".kml,application/vnd.google-earth.kml+xml" onChange={selectMission} />
            <span>Choose KML file</span>
          </label>
          
          {fileName && (
            <div className="selected-file">
              <span>Selected</span><strong>{fileName}</strong>
            </div>
          )}
          
          <button className="upload-button" onClick={uploadMission} disabled={!preview || isUploading}>
            {isUploading ? "Uploading…" : "Upload mission to /mission"}
          </button>
          <p className="mission-status" role="status">{status}</p>
        </aside>
          
        <section className="map-panel">
          <div className="map-heading">
            <div>
              <span className="eyebrow">Satellite preview</span>
              <h2>{preview ? "Selected mission" : "Awaiting mission"}</h2>
            </div>
            <span>{preview ? `${preview.waypointCount} points` : "No route"}</span>
          </div>
          
          <MissionMap preview={preview} />
        </section>
      </section>
    </main>
  );
}
