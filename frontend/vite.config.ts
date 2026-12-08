import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// Set VITE_USE_POLLING=true if file changes are not picked up inside Docker
// (some hosts don't propagate file-system events into bind mounts).
const usePolling = process.env.VITE_USE_POLLING === 'true';

export default defineConfig({
  plugins: [react()],
  server: {
    host: true, // listen on 0.0.0.0 so the Docker port mapping works
    port: 5173,
    strictPort: true,
    watch: usePolling ? { usePolling: true, interval: 300 } : undefined,
  },
});
