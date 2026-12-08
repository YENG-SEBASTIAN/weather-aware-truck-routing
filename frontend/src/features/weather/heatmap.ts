import type { FeatureCollection, Point } from 'geojson';

import type { HeatmapResponse } from '../../types/api';

export const FORECAST_HOURS_MAX = 48;

export type HeatmapFrame = FeatureCollection<Point, { weight: number }>;

export const EMPTY_HEATMAP_FRAME: HeatmapFrame = { type: 'FeatureCollection', features: [] };

// All frames arrive at once, so slider changes never hit the network.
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
