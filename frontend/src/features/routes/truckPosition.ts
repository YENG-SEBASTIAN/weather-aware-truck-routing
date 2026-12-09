import type { RouteOption } from '../../types/api';

export interface TruckPosition {
  coordinates: [lon: number, lat: number];
  mile: number;
  arrived: boolean;
}

const EARTH_RADIUS_MILES = 3958.8;
const toRadians = (degrees: number) => (degrees * Math.PI) / 180;

function haversineMiles([lon1, lat1]: [number, number], [lon2, lat2]: [number, number]): number {
  const dLat = toRadians(lat2 - lat1);
  const dLon = toRadians(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRadians(lat1)) * Math.cos(toRadians(lat2)) * Math.sin(dLon / 2) ** 2;
  return 2 * EARTH_RADIUS_MILES * Math.asin(Math.sqrt(a));
}

const cumulativeMilesCache = new WeakMap<RouteOption, number[]>();

function cumulativeMiles(route: RouteOption): number[] {
  let cumulative = cumulativeMilesCache.get(route);
  if (!cumulative) {
    cumulative = [0];
    for (let i = 1; i < route.geometry.length; i += 1) {
      cumulative.push(cumulative[i - 1] + haversineMiles(route.geometry[i - 1], route.geometry[i]));
    }
    cumulativeMilesCache.set(route, cumulative);
  }
  return cumulative;
}

// Mile reached at a time, from the checkpoint ETAs (which follow Mapbox's per-segment timings).
function mileAt(route: RouteOption, time: number): number {
  const { checkpoints } = route;
  const next = checkpoints.findIndex((checkpoint) => Date.parse(checkpoint.eta) >= time);
  if (next <= 0) return next === 0 ? 0 : route.distance_miles;
  const before = checkpoints[next - 1];
  const after = checkpoints[next];
  const start = Date.parse(before.eta);
  const span = Date.parse(after.eta) - start;
  const fraction = span > 0 ? (time - start) / span : 1;
  return before.mile + (after.mile - before.mile) * fraction;
}

function pointAtMile(route: RouteOption, mile: number): [number, number] {
  const cumulative = cumulativeMiles(route);
  const measured = cumulative[cumulative.length - 1];
  const target = measured > 0 ? (mile / route.distance_miles) * measured : 0;
  const index = cumulative.findIndex((value) => value >= target);
  if (index <= 0) return route.geometry[index === 0 ? 0 : route.geometry.length - 1];
  const [lon1, lat1] = route.geometry[index - 1];
  const [lon2, lat2] = route.geometry[index];
  const length = cumulative[index] - cumulative[index - 1];
  const fraction = length > 0 ? (target - cumulative[index - 1]) / length : 0;
  return [lon1 + (lon2 - lon1) * fraction, lat1 + (lat2 - lat1) * fraction];
}

export function truckPositionAt(
  route: RouteOption | undefined,
  time: Date | null,
): TruckPosition | null {
  if (!route || !time || route.geometry.length === 0) return null;
  const arrived = time.getTime() >= Date.parse(route.arrival_at);
  const mile = arrived ? route.distance_miles : mileAt(route, time.getTime());
  return { coordinates: pointAtMile(route, mile), mile, arrived };
}
