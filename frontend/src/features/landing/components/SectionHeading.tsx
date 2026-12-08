import { Box, Typography } from '@mui/material';

import { ACCENT_GRADIENT } from '../styles';

interface SectionHeadingProps {
  eyebrow: string;
  title: string;
  subtitle: string;
  light?: boolean;
}

export function SectionHeading({ eyebrow, title, subtitle, light = false }: SectionHeadingProps) {
  return (
    <Box sx={{ textAlign: 'center', maxWidth: 720, mx: 'auto', mb: { xs: 5, md: 7 } }}>
      <Typography
        variant="overline"
        sx={{
          fontWeight: 700,
          letterSpacing: 2,
          background: ACCENT_GRADIENT,
          backgroundClip: 'text',
          WebkitBackgroundClip: 'text',
          color: 'transparent',
        }}
      >
        {eyebrow}
      </Typography>
      <Typography
        variant="h3"
        component="h2"
        sx={{
          fontWeight: 800,
          fontSize: { xs: '1.9rem', md: '2.6rem' },
          lineHeight: 1.15,
          mt: 1,
          color: light ? 'common.white' : 'text.primary',
        }}
      >
        {title}
      </Typography>
      <Typography
        sx={{
          mt: 2,
          fontSize: { xs: '1rem', md: '1.125rem' },
          color: light ? 'rgba(255, 255, 255, 0.75)' : 'text.secondary',
        }}
      >
        {subtitle}
      </Typography>
    </Box>
  );
}
