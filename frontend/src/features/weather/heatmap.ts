import type { DataDrivenPropertyValueSpecification } from 'mapbox-gl';
import type { FeatureCollection, Polygon } from 'geojson';

import type { HeatmapResponse, RiskLevel } from '../../types/api';
import { RISK_LEVELS, RISK_LEVEL_META } from '../risk/riskLevels';

export const FORECAST_HOURS_MAX = 48;

const NO_FORECAST = -1;
const MIN_COS_LAT = 0.1;
// Low is kept faint so the corridor stays readable; risk shows up stronger.
const RISK_FILL_OPACITY: Record<RiskLevel, number> = {
  low: 0.14,
  moderate: 0.38,
  high: 0.45,
  severe: 0.5,
  no_travel: 0.55,
};

// One property per hour (h0…h48) so a slider move only swaps the paint expression.
export type HeatmapCells = FeatureCollection<Polygon, Record<string, number>>;

export const EMPTY_HEATMAP_CELLS: HeatmapCells = { type: 'FeatureCollection', features: [] };

export function buildHeatmapCells(heatmap: HeatmapResponse | null): HeatmapCells {
  if (!heatmap) return EMPTY_HEATMAP_CELLS;
  const halfHeight = heatmap.cell_degrees / 2;

  return {
    type: 'FeatureCollection',
    features: heatmap.points.map(([lon, lat], index) => {
      const halfWidth = halfHeight / Math.max(Math.cos((lat * Math.PI) / 180), MIN_COS_LAT);
      const properties: Record<string, number> = {};
      heatmap.frames.forEach((frame, hour) => {
        properties[`h${hour}`] = frame[index] ?? NO_FORECAST;
      });
      return {
        type: 'Feature',
        geometry: {
          type: 'Polygon',
          coordinates: [
            [
              [lon - halfWidth, lat - halfHeight],
              [lon + halfWidth, lat - halfHeight],
              [lon + halfWidth, lat + halfHeight],
              [lon - halfWidth, lat + halfHeight],
              [lon - halfWidth, lat - halfHeight],
            ],
          ],
        },
        properties,
      };
    }),
  };
}

function byRiskScore<T extends string | number>(
  hour: number,
  valueFor: (level: RiskLevel) => T,
  fallback: T,
): DataDrivenPropertyValueSpecification<T> {
  return [
    'match',
    ['get', `h${hour}`],
    ...RISK_LEVELS.flatMap((level, score) => [score, valueFor(level)]),
    fallback,
  ] as DataDrivenPropertyValueSpecification<T>;
}

export function heatmapFillColor(hour: number): DataDrivenPropertyValueSpecification<string> {
  return byRiskScore(hour, (level) => RISK_LEVEL_META[level].color, 'rgba(0,0,0,0)');
}

export function heatmapFillOpacity(hour: number): DataDrivenPropertyValueSpecification<number> {
  return byRiskScore(hour, (level) => RISK_FILL_OPACITY[level], 0);
}

export function hasForecastAt(heatmap: HeatmapResponse | null, hour: number): boolean {
  return Boolean(heatmap?.frames[hour]?.some((score) => score !== null));
}
