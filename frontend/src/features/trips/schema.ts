import { z } from 'zod';

import type { TripPlanRequest } from '../../types/api';
import { toDateTimeLocalValue } from '../../utils/format';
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
    // `datetime-local` value, interpreted in the browser's time zone.
    departureAt: z
      .string()
      .min(1, 'Choose a departure time')
      .refine((value) => !Number.isNaN(Date.parse(value)), 'Enter a valid date and time')
      .refine(
        (value) => Date.parse(value) >= Date.now() - DEPARTURE_PAST_TOLERANCE_MINUTES * MS_PER_MINUTE,
        'Departure time cannot be in the past',
      )
      .refine(
        (value) => Date.parse(value) <= Date.now() + MAX_DEPARTURE_DAYS_AHEAD * MS_PER_DAY,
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

/** Defaults: departure at the next quarter hour, 25-mile checkpoints, load left blank. */
export function getDefaultTripFormValues(now: Date = new Date()): Partial<TripFormValues> {
  const departure = new Date(now);
  const roundedMinutes =
    Math.ceil(departure.getMinutes() / DEPARTURE_ROUNDING_MINUTES) * DEPARTURE_ROUNDING_MINUTES;
  departure.setMinutes(roundedMinutes, 0, 0);

  return {
    origin: '',
    destination: '',
    departureAt: toDateTimeLocalValue(departure),
    intervalMiles: DEFAULT_CHECKPOINT_INTERVAL,
  };
}

export function toTripPlanRequest(values: TripFormValues): TripPlanRequest {
  return {
    origin: values.origin,
    destination: values.destination,
    departure_at: new Date(values.departureAt).toISOString(),
    load_lb: values.loadLb,
    interval_miles: values.intervalMiles,
  };
}
