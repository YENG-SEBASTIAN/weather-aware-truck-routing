export const LANDING_COLORS = {
  navyDeep: '#04202d',
  navy: '#062a3a',
  teal: '#0e7490',
  cyan: '#22d3ee',
  amber: '#fbbf24',
  amberDark: '#f59e0b',
  orange: '#f97316',
} as const;

export const SOLID_BUTTON = {
  bgcolor: LANDING_COLORS.amber,
  color: LANDING_COLORS.navyDeep,
  boxShadow: 'none',
  '&:hover': { bgcolor: LANDING_COLORS.amberDark, boxShadow: 'none' },
} as const;

export const GLASS_SURFACE = {
  bgcolor: 'rgba(255, 255, 255, 0.08)',
  border: '1px solid rgba(255, 255, 255, 0.16)',
  backdropFilter: 'blur(12px)',
} as const;

export const NAV_HEIGHT = 72;

export const SECTION_IDS = {
  features: 'features',
  howItWorks: 'how-it-works',
  riskModel: 'risk-model',
} as const;
