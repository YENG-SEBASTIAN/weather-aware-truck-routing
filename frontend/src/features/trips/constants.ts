import type { CheckpointIntervalMiles } from '../../types/api';

/*
 * Input limits mirrored from backend/apps/trips/constants.py so the form can give
 * instant feedback. The backend remains authoritative and re-validates everything.
 */
export const CHECKPOINT_INTERVAL_OPTIONS: readonly CheckpointIntervalMiles[] = [10, 25, 50];
export const DEFAULT_CHECKPOINT_INTERVAL: CheckpointIntervalMiles = 25;
export const MAX_LOAD_LB = 100_000;
export const MAX_LOCATION_LENGTH = 200;
export const MAX_DEPARTURE_DAYS_AHEAD = 16; // weather forecast horizon
export const DEPARTURE_PAST_TOLERANCE_MINUTES = 15;
