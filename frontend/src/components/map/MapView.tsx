import MapIcon from '@mui/icons-material/Map';
import { Alert, Box } from '@mui/material';
import type { FeatureCollection, LineString, Point } from 'geojson';
import mapboxgl, {
  type GeoJSONSource,
  type LineLayerSpecification,
  type Map as MapboxMap,
} from 'mapbox-gl';
import 'mapbox-gl/dist/mapbox-gl.css';
import { useEffect, useRef, useState } from 'react';

import { routeColor } from '../../features/routes/routeColors';
import type { TruckPosition } from '../../features/routes/truckPosition';
import {
  EMPTY_HEATMAP_CELLS,
  heatmapFillColor,
  heatmapFillOpacity,
  type HeatmapCells,
} from '../../features/weather/heatmap';
import type { Checkpoint, RouteOption } from '../../types/api';
import { env } from '../../utils/env';
import { EmptyState } from '../EmptyState';
import { buildCheckpointPopup, checkpointColor } from './checkpointPopup';

export interface MapViewProps {
  routes: RouteOption[];
  selectedRouteId: string | null;
  heatmapCells: HeatmapCells;
  forecastHour: number;
  truckPosition: TruckPosition | null;
}

const MAP_STYLE = 'mapbox://styles/mapbox/light-v11';
const WORLD_CENTER: [number, number] = [10, 25];
const INITIAL_ZOOM = 1.3;
const FIT_BOUNDS_PADDING_PX = 60;
const OPEN_METEO_ATTRIBUTION =
  '<a href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Weather data by Open-Meteo.com</a>';

const SOURCE_IDS = {
  heatmap: 'weather-heatmap',
  routes: 'routes',
  checkpoints: 'checkpoints',
  truck: 'truck',
} as const;
const ROUTE_CASING_LAYER_ID = 'routes-casing';
const CHECKPOINT_LAYER_ID = 'checkpoints';

type RouteFeatures = FeatureCollection<LineString, { id: string; color: string; selected: boolean }>;
type CheckpointFeatures = FeatureCollection<Point, { index: number; color: string }>;

function toTruckFeatures(position: TruckPosition | null): FeatureCollection<Point> {
  return {
    type: 'FeatureCollection',
    features: position
      ? [
          {
            type: 'Feature',
            geometry: { type: 'Point', coordinates: position.coordinates },
            properties: {},
          },
        ]
      : [],
  };
}

function toRouteFeatures(routes: RouteOption[], selectedRouteId: string | null): RouteFeatures {
  return {
    type: 'FeatureCollection',
    features: routes.map((route, index) => ({
      type: 'Feature',
      geometry: { type: 'LineString', coordinates: route.geometry },
      properties: { id: route.id, color: routeColor(index), selected: route.id === selectedRouteId },
    })),
  };
}

function selectedCheckpoints(routes: RouteOption[], selectedRouteId: string | null): Checkpoint[] {
  return routes.find((route) => route.id === selectedRouteId)?.checkpoints ?? [];
}

function toCheckpointFeatures(checkpoints: Checkpoint[]): CheckpointFeatures {
  return {
    type: 'FeatureCollection',
    features: checkpoints.map((checkpoint, index) => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [checkpoint.lon, checkpoint.lat] },
      properties: { index, color: checkpointColor(checkpoint) },
    })),
  };
}

