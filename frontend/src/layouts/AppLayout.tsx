import MenuIcon from '@mui/icons-material/Menu';
import {
  AppBar,
  Box,
  Drawer,
  IconButton,
  Toolbar,
  Typography,
  useMediaQuery,
  useTheme,
} from '@mui/material';
import { useState, type ReactNode } from 'react';
import { Link as RouterLink } from 'react-router';

import { ApiStatusChip } from '../components/ApiStatusChip';
import { BrandMark } from '../components/BrandMark';
import { PATHS } from '../paths';
import { SIDEBAR_WIDTH } from '../theme';

interface AppLayoutProps {
  sidebar: ReactNode;
  children: ReactNode;
}

export function AppLayout({ sidebar, children }: AppLayoutProps) {
  const theme = useTheme();
  const isDesktop = useMediaQuery(theme.breakpoints.up('md'));
  const [mobileOpen, setMobileOpen] = useState(false);

  const sidebarContent = (
    <>
      <Toolbar />
      <Box sx={{ p: 2.5, overflowY: 'auto', flex: 1 }}>{sidebar}</Box>
    </>
  );

  return (
    <Box sx={{ display: 'flex', height: '100vh', overflow: 'hidden' }}>
      <AppBar position="fixed" elevation={0} sx={{ zIndex: (t) => t.zIndex.drawer + 1 }}>
        <Toolbar sx={{ gap: 1 }}>
          {!isDesktop && (
            <IconButton
              color="inherit"
              edge="start"
              aria-label="Open trip panel"
              onClick={() => setMobileOpen((open) => !open)}
              sx={{ mr: 1 }}
            >
              <MenuIcon />
            </IconButton>
          )}
          <Box
            component={RouterLink}
            to={PATHS.home}
            aria-label="Weather-Aware Truck Routing home"
            sx={{ display: 'flex', alignItems: 'center', gap: 1.25, flexGrow: 1, minWidth: 0, mr: 1, color: 'inherit', textDecoration: 'none' }}
          >
            <BrandMark />
            <Typography component="h1" noWrap sx={{ fontWeight: 700, fontSize: '1.05rem' }}>
              Weather-Aware Truck Routing
            </Typography>
          </Box>
          <ApiStatusChip />
        </Toolbar>
      </AppBar>

      <Drawer
        variant={isDesktop ? 'permanent' : 'temporary'}
        open={isDesktop || mobileOpen}
        onClose={() => setMobileOpen(false)}
        ModalProps={{ keepMounted: true }}
        sx={{
          width: { md: SIDEBAR_WIDTH },
          flexShrink: 0,
          '& .MuiDrawer-paper': {
            width: { xs: '100%', sm: SIDEBAR_WIDTH },
            boxSizing: 'border-box',
            display: 'flex',
            flexDirection: 'column',
          },
        }}
      >
        {sidebarContent}
      </Drawer>

      <Box component="main" sx={{ flexGrow: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
        <Toolbar />
        <Box sx={{ position: 'relative', flex: 1, minHeight: 0 }}>{children}</Box>
      </Box>
    </Box>
  );
}
