import type { FeatureCollection, Point } from 'geojson';

import type { HeatmapResponse } from '../../types/api';

export const FORECAST_HOURS_MAX = 48;

export type HeatmapFrame = FeatureCollection<Point, { weight: number }>;

export const EMPTY_HEATMAP_FRAME: HeatmapFrame = { type: 'FeatureCollection', features: [] };

/**
 * GeoJSON for one forecast hour. All frames arrive in one response, so moving
 * the slider only rebuilds this small object, with no network request.
 */
export function buildHeatmapFrame(heatmap: HeatmapResponse | null, hour: number): HeatmapFrame {
  const weights = heatmap?.frames[hour];
  if (!heatmap || !weights) return EMPTY_HEATMAP_FRAME;

  return {
    type: 'FeatureCollection',
    features: heatmap.points.map((coordinates, index) => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates },
      properties: { weight: weights[index] ?? 0 },
    })),
  };
}
