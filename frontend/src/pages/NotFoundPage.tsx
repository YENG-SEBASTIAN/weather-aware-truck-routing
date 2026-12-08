import { Box, Button, Typography } from '@mui/material';
import { Link } from 'react-router';

import { PATHS } from '../paths';

export function NotFoundPage() {
  return (
    <Box sx={{ minHeight: '100vh', display: 'grid', placeItems: 'center', textAlign: 'center', p: 3 }}>
      <Box>
        <Typography variant="h4" gutterBottom>
          Page not found
        </Typography>
        <Typography color="text.secondary" sx={{ mb: 3 }}>
          The page you are looking for does not exist.
        </Typography>
        <Button component={Link} to={PATHS.home} variant="contained">
          Back to home
        </Button>
      </Box>
    </Box>
  );
}
