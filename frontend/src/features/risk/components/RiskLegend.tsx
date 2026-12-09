import { Box, Paper, Stack, Typography } from '@mui/material';
import { memo } from 'react';

import { RISK_LEVELS, RISK_LEVEL_META } from '../riskLevels';

export const RiskLegend = memo(function RiskLegend() {
  return (
    <Paper elevation={2} sx={{ px: 1.5, py: 1 }}>
      <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
        Risk level
      </Typography>
      <Stack spacing={0.5} sx={{ mt: 0.5 }}>
        {RISK_LEVELS.map((level) => (
          <Stack key={level} direction="row" spacing={1} sx={{ alignItems: 'center' }}>
            <Box
              sx={{ width: 12, height: 12, borderRadius: '50%', bgcolor: RISK_LEVEL_META[level].color }}
            />
            <Typography variant="caption">{RISK_LEVEL_META[level].label}</Typography>
          </Stack>
        ))}
      </Stack>
    </Paper>
  );
});
