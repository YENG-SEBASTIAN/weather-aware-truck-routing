import axios from 'axios';

import type { ApiErrorBody } from '../types/api';
import { env } from '../utils/env';

const REQUEST_TIMEOUT_MS = 30_000; // route planning calls several external APIs

export const apiClient = axios.create({
  baseURL: env.apiBaseUrl,
  timeout: REQUEST_TIMEOUT_MS,
  headers: { 'Content-Type': 'application/json' },
});

/** Normalised error for every failed API call. */
export class ApiError extends Error {
  readonly code: string;
  readonly status: number | null;
  readonly details: ApiErrorBody['error']['details'];

  constructor(
    message: string,
    code: string,
    status: number | null,
    details: ApiErrorBody['error']['details'] = null,
  ) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

function isApiErrorBody(data: unknown): data is ApiErrorBody {
  return typeof data === 'object' && data !== null && 'error' in data;
}

export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;

  if (axios.isAxiosError(error)) {
    const status = error.response?.status ?? null;
    const data: unknown = error.response?.data;
    if (isApiErrorBody(data)) {
      return new ApiError(data.error.message, data.error.code, status, data.error.details);
    }
    if (!error.response) {
      return new ApiError(
        'Cannot reach the server. Check that the backend is running.',
        'network_error',
        null,
      );
    }
    return new ApiError(`Request failed with status ${status}.`, 'http_error', status);
  }

  return new ApiError('An unexpected error occurred.', 'unknown_error', null);
}
