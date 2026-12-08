import AltRouteIcon from '@mui/icons-material/AltRoute';
import { Alert, AlertTitle, Skeleton, Stack, Typography } from '@mui/material';

import { EmptyState } from '../../../components/EmptyState';
import type { TripPlanState } from '../../trips/hooks/useTripPlan';
import { RouteSummaryCard } from './RouteSummaryCard';

interface RouteComparisonProps {
  state: TripPlanState;
  selectedRouteId: string | null;
  onSelectRoute: (routeId: string) => void;
}

const ROUTE_LABELS = ['Route A', 'Route B', 'Route C'];
const SKELETON_COUNT = 3;

export function RouteComparison({ state, selectedRouteId, onSelectRoute }: RouteComparisonProps) {
  return (
    <Stack spacing={1.5}>
      <Typography variant="h6" component="h2">
        Route comparison
      </Typography>

      {state.status === 'idle' && (
        <EmptyState
          icon={<AltRouteIcon fontSize="inherit" />}
          title="No routes yet"
          description="Enter your trip details and press Find Routes to compare up to three routes."
        />
      )}

      {state.status === 'loading' && (
        <>
          <Typography variant="body2" color="text.secondary">
            Fetching routes and checking the weather along each one…
          </Typography>
          {Array.from({ length: SKELETON_COUNT }, (_, i) => (
            <Skeleton key={i} variant="rounded" height={132} />
          ))}
        </>
      )}

      {state.status === 'error' && (
        <Alert severity={state.error.code === 'not_implemented' ? 'info' : 'error'}>
          <AlertTitle>
            {state.error.code === 'not_implemented' ? 'Not available yet' : 'Could not plan this trip'}
          </AlertTitle>
          {state.error.message}
        </Alert>
      )}

      {state.status === 'success' && (
        <>
          {state.data.warnings.map((warning) => (
            <Alert key={warning} severity="warning">
              {warning}
            </Alert>
          ))}
          {state.data.recommendation_reason && (
            <Typography variant="body2" color="text.secondary">
              {state.data.recommendation_reason}
            </Typography>
          )}
          {state.data.routes.map((route, index) => (
            <RouteSummaryCard
              key={route.id}
              route={route}
              label={ROUTE_LABELS[index] ?? `Route ${index + 1}`}
              isRecommended={route.id === state.data.recommended_route_id}
              isSelected={route.id === selectedRouteId}
              onSelect={onSelectRoute}
            />
          ))}
        </>
      )}
    </Stack>
  );
}