function addSourcesAndLayers(map: MapboxMap) {
  // Under the base map's labels so place names stay readable.
  const firstLabelLayerId = map.getStyle()?.layers?.find((layer) => layer.type === 'symbol')?.id;
  map.addSource(SOURCE_IDS.heatmap, { type: 'geojson', data: EMPTY_HEATMAP_CELLS });
  map.addLayer(
    {
      id: SOURCE_IDS.heatmap,
      type: 'fill',
      source: SOURCE_IDS.heatmap,
      paint: {
        'fill-color': heatmapFillColor(0),
        'fill-opacity': heatmapFillOpacity(0),
        'fill-antialias': false,
      },
    },
    firstLabelLayerId,
  );

  map.addSource(SOURCE_IDS.routes, { type: 'geojson', data: toRouteFeatures([], null) });
  const routeLayout: LineLayerSpecification['layout'] = {
    'line-join': 'round',
    'line-cap': 'round',
    'line-sort-key': ['case', ['get', 'selected'], 1, 0],
  };
  map.addLayer({
    id: ROUTE_CASING_LAYER_ID,
    type: 'line',
    source: SOURCE_IDS.routes,
    layout: routeLayout,
    paint: {
      'line-color': '#ffffff',
      'line-width': ['case', ['get', 'selected'], 11, 8],
      'line-opacity': ['case', ['get', 'selected'], 1, 0.85],
    },
  });
  map.addLayer({
    id: SOURCE_IDS.routes,
    type: 'line',
    source: SOURCE_IDS.routes,
    layout: routeLayout,
    paint: {
      'line-color': ['get', 'color'],
      'line-width': ['case', ['get', 'selected'], 7, 5],
      'line-opacity': ['case', ['get', 'selected'], 1, 0.9],
    },
  });

  map.addSource(SOURCE_IDS.checkpoints, { type: 'geojson', data: toCheckpointFeatures([]) });
  map.addLayer({
    id: CHECKPOINT_LAYER_ID,
    type: 'circle',
    source: SOURCE_IDS.checkpoints,
    paint: {
      'circle-radius': 6,
      'circle-color': ['get', 'color'],
      'circle-stroke-color': '#ffffff',
      'circle-stroke-width': 2,
    },
  });

  map.addSource(SOURCE_IDS.truck, { type: 'geojson', data: toTruckFeatures(null) });
  map.addLayer({
    id: SOURCE_IDS.truck,
    type: 'circle',
    source: SOURCE_IDS.truck,
    paint: {
      'circle-radius': 9,
      'circle-color': '#0f172a',
      'circle-stroke-color': '#ffffff',
      'circle-stroke-width': 3,
    },
  });
}

function setSourceData(map: MapboxMap, sourceId: string, data: FeatureCollection) {
  (map.getSource(sourceId) as GeoJSONSource | undefined)?.setData(data);
}

