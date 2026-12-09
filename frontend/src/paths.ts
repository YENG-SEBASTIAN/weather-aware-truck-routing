export const PATHS = {
  home: '/',
  planner: '/planner',
  savedPlan: '/plan/:planId',
} as const;

export function savedPlanPath(planId: string): string {
  return `/plan/${planId}`;
}
