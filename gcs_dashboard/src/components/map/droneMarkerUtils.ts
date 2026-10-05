import * as maplibregl from "maplibre-gl";
import { getDroneTheme, type DroneTheme } from "../../helper/map/droneTheme";
import { getThemedNavigationIconUrl } from "../../helper/map/navigationIcon";

/**
 * Creates an HTML element for the drone current position marker
 * represented with navigation.svg and rotated according to telemetry yaw.
 * The vehicle icon is dynamically colored based on the assigned drone theme.
 */
export function createDroneMarkerElement(
  droneId: string,
  index: number,
  headingDeg: number = 0,
  onClick?: () => void
): HTMLElement {
  const theme = getDroneTheme(droneId || index);

  const container = document.createElement("div");
  container.className = "relative flex flex-col items-center select-none cursor-pointer group";
  container.style.transform = "translate(-50%, -50%)";

  // Label tag above (e.g. karna_01)
  const tag = document.createElement("div");
  tag.className =
    "absolute -top-7 whitespace-nowrap px-2 py-0.5 rounded-md text-[10px] font-bold text-white shadow-md tracking-wider transition-all duration-150 group-hover:scale-110 pointer-events-none z-20";
  tag.style.backgroundColor = theme.badge;
  tag.style.boxShadow = `0 2px 8px ${theme.glow}`;
  tag.textContent = droneId;
  container.appendChild(tag);

  // Drone Icon Badge Wrapper
  const badgeWrapper = document.createElement("div");
  badgeWrapper.className = "relative flex items-center justify-center";

  // Subtle glowing radar pulse ring matching drone theme
  const pulseRing = document.createElement("div");
  pulseRing.className = "absolute w-10 h-10 rounded-full animate-ping opacity-35 pointer-events-none";
  pulseRing.style.backgroundColor = theme.primary;
  badgeWrapper.appendChild(pulseRing);

  // Vehicle Icon Wrapper (contains navigation.svg) with heading rotation
  const vehicleIcon = document.createElement("div");
  vehicleIcon.setAttribute("data-vehicle-icon", "true");
  vehicleIcon.className =
    "relative w-11 h-11 flex items-center justify-center transition-transform duration-200 ease-out";
  vehicleIcon.style.transform = `rotate(${headingDeg}deg)`;
  vehicleIcon.style.transformOrigin = "center center";
  vehicleIcon.style.filter = "drop-shadow(0 3px 6px rgba(0, 0, 0, 0.5))";

  // Navigation SVG Image colored dynamically by drone theme
  const img = document.createElement("img");
  img.src = getThemedNavigationIconUrl(theme);
  img.alt = droneId;
  img.className = "w-full h-full object-contain pointer-events-none select-none";
  img.draggable = false;
  vehicleIcon.appendChild(img);

  badgeWrapper.appendChild(vehicleIcon);
  container.appendChild(badgeWrapper);

  if (onClick) {
    container.addEventListener("click", (e) => {
      e.stopPropagation();
      onClick();
    });
  }

  return container;
}

/**
 * Updates an existing drone marker's coordinate, yaw rotation, and theme smoothly.
 */
export function updateDroneMarker(
  marker: maplibregl.Marker,
  lngLat: [number, number],
  headingDeg: number,
  theme?: DroneTheme
): void {
  marker.setLngLat(lngLat);
  const element = marker.getElement();
  const icon = element.querySelector<HTMLElement>("[data-vehicle-icon]");
  if (icon) {
    icon.style.transform = `rotate(${headingDeg}deg)`;
    if (theme) {
      const img = icon.querySelector<HTMLImageElement>("img");
      if (img) {
        const themedUrl = getThemedNavigationIconUrl(theme);
        if (img.src !== themedUrl) {
          img.src = themedUrl;
        }
      }
    }
  }
}

/**
 * Creates an HTML element for the drone home base marker
 * matching the visual design in map-stage-0 (1).png.
 */
export function createHomeBaseMarkerElement(
  droneId: string,
  index: number
): HTMLElement {
  const theme = getDroneTheme(droneId || index);

  const container = document.createElement("div");
  container.className = "flex flex-col items-center select-none cursor-pointer group";
  container.style.transform = "translate(-50%, -50%)";

  // Circular white badge with house icon
  const badge = document.createElement("div");
  badge.className = "w-7 h-7 rounded-full bg-white flex items-center justify-center shadow-lg border-2 transition-transform duration-200 group-hover:scale-110";
  badge.style.borderColor = theme.primary;
  badge.style.boxShadow = `0 0 10px ${theme.glow}`;

  // Blue / colored Home Icon
  badge.innerHTML = `
    <svg viewBox="0 0 24 24" class="w-4 h-4" fill="${theme.badge}">
      <path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z" />
    </svg>
  `;

  container.appendChild(badge);
  return container;
}

/**
 * Helper to update or create MapLibre marker
 */
export function updateOrCreateMarker(
  map: maplibregl.Map,
  existingMarker: maplibregl.Marker | null,
  element: HTMLElement,
  lngLat: [number, number]
): maplibregl.Marker {
  if (existingMarker) {
    existingMarker.setLngLat(lngLat);
    return existingMarker;
  }

  return new maplibregl.Marker({ element })
    .setLngLat(lngLat)
    .addTo(map);
}
