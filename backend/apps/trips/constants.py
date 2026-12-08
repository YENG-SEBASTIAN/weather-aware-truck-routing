from datetime import timedelta

CHECKPOINT_INTERVAL_MILES: tuple[int, ...] = (10, 25, 50)
DEFAULT_CHECKPOINT_INTERVAL_MILES = 25

# Sanity bound; the US federal gross limit is 80,000 lb.
MAX_LOAD_LB = 100_000

# Open-Meteo forecast horizon.
MAX_DEPARTURE_AHEAD = timedelta(days=16)
# Allows for clock skew and time spent filling in the form.
DEPARTURE_PAST_TOLERANCE = timedelta(minutes=15)

MAX_LOCATION_LENGTH = 200
