import { useCallback, useEffect, useRef, useState } from 'react';

import { ApiError, toApiError } from '../../../services/apiClient';
import { createTripPlan, getTripPlan } from '../../../services/tripService';
import type { TripPlanRequest, TripPlanResponse } from '../../../types/api';

export type TripPlanSource = 'new' | 'saved';

export type TripPlanState =
  | { status: 'idle' }
  | { status: 'loading'; source: TripPlanSource; request: TripPlanRequest | null }
  | { status: 'success'; source: TripPlanSource; request: TripPlanRequest; data: TripPlanResponse }
  | { status: 'error'; source: TripPlanSource; request: TripPlanRequest | null; error: ApiError };

export function requestFromPlan(plan: TripPlanResponse): TripPlanRequest {
  return {
    origin: plan.origin.query,
    destination: plan.destination.query,
    departure_at: plan.departure_at,
    load_lb: plan.load_lb,
    interval_miles: plan.interval_miles,
  };
}

// Each submit or load cancels the request before it.
export function useTripPlan() {
  const [state, setState] = useState<TripPlanState>({ status: 'idle' });
  const controllerRef = useRef<AbortController | null>(null);

  const run = useCallback(
    async (
      source: TripPlanSource,
      request: TripPlanRequest | null,
      fetchPlan: (signal: AbortSignal) => Promise<TripPlanResponse>,
    ): Promise<TripPlanResponse | null> => {
      controllerRef.current?.abort();
      const controller = new AbortController();
      controllerRef.current = controller;

      setState({ status: 'loading', source, request });
      try {
        const data = await fetchPlan(controller.signal);
        if (controller.signal.aborted) return null;
        setState({ status: 'success', source, request: request ?? requestFromPlan(data), data });
        return data;
      } catch (error) {
        if (!controller.signal.aborted) {
          setState({ status: 'error', source, request, error: toApiError(error) });
        }
        return null;
      }
    },
    [],
  );

  const submit = useCallback(
    (request: TripPlanRequest) =>
      run('new', request, (signal) => createTripPlan(request, signal)),
    [run],
  );

  const load = useCallback(
    (planId: string) => run('saved', null, (signal) => getTripPlan(planId, signal)),
    [run],
  );

  useEffect(() => () => controllerRef.current?.abort(), []);

  return { state, submit, load };
}
