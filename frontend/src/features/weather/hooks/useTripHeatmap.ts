import { useCallback, useEffect, useState } from 'react';

import { ApiError, toApiError } from '../../../services/apiClient';
import { getTripHeatmap } from '../../../services/tripService';
import type { HeatmapResponse } from '../../../types/api';

export type TripHeatmapState =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'success'; data: HeatmapResponse }
  | { status: 'error'; error: ApiError };

type Result = { key: string } & ({ data: HeatmapResponse } | { error: ApiError });

export function useTripHeatmap(planId: string | null) {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<Result | null>(null);
  const key = planId ? `${planId}#${attempt}` : null;

  useEffect(() => {
    if (!planId || !key) return;
    const controller = new AbortController();
    getTripHeatmap(planId, controller.signal)
      .then((data) => setResult({ key, data }))
      .catch((error: unknown) => {
        if (!controller.signal.aborted) setResult({ key, error: toApiError(error) });
      });
    return () => controller.abort();
  }, [planId, key]);

  const retry = useCallback(() => setAttempt((count) => count + 1), []);

  let state: TripHeatmapState;
  if (!key) state = { status: 'idle' };
  else if (result?.key !== key) state = { status: 'loading' };
  else if ('data' in result) state = { status: 'success', data: result.data };
  else state = { status: 'error', error: result.error };

  return { state, retry };
}
