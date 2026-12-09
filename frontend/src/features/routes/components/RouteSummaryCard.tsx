import StarIcon from '@mui/icons-material/Star';
import { Box, Card, CardActionArea, CardContent, Chip, Stack, Typography } from '@mui/material';

import type { RouteOption } from '../../../types/api';
import { formatDuration, formatMiles } from '../../../utils/format';
import { RISK_LEVEL_META } from '../../risk/riskLevels';

interface RouteSummaryCardProps {
  route: RouteOption;
  label: string;
  color: string;
  isRecommended: boolean;
  isSelected: boolean;
  onSelect: (routeId: string) => void;
}

function Stat({ label, value, color }: { label: string; value: string; color?: string }) {
  return (
    <Box>
      <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
        {label}
      </Typography>
      <Typography variant="body2" sx={{ fontWeight: 600, color }}>
        {value}
      </Typography>
    </Box>
  );
}

export function RouteSummaryCard({
  route,
  label,
  color,
  isRecommended,
  isSelected,
  onSelect,
}: RouteSummaryCardProps) {
  const { summary } = route;

  return (
    <Card
      sx={{
        borderColor: isSelected ? color : undefined,
        borderWidth: isSelected ? 2 : 1,
      }}
    >
      <CardActionArea onClick={() => onSelect(route.id)} aria-pressed={isSelected}>
        <CardContent>
          <Stack
            direction="row"
            sx={{ justifyContent: 'space-between', alignItems: 'center', mb: 1.5 }}
          >
            <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
              <Box
                aria-hidden
                sx={{ width: 22, height: 6, borderRadius: 3, bgcolor: color, flexShrink: 0 }}
              />
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                {label}
              </Typography>
            </Stack>
            {isRecommended && (
              <Chip icon={<StarIcon />} label="Recommended" color="secondary" size="small" />
            )}
          </Stack>
          <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 1.5 }}>
            <Stat label="Distance" value={formatMiles(route.distance_miles)} />
            <Stat label="Travel time" value={formatDuration(route.duration_seconds)} />
            <Stat label="Avg risk" value={`${summary.average_risk.toFixed(2)} / 4`} />
            <Stat
              label="Severe miles"
              value={formatMiles(summary.severe_miles)}
              color={summary.severe_miles > 0 ? RISK_LEVEL_META.severe.color : undefined}
            />
            <Stat
              label="High miles"
              value={formatMiles(summary.high_miles)}
              color={summary.high_miles > 0 ? RISK_LEVEL_META.high.color : undefined}
            />
            {summary.no_travel_miles > 0 && (
              <Stat
                label="No Travel miles"
                value={formatMiles(summary.no_travel_miles)}
                color={RISK_LEVEL_META.no_travel.color}
              />
            )}
          </Box>
        </CardContent>
      </CardActionArea>
    </Card>
  );
}
