import { lazy, Suspense } from 'react';
import { Route, Routes } from 'react-router';

import { PageLoader } from './components/PageLoader';
import { LandingPage } from './pages/LandingPage';
import { NotFoundPage } from './pages/NotFoundPage';
import { PATHS } from './paths';

const DashboardPage = lazy(() =>
  import('./pages/DashboardPage').then((module) => ({ default: module.DashboardPage })),
);

export default function App() {
  const dashboard = (
    <Suspense fallback={<PageLoader />}>
      <DashboardPage />
    </Suspense>
  );

  return (
    <Routes>
      <Route path={PATHS.home} element={<LandingPage />} />
      <Route path={PATHS.planner} element={dashboard} />
      <Route path={PATHS.savedPlan} element={dashboard} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
