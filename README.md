# Weather-Aware Truck Routing

A full-stack web app that helps a truck driver pick the **safest route** by weighing **weather along the route, cargo weight and travel time**. Built for the Spotter AI Full-Stack Developer assessment.

The driver enters an origin, a destination, a departure time, the load weight and a checkpoint interval (10 / 25 / 50 mi). The app fetches up to three alternative routes and estimates when the truck reaches each checkpoint. It checks the forecast **at that time**, scores risk using the assessment's weather and load rules, and recommends a route. Everything is shown on a map with a 0–48 h weather forecast slider.

> **Project status: foundation stage.** See [Implemented vs planned](#implemented-vs-planned) for exactly what works today.

---

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, TypeScript (strict), Vite, Material UI, React Router, Axios, React Hook Form + Zod, Mapbox GL JS |
| Backend | Python 3.12, Django 5.2, Django REST Framework, django-environ, django-cors-headers, Requests |
| Database | PostgreSQL 16 |
| External APIs | Mapbox (geocoding, directions, map tiles), Open-Meteo (hourly forecasts, no key) |
| Infrastructure | Docker, Docker Compose |
| Quality | pytest + pytest-django, Ruff, ESLint, `tsc` |

---

## Architecture overview

```
Browser (React + MUI)                      Django REST API  /api/v1/
┌─────────────────────────────┐            ┌──────────────────────────────────────┐
│ TripForm (RHF + Zod)        │  Axios     │ common   health check, error format  │
│ RouteComparison cards       │ ─────────► │ trips    request validation, plans   │
│ MapView (Mapbox GL JS)      │   JSON     │ routing  Mapbox geocode/directions,  │
│ ForecastSlider (0–48 h)     │            │          checkpoints + ETAs          │
└─────────────────────────────┘            │ weather  Open-Meteo, forecast-at-ETA │
                                           │ risk     thresholds, load rules,     │
                                           │          route metrics, ranking      │
                                           └──────────────┬───────────────────────┘
                                                          │
                                                     PostgreSQL
```

**Backend principles**
- Views handle HTTP only. Serializers validate input. Business logic lives in plain service modules (`rules.py`, `ranking.py`, `checkpoints.py`, …) that can be tested without HTTP.
- **All risk thresholds live in one module:** [`backend/apps/risk/rules.py`](backend/apps/risk/rules.py). Nothing else (views, serializers, the frontend) contains a threshold value.
- One settings file, [`backend/config/settings.py`](backend/config/settings.py). Development and production differ only through environment variables.
- Every error response has the same shape: `{"error": {"code", "message", "details"}}`.

**Frontend principles**
- Folders are organised by feature (`features/trips`, `routes`, `weather`, `risk`). API calls go through `services/`, and API types live in `types/api.ts`.
- MUI is the only component and styling system. The theme is in `src/theme/`.
- The map is lazy-loaded in its own chunk because mapbox-gl is large.

More detail: [docs/](docs/README.md), including the [risk rules](docs/02-risk-and-recommendation-rules.md) and the [decisions log](docs/05-decisions-log.md).

---

## Risk rules (summary)

Thresholds come from the assessment brief. The brief's ranges overlap at their endpoints (rain 0.25 in/hr appears in both Moderate and High), and wind uses whole-number ranges that leave gaps (34.5 mph fits neither). We use one consistent convention **without changing any published number**:

- A band's **lower bound is inclusive**, so 0.25 in/hr is High and 35.0 mph is High.
- The brief writes No Travel as **strictly greater than** for rain (> 1.00) and snow (> 3.0), so exactly 1.00 in/hr stays Severe. Wind No Travel is **≥ 55 mph**.
- Load rules use strict comparisons: 45–54 mph with **> 30,000 lb** gives No Travel, and 35–44 mph with **> 40,000 lb** gives Severe. Load rules only ever raise risk.
- A checkpoint's level is the worst of wind (after load rules), rain and snow.
- Routes are ranked by: fewest Severe miles, then fewest High miles, then lowest distance-weighted average risk, then shortest travel time. **Documented addition:** No Travel miles are compared first, because the brief doesn't rank them ([D3](docs/05-decisions-log.md#d3)).

Full tables and test cases: [docs/02-risk-and-recommendation-rules.md](docs/02-risk-and-recommendation-rules.md).

---

## Repository structure

```text
weather-aware-truck-routing/
├── backend/
│   ├── config/                 settings.py (single file), urls.py, asgi.py, wsgi.py
│   ├── apps/
│   │   ├── common/             health view, exception handler, base model, units
│   │   ├── trips/              TripPlan model, request serializer, plan endpoint, services
│   │   ├── routing/            Mapbox client, route/checkpoint types, checkpoint generation
│   │   ├── weather/            Open-Meteo client, forecast-at-ETA matching
│   │   └── risk/               rules.py (thresholds), assessment.py, ranking.py
│   ├── requirements/           base.txt, development.txt, production.txt
│   ├── tests/                  pytest suite
│   ├── pyproject.toml          pytest + ruff config
│   ├── Dockerfile
│   └── manage.py
├── frontend/
│   ├── src/
│   │   ├── components/         EmptyState, ApiStatusChip, map/MapView
│   │   ├── features/           trips/ routes/ weather/ risk/
│   │   ├── hooks/              useApiHealth
│   │   ├── layouts/            AppLayout (AppBar + Drawer + main)
│   │   ├── pages/              DashboardPage, NotFoundPage
│   │   ├── services/           apiClient (Axios), tripService, healthService
│   │   ├── theme/              MUI theme
│   │   ├── types/              API contract types
│   │   └── utils/              env, formatting
│   ├── Dockerfile
│   └── package.json
├── docs/                       brief, risk rules, architecture, plan, decisions
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Prerequisites

- **Docker Desktop** (or Docker Engine) with Compose v2: `docker compose version`
- Optional, to run the frontend outside Docker: Node.js 24+ and npm
- A **Mapbox account** for routing and the map (free tier). The app starts without one, but routing and the map stay disabled.

---

## Environment setup

```bash
cp .env.example .env
```

Then edit `.env`:

| Variable | Required | Notes |
|---|---|---|
| `DJANGO_SECRET_KEY` | yes | Generate: `python3 -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DATABASE_PASSWORD` | yes | Any strong value. Used to initialise the Postgres container. |
| `DATABASE_NAME`, `DATABASE_USER` | yes | Defaults in `.env.example` are fine |
| `MAPBOX_ACCESS_TOKEN` | for routing | **Server-side** token for Geocoding + Directions |
| `VITE_MAPBOX_ACCESS_TOKEN` | for the map | **Public** `pk.*` token, URL-restricted to your frontend domains |
| `OPEN_METEO_BASE_URL` | no | Defaults to `https://api.open-meteo.com/v1`. No key needed. |
| `VITE_API_BASE_URL` | no | Defaults to `http://localhost:8000/api/v1` |

**Getting Mapbox tokens:** sign in at <https://account.mapbox.com/access-tokens/>. Use the default public token (or create one) for `VITE_MAPBOX_ACCESS_TOKEN`, and add URL restrictions for production. For `MAPBOX_ACCESS_TOKEN`, use a separate token that isn't URL-restricted, because it is called from the server.

**Security:** only `VITE_*` variables reach the browser, and Compose passes only those to the frontend container. Never put the Django secret key, database credentials or the server Mapbox token in a `VITE_*` variable. `.env` is git-ignored.

---

## Running the application (Docker)

```bash
docker compose up --build        # first run, or after dependency changes
docker compose up -d             # later runs, in the background
docker compose logs -f backend   # follow logs for one service
docker compose down              # stop and remove containers (data is kept)
```

| URL | What |
|---|---|
| <http://localhost:5173> | Frontend (Vite dev server) |
| <http://localhost:8000/api/v1/health/> | Backend health check (`{"status":"ok","database":"ok"}`) |
| <http://localhost:8000/admin/> | Django admin (create a user with `docker compose exec backend python manage.py createsuperuser`) |

**How the services start:**
- `db` (Postgres 16) stores data in the named volume `postgres_data` and has a `pg_isready` health check.
- `backend` waits until `db` is **healthy**, runs migrations, then starts Django's dev server. It has its own health check against `/api/v1/health/`.
- `frontend` runs the Vite dev server on port 5173.
- Both `./backend` and `./frontend` are bind-mounted, so code changes hot-reload. If file changes are not picked up on your host, set `VITE_USE_POLLING=true` for the frontend.

**Data persistence:** `docker compose down` keeps the database. `docker compose down -v` **deletes the volume and all data**.

---

## Running tests and checks

```bash
# Backend (runs against the Compose Postgres; the stack must be up)
docker compose exec backend pytest
docker compose exec backend ruff check .

# Frontend
docker compose exec frontend npm run typecheck
docker compose exec frontend npm run lint
```

Backend tests cover: the health endpoint (healthy and database-down), trip input validation (serializer and endpoint), every boundary in the risk thresholds, the load rules (including a check that load rules never lower risk), and route ranking (each tie-break, floating-point noise, No Travel ordering).

---

## External API configuration

| Provider | Used for | Key | Notes |
|---|---|---|---|
| Mapbox Geocoding v6 | Origin/destination to coordinates | `MAPBOX_ACCESS_TOKEN` | Called from the backend only |
| Mapbox Directions v5 | Up to 3 routes (`alternatives=true`), per-segment `duration`/`distance` annotations for ETAs | `MAPBOX_ACCESS_TOKEN` | **No truck profile:** load weight affects risk scoring, not the road network ([D8](docs/05-decisions-log.md#d8)) |
| Mapbox GL JS | Map rendering | `VITE_MAPBOX_ACCESS_TOKEN` | Public token |
| Open-Meteo | Hourly wind, gusts, rain, snowfall in mph and inches | none | Imperial units requested from the API, so our code does no unit conversion |

When `MAPBOX_ACCESS_TOKEN` is missing, routing endpoints will return `503 service_not_configured`. When `VITE_MAPBOX_ACCESS_TOKEN` is missing, the map area shows a "Map unavailable" message instead of failing.

---

## Implemented vs planned

**Implemented and tested**
- Docker Compose dev environment: Postgres health check and persistent volume, backend waits for the database, hot reload for backend and frontend
- `GET /api/v1/health/`: checks the database connection and returns 503 when it's down
- `POST /api/v1/trips/plans/`: validates the request (locations, departure within the 16-day forecast range, load 0–100,000 lb, interval 10/25/50), then returns **501 Not Implemented**, because the planning pipeline isn't built yet
- Risk engine: thresholds, boundary convention, load rules, checkpoint assessment, route metrics, ranking (`apps/risk`)
- Standard error format, CORS, `TripPlan` model and admin
- Frontend shell: AppBar, responsive Drawer, trip form with Zod validation, route-comparison empty/loading/error states, Mapbox map (sources and layers for routes, checkpoints and heatmap), 0–48 h forecast slider, live API status indicator

**Prepared (interfaces only, not implemented)**
- `routing/mapbox.py`: geocoding and directions calls
- `routing/checkpoints.py`: checkpoint generation and ETA calculation
- `weather/open_meteo.py`, `weather/forecast.py`: forecast fetching and choosing the forecast hour for an ETA
- `trips/services.plan_trip`: the pipeline connecting the steps above
- Corridor heatmap endpoint and data. The slider and map layer are in place, but no data reaches them yet.

---

## Planned milestones

| # | Milestone | Main work |
|---|---|---|
| 1 | Routing | Mapbox geocoding and directions, normalising up to 3 routes, checkpoint generation with ETAs from cumulative segment durations |
| 2 | Weather | Batched Open-Meteo requests, deduplicating and caching checkpoint locations, choosing the forecast hour for each ETA |
| 3 | Planning pipeline | `plan_trip` connecting routing, weather, risk and ranking; persisting `TripPlan`; final response serializer |
| 4 | Map and comparison UI | Routes coloured by risk, checkpoint popups (ETA and weather), syncing the selected card with the map |
| 5 | Corridor heatmap | Grid along the route corridor × 49 hourly frames in one response; the slider swaps frames on the client with no network request |
| 6 | Deploy and polish | Hosting, README screenshots, Loom walkthrough |

Detailed checklist: [docs/04-implementation-plan.md](docs/04-implementation-plan.md).

---

## Production deployment (how it differs)

The Compose setup is for **development only**. Django's `runserver` and Vite's dev server are not production servers. A production deployment would:

- **Backend:** build with `--build-arg REQUIREMENTS=production` and run `gunicorn config.wsgi:application --bind 0.0.0.0:8000` instead of `runserver`. Set `DJANGO_DEBUG=False`, real `DJANGO_ALLOWED_HOSTS` and `DJANGO_CORS_ALLOWED_ORIGINS`, and run `python manage.py migrate` as a release step. Settings already turn on secure cookies and proxy SSL handling when `DEBUG` is off. Admin static files need `collectstatic` plus a static file server (e.g. WhiteNoise or a CDN), which is not set up yet.
- **Frontend:** run `npm run build` and serve the static `frontend/dist/` folder from a CDN or static host (e.g. Vercel or Netlify), with `VITE_API_BASE_URL` pointing at the production API.
- **Database:** a managed PostgreSQL instance with backups, instead of a container.
- **Secrets:** stored in the hosting platform's environment settings, never in files. Use a URL-restricted public Mapbox token.

None of the production steps above have been run or verified yet.
