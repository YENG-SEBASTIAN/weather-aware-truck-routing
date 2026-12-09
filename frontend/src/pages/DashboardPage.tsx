import { Box, Divider, Skeleton, Stack } from '@mui/material';
import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router';

import { RiskLegend } from '../features/risk/components/RiskLegend';
import { RouteComparison } from '../features/routes/components/RouteComparison';
import { TripForm } from '../features/trips/components/TripForm';
import { useTripPlan } from '../features/trips/hooks/useTripPlan';
import { ForecastSlider } from '../features/weather/components/ForecastSlider';
import { buildHeatmapFrame } from '../features/weather/heatmap';
import { AppLayout } from '../layouts/AppLayout';
import { savedPlanPath } from '../paths';
import type { HeatmapResponse, RouteOption, TripPlanRequest } from '../types/api';

// mapbox-gl is large, so it loads in its own chunk.
const MapView = lazy(() => import('../components/map/MapView'));

const NO_ROUTES: RouteOption[] = [];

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

  // Planned: GET /trips/plans/{id}/heatmap/
  const heatmap: HeatmapResponse | null = null;
  const heatmapFrame = useMemo(
    () => buildHeatmapFrame(heatmap, forecastHour),
    [heatmap, forecastHour],
  );

  const handleSubmit = async (request: TripPlanRequest) => {
    setSelectedRouteId(null);
    const plan = await submit(request);
    if (plan) {
      shownPlanIdRef.current = plan.id;
      void navigate(savedPlanPath(plan.id));
    }
  };

  return (
    <AppLayout
      sidebar={
        <Stack spacing={3}>
          <TripForm
            onSubmit={(request) => void handleSubmit(request)}
            isSubmitting={state.status === 'loading'}
            savedRequest={savedRequest}
          />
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
