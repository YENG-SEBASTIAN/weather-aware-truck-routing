import type { RiskLevel } from '../../types/api';

/*
 * Display metadata only (labels, colors). Risk THRESHOLDS live exclusively in
 * backend/apps/risk/rules.py; the frontend never classifies weather itself.
 */
export const RISK_LEVELS: readonly RiskLevel[] = ['low', 'moderate', 'high', 'severe', 'no_travel'];

export const RISK_LEVEL_META: Record<RiskLevel, { label: string; color: string }> = {
  low: { label: 'Low', color: '#2e7d32' },
  moderate: { label: 'Moderate', color: '#f9a825' },
  high: { label: 'High', color: '#ef6c00' },
  severe: { label: 'Severe', color: '#c62828' },
  no_travel: { label: 'No Travel', color: '#4a0d0d' },
};
