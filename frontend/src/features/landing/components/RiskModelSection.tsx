import ScaleIcon from '@mui/icons-material/Scale';
import { Box, Container, Paper, Stack, Typography } from '@mui/material';

import { RISK_LEVEL_META, RISK_LEVELS } from '../../risk/riskLevels';
import type { RiskLevel } from '../../../types/api';
import { SECTION_IDS } from '../styles';
import { SectionHeading } from './SectionHeading';

const LEVEL_DESCRIPTIONS: Record<RiskLevel, string> = {
  low: 'Normal driving conditions.',
  moderate: 'Noticeable wind, rain or snow. Drive with care.',
  high: 'Strong wind or heavy rain or snow. Consider alternatives.',
  severe: 'Dangerous conditions for a loaded truck. Avoid if possible.',
  no_travel: 'Conditions that should stop travel entirely.',
};

const RANKING = [
  'Fewest miles at No Travel',
  'Fewest miles at Severe',
  'Fewest miles at High',
  'Lowest average risk',
  'Shortest drive time',
];

export function RiskModelSection() {
  return (
    <Box component="section" id={SECTION_IDS.riskModel} sx={{ py: { xs: 10, md: 14 }, bgcolor: 'background.paper' }}>
      <Container maxWidth="lg">
        <SectionHeading
          eyebrow="Risk model"
          title="Transparent rules, not a black box"
          subtitle="Every checkpoint gets one of five risk levels. Routes are then ranked with a fixed, explainable order of priorities."
        />

        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1.2fr 1fr' }, gap: 4 }}>
          <Stack spacing={1.5}>
            {RISK_LEVELS.map((level) => (
              <Paper
                key={level}
                variant="outlined"
                sx={{ p: 2, borderRadius: 3, display: 'flex', alignItems: 'center', gap: 2 }}
              >
                <Box
                  sx={{
                    minWidth: 104,
                    textAlign: 'center',
                    py: 0.75,
                    px: 1.5,
                    borderRadius: 999,
                    bgcolor: RISK_LEVEL_META[level].color,
                    color: 'common.white',
                    fontWeight: 700,
                    fontSize: 14,
                  }}
                >
                  {RISK_LEVEL_META[level].label}
                </Box>
                <Typography sx={{ color: 'text.secondary' }}>{LEVEL_DESCRIPTIONS[level]}</Typography>
              </Paper>
            ))}
          </Stack>

          <Paper
            variant="outlined"
            sx={{ p: { xs: 3, md: 4 }, borderRadius: 4, bgcolor: 'background.default' }}
          >
            <Typography component="h3" sx={{ fontWeight: 700, fontSize: '1.25rem', mb: 2.5 }}>
              How the recommended route is chosen
            </Typography>
            <Stack component="ol" spacing={1.75} sx={{ listStyle: 'none', p: 0, m: 0 }}>
              {RANKING.map((rule, index) => (
                <Stack component="li" key={rule} direction="row" spacing={1.75} sx={{ alignItems: 'center' }}>
                  <Box
                    sx={{
                      width: 30,
                      height: 30,
                      flexShrink: 0,
                      borderRadius: '50%',
                      display: 'grid',
                      placeItems: 'center',
                      bgcolor: 'primary.main',
                      color: 'primary.contrastText',
                      fontWeight: 700,
                      fontSize: 14,
                    }}
                  >
                    {index + 1}
                  </Box>
                  <Typography sx={{ fontWeight: 500 }}>{rule}</Typography>
                </Stack>
              ))}
            </Stack>
            <Stack
              direction="row"
              spacing={1.5}
              sx={{ mt: 3.5, p: 2, borderRadius: 3, bgcolor: 'action.hover', alignItems: 'flex-start' }}
            >
              <ScaleIcon sx={{ color: 'primary.main', mt: 0.25 }} />
              <Typography sx={{ color: 'text.secondary', fontSize: 14, lineHeight: 1.6 }}>
                Heavy loads only ever raise a checkpoint's wind risk, never lower it. Ties at one step fall
                through to the next.
              </Typography>
            </Stack>
          </Paper>
        </Box>
      </Container>
    </Box>
  );
}
