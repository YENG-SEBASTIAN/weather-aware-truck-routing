import GitHubIcon from '@mui/icons-material/GitHub';
import LocalShippingIcon from '@mui/icons-material/LocalShipping';
import { Box, Container, Link, Stack, Typography } from '@mui/material';

import { LANDING_COLORS } from '../styles';

const REPOSITORY_URL = 'https://github.com/YENG-SEBASTIAN/weather-aware-truck-routing';

export function LandingFooter() {
  return (
    <Box component="footer" sx={{ bgcolor: LANDING_COLORS.navyDeep, color: 'rgba(255, 255, 255, 0.72)', py: 5 }}>
      <Container maxWidth="lg">
        <Stack
          direction={{ xs: 'column', md: 'row' }}
          spacing={2}
          sx={{ justifyContent: 'space-between', alignItems: { xs: 'flex-start', md: 'center' } }}
        >
          <Stack direction="row" spacing={1.25} sx={{ alignItems: 'center', color: 'common.white' }}>
            <LocalShippingIcon fontSize="small" />
            <Typography sx={{ fontWeight: 700 }}>Weather-Aware Truck Routing</Typography>
          </Stack>
          <Typography sx={{ fontSize: 14 }}>
            Built with React, Django and Mapbox.{' '}
            <Link href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer" sx={{ color: LANDING_COLORS.cyan }}>
              Weather data by Open-Meteo.com
            </Link>
          </Typography>
          <Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}>
            <Link
              href={REPOSITORY_URL}
              target="_blank"
              rel="noopener noreferrer"
              aria-label="Source code on GitHub"
              sx={{ color: 'inherit', display: 'flex', '&:hover': { color: 'common.white' } }}
            >
              <GitHubIcon fontSize="small" />
            </Link>
            <Typography sx={{ fontSize: 14 }}>© 2026</Typography>
          </Stack>
        </Stack>
      </Container>
    </Box>
  );
}
