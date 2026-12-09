export type RiskLevel = 'low' | 'moderate' | 'high' | 'severe' | 'no_travel';

export type CheckpointIntervalMiles = 10 | 25 | 50;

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
  weather: WeatherConditions | null;
  risk_level: RiskLevel | null;
  drivers: Array<'wind' | 'rain' | 'snow'>;
}

export interface RouteRiskSummary {
  miles_by_level: Record<RiskLevel, number>;
  severe_miles: number;
  high_miles: number;
  no_travel_miles: number;
  no_forecast_miles: number;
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

export interface ResolvedPlace {
  query: string;
  label: string;
  lat: number;
  lon: number;
}

export interface TripPlanResponse {
  id: string;
  origin: ResolvedPlace;
  destination: ResolvedPlace;
  departure_at: string;
  load_lb: number;
  interval_miles: CheckpointIntervalMiles;
  recommended_route_id: string;
  recommendation_reason: string;
  warnings: string[];
  routes: RouteOption[];
}

export interface HeatmapResponse {
  start: string;
  hours: number;
  cell_degrees: number; // cell height; width is cell_degrees / cos(lat)
  points: Array<[lon: number, lat: number]>;
  frames: Array<Array<number | null>>; // frames[hour][pointIndex] = risk score 0–4, null = no forecast
}
