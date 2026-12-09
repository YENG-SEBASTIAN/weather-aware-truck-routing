import PauseIcon from '@mui/icons-material/Pause';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import {
  Button,
  IconButton,
  LinearProgress,
  Paper,
  Slider,
  Stack,
  Tooltip,
  Typography,
} from '@mui/material';
import { useEffect, useState } from 'react';

import { formatDateTime } from '../../../utils/format';
import { FORECAST_HOURS_MAX } from '../heatmap';
import type { TripHeatmapState } from '../hooks/useTripHeatmap';

interface ForecastSliderProps {
  hour: number;
  onChange: (hour: number) => void;
  startTime: Date | null;
  heatmap: TripHeatmapState;
  onRetry: () => void;
  hasForecast: boolean;
  truckCaption: string | null;
}

const MS_PER_HOUR = 3_600_000;
const MARK_EVERY_HOURS = 6;
const PLAY_STEP_MS = 600;
const MARKS = Array.from({ length: FORECAST_HOURS_MAX / MARK_EVERY_HOURS + 1 }, (_, i) => ({
  value: i * MARK_EVERY_HOURS,
  label: `${i * MARK_EVERY_HOURS}h`,
}));

type StatusLineProps = Pick<ForecastSliderProps, 'heatmap' | 'onRetry' | 'hasForecast' | 'truckCaption'>;

function StatusLine({ heatmap, onRetry, hasForecast, truckCaption }: StatusLineProps) {
  const caption = (text: string) => (
    <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
      {text}
    </Typography>
  );

  switch (heatmap.status) {
    case 'idle':
      return caption('The corridor weather heatmap will appear here once a trip is planned.');
    case 'loading':
      return (
        <Stack spacing={0.5}>
          <LinearProgress />
          {caption('Loading the forecast for the area around the routes…')}
        </Stack>
      );
    case 'error':
      return (
        <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
          <Typography variant="caption" color="error" sx={{ flex: 1 }}>
            Heatmap unavailable: {heatmap.error.message}
          </Typography>
          <Button size="small" onClick={onRetry}>
            Retry
          </Button>
        </Stack>
      );
    case 'success':
      if (!hasForecast) return caption('No forecast this far ahead: past the 16-day forecast range.');
      return caption(
        ['Cells show forecast risk around the routes at this hour.', truckCaption]
          .filter(Boolean)
          .join(' '),
      );
  }
}

export function ForecastSlider({
  hour,
  onChange,
  startTime,
  heatmap,
  onRetry,
  hasForecast,
  truckCaption,
}: ForecastSliderProps) {
  const [isPlaying, setIsPlaying] = useState(false);
  const canPlay = heatmap.status === 'success';
  const playing = isPlaying && canPlay && hour < FORECAST_HOURS_MAX;
  const selectedTime = startTime ? new Date(startTime.getTime() + hour * MS_PER_HOUR) : null;

  useEffect(() => {
    if (!playing) return;
    const timer = window.setTimeout(() => onChange(hour + 1), PLAY_STEP_MS);
    return () => window.clearTimeout(timer);
  }, [playing, hour, onChange]);

  const togglePlay = () => {
    if (!playing && hour >= FORECAST_HOURS_MAX) onChange(0);
    setIsPlaying(!playing);
  };

  return (
    <Paper elevation={3} sx={{ px: 2, pt: 1, pb: 1 }}>
      <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
        <Tooltip title={playing ? 'Pause' : 'Play the next 48 hours'}>
          <span>
            <IconButton
              aria-label={playing ? 'Pause forecast animation' : 'Play forecast animation'}
              onClick={togglePlay}
              disabled={!canPlay}
              size="small"
            >
              {playing ? <PauseIcon /> : <PlayArrowIcon />}
            </IconButton>
          </span>
        </Tooltip>
        <Typography variant="subtitle2" sx={{ flex: 1 }}>
          Weather forecast
        </Typography>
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
        onChange={(_, value) => {
          setIsPlaying(false);
          onChange(value as number);
        }}
        sx={{ mx: 1, width: 'auto', display: 'block' }}
      />
      <StatusLine
        heatmap={heatmap}
        onRetry={onRetry}
        hasForecast={hasForecast}
        truckCaption={truckCaption}
      />
    </Paper>
  );
}
