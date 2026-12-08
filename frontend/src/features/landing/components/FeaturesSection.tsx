import AltRouteIcon from '@mui/icons-material/AltRoute';
import ScaleIcon from '@mui/icons-material/Scale';
import ScheduleIcon from '@mui/icons-material/Schedule';
import ThermostatIcon from '@mui/icons-material/Thermostat';
import { Box, Container, Paper, Typography } from '@mui/material';
import type { ReactNode } from 'react';

import { SECTION_IDS } from '../styles';
import { SectionHeading } from './SectionHeading';

interface Feature {
  icon: ReactNode;
  title: string;
  description: string;
  gradient: string;
}

const FEATURES: Feature[] = [
  {
    icon: <AltRouteIcon />,
    title: 'Three routes, side by side',
    description:
      'Up to three alternative routes between your origin and destination, compared on distance, drive time and weather exposure.',
    gradient: 'linear-gradient(135deg, #0e7490, #22d3ee)',
  },
  {
    icon: <ScheduleIcon />,
    title: 'Weather at arrival time',
    description:
      'Checkpoints every 10, 25 or 50 miles. Each one is checked against the forecast for the hour your truck actually gets there, not the hour you leave.',
    gradient: 'linear-gradient(135deg, #f97316, #fbbf24)',
  },
  {
    icon: <ScaleIcon />,
    title: 'Load-aware risk',
    description:
      'Heavy trailers are more exposed to strong crosswinds, so wind risk is raised when the load you are hauling crosses set weights.',
    gradient: 'linear-gradient(135deg, #7c3aed, #c084fc)',
  },
  {
    icon: <ThermostatIcon />,
    title: '48-hour forecast heatmap',
    description:
      'Scrub through the next 48 hours on the map to see how conditions along each route shift before you commit to a departure time.',
    gradient: 'linear-gradient(135deg, #be123c, #fb7185)',
  },
];

export function FeaturesSection() {
  return (
    <Box component="section" id={SECTION_IDS.features} sx={{ py: { xs: 10, md: 14 }, bgcolor: 'background.default' }}>
      <Container maxWidth="lg">
        <SectionHeading
          eyebrow="What it does"
          title="Route planning that looks at the sky"
          subtitle="Fastest isn't always safest. The planner weighs the weather along every mile so dispatchers and drivers can make the call with confidence."
        />
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', lg: 'repeat(4, 1fr)' },
            gap: 3,
          }}
        >
          {FEATURES.map((feature) => (
            <Paper
              key={feature.title}
              variant="outlined"
              sx={{
                p: 3.5,
                borderRadius: 4,
                height: '100%',
                transition: 'transform 200ms ease, box-shadow 200ms ease',
                '&:hover': { transform: 'translateY(-4px)', boxShadow: '0 18px 40px rgba(6, 42, 58, 0.12)' },
                '@media (prefers-reduced-motion: reduce)': { transition: 'none', '&:hover': { transform: 'none' } },
              }}
            >
              <Box
                sx={{
                  width: 52,
                  height: 52,
                  borderRadius: 3,
                  display: 'grid',
                  placeItems: 'center',
                  color: 'common.white',
                  background: feature.gradient,
                  mb: 2.5,
                }}
              >
                {feature.icon}
              </Box>
              <Typography component="h3" sx={{ fontWeight: 700, fontSize: '1.15rem', mb: 1 }}>
                {feature.title}
              </Typography>
              <Typography sx={{ color: 'text.secondary', lineHeight: 1.65 }}>{feature.description}</Typography>
            </Paper>
          ))}
        </Box>
      </Container>
    </Box>
  );
}
