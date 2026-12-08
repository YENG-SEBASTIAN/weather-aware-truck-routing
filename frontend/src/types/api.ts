// Mirrors the Django API (snake_case).
export type RiskLevel = 'low' | 'moderate' | 'high' | 'severe' | 'no_travel';

export type CheckpointIntervalMiles = 10 | 25 | 50;

// Implemented

export interface HealthResponse {
  status: 'ok' | 'degraded';
  database: 'ok' | 'unavailable';
}

export interface TripPlanRequest {
  origin: string;
  destination: string;
  departure_at: string;
  load_lb: number;
  interval_miles: CheckpointIntervalMiles;
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details: Record<string, string[] | string> | null;
  };
}

// Planned (not served by the backend yet)

export interface WeatherConditions {
  wind_mph: number;
  gust_mph: number;
  rain_in_per_hr: number;
  snow_in_per_hr: number;
}

export interface Checkpoint {
  index: number;
  mile: number;
  lat: number;
  lon: number;
  eta: string;
  covered_miles: number;
  weather: WeatherConditions;
  risk_level: RiskLevel;
  drivers: Array<'wind' | 'rain' | 'snow'>;
}

export interface RouteRiskSummary {
  miles_by_level: Record<RiskLevel, number>;
  severe_miles: number;
  high_miles: number;
  no_travel_miles: number;
  average_risk: number; // distance-weighted, 0–4
}

export interface RouteOption {
  id: string;
  geometry: Array<[lon: number, lat: number]>;
  distance_miles: number;
  duration_seconds: number;
  arrival_at: string;
  summary: RouteRiskSummary;
  checkpoints: Checkpoint[];
}

export interface TripPlanResponse {
  id: string;
  recommended_route_id: string;
  recommendation_reason: string;
  warnings: string[];
  routes: RouteOption[];
}

export interface HeatmapResponse {
  start: string;
  hours: number;
  points: Array<[lon: number, lat: number]>;
  frames: number[][]; // frames[hour][pointIndex] = risk score
}
