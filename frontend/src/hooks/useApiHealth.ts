import { useEffect, useState } from 'react';

import { getHealth } from '../services/healthService';

export type ApiHealthStatus = 'checking' | 'online' | 'degraded' | 'offline';

const POLL_INTERVAL_MS = 30_000;

/** Polls GET /health/ so the UI can show whether the backend (and its database) is reachable. */
export function useApiHealth(): ApiHealthStatus {
  const [status, setStatus] = useState<ApiHealthStatus>('checking');

  useEffect(() => {
    let controller: AbortController | null = null;

    const check = async () => {
      controller?.abort();
      const current = new AbortController();
      controller = current;
      try {
        const health = await getHealth(current.signal);
        setStatus(health.status === 'ok' ? 'online' : 'degraded');
      } catch {
        if (!current.signal.aborted) setStatus('offline');
      }
    };

    void check();
    const intervalId = window.setInterval(check, POLL_INTERVAL_MS);
    return () => {
      window.clearInterval(intervalId);
      controller?.abort();
    };
  }, []);

  return status;
}