function MapCanvas({
  routes,
  selectedRouteId,
  heatmapCells,
  forecastHour,
  truckPosition,
}: MapViewProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapboxMap | null>(null);
  const checkpointsRef = useRef<Checkpoint[]>([]);
  const popupRef = useRef<mapboxgl.Popup | null>(null);
  const [isLoaded, setIsLoaded] = useState(false);
  const [mapError, setMapError] = useState<string | null>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const map = new mapboxgl.Map({
      container,
      accessToken: env.mapboxAccessToken,
      style: MAP_STYLE,
      center: WORLD_CENTER,
      zoom: INITIAL_ZOOM,
      customAttribution: OPEN_METEO_ATTRIBUTION,
    });
    map.addControl(new mapboxgl.NavigationControl(), 'top-left');

    map.on('load', () => {
      addSourcesAndLayers(map);
      setIsLoaded(true);
    });
    map.on('error', (event) => {
      const status = (event.error as { status?: number } | undefined)?.status;
      if (status === 401 || status === 403) {
        setMapError('Mapbox rejected the access token. Check VITE_MAPBOX_ACCESS_TOKEN.');
      }
    });
    map.on('click', CHECKPOINT_LAYER_ID, (event) => {
      const feature = event.features?.[0];
      if (!feature || feature.geometry.type !== 'Point') return;
      const { index } = feature.properties as CheckpointFeatures['features'][number]['properties'];
      const checkpoints = checkpointsRef.current;
      const checkpoint = checkpoints[index];
      if (!checkpoint) return;
      popupRef.current?.remove();
      popupRef.current = new mapboxgl.Popup({ offset: 10, maxWidth: '260px' })
        .setLngLat(feature.geometry.coordinates as [number, number])
        .setDOMContent(buildCheckpointPopup(checkpoint, index === checkpoints.length - 1))
        .addTo(map);
    });
    map.on('mouseenter', CHECKPOINT_LAYER_ID, () => {
      map.getCanvas().style.cursor = 'pointer';
    });
    map.on('mouseleave', CHECKPOINT_LAYER_ID, () => {
      map.getCanvas().style.cursor = '';
    });

    // Resize when the sidebar toggles.
    const resizeObserver = new ResizeObserver(() => map.resize());
    resizeObserver.observe(container);

    mapRef.current = map;
    return () => {
      resizeObserver.disconnect();
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !isLoaded) return;
    const checkpoints = selectedCheckpoints(routes, selectedRouteId);
    checkpointsRef.current = checkpoints;
    popupRef.current?.remove();
    setSourceData(map, SOURCE_IDS.routes, toRouteFeatures(routes, selectedRouteId));
    setSourceData(map, SOURCE_IDS.checkpoints, toCheckpointFeatures(checkpoints));
  }, [isLoaded, routes, selectedRouteId]);

  // Fit only when new routes arrive, not on selection.
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !isLoaded || routes.length === 0) return;
    const bounds = new mapboxgl.LngLatBounds();
    routes.forEach((route) => route.geometry.forEach((coordinate) => bounds.extend(coordinate)));
    if (!bounds.isEmpty()) map.fitBounds(bounds, { padding: FIT_BOUNDS_PADDING_PX, duration: 800 });
  }, [isLoaded, routes]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !isLoaded) return;
    setSourceData(map, SOURCE_IDS.heatmap, heatmapCells);
  }, [isLoaded, heatmapCells]);

  // Every hour is already in the cell data, so moving the slider only swaps the paint.
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !isLoaded) return;
    map.setPaintProperty(SOURCE_IDS.heatmap, 'fill-color', heatmapFillColor(forecastHour));
    map.setPaintProperty(SOURCE_IDS.heatmap, 'fill-opacity', heatmapFillOpacity(forecastHour));
  }, [isLoaded, forecastHour]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !isLoaded) return;
    setSourceData(map, SOURCE_IDS.truck, toTruckFeatures(truckPosition));
  }, [isLoaded, truckPosition]);

  return (
    <Box sx={{ position: 'absolute', inset: 0 }}>
      <Box ref={containerRef} sx={{ width: '100%', height: '100%' }} />
      {mapError && (
        <Alert severity="error" sx={{ position: 'absolute', top: 16, left: 64, right: 16 }}>
          {mapError}
        </Alert>
      )}
    </Box>
  );
}

function MapUnavailable({ description }: { description: string }) {
  return (
    <Box
      sx={{
        position: 'absolute',
        inset: 0,
        display: 'grid',
        placeItems: 'center',
        bgcolor: 'grey.100',
        p: 3,
      }}
    >
      <Box sx={{ maxWidth: 420, bgcolor: 'background.paper', borderRadius: 2 }}>
        <EmptyState
          icon={<MapIcon fontSize="inherit" />}
          title="Map unavailable"
          description={description}
        />
      </Box>
    </Box>
  );
}

const MISSING_TOKEN_MESSAGE =
  'Set VITE_MAPBOX_ACCESS_TOKEN in .env, then rebuild the frontend to display the map.';
const NO_WEBGL_MESSAGE = 'This browser or device does not support WebGL, which the map needs.';

export default function MapView(props: MapViewProps) {
  if (!env.mapboxAccessToken) return <MapUnavailable description={MISSING_TOKEN_MESSAGE} />;
  // Mapbox throws without WebGL, which would otherwise unmount the whole app.
  if (!mapboxgl.supported()) return <MapUnavailable description={NO_WEBGL_MESSAGE} />;
  return <MapCanvas {...props} />;
}
