import { Box, Container, Typography } from '@mui/material';

import { BRAND_COLORS } from '../../../theme/brand';
import { SECTION_IDS } from '../styles';
import { SectionHeading } from './SectionHeading';

const STEPS = [
  {
    title: 'Enter your trip',
    description: 'Origin, destination, departure time in UTC, load weight and how often to check the weather.',
  },
  {
    title: 'We find the routes',
    description: 'Up to three driving routes are generated and split into checkpoints along the way.',
  },
  {
    title: 'Forecast every checkpoint',
    description: 'Each checkpoint gets an ETA, and the forecast for that exact hour is scored for wind, rain and snow.',
  },
  {
    title: 'Get a recommendation',
    description: 'Routes are ranked by risk first and time last, and the safest option is highlighted on the map.',
  },
];

export function HowItWorksSection() {
  return (
    <Box
      component="section"
      id={SECTION_IDS.howItWorks}
      sx={{ py: { xs: 10, md: 14 }, bgcolor: BRAND_COLORS.navy, color: 'common.white' }}
    >
      <Container maxWidth="lg">
        <SectionHeading
          light
          eyebrow="How it works"
          title="From address to recommendation in four steps"
          subtitle="No guesswork: every recommendation can be traced back to the forecast at a specific mile and hour."
        />
        <Box
          component="ol"
          sx={{
            listStyle: 'none',
            p: 0,
            m: 0,
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', md: 'repeat(4, 1fr)' },
            gap: { xs: 4, md: 3 },
          }}
        >
          {STEPS.map((step, index) => (
            <Box component="li" key={step.title} sx={{ position: 'relative' }}>
              <Box
                sx={{
                  width: 56,
                  height: 56,
                  borderRadius: '50%',
                  display: 'grid',
                  placeItems: 'center',
                  fontWeight: 800,
                  fontSize: '1.3rem',
                  color: '#04202d',
                  bgcolor: BRAND_COLORS.amber,
                  boxShadow: '0 0 0 8px rgba(251, 191, 36, 0.15)',
                  mb: 3,
                }}
              >
                {index + 1}
              </Box>
              <Typography component="h3" sx={{ fontWeight: 700, fontSize: '1.2rem', mb: 1 }}>
                {step.title}
              </Typography>
              <Typography sx={{ color: 'rgba(255, 255, 255, 0.78)', lineHeight: 1.65 }}>
                {step.description}
              </Typography>
            </Box>
          ))}
        </Box>
      </Container>
    </Box>
  );
}
