import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// Set VITE_USE_POLLING=true if Docker misses file changes.
const usePolling = process.env.VITE_USE_POLLING === 'true';

export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    strictPort: true,
    watch: usePolling ? { usePolling: true, interval: 300 } : undefined,
  },
});
