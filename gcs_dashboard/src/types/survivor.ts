export interface Survivor {
  id: string;
  latitude: number;
  longitude: number;
  confidence: number;
  status: "detected" | "delivery_scheduled" | "delivered" | string;
  timestamp: number;
}

export interface SurvivorList {
  survivors: Survivor[];
}
