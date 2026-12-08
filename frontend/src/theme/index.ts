import { createTheme } from '@mui/material/styles';

import { BRAND_COLORS } from './brand';

export const SIDEBAR_WIDTH = 400;

export const theme = createTheme({
  palette: {
    mode: 'light',
    primary: { main: BRAND_COLORS.navy, contrastText: '#ffffff' },
    secondary: { main: BRAND_COLORS.amber, dark: BRAND_COLORS.amberDark, contrastText: BRAND_COLORS.navyDeep },
    background: { default: '#f4f6f8', paper: '#ffffff' },
  },
  shape: { borderRadius: 10 },
  typography: {
    fontFamily:
      '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
    h6: { fontWeight: 600 },
    button: { textTransform: 'none', fontWeight: 600 },
  },
  components: {
    MuiButton: { defaultProps: { disableElevation: true } },
    MuiCard: { defaultProps: { variant: 'outlined' } },
    MuiTextField: { defaultProps: { fullWidth: true, size: 'small' } },
  },
});
