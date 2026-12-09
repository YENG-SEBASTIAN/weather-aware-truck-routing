import type { TripPlanRequest, TripPlanResponse } from '../types/api';
import { apiClient, toApiError } from './apiClient';

export async function createTripPlan(
  request: TripPlanRequest,
  signal?: AbortSignal,
): Promise<TripPlanResponse> {
  try {
    const response = await apiClient.post<TripPlanResponse>('/trips/plans/', request, { signal });
    return response.data;
  } catch (error) {
    throw toApiError(error);
  }
}

export async function getTripPlan(planId: string, signal?: AbortSignal): Promise<TripPlanResponse> {
  try {
    const response = await apiClient.get<TripPlanResponse>(
      `/trips/plans/${encodeURIComponent(planId)}/`,
      { signal },
    );
    return response.data;
  } catch (error) {
    throw toApiError(error);
  }
}
