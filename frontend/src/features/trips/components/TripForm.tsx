import { zodResolver } from '@hookform/resolvers/zod';
import PlaceIcon from '@mui/icons-material/Place';
import RouteIcon from '@mui/icons-material/Route';
import TripOriginIcon from '@mui/icons-material/TripOrigin';
import {
  Box,
  Button,
  FormControl,
  FormHelperText,
  FormLabel,
  InputAdornment,
  Stack,
  TextField,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from '@mui/material';
import { useEffect } from 'react';
import { Controller, useForm, type FieldPath } from 'react-hook-form';

import type { CheckpointIntervalMiles, TripPlanRequest } from '../../../types/api';
import { CHECKPOINT_INTERVAL_OPTIONS, MAX_LOAD_LB } from '../constants';
import {
  getDefaultTripFormValues,
  toTripFormValues,
  toTripPlanRequest,
  tripFormSchema,
  type TripFormValues,
} from '../schema';

interface TripFormProps {
  onSubmit: (request: TripPlanRequest) => void;
  isSubmitting: boolean;
  savedRequest: TripPlanRequest | null;
}

const LOAD_STEP_LB = 500;

export function TripForm({ onSubmit, isSubmitting, savedRequest }: TripFormProps) {
  const {
    register,
    control,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<TripFormValues>({
    resolver: zodResolver(tripFormSchema),
    defaultValues: getDefaultTripFormValues(),
    mode: 'onTouched',
  });

  useEffect(() => {
    if (savedRequest) reset(toTripFormValues(savedRequest));
  }, [savedRequest, reset]);

  // MUI TextField forwards `ref` to its wrapper; React Hook Form needs the <input>.
  const field = (name: FieldPath<TripFormValues>, options?: Parameters<typeof register>[1]) => {
    const { ref, ...rest } = register(name, options);
    return { ...rest, inputRef: ref };
  };

  return (
    <Box
      component="form"
      noValidate
      onSubmit={handleSubmit((values) => onSubmit(toTripPlanRequest(values)))}
    >
      <Stack spacing={2}>
        <Typography variant="h6" component="h2">
          Plan a trip
        </Typography>

        <TextField
          label="Origin"
          placeholder="e.g. Dallas, TX"
          {...field('origin')}
          error={Boolean(errors.origin)}
          helperText={errors.origin?.message}
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <TripOriginIcon fontSize="small" color="primary" />
                </InputAdornment>
              ),
            },
          }}
        />

        <TextField
          label="Destination"
          placeholder="e.g. Denver, CO"
          {...field('destination')}
          error={Boolean(errors.destination)}
          helperText={errors.destination?.message}
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <PlaceIcon fontSize="small" color="error" />
                </InputAdornment>
              ),
            },
          }}
        />

        <TextField
          label="Departure (UTC)"
          type="datetime-local"
          {...field('departureAt')}
          error={Boolean(errors.departureAt)}
          helperText={errors.departureAt?.message ?? 'All times are in UTC'}
          slotProps={{ inputLabel: { shrink: true } }}
        />

        <TextField
          label="Load weight"
          type="number"
          {...field('loadLb', { valueAsNumber: true })}
          error={Boolean(errors.loadLb)}
          helperText={errors.loadLb?.message ?? 'Cargo weight. Heavy loads raise wind risk.'}
          slotProps={{
            input: { endAdornment: <InputAdornment position="end">lb</InputAdornment> },
            htmlInput: { min: 0, max: MAX_LOAD_LB, step: LOAD_STEP_LB, inputMode: 'numeric' },
          }}
        />

        <Controller
          name="intervalMiles"
          control={control}
          render={({ field: intervalField }) => (
            <FormControl>
              <FormLabel sx={{ mb: 0.75, fontSize: 14 }}>Checkpoint interval</FormLabel>
              <ToggleButtonGroup
                exclusive
                fullWidth
                size="small"
                color="primary"
                value={intervalField.value}
                onChange={(_, value: CheckpointIntervalMiles | null) => {
                  if (value !== null) intervalField.onChange(value);
                }}
              >
                {CHECKPOINT_INTERVAL_OPTIONS.map((miles) => (
                  <ToggleButton key={miles} value={miles}>
                    {miles} mi
                  </ToggleButton>
                ))}
              </ToggleButtonGroup>
              <FormHelperText>
                Weather is checked at the truck&apos;s ETA at each checkpoint.
              </FormHelperText>
            </FormControl>
          )}
        />

        <Button
          type="submit"
          variant="contained"
          color="secondary"
          size="large"
          loading={isSubmitting}
          loadingPosition="start"
          startIcon={<RouteIcon />}
        >
          Find Routes
        </Button>
      </Stack>
    </Box>
  );
}
