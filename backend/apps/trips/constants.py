from datetime import timedelta

# Checkpoint sampling intervals allowed by the assessment brief.
CHECKPOINT_INTERVAL_MILES: tuple[int, ...] = (10, 25, 50)
DEFAULT_CHECKPOINT_INTERVAL_MILES = 25

# Cargo weight sanity bound. The US federal GROSS limit is 80,000 lb, so cargo
# above 100,000 lb is certainly a typo rather than a real load.
MAX_LOAD_LB = 100_000

# Open-Meteo forecasts up to 16 days ahead; later departures can't be scored.
MAX_DEPARTURE_AHEAD = timedelta(days=16)
# Tolerates clock skew and the time spent filling in a form that defaulted to "now".
DEPARTURE_PAST_TOLERANCE = timedelta(minutes=15)

MAX_LOCATION_LENGTH = 200
