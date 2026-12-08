import { Paper, Slider, Stack, Typography } from '@mui/material';

import { formatDateTime } from '../../../utils/format';
import { FORECAST_HOURS_MAX } from '../heatmap';

interface ForecastSliderProps {
  hour: number;
  onChange: (hour: number) => void;
  /** Time of hour 0 (the trip's departure). Null before a trip is planned. */
  startTime: Date | null;
  hasData: boolean;
}

const MS_PER_HOUR = 3_600_000;
const MARK_EVERY_HOURS = 6;
const MARKS = Array.from({ length: FORECAST_HOURS_MAX / MARK_EVERY_HOURS + 1 }, (_, i) => ({
  value: i * MARK_EVERY_HOURS,
  label: `${i * MARK_EVERY_HOURS}h`,
}));

export function ForecastSlider({ hour, onChange, startTime, hasData }: ForecastSliderProps) {
  const selectedTime = startTime ? new Date(startTime.getTime() + hour * MS_PER_HOUR) : null;

  return (
    <Paper elevation={3} sx={{ px: 3, pt: 1.5, pb: 0.5 }}>
      <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'baseline' }}>
        <Typography variant="subtitle2">Weather forecast</Typography>
        <Typography variant="body2" color="text.secondary">
          +{hour}h{selectedTime && ` · ${formatDateTime(selectedTime)}`}
        </Typography>
      </Stack>
      <Slider
        aria-label="Forecast hour"
        value={hour}
        min={0}
        max={FORECAST_HOURS_MAX}
        step={1}
        marks={MARKS}
        valueLabelDisplay="auto"
        valueLabelFormat={(value) => `+${value}h`}
        onChange={(_, value) => onChange(value as number)}
      />
      {!hasData && (
        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1 }}>
          The corridor weather heatmap will appear here once a trip is planned.
        </Typography>
      )}
    </Paper>
  );
}
