import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import {
  AppBar,
  Box,
  Button,
  Container,
  Stack,
  Toolbar,
  Typography,
  useScrollTrigger,
} from '@mui/material';
import { Link as RouterLink } from 'react-router';

import { BrandMark } from '../../../components/BrandMark';
import { PATHS } from '../../../paths';
import { NAV_HEIGHT, SECTION_IDS } from '../styles';

const NAV_LINKS = [
  { label: 'Features', href: `#${SECTION_IDS.features}` },
  { label: 'How it works', href: `#${SECTION_IDS.howItWorks}` },
  { label: 'Risk model', href: `#${SECTION_IDS.riskModel}` },
];

export function LandingNavBar() {
  const scrolled = useScrollTrigger({ disableHysteresis: true, threshold: 16 });

  return (
    <AppBar
      position="fixed"
      elevation={0}
      sx={{
        bgcolor: scrolled ? 'rgba(4, 32, 45, 0.82)' : 'transparent',
        backdropFilter: scrolled ? 'blur(14px)' : 'none',
        borderBottom: '1px solid',
        borderColor: scrolled ? 'rgba(255, 255, 255, 0.08)' : 'transparent',
        transition: 'background-color 200ms ease, border-color 200ms ease',
      }}
    >
      <Container maxWidth="lg">
        <Toolbar disableGutters sx={{ minHeight: NAV_HEIGHT, gap: 2 }}>
          <Box
            component={RouterLink}
            to={PATHS.home}
            sx={{
              display: 'flex',
              alignItems: 'center',
              gap: 1.25,
              color: 'common.white',
              textDecoration: 'none',
              flexGrow: 1,
              minWidth: 0,
            }}
          >
            <BrandMark />
            <Typography noWrap sx={{ fontWeight: 700, fontSize: '1.05rem' }}>
              Weather-Aware Truck Routing
            </Typography>
          </Box>

          <Stack direction="row" spacing={0.5} sx={{ display: { xs: 'none', md: 'flex' } }}>
            {NAV_LINKS.map((link) => (
              <Button
                key={link.href}
                href={link.href}
                sx={{ color: 'rgba(255, 255, 255, 0.82)', '&:hover': { color: 'common.white' } }}
              >
                {link.label}
              </Button>
            ))}
          </Stack>

          <Button
            color="secondary"
            component={RouterLink}
            to={PATHS.planner}
            variant="contained"
            endIcon={<ArrowForwardIcon />}
            sx={{
              px: 2.5,
              flexShrink: 0,
            }}
          >
            Open planner
          </Button>
        </Toolbar>
      </Container>
    </AppBar>
  );
}
