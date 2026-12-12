from datetime import UTC, datetime, timedelta
from typing import Any

from apps.risk.assessment import assess_conditions
from apps.routing.corridor import corridor_grid
from apps.weather.forecast import ceil_hour, conditions_at, floor_hour, grid_cell, hourly_for_cells
from apps.weather.open_meteo import OpenMeteoClient, forecast_horizon

HEATMAP_HOURS = 48
GRID_SPACING_KM = 25.0
CORRIDOR_HALF_WIDTH_KM = 50.0
# Each cell is one Open-Meteo call; the free tier allows 600 a minute.
MAX_GRID_POINTS = 200
CELL_DEGREES_DECIMALS = 6
HOUR = timedelta(hours=1)


def build_heatmap(
    result: dict[str, Any],
    departure_at: datetime,
    load_lb: int,
    client: OpenMeteoClient,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Risk score (0–4, or None past the forecast range) per corridor cell for hours 0–48."""
    lines = [route["geometry"] for route in result.get("routes", [])]
    grid = corridor_grid(lines, GRID_SPACING_KM, CORRIDOR_HALF_WIDTH_KM, MAX_GRID_POINTS)
    times = [departure_at + HOUR * hour for hour in range(HEATMAP_HOURS + 1)]
    now = now or datetime.now(UTC)
    horizon = forecast_horizon(now)
    in_range = [moment for moment in times if ceil_hour(moment) <= horizon]

    frames: list[list[int | None]] = [[None] * len(grid.points) for _ in times]
    if in_range and grid.points:
        cells = [grid_cell(point) for point in grid.points]
        hourly = hourly_for_cells(
            client,
            list(dict.fromkeys(cells)),
            floor_hour(in_range[0]),
            ceil_hour(in_range[-1]),
            now,
        )
        for hour, moment in enumerate(times):
            if ceil_hour(moment) > horizon:
                continue
            for index, cell in enumerate(cells):
                weather = conditions_at(hourly[cell], moment)
                if weather is not None:
                    frames[hour][index] = int(
                        assess_conditions(
                            wind_mph=weather.wind_mph,
                            rain_in_per_hr=weather.rain_in_per_hr,
                            snow_in_per_hr=weather.snow_in_per_hr,
                            load_lb=load_lb,
                        ).level
                    )

    return {
        "start": departure_at.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "hours": HEATMAP_HOURS,
        "cell_degrees": round(grid.cell_degrees, CELL_DEGREES_DECIMALS),
        "points": [[point.lon, point.lat] for point in grid.points],
        "frames": frames,
    }
