// Kept clear of the risk palette (green → red) so a route line is never read as a risk level.
export const ROUTE_COLORS = ['#1d4ed8', '#c026d3', '#06b6d4'] as const;

export function routeColor(index: number): string {
  return ROUTE_COLORS[index % ROUTE_COLORS.length];
}

export function routeLabel(index: number): string {
  return `Route ${String.fromCharCode(65 + index)}`;
}
