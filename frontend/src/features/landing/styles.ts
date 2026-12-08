export const LANDING_COLORS = {
  navyDeep: '#04202d',
  navy: '#062a3a',
  teal: '#0e7490',
  cyan: '#22d3ee',
  amber: '#fbbf24',
  orange: '#f97316',
} as const;

export const HERO_BACKGROUND = [
  'radial-gradient(circle at 85% 12%, rgba(251, 191, 36, 0.22), transparent 42%)',
  'radial-gradient(circle at 8% 92%, rgba(34, 211, 238, 0.2), transparent 45%)',
  `linear-gradient(135deg, ${LANDING_COLORS.navyDeep} 0%, #0b4f6c 55%, ${LANDING_COLORS.teal} 100%)`,
].join(', ');

export const ACCENT_GRADIENT = `linear-gradient(90deg, ${LANDING_COLORS.amber} 0%, ${LANDING_COLORS.orange} 100%)`;
export const TEAL_GRADIENT = `linear-gradient(135deg, #0b4f6c 0%, ${LANDING_COLORS.cyan} 100%)`;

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
