import { Box, Divider, Skeleton, Stack } from '@mui/material';
import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router';

import { RiskLegend } from '../features/risk/components/RiskLegend';
import { RouteComparison } from '../features/routes/components/RouteComparison';
import { routeLabel } from '../features/routes/routeColors';
import { truckPositionAt } from '../features/routes/truckPosition';
import { TripForm } from '../features/trips/components/TripForm';
import { useTripPlan } from '../features/trips/hooks/useTripPlan';
import { ForecastSlider } from '../features/weather/components/ForecastSlider';
import { buildHeatmapCells, hasForecastAt } from '../features/weather/heatmap';
import { useTripHeatmap } from '../features/weather/hooks/useTripHeatmap';
import { AppLayout } from '../layouts/AppLayout';
import { savedPlanPath } from '../paths';
import type { RouteOption, TripPlanRequest } from '../types/api';
import { formatMiles } from '../utils/format';

// mapbox-gl is large, so it loads in its own chunk.
const MapView = lazy(() => import('../components/map/MapView'));

const NO_ROUTES: RouteOption[] = [];
const MS_PER_HOUR = 3_600_000;

export function DashboardPage() {
  const { planId } = useParams<{ planId: string }>();
  const navigate = useNavigate();
  const { state, submit, load } = useTripPlan();
  const [selectedRouteId, setSelectedRouteId] = useState<string | null>(null);
  const [forecastHour, setForecastHour] = useState(0);
  // The plan on screen, so moving to its own URL after a submit does not fetch it again.
  const shownPlanIdRef = useRef<string | null>(null);

  useEffect(() => {
    if (!planId || planId === shownPlanIdRef.current) return;
    setSelectedRouteId(null);
    void load(planId).then((plan) => {
      if (plan) shownPlanIdRef.current = plan.id;
    });
  }, [planId, load]);

  const routes = state.status === 'success' ? state.data.routes : NO_ROUTES;
  const recommendedRouteId = state.status === 'success' ? state.data.recommended_route_id : null;
  const activeRouteId = selectedRouteId ?? recommendedRouteId;
  const departureAt = state.status === 'idle' ? null : (state.request?.departure_at ?? null);
  const savedRequest = state.status === 'success' && state.source === 'saved' ? state.request : null;
  const departureTime = useMemo(() => (departureAt ? new Date(departureAt) : null), [departureAt]);

  const { state: heatmapState, retry: retryHeatmap } = useTripHeatmap(
    state.status === 'success' ? state.data.id : null,
  );
  const heatmap = heatmapState.status === 'success' ? heatmapState.data : null;
  const heatmapCells = useMemo(() => buildHeatmapCells(heatmap), [heatmap]);

  const activeIndex = routes.findIndex((route) => route.id === activeRouteId);
  const activeRoute = routes[activeIndex];
  const forecastTime = useMemo(
    () => (departureTime ? new Date(departureTime.getTime() + forecastHour * MS_PER_HOUR) : null),
    [departureTime, forecastHour],
  );
  const truckPosition = useMemo(
    () => truckPositionAt(activeRoute, forecastTime),
    [activeRoute, forecastTime],
  );
  let truckCaption: string | null = null;
  if (truckPosition && activeRoute) {
    const label = routeLabel(activeIndex);
    truckCaption = truckPosition.arrived
      ? `The truck (dark dot) has arrived on ${label}.`
      : `The truck (dark dot) is at ${formatMiles(truckPosition.mile)} of ` +
        `${formatMiles(activeRoute.distance_miles)} on ${label}.`;
  }

  const handleSubmit = useCallback(
    async (request: TripPlanRequest) => {
      setSelectedRouteId(null);
      const plan = await submit(request);
      if (plan) {
        shownPlanIdRef.current = plan.id;
        void navigate(savedPlanPath(plan.id));
      }
    },
    [submit, navigate],
  );

  // Kept out of slider re-renders, which happen on every forecast hour.
  const isSubmitting = state.status === 'loading';
  const sidebar = useMemo(
    () => (
      <Stack spacing={3}>
        <TripForm
          onSubmit={(request) => void handleSubmit(request)}
          isSubmitting={isSubmitting}
          savedRequest={savedRequest}
        />
        <Divider />
        <RouteComparison
          state={state}
          selectedRouteId={activeRouteId}
          onSelectRoute={setSelectedRouteId}
        />
      </Stack>
    ),
    [handleSubmit, isSubmitting, savedRequest, state, activeRouteId],
  );

  return (
    <AppLayout sidebar={sidebar}>
      <Suspense
        fallback={<Skeleton variant="rectangular" sx={{ position: 'absolute', inset: 0, height: 'auto' }} />}
      >
        <MapView
          routes={routes}
          selectedRouteId={activeRouteId}
          heatmapCells={heatmapCells}
          forecastHour={forecastHour}
          truckPosition={truckPosition}
        />
      </Suspense>

      <Box sx={{ position: 'absolute', top: 16, right: 16 }}>
        <RiskLegend />
      </Box>

      <Box sx={{ position: 'absolute', left: 16, right: 16, bottom: 32, maxWidth: 720, mx: 'auto' }}>
        <ForecastSlider
          hour={forecastHour}
          onChange={setForecastHour}
          startTime={departureTime}
          heatmap={heatmapState}
          onRetry={retryHeatmap}
          hasForecast={hasForecastAt(heatmap, forecastHour)}
          truckCaption={truckCaption}
        />
      </Box>
    </AppLayout>
  );
}
