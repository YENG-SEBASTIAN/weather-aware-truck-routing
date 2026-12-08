import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import { Box, Button, Container, Typography } from '@mui/material';
import { Link as RouterLink } from 'react-router';

import { PATHS } from '../../../paths';
import { ACCENT_GRADIENT, HERO_BACKGROUND, LANDING_COLORS } from '../styles';

export function CallToActionSection() {
  return (
    <Box component="section" sx={{ py: { xs: 8, md: 12 }, bgcolor: 'background.paper' }}>
      <Container maxWidth="md">
        <Box
          sx={{
            position: 'relative',
            overflow: 'hidden',
            textAlign: 'center',
            borderRadius: 6,
            px: { xs: 3, md: 8 },
            py: { xs: 6, md: 8 },
            background: HERO_BACKGROUND,
            color: 'common.white',
            boxShadow: '0 30px 60px rgba(6, 42, 58, 0.25)',
          }}
        >
          <Typography component="h2" sx={{ fontWeight: 800, fontSize: { xs: '1.9rem', md: '2.5rem' }, lineHeight: 1.15 }}>
            Ready to plan a safer trip?
          </Typography>
          <Typography sx={{ mt: 2, mb: 4, fontSize: '1.1rem', color: 'rgba(255, 255, 255, 0.8)' }}>
            Open the planner, enter where you are going, and see which route the weather favours.
          </Typography>
          <Button
            component={RouterLink}
            to={PATHS.planner}
            size="large"
            variant="contained"
            endIcon={<ArrowForwardIcon />}
            sx={{
              background: ACCENT_GRADIENT,
              color: LANDING_COLORS.navyDeep,
              px: 4,
              py: 1.5,
              fontSize: '1rem',
              '&:hover': { filter: 'brightness(1.06)' },
            }}
          >
            Open the planner
          </Button>
        </Box>
      </Container>
    </Box>
  );
}
