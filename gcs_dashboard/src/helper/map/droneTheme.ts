export interface DroneTheme {
  primary: string;
  secondary: string;
  fill: string;
  path: string;
  badge: string;
  text: string;
  glow: string;
}

export const DRONE_THEMES: DroneTheme[] = [
  {
    // Drone 1 (karna_01) - Electric Blue / Cyan
    primary: "#00E5FF",
    secondary: "#0284C7",
    fill: "rgba(0, 229, 255, 0.16)",
    path: "#38BDF8",
    badge: "#0284C7",
    text: "#0284C7",
    glow: "rgba(0, 229, 255, 0.4)",
  },
  {
    // Drone 2 (karna_02) - Vibrant Orange
    primary: "#FB923C",
    secondary: "#EA580C",
    fill: "rgba(249, 115, 22, 0.16)",
    path: "#FB923C",
    badge: "#EA580C",
    text: "#EA580C",
    glow: "rgba(249, 115, 22, 0.4)",
  },
  {
    // Drone 3 (karna_03) - Emerald Green
    primary: "#34D399",
    secondary: "#059669",
    fill: "rgba(16, 185, 129, 0.16)",
    path: "#34D399",
    badge: "#059669",
    text: "#059669",
    glow: "rgba(16, 185, 129, 0.4)",
  },
  {
    // Drone 4 (karna_04) - Violet Purple
    primary: "#C084FC",
    secondary: "#7C3AED",
    fill: "rgba(168, 85, 247, 0.16)",
    path: "#C084FC",
    badge: "#7C3AED",
    text: "#7C3AED",
    glow: "rgba(168, 85, 247, 0.4)",
  },
  {
    // Drone 5 (karna_05) - Rose Pink
    primary: "#FB7185",
    secondary: "#E11D48",
    fill: "rgba(244, 63, 94, 0.16)",
    path: "#FB7185",
    badge: "#E11D48",
    text: "#E11D48",
    glow: "rgba(244, 63, 94, 0.4)",
  },
];

export function getDroneTheme(indexOrId: number | string): DroneTheme {
  let index = 0;
  if (typeof indexOrId === "number") {
    index = indexOrId;
  } else {
    const match = indexOrId.match(/\d+$/);
    if (match) {
      index = Math.max(0, parseInt(match[0], 10) - 1);
    }
  }

  return DRONE_THEMES[index % DRONE_THEMES.length];
}
