import type { HealthResponse } from '../types/api';
import { apiClient, toApiError } from './apiClient';

export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  try {
    const response = await apiClient.get<HealthResponse>('/health/', {
      signal,
      // 503 still carries a meaningful body ("degraded": database down).
      validateStatus: (status) => status === 200 || status === 503,
    });
    return response.data;
  } catch (error) {
    throw toApiError(error);
  }
}
