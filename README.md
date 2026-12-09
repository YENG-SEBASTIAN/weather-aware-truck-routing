# Weather-Aware Truck Routing

A full-stack web app that helps truck drivers choose the **safest route** by combining **weather along the route**, **cargo weight** and **travel time**. Built for the Spotter AI Full-Stack Developer assessment.

The driver enters an origin, a destination, a departure time, the load weight and a checkpoint interval (10 / 25 / 50 miles). The app fetches up to three alternative routes and estimates when the truck reaches each checkpoint. It checks the forecast **for that moment**, scores the risk with the assessment's weather and load rules, and recommends a route. Everything is shown on an interactive map with a 0–48 hour forecast slider.

> **Status:** feature-complete: routes, checkpoints, forecasts at each ETA, risk scoring, the recommendation, shareable saved plans and the 0–48 h corridor heatmap. See [Project status](#project-status).

---

## Quick start

**Prerequisite:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) (or Docker Engine with Compose v2).

```bash
git clone https://github.com/YENG-SEBASTIAN/weather-aware-truck-routing.git
cd weather-aware-truck-routing

cp .env.example .env
python3 -c "import secrets; print(secrets.token_urlsafe(50))"   # paste into DJANGO_SECRET_KEY in .env

docker compose up --build
```

This starts the **production stack**: gunicorn, nginx, PostgreSQL and Redis. When all four containers are healthy, open:

| URL | What |
|---|---|
| <http://localhost:8080> | Landing page: what the app does, how it works, the risk model |
| <http://localhost:8080/planner> | Trip planner (also reachable from **Open planner** in the nav bar) |
| <http://localhost:8000/api/v1/health/> | API health check: `{"status":"ok","database":"ok"}` |
| <http://localhost:8000/admin/> | Django admin |

