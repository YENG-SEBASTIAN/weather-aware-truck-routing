# Weather-Aware Truck Routing

A web app that helps truck drivers pick the **safest route**, based on the **weather along the way**, the **weight of the load** and the **travel time**. Built for the Spotter AI Full-Stack Developer assessment.

**Live app:** <https://weather-route-risk.onrender.com>

You enter where you're going, when you leave and how heavy the load is. The app finds up to three routes, works out when the truck reaches each point along them, checks the forecast for that moment, scores the risk and recommends a route. Everything is shown on a map, with a weather heatmap you can play through the next 48 hours.

---

## Quick start

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
git clone https://github.com/YENG-SEBASTIAN/weather-aware-truck-routing.git
cd weather-aware-truck-routing
cp .env.example .env
```

Open `.env` and set:
- `DJANGO_SECRET_KEY`: any long random string. Generate one with `python3 -c "import secrets; print(secrets.token_urlsafe(50))"`.
- `MAPBOX_ACCESS_TOKEN` and `VITE_MAPBOX_ACCESS_TOKEN`: your Mapbox tokens, from <https://account.mapbox.com/access-tokens/>.

Then start it:

```bash
docker compose up --build
```

| Open | What you get |
|---|---|
| <http://localhost:8080> | The landing page |
| <http://localhost:8080/planner> | The trip planner |
| <http://localhost:8000/api/v1/health/> | API health check |
| <http://localhost:8000/admin/> | Django admin |

Stop it with `docker compose down`. Add `-v` to also delete the database.

---

## Running the tests

The tests need no Docker, database or API keys.

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements/development.txt
DJANGO_DEBUG=True DJANGO_SECRET_KEY=test DATABASE_URL=sqlite:///test.sqlite3 pytest   # 342 tests
ruff check .

cd ../frontend
npm ci
npm run typecheck
npm run lint
```

The tests cover every risk threshold and load rule, the route ranking, checkpoint times, the weather and routing clients, the heatmap, input validation and the health check.

---

## How it works

1. **Check the input:** places, departure time, load weight and checkpoint spacing.
2. **Find the places** on the map with Mapbox.
3. **Get up to three routes** from Mapbox.
4. **Place a checkpoint** every 10, 25 or 50 miles and work out when the truck gets there.
5. **Get the forecast** for each checkpoint at that time, from Open-Meteo.
6. **Score the risk** at each checkpoint.
7. **Rank the routes** and explain the choice.
8. **Save the plan** and show it on the map.

Arrival times follow the real speed of each stretch of road, so slow sections push later checkpoints later.

---

## Risk rules

| Condition | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind (mph) | under 25 | 25–34 | 35–44 | 45–54 | 55 or more |
| Rain (in/hr) | under 0.10 | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | over 1.00 |
| Snow (in/hr) | under 0.5 | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | over 3.0 |

**Values on a boundary:**
- A value at the start of a band belongs to that band. So 25 mph is Moderate, and 0.25 in/hr of rain is High.
- Exactly 1.00 in/hr of rain, or exactly 3.0 in/hr of snow, is still Severe. No Travel starts above those values.

**Load rules (wind only):**
- 45–54 mph with **more than 30,000 lb** becomes **No Travel**.
- 35–44 mph with **more than 40,000 lb** becomes **Severe**.
- The load can only raise the risk, never lower it.

A checkpoint's level is the **worst** of its wind, rain and snow levels.

**Choosing a route.** Routes are compared in this order. Each step only matters when the routes are tied on all the steps before it:
1. Fewest **No Travel** miles
2. Fewest **Severe** miles
3. Fewest **High** miles
4. Lowest **average risk**
5. Shortest **travel time**

All thresholds live in one file: [`backend/apps/risk/rules.py`](backend/apps/risk/rules.py).

---

## Technology

| Part | Tools |
|---|---|
| Frontend | React, TypeScript, Vite, Material UI, Mapbox GL |
| Backend | Django, Django REST Framework |
| Data | PostgreSQL for saved plans, Redis for cached forecasts |
| Outside services | Mapbox for places and routes, Open-Meteo for weather (free, no key) |
| Running it | Docker Compose locally, Render in production |

---

## API

| Method | Path | What it does |
|---|---|---|
| `GET` | `/api/v1/health/` | Checks the API and database |
| `POST` | `/api/v1/trips/plans/` | Plans a trip and saves it |
| `GET` | `/api/v1/trips/plans/{id}/` | Returns a saved plan |
| `GET` | `/api/v1/trips/plans/{id}/heatmap/` | Returns the 48-hour weather heatmap for a plan |

