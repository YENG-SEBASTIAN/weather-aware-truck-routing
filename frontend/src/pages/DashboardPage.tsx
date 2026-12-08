import { Box, Divider, Skeleton, Stack } from '@mui/material';
import { lazy, Suspense, useMemo, useState } from 'react';

import { RiskLegend } from '../features/risk/components/RiskLegend';
import { RouteComparison } from '../features/routes/components/RouteComparison';
import { TripForm } from '../features/trips/components/TripForm';
import { useTripPlan } from '../features/trips/hooks/useTripPlan';
import { ForecastSlider } from '../features/weather/components/ForecastSlider';
import { buildHeatmapFrame } from '../features/weather/heatmap';
import { AppLayout } from '../layouts/AppLayout';
import type { HeatmapResponse, RouteOption, TripPlanRequest } from '../types/api';

// mapbox-gl is large: load it in its own chunk so the form is interactive sooner.
const MapView = lazy(() => import('../components/map/MapView'));

const NO_ROUTES: RouteOption[] = [];

export function DashboardPage() {
  const { state, submit } = useTripPlan();
  const [selectedRouteId, setSelectedRouteId] = useState<string | null>(null);
  const [forecastHour, setForecastHour] = useState(0);

  const routes = state.status === 'success' ? state.data.routes : NO_ROUTES;
  const recommendedRouteId = state.status === 'success' ? state.data.recommended_route_id : null;
  const activeRouteId = selectedRouteId ?? recommendedRouteId;
  const departureAt = state.status === 'idle' ? null : state.request.departure_at;
  const departureTime = useMemo(() => (departureAt ? new Date(departureAt) : null), [departureAt]);

  // Planned (heatmap milestone): fetched from GET /trips/plans/{id}/heatmap/.
  // Until that endpoint exists there is no heatmap data, so none is shown.
  const heatmap: HeatmapResponse | null = null;
  const heatmapFrame = useMemo(
    () => buildHeatmapFrame(heatmap, forecastHour),
    [heatmap, forecastHour],
  );

  const handleSubmit = (request: TripPlanRequest) => {
    setSelectedRouteId(null);
    setForecastHour(0);
    void submit(request);
  };

  return (
    <AppLayout
      sidebar={
        <Stack spacing={3}>
          <TripForm onSubmit={handleSubmit} isSubmitting={state.status === 'loading'} />
          <Divider />
          <RouteComparison
            state={state}
            selectedRouteId={activeRouteId}
            onSelectRoute={setSelectedRouteId}
          />
        </Stack>
      }
    >
      <Suspense
        fallback={<Skeleton variant="rectangular" sx={{ position: 'absolute', inset: 0, height: 'auto' }} />}
      >
        <MapView routes={routes} selectedRouteId={activeRouteId} heatmapFrame={heatmapFrame} />
      </Suspense>

      <Box sx={{ position: 'absolute', top: 16, right: 16 }}>
        <RiskLegend />
      </Box>

      <Box sx={{ position: 'absolute', left: 16, right: 16, bottom: 32, maxWidth: 720, mx: 'auto' }}>
        <ForecastSlider
          hour={forecastHour}
          onChange={setForecastHour}
          startTime={departureTime}
          hasData={heatmap !== null}
        />
      </Box>
    </AppLayout>
  );
}