**What you should see:** a landing page that explains the app, with a nav bar linking to the planner. The planner shows a green **API online** badge (the browser reaching the API), the trip form, the route comparison panel, the risk legend and the forecast slider.
- **Map:** add a Mapbox token (see [Configuration](#configuration)) to display it.
- **Find Routes:** plans the trip (about 1–4 s) and shows up to three route cards with the recommendation, while the map draws the recommended route and its checkpoints coloured by risk.

```bash
docker compose down      # stop (data is kept)
docker compose down -v   # stop and delete the database volume
```

---

## Tests and code quality

The tests need no Docker, database server or API keys: they run on SQLite with fake Mapbox and Open-Meteo responses.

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

The backend tests cover every risk threshold boundary, the load rules (including a check that load can never *lower* risk), each route-ranking tie-break, checkpoint placement and ETAs (including a slow middle section), the Mapbox client and its three-route fallback against Mapbox-shaped responses, the forecast hour chosen for each ETA, the Open-Meteo client (units checked, showers counted as rain), the forecast range and the cache, the corridor grid (coverage, cap, antimeridian) and the heatmap endpoint (load rules, forecast range, saved after the first build, retry after a weather failure), trip input validation, and the health endpoint with the database up and down.

---

## Technology

| Layer | Stack | Why |
|---|---|---|
| Frontend | React 19, TypeScript (strict), Vite | Required by the brief (React); strict types catch mismatches with the API |
| UI | Material UI | One consistent component and styling system |
| Forms | React Hook Form + Zod | Instant validation that mirrors the backend's limits |
| Map | Mapbox GL JS | WebGL map with GeoJSON line, circle and fill layers |
| HTTP | Axios | One client that converts every failure into a typed `ApiError` |
| Backend | Django 5.2, Django REST Framework | Required by the brief (Django) |
| Config | django-environ, one `config/settings.py` | Dev and prod differ only by environment variables |
| Database | PostgreSQL 16 | Stores trip plans |
| Cache | Redis 7 | Forecast cache shared by all gunicorn workers; each Open-Meteo location costs an API call |
| External APIs | Mapbox (geocoding, directions), Open-Meteo (forecasts) | Open-Meteo is free and needs no key |
| Serving | gunicorn, WhiteNoise, nginx | Production app server, compressed static files, SPA hosting |
| Infra | Docker multi-stage builds, Docker Compose | One command for each environment |

---

## How it works

```
 Driver input                 Backend pipeline (POST /api/v1/trips/plans/)
 ─────────────                ─────────────────────────────────────────────────────────
 origin, destination   ──►  1. Validate input                                  ✅ done
 departure time             2. Geocode origin/destination (Mapbox)             ✅ done
 load weight (lb)           3. Fetch up to 3 routes + per-segment timings      ✅ done
 interval (10/25/50 mi)     4. Place checkpoints every N miles, compute ETAs   ✅ done
                            5. Forecast at each checkpoint's ETA (Open-Meteo)  ✅ done
                            6. Classify risk per checkpoint (+ load rules)     ✅ done
                            7. Route metrics + ranking → recommendation        ✅ done
                            8. Save the plan, return routes to the map         ✅ done
```

**Accurate ETAs:** each checkpoint's arrival time comes from the routing provider's **per-segment durations**, not distance divided by average speed. Slow stretches such as cities and mountains push later checkpoints later, and the forecast is looked up for that exact time.

## Risk rules and recommendation

All thresholds live in **one module**, [`backend/apps/risk/rules.py`](backend/apps/risk/rules.py). No view, serializer or frontend file contains a threshold value.

| Condition | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind (mph) | < 25 | 25–34 | 35–44 | 45–54 | ≥ 55 |
| Rain (in/hr) | < 0.10 | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | > 1.00 |
| Snow (in/hr) | < 0.5 | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | > 3.0 |

**Load rules:** 45–54 mph with **> 30,000 lb** becomes No Travel, and 35–44 mph with **> 40,000 lb** becomes Severe. ≥ 55 mph is No Travel for any load.

**Boundary convention.** The brief's ranges overlap at their endpoints (0.25 in/hr is in both Moderate and High), and wind uses whole-number ranges that leave gaps (34.5 mph fits neither). We resolve this **without changing any published number**:
- A band's **lower bound is inclusive**, so 0.25 in/hr is High and 35.0 mph is High.
- Where the brief writes No Travel as strictly **greater than** (rain > 1.00, snow > 3.0), exactly 1.00 in/hr stays Severe.
- Load thresholds are strict: exactly 30,000 lb does not trigger the 45–54 mph rule.
- A checkpoint's level is the **worst** of wind (after load rules), rain and snow.

**Ranking:** fewest Severe miles, then fewest High miles, then lowest distance-weighted average risk, then shortest travel time. The brief never ranks **No Travel**, so it is compared **first**: a route with any No Travel miles never beats one without. Rounding (0.1 mi, 0.01 risk) stops floating-point noise from deciding a winner.

---

## Architecture

```
React + MUI (nginx in production)              Django REST API /api/v1/ (gunicorn)
┌───────────────────────────────┐   Axios      ┌──────────────────────────────────────────┐
│ TripForm (RHF + Zod)          │  ─────────►  │ common   health, error format, BaseModel │
│ RouteComparison cards         │    JSON      │ trips    validation, TripPlan, endpoint  │
│ MapView (Mapbox GL, lazy)     │              │ routing  Mapbox client, checkpoints/ETAs │
│ ForecastSlider (0–48 h)       │              │ weather  Open-Meteo client, hour-at-ETA  │
└───────────────────────────────┘              │ risk     rules, assessment, ranking      │
                                               └────────────────────┬─────────────────────┘
                                                                    │
                                                          PostgreSQL + Redis
```

- **Views handle HTTP only.** Serializers validate input, and business logic lives in plain modules that can be tested without HTTP.
- **`risk/` has no dependencies.** It takes raw numbers (mph, in/hr, lb), so it can be tested completely in isolation.
- **One error format** for every endpoint: `{"error": {"code", "message", "details"}}`.
- **The frontend never classifies weather.** It only displays the risk levels the API returns.
- **The map loads in its own chunk** because mapbox-gl is large. Without a token or WebGL support, the map area shows a "Map unavailable" message instead of breaking the page.

## API

| Method | Path | Status |
|---|---|---|
| `GET` | `/api/v1/health/` | ✅ `200 {"status":"ok","database":"ok"}`, or `503` when the database is down |
| `POST` | `/api/v1/trips/plans/` | ✅ `201` with the full plan (routes, checkpoints, weather, risk, recommendation, warnings), saved |
| `GET` | `/api/v1/trips/plans/{id}/` | ✅ a saved plan, or `404` |
| `GET` | `/api/v1/trips/plans/{id}/heatmap/` | ✅ corridor grid and 49 hourly risk frames; built on first request, then saved with the plan |

```bash
DEPARTURE=$(python3 -c "import datetime as d; print((d.datetime.now(d.timezone.utc) + d.timedelta(hours=2)).isoformat())")
curl -X POST http://localhost:8000/api/v1/trips/plans/ \
  -H "Content-Type: application/json" \
  -d "{\"origin\":\"Dallas, TX\",\"destination\":\"Denver, CO\",\"departure_at\":\"$DEPARTURE\",\"load_lb\":42000,\"interval_miles\":25}"
```

The response has the matched places (`origin.label`, `destination.label`), `recommended_route_id`, a plain-language `recommendation_reason`, `warnings`, and per route: a simplified `geometry`, distance, duration, arrival time, miles per risk level and every checkpoint with its ETA, weather, `risk_level` and the factors that caused it. Checkpoints past the 16-day forecast range have `weather: null` and `risk_level: null`. The full contract is [`frontend/src/types/api.ts`](frontend/src/types/api.ts).

The heatmap response is `{start, hours: 48, cell_degrees, points: [[lon, lat]], frames}`, where `frames[hour][point]` is a risk score 0–4 (Low → No Travel) for `start + hour`, or `null` past the forecast range. A cell is `cell_degrees` tall and `cell_degrees / cos(lat)` wide, so cells are about square on the ground. A typical response is ~30 KB.

Errors: `400 validation_error`, `400 location_not_found`, `400 route_not_found` (the message names what each place matched), `502 external_service_error` (Mapbox or Open-Meteo failed), `503 service_not_configured` (no Mapbox token).

Validation rules: non-empty and different locations; departure no more than 15 minutes in the past and within 16 days (the forecast range); load 0–100,000 lb; interval 10, 25 or 50. An invalid request returns:

```json
{"error": {"code": "validation_error", "message": "The request contains invalid fields.",
           "details": {"load_lb": ["Ensure this value is greater than or equal to 0."]}}}
```

---

## Configuration

Both Compose files read `.env`. Every variable is listed in [`.env.example`](.env.example).

| Variable | Notes |
|---|---|
| `DJANGO_SECRET_KEY` | **Required** for `docker-compose.yml`. The backend refuses to start in production with a placeholder. |
| `DJANGO_ALLOWED_HOSTS`, `DJANGO_CORS_ALLOWED_ORIGINS`, `DJANGO_CSRF_TRUSTED_ORIGINS` | Hostnames and origins of your deployment |
| `DJANGO_SECURE_COOKIES`, `DJANGO_SECURE_SSL_REDIRECT`, `DJANGO_SECURE_HSTS_SECONDS` | HTTPS hardening. Leave off for local http; turn on behind TLS. |
| `DATABASE_*` or `DATABASE_URL` | `DATABASE_URL` (provided by most hosts) overrides the individual parts |
| `REDIS_URL` | Forecast cache. Compose sets it to its `redis` service. When empty, each process uses an in-memory cache. |
| `MAPBOX_ACCESS_TOKEN` | Server-side token for geocoding and directions |
| `VITE_MAPBOX_ACCESS_TOKEN` | **Public** `pk.*` token for the map, URL-restricted to your domains |
| `VITE_API_BASE_URL` | API URL baked into the frontend build |
| `GUNICORN_WORKERS`, `BACKEND_PORT`, `FRONTEND_PORT` | Production server sizing and host ports |

**Mapbox tokens:** create them at <https://account.mapbox.com/access-tokens/>. Only `VITE_*` values reach the browser. Never put the secret key, database credentials or the server token in a `VITE_*` variable. `.env` is git-ignored.

---

## Docker setup

| File | Purpose |
|---|---|
| `docker-compose.yml` | **Production**: gunicorn + nginx + Postgres + Redis, health checks, restart policies, migrations on start |
| `backend/Dockerfile` | Production image: installs gunicorn, collects static files at build time and runs as a non-root user. |
| `frontend/Dockerfile` | Multi-stage: builds the static bundle and serves it from nginx with SPA fallback, gzip and long-lived caching for hashed assets. |
| `backend/entrypoint.sh` | Runs `migrate` when `DJANGO_MIGRATE_ON_START=true`, then starts the server |

**Production behaviour, verified locally:** `DEBUG` off, JSON-only API, admin static files served by WhiteNoise (hashed, gzipped, cached for a year), gunicorn workers, nginx SPA routing, CORS limited to configured origins, all containers healthy.

## Deploying

**On a single server (VM):** copy the repo, fill in `.env` for your domain, then run:

```bash
docker compose up -d --build
```

Put a TLS-terminating reverse proxy in front (Caddy, Traefik, nginx or a cloud load balancer). Then set `DJANGO_SECURE_COOKIES=True`, `DJANGO_SECURE_SSL_REDIRECT=True` and a non-zero `DJANGO_SECURE_HSTS_SECONDS`. `python manage.py check --deploy` then has no warnings left to report.

**On Render:** [`render.yaml`](render.yaml) is a Render Blueprint that creates the whole stack: the API from `backend/Dockerfile`, the React app as a static site, PostgreSQL 16 and a Key Value (Redis) cache.

1. In the Render dashboard, choose **New → Blueprint** and select this repository.
2. When asked, paste `MAPBOX_ACCESS_TOKEN` (server token) and `VITE_MAPBOX_ACCESS_TOKEN` (public `pk.*` token). The Django secret key is generated for you.
3. Apply. The API runs its migrations on start. The app is then at `https://weather-truck-routing.onrender.com`.

Render gives each service a hostname from its name, with a suffix added if the name is taken. If either hostname differs from the one in `render.yaml`, update `DJANGO_CORS_ALLOWED_ORIGINS` and `DJANGO_CSRF_TRUSTED_ORIGINS` on the API and `VITE_API_BASE_URL` on the static site, then redeploy both. `ALLOWED_HOSTS` picks up the API's hostname automatically from `RENDER_EXTERNAL_HOSTNAME`. If the public Mapbox token is URL-restricted, add the static site's URL to it.

Everything uses Render's free plans. A free API service sleeps after 15 minutes without traffic and takes about a minute to wake, and a free database expires after 30 days. For a demo that has to respond instantly, move the API to a paid instance and the database to a paid plan.

**On another container platform** (Railway, Fly.io, ECS, …): build `backend/Dockerfile`, which listens on `$PORT` (default 8000) and accepts `DATABASE_URL`, and set `DJANGO_MIGRATE_ON_START=true` for a single instance or run `python manage.py migrate` as a release command. Build the frontend with `npm run build` and `VITE_API_BASE_URL=https://your-api/api/v1`, then serve `frontend/dist/` from any static host with a fallback to `index.html`.

---

## Project status

| Area | State |
|---|---|
| Docker (dev and prod), settings, health check, error format | ✅ Done |
| Risk engine: thresholds, load rules, checkpoint scoring, ranking | ✅ Done, fully tested |
| Trip input validation (backend and frontend) | ✅ Done |
| Dashboard shell: form, comparison states, map, slider, API status | ✅ Done |
| Mapbox geocoding and directions, three-route fallback, checkpoints with ETAs | ✅ Done, tested |
| Open-Meteo forecasts matched to ETAs, with grid-cell merging and a 1 h cache | ✅ Done, tested |
| Planning pipeline, recommendation reason, warnings, saved plans | ✅ Done, tested |
| Map: a distinct colour per route, checkpoint popups with weather and cause, saved-plan links | ✅ Done |
| Corridor weather heatmap: 49 hourly frames, slider and play/pause, truck position | ✅ Done, tested |
| Hosted deployment and demo video | ⏳ Not started |

## Design decisions

- **Mapbox has no truck profile.** Load weight changes risk scoring, not the roads chosen. Because the routing client returns plain route objects, a truck-aware provider (HERE, TomTom) would only need a new client.
- **Always aiming for three routes.** Mapbox often returns only one or two. The backend then requests routes through via-points offset to each side of the primary route's midpoint (15%, then 8% of the straight-line distance). It drops candidates that are more than 1.5× longer or slower, mostly share the same road, or drive out to the via-point and back. When no good third road exists (Seattle → Portland, for example), it returns fewer routes rather than a bad one.
- **Worldwide.** Geocoding searches every country and returns the matched place name, because geocoding is fuzzy and the driver should see what their text resolved to. No result language is forced: that breaks matching of local names ("München" matched a Swiss town). Mapbox caps a driving route at about 10,000 km, and a trip over that gets its own error message. Units stay imperial (mph, inches) everywhere, because the risk rules are written in them.
- **Ferries are included but not flagged.** Mapbox's driving profile uses ferries where they're the only link (Reykjavik → Oslo, for example) and counts their time in the ETA. Detecting them reliably needs turn-by-turn steps, which made Mapbox responses 2–8× larger, so the UI doesn't warn about them yet.
- **One colour per route, risk on the dots.** Each route line has its own colour (blue, fuchsia, cyan), matched on its card and kept out of the green-to-red risk palette. Risk is shown by the checkpoint dots. Colouring the lines by risk would make overlapping routes hard to tell apart.
- **Shareable plans.** Every plan gets its own URL (`/plan/<id>`). Opening it reloads the saved result, with the weather as forecast at planning time, and costs no Mapbox or Open-Meteo calls.
- **The heatmap is a grid of coloured cells, not a blurred heatmap.** Mapbox's `heatmap` layer is density-based: overlapping points add up and look riskier, and Low (score 0) disappears. Instead the backend lays a regular grid over a band around all routes (25 km cells, ±50 km), scores each cell with the same rules and load weight as the checkpoints, and the map draws each cell in its exact risk colour. Low is kept faint so real risk stands out.
- **The heatmap budget is capped.** Each cell is one Open-Meteo call, so a corridor is capped at 200 cells; longer trips get proportionally larger cells (Seattle → Miami uses ~175 km cells). A new plan costs its checkpoint cells plus at most 200 heatmap cells; a reopened plan costs nothing, because the heatmap is saved with the plan. On the free tier (600 calls a minute) that leaves room for about one new plan a minute; a rate-limited heatmap shows a Retry button. It is fetched after the routes, so the routes appear first.
- **The slider never touches the network or rebuilds map data.** All 49 hours arrive at once as properties on each cell (`h0`…`h48`), so moving the slider only swaps the layer's colour expression. The sidebar is memoised so it doesn't re-render per hour. Measured while scrubbing hour by hour: ~7 ms of main-thread work per step and no long tasks (> 50 ms), even with software WebGL.
- **The truck moves with the slider.** A dark dot shows where the truck is on the selected route at the chosen hour (from the checkpoint ETAs), so you can see which weather it actually drives into.
- **No Travel ranks first.** The brief doesn't place it, and a route with No Travel miles should never be recommended over one without.
- **Forecast hour per ETA.** Wind uses the nearest forecast hour, since it's an instantaneous value. Rain, snow and gusts use the hour containing the ETA, since Open-Meteo reports them as totals or maxima over the preceding hour.
- **Rain includes showers.** Open-Meteo reports large-scale `rain` and convective `showers` (thunderstorms) separately. Rain risk uses their sum, so a downpour isn't missed.
- **Units are checked on every response.** Open-Meteo returns mph and inches as requested; any other unit is rejected instead of silently skewing risk scores.
- **Forecast calls are economical.** Each location costs one Open-Meteo call (free tier: 600 a minute, 10,000 a day). Checkpoints are merged into ~5 km grid cells, mostly where routes overlap. Only checkpoints inside the 16-day forecast range are fetched, and forecasts are cached per cell for an hour in Redis, so repeating a plan costs no calls. If Redis is unreachable, plans still work and fetch directly. Checkpoints past the range are marked as having no forecast.
- **All times are UTC**, both the departure input and every displayed time, matching the backend. Everyone sees the same values whatever their time zone.
- **Imperial units straight from Open-Meteo** (mph, inches), so the risk rules need no unit conversion.
- **The route line is simplified for the map** (Douglas–Peucker, ~50 m tolerance): Lisbon → Moscow drops from ~51,000 to ~3,300 points per route. Checkpoints and ETAs use the full-detail geometry.
- **The recommendation explains itself** by naming the first ranking rule that separates the winner from the runner-up, e.g. "No route has No Travel weather. Route B is recommended: it has 0 mi of Severe weather (Route A: 35 mi, Route C: 12 mi). It takes 25m longer than the fastest route (Route A)."
- **One settings file** driven by environment variables, instead of per-environment settings modules.

## Repository structure

```text
├── backend/
│   ├── config/            settings.py (single file), urls.py, wsgi.py, asgi.py
│   ├── apps/
│   │   ├── common/        health check, error handler, BaseModel (UUID id + timestamps)
│   │   ├── trips/         TripPlan model, request validation, plan endpoint
│   │   ├── routing/       Mapbox client, three-route fallback, checkpoints with ETAs
│   │   ├── weather/       Open-Meteo client, forecast hour per ETA, grid cells, cache
│   │   └── risk/          rules.py, assessment.py, ranking.py
│   ├── tests/             pytest suite
│   ├── requirements/      base / development / production
│   ├── Dockerfile
│   └── entrypoint.sh
├── frontend/
│   ├── src/
│   │   ├── features/      landing, trips, routes, weather, risk
│   │   ├── components/    shared UI, map/MapView
│   │   ├── services/      Axios client, API calls
│   │   ├── layouts/ pages/ hooks/ theme/ types/ utils/
│   ├── nginx.conf
│   └── Dockerfile
├── docker-compose.yml      production stack
└── .env.example
```
