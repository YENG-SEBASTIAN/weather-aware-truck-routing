import { Box, GlobalStyles } from '@mui/material';

import { CallToActionSection } from '../features/landing/components/CallToActionSection';
import { FeaturesSection } from '../features/landing/components/FeaturesSection';
import { HeroSection } from '../features/landing/components/HeroSection';
import { HowItWorksSection } from '../features/landing/components/HowItWorksSection';
import { LandingFooter } from '../features/landing/components/LandingFooter';
import { LandingNavBar } from '../features/landing/components/LandingNavBar';
import { RiskModelSection } from '../features/landing/components/RiskModelSection';
import { NAV_HEIGHT } from '../features/landing/styles';

export function LandingPage() {
  return (
    <>
      <GlobalStyles
        styles={{
          html: { scrollBehavior: 'smooth' },
          '@media (prefers-reduced-motion: reduce)': { html: { scrollBehavior: 'auto' } },
          'section[id]': { scrollMarginTop: NAV_HEIGHT },
        }}
      />
      <LandingNavBar />
      <Box component="main">
        <HeroSection />
        <FeaturesSection />
        <HowItWorksSection />
        <RiskModelSection />
        <CallToActionSection />
      </Box>
      <LandingFooter />
    </>
  );
}
