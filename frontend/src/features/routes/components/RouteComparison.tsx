import AltRouteIcon from '@mui/icons-material/AltRoute';
import { Alert, AlertTitle, Skeleton, Stack, Typography } from '@mui/material';

import { EmptyState } from '../../../components/EmptyState';
import { formatDateTime } from '../../../utils/format';
import { CopyPlanLinkButton } from '../../trips/components/CopyPlanLinkButton';
import type { TripPlanState } from '../../trips/hooks/useTripPlan';
import { routeColor } from '../routeColors';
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
            {state.source === 'saved'
              ? 'Opening the saved plan…'
              : 'Fetching routes and checking the weather along each one…'}
          </Typography>
          {Array.from({ length: SKELETON_COUNT }, (_, i) => (
            <Skeleton key={i} variant="rounded" height={132} />
          ))}
        </>
      )}

      {state.status === 'error' && (
        <Alert severity="error">
          <AlertTitle>
            {state.source === 'saved' ? 'Could not open this saved plan' : 'Could not plan this trip'}
          </AlertTitle>
          {state.source === 'saved' && state.error.status === 404
            ? 'No saved plan matches this link. Check that it was copied in full.'
            : state.error.message}
        </Alert>
      )}

      {state.status === 'success' && (
        <>
          {state.source === 'saved' && (
            <Alert severity="info">
              Saved plan for a departure on {formatDateTime(state.data.departure_at)}. The weather
              shown is the forecast from when it was planned.
            </Alert>
          )}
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
              color={routeColor(index)}
              isRecommended={route.id === state.data.recommended_route_id}
              isSelected={route.id === selectedRouteId}
              onSelect={onSelectRoute}
            />
          ))}
          <CopyPlanLinkButton planId={state.data.id} />
        </>
      )}
    </Stack>
  );
}
