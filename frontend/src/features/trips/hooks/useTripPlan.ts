import { useCallback, useEffect, useRef, useState } from 'react';

import { ApiError, toApiError } from '../../../services/apiClient';
import { createTripPlan } from '../../../services/tripService';
import type { TripPlanRequest, TripPlanResponse } from '../../../types/api';

export type TripPlanState =
  | { status: 'idle' }
  | { status: 'loading'; request: TripPlanRequest }
  | { status: 'success'; request: TripPlanRequest; data: TripPlanResponse }
  | { status: 'error'; request: TripPlanRequest; error: ApiError };

/** Submits a trip and tracks the request lifecycle. A new submit cancels the previous one. */
export function useTripPlan() {
  const [state, setState] = useState<TripPlanState>({ status: 'idle' });
  const controllerRef = useRef<AbortController | null>(null);

  const submit = useCallback(async (request: TripPlanRequest) => {
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;

    setState({ status: 'loading', request });
    try {
      const data = await createTripPlan(request, controller.signal);
      if (!controller.signal.aborted) setState({ status: 'success', request, data });
    } catch (error) {
      if (!controller.signal.aborted) {
        setState({ status: 'error', request, error: toApiError(error) });
      }
    }
  }, []);

  useEffect(() => () => controllerRef.current?.abort(), []);

  return { state, submit };
}