Example request:

```bash
DEPARTURE=$(python3 -c "import datetime as d; print((d.datetime.now(d.timezone.utc) + d.timedelta(hours=2)).isoformat())")
curl -X POST http://localhost:8000/api/v1/trips/plans/ \
  -H "Content-Type: application/json" \
  -d "{\"origin\":\"Dallas, TX\",\"destination\":\"Denver, CO\",\"departure_at\":\"$DEPARTURE\",\"load_lb\":42000,\"interval_miles\":25}"
```

The departure must be within the next 16 days. Load can be 0–100,000 lb, and the checkpoint spacing is 10, 25 or 50 miles. Every error comes back in the same shape: `{"error": {"code", "message", "details"}}`. The full response format is in [`frontend/src/types/api.ts`](frontend/src/types/api.ts).

---

## Configuration

All settings are environment variables, listed in [`.env.example`](.env.example).

| Variable | What it's for |
|---|---|
| `DJANGO_SECRET_KEY` | Required. Django's secret key. |
| `MAPBOX_ACCESS_TOKEN` | Server-side Mapbox token, for places and routes |
| `VITE_MAPBOX_ACCESS_TOKEN` | Public Mapbox token (`pk.…`), for the map in the browser |
| `VITE_API_BASE_URL` | The API address the frontend calls |
| `DATABASE_URL` or `DATABASE_*` | The database connection |
| `REDIS_URL` | The forecast cache. If empty, each process uses memory instead. |
| `DJANGO_ALLOWED_HOSTS`, `DJANGO_CORS_ALLOWED_ORIGINS` | The addresses the app is served from |

Only `VITE_*` values reach the browser, so never put a secret in one.

---

## Deploying

The app is deployed on Render with [`render.yaml`](render.yaml), which creates the API, the website, the database and the cache in one go.

1. In Render, choose **New → Blueprint** and pick this repository.
2. Paste the two Mapbox tokens when asked.
3. Click **Apply**.

Render's free plan puts the API to sleep after 15 minutes without visitors, so the first visit after that takes about a minute.

To run it on your own server instead, use `docker compose up -d --build` behind an HTTPS proxy.

---

## Design decisions

- **Load weight affects risk, not the route.** Mapbox has no truck-specific roads, so the load only changes the risk score.
- **Up to three routes.** If Mapbox returns fewer, the app tries detours on both sides and picks the ones that are quick but follow different roads from the routes already chosen. It shows fewer rather than a bad one.
- **Weather at arrival time.** Each checkpoint uses the forecast for when the truck gets there, not when it leaves.
- **No Travel ranks first.** The brief doesn't rank it, but a route with any No Travel miles should never be recommended.
- **Rain includes thunderstorms.** Rain risk adds Open-Meteo's showers to its rain, so downpours aren't missed.
- **Gusts are shown but not scored.** The brief only mentions wind, so the score uses steady wind speed.
- **One colour per route.** Route lines have their own colours, and risk is shown on the checkpoint dots, so overlapping routes stay easy to tell apart.
- **The heatmap is a grid of coloured squares.** Each square is scored with the same rules as the checkpoints, so the colours mean the same thing.
- **The slider is instant.** All 48 hours load at once, so moving the slider never waits for the network.
- **The truck moves with the slider.** A dot shows where the truck will be at the chosen hour.
- **Plans can be shared.** Every plan has its own link, and reopening it costs no new API calls.
- **Weather calls are kept low.** Nearby checkpoints share one forecast, and forecasts are cached for an hour.
- **All times are in UTC**, so everyone sees the same times wherever they are.
- **Ferries aren't flagged yet.** Routes can include ferries where they're the only link, but the app doesn't warn about them.

---

## Project structure

```text
backend/
  config/       Django settings and URLs
  apps/
    common/     health check, error format
    trips/      trip plans and the API endpoints
    routing/    Mapbox routes and checkpoints
    weather/    Open-Meteo forecasts and caching
    risk/       risk rules and route ranking
  tests/        backend tests
frontend/
  src/
    features/   landing page, trip form, routes, weather, risk
    components/ shared UI and the map
    services/   API calls
docker-compose.yml   runs the full app locally
render.yaml          deploys the app to Render
.env.example         settings template
```
