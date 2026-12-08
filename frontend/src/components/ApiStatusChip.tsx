import CircleIcon from '@mui/icons-material/Circle';
import { Chip, Tooltip } from '@mui/material';

import { useApiHealth, type ApiHealthStatus } from '../hooks/useApiHealth';

const STATUS_META: Record<
  ApiHealthStatus,
  { label: string; color: 'default' | 'success' | 'warning' | 'error'; hint: string }
> = {
  checking: { label: 'Checking API…', color: 'default', hint: 'Contacting the backend' },
  online: { label: 'API online', color: 'success', hint: 'Backend and database reachable' },
  degraded: { label: 'API degraded', color: 'warning', hint: 'Backend up, database unreachable' },
  offline: { label: 'API offline', color: 'error', hint: 'Backend unreachable' },
};

export function ApiStatusChip() {
  const status = useApiHealth();
  const meta = STATUS_META[status];

  return (
    <Tooltip title={meta.hint}>
      <Chip
        size="small"
        color={meta.color}
        icon={<CircleIcon sx={{ fontSize: '10px !important' }} />}
        label={meta.label}
        sx={{ bgcolor: status === 'checking' ? 'rgba(255,255,255,0.85)' : undefined }}
      />
    </Tooltip>
  );
}
