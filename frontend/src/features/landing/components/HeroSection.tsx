import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import { Box, Button, Chip, Container, Stack, Typography } from '@mui/material';
import { Link as RouterLink } from 'react-router';

import { PATHS } from '../../../paths';
import {
  ACCENT_GRADIENT,
  GLASS_SURFACE,
  HERO_BACKGROUND,
  LANDING_COLORS,
  NAV_HEIGHT,
  SECTION_IDS,
} from '../styles';
import { RouteIllustration } from './RouteIllustration';

const HIGHLIGHTS = [
  'Up to three routes compared',
  'Forecast at your arrival time',
  'Load-aware risk scoring',
];

export function HeroSection() {
  return (
    <Box
      component="section"
      sx={{
        background: HERO_BACKGROUND,
        color: 'common.white',
        pt: `${NAV_HEIGHT + 56}px`,
        pb: { xs: 8, md: 12 },
        overflow: 'hidden',
      }}
    >
      <Container maxWidth="lg">
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', md: '1.05fr 1fr' },
            gap: { xs: 6, md: 8 },
            alignItems: 'center',
          }}
        >
          <Box>
            <Chip
              label="Weather-aware route planning for trucks"
              sx={{ ...GLASS_SURFACE, color: 'common.white', fontWeight: 600, mb: 3 }}
            />
            <Typography
              component="h1"
              sx={{
                fontWeight: 800,
                fontSize: { xs: '2.4rem', sm: '3rem', md: '3.6rem' },
                lineHeight: 1.08,
                letterSpacing: '-0.02em',
              }}
            >
              Choose the{' '}
              <Box
                component="span"
                sx={{
                  background: ACCENT_GRADIENT,
                  backgroundClip: 'text',
                  WebkitBackgroundClip: 'text',
                  color: 'transparent',
                }}
              >
                safest road
              </Box>
              , not just the fastest one.
            </Typography>
            <Typography
              sx={{
                mt: 3,
                fontSize: { xs: '1.05rem', md: '1.2rem' },
                color: 'rgba(255, 255, 255, 0.8)',
                maxWidth: 560,
              }}
            >
              Enter your trip and load weight. We compare alternative routes, check the forecast at
              the exact time your truck reaches each checkpoint, and recommend the route that keeps
              you out of dangerous wind, rain and snow.
            </Typography>

            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ mt: 4 }}>
              <Button
                component={RouterLink}
                to={PATHS.planner}
                size="large"
                variant="contained"
                endIcon={<ArrowForwardIcon />}
                sx={{
                  background: ACCENT_GRADIENT,
                  color: LANDING_COLORS.navyDeep,
                  px: 3.5,
                  py: 1.5,
                  fontSize: '1rem',
                  boxShadow: '0 10px 30px rgba(249, 115, 22, 0.35)',
                  '&:hover': { filter: 'brightness(1.06)' },
                }}
              >
                Plan a trip
              </Button>
              <Button
                href={`#${SECTION_IDS.howItWorks}`}
                size="large"
                variant="outlined"
                sx={{
                  color: 'common.white',
                  borderColor: 'rgba(255, 255, 255, 0.4)',
                  px: 3.5,
                  py: 1.5,
                  fontSize: '1rem',
                  '&:hover': { borderColor: 'common.white', bgcolor: 'rgba(255, 255, 255, 0.06)' },
                }}
              >
                See how it works
              </Button>
            </Stack>

            <Stack
              direction={{ xs: 'column', sm: 'row' }}
              sx={{ mt: 4, flexWrap: 'wrap', rowGap: 1, columnGap: 3 }}
            >
              {HIGHLIGHTS.map((item) => (
                <Stack key={item} direction="row" spacing={1} sx={{ alignItems: 'center' }}>
                  <CheckCircleIcon sx={{ fontSize: 18, color: LANDING_COLORS.cyan }} />
                  <Typography sx={{ fontSize: 14, color: 'rgba(255, 255, 255, 0.85)' }}>
                    {item}
                  </Typography>
                </Stack>
              ))}
            </Stack>
          </Box>

          <RouteIllustration />
        </Box>
      </Container>
    </Box>
  );
}
