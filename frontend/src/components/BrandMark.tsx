import LocalShippingIcon from '@mui/icons-material/LocalShipping';
import { Box } from '@mui/material';

export function BrandMark({ size = 36 }: { size?: number }) {
  return (
    <Box
      aria-hidden
      sx={{
        width: size,
        height: size,
        borderRadius: 2,
        display: 'grid',
        placeItems: 'center',
        bgcolor: 'secondary.main',
        color: 'secondary.contrastText',
        flexShrink: 0,
      }}
    >
      <LocalShippingIcon sx={{ fontSize: size * 0.56 }} />
    </Box>
  );
}
