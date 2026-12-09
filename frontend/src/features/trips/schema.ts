import { z } from 'zod';

import type { TripPlanRequest } from '../../types/api';
import { parseUtcInputValue, toUtcInputValue } from '../../utils/format';
import {
  DEFAULT_CHECKPOINT_INTERVAL,
  DEPARTURE_PAST_TOLERANCE_MINUTES,
  MAX_DEPARTURE_DAYS_AHEAD,
  MAX_LOAD_LB,
  MAX_LOCATION_LENGTH,
} from './constants';

const MS_PER_MINUTE = 60_000;
const MS_PER_DAY = 86_400_000;
const DEPARTURE_ROUNDING_MINUTES = 15;

const location = (label: string) =>
  z
    .string()
    .trim()
    .min(1, `Enter ${label}`)
    .max(MAX_LOCATION_LENGTH, `Keep it under ${MAX_LOCATION_LENGTH} characters`);

export const tripFormSchema = z
  .object({
    origin: location('an origin'),
    destination: location('a destination'),
    // datetime-local value, interpreted as UTC
    departureAt: z
      .string()
      .min(1, 'Choose a departure time')
      .refine((value) => !Number.isNaN(parseUtcInputValue(value)), 'Enter a valid date and time')
      .refine(
        (value) => parseUtcInputValue(value) >= Date.now() - DEPARTURE_PAST_TOLERANCE_MINUTES * MS_PER_MINUTE,
        'Departure time cannot be in the past',
      )
      .refine(
        (value) => parseUtcInputValue(value) <= Date.now() + MAX_DEPARTURE_DAYS_AHEAD * MS_PER_DAY,
        `Departure must be within ${MAX_DEPARTURE_DAYS_AHEAD} days (weather forecast horizon)`,
      ),
    loadLb: z
      .number({ error: 'Enter the load weight in pounds' })
      .int('Use whole pounds')
      .min(0, 'Load cannot be negative')
      .max(MAX_LOAD_LB, `Load cannot exceed ${MAX_LOAD_LB.toLocaleString()} lb`),
    intervalMiles: z.union([z.literal(10), z.literal(25), z.literal(50)]),
  })
  .refine((values) => values.origin.toLowerCase() !== values.destination.toLowerCase(), {
    path: ['destination'],
    message: 'Destination must be different from the origin',
  });

export type TripFormValues = z.infer<typeof tripFormSchema>;

export function getDefaultTripFormValues(now: Date = new Date()): Partial<TripFormValues> {
  const departure = new Date(now);
  const roundedMinutes =
    Math.ceil(departure.getUTCMinutes() / DEPARTURE_ROUNDING_MINUTES) * DEPARTURE_ROUNDING_MINUTES;
  departure.setUTCMinutes(roundedMinutes, 0, 0);

  return {
    origin: '',
    destination: '',
    departureAt: toUtcInputValue(departure),
    intervalMiles: DEFAULT_CHECKPOINT_INTERVAL,
  };
}

export function toTripPlanRequest(values: TripFormValues): TripPlanRequest {
  return {
    origin: values.origin,
    destination: values.destination,
    departure_at: new Date(parseUtcInputValue(values.departureAt)).toISOString(),
    load_lb: values.loadLb,
    interval_miles: values.intervalMiles,
  };
}

export function toTripFormValues(request: TripPlanRequest): TripFormValues {
  return {
    origin: request.origin,
    destination: request.destination,
    departureAt: toUtcInputValue(new Date(request.departure_at)),
    loadLb: request.load_lb,
    intervalMiles: request.interval_miles,
  };
}
