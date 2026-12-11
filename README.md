# TraMeOut

**TRAining MEtrics OUTdoor**: a self-hosted dashboard that downloads your outdoor activities (running, cycling, ski touring, climbing, ...), stores them in your own database and shows heart-rate zones, maps and weekly / monthly / four-monthly / yearly training reports.

![Weekly report](docs/images/weekly-report.png)

> **Status:** personal project, work in progress. It works end to end (download, storage, reports, login), but it has one shared password and no user accounts, so read [Security and privacy](#security-and-privacy) before putting it on the internet.

- [Features](#features)
- [How it fits together](#how-it-fits-together)
- [Quick start (Docker)](#quick-start-docker)
- [Using the app](#using-the-app)
- [Configuration](#configuration)
- [Databases: local, cloud, backups](#databases-local-cloud-backups)
- [Development without Docker](#development-without-docker)
- [Tests](#tests)
- [API overview](#api-overview)
- [Data model](#data-model)
- [Project structure](#project-structure)
- [Deploying to the cloud](#deploying-to-the-cloud)
- [Security and privacy](#security-and-privacy)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [License, credits and disclaimer](#license-credits-and-disclaimer)

## Features

- **Several athletes** in one installation, each with their own max heart rate and aerobic / anaerobic thresholds.
- **Download from Garmin Connect** (unofficial library): first the activity list, then the full recording of every activity that doesn't have one yet. Safe to stop and restart: it continues with what is missing.
- **A "fake" data source** that invents activities, so you can try the whole app **without a Garmin account**.
- **Activity page**: GPS track on a map (Leaflet + OpenStreetMap), time-series charts, editable name, sport and description.
- **Heart-rate zones** (z0 to z5) per activity, with thresholds that depend on the sport.
- **Reports** per week (Monday to Sunday), month, four-month period (quadrimester) and year: totals per sport, time in each zone, distance and elevation charts, pies by sport class.
- **Sport mapping you can edit**: Garmin's activity types are translated into your own short list of sports (`backend/app/sports.py`); the original Garmin type is always kept.
- **Login** with one shared password (signed tokens), and a health endpoint for hosting platforms.
- **Runs in Docker** with one command: PostgreSQL + API + web interface.

## How it fits together

```mermaid
flowchart LR
  B[Browser] -->|static files| F["frontend<br/>nginx, port 8080"]
  B -->|"JSON + login token"| A["backend<br/>FastAPI, port 8000"]
  A --> D[("PostgreSQL")]
  A -.->|sync| G[Garmin Connect]
```

| Part | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL (psycopg 3) |
| Frontend | React 19, Vite, React Router, Recharts, Leaflet |
| Packaging | Docker and Docker Compose |
| Data sources | Garmin Connect (`garminconnect`, unofficial) and a built-in fake provider |

Design rule worth knowing: **the raw recording is the source of truth.** Each activity's original recording is stored compressed; the time series shown in the charts are *derived* from it and can be rebuilt at any time (`python -m app.rebuild_details`), for example after fixing a parser.

## Quick start (Docker)

**You need:** Docker with the Compose plugin (`docker compose version` should work) and, for the one-time password setup, Python 3 (any version; standard library only) *or* just Docker (see the alternative below). The commands are for Linux, macOS and WSL (on macOS write `sed -i ''` instead of `sed -i`).

```bash
git clone https://github.com/<owner>/TraMeOut_v2.0.git
cd TraMeOut_v2.0

mkdir -p data                     # holds Garmin session tokens (and an optional old SQLite file)
cp .env.example .env              # your private settings; never commit this file
sed -i "s/change-me/$(openssl rand -hex 16)/g" .env   # random database password (replaces both occurrences)
```

Create the login secrets. The script asks for the shared password (at least 12 characters, typed twice) and prints two lines:

```bash
cd backend && python3 -m app.auth_setup && cd ..
```

Open `.env` and **replace the two empty lines** `APP_SECRET_KEY=` and `APP_PASSWORD_HASH=` with the lines the script printed.

<details>
<summary>No Python on your machine? Use Docker for this step</summary>

```bash
docker run --rm -it -v "$PWD/backend:/app" -w /app python:3.12-slim python -m app.auth_setup
```
</details>

Start everything:

```bash
docker compose up -d --build
docker compose ps                 # wait until backend shows "healthy"
```

Open **http://localhost:8080** and log in with the shared password.

To stop: `docker compose down`. Your data is kept in the Docker volume `pgdata`.
> **Never run `docker compose down -v`**: `-v` deletes the volume, i.e. the whole database.

## Using the app

### 1. Try it with fake data (no Garmin account)

1. Create an athlete (name, sex, birth date, max heart rate and the two thresholds).
2. On the home page choose **Fake (testing)** as the download source and start the sync for that athlete.
3. Open the athlete: activities, charts and reports are filled with invented data.

### 2. Connect a real Garmin account

Passwords never travel through the API or the browser. You log in once from a terminal; only a session token is stored (in `./data/garmin_tokens/athlete_<id>/`):

```bash
docker compose run --rm backend python -m app.garmin_login 1     # 1 = the athlete's id in the app
```

It asks for the Garmin email, password and, if enabled, the MFA code. Repeat only if the token expires. Then choose **Garmin** as the source and sync.

Notes on the sync:
- The first run downloads a lot (one recording per activity) and pauses between requests on purpose. If Garmin answers "slow down" (HTTP 429) the download stops cleanly; start it again later and it continues.
- Garmin may block or rate-limit logins coming from data-center IP addresses. If you host the app in the cloud, run the Garmin login and sync from your home network.
- Progress is kept in memory. A server restart loses the progress display but not data.

### 3. Reports

After a sync, recalculate the periodic reports from the athlete page (weekly, monthly, four-monthly, yearly). Weeks start on Monday and weeks without activity are shown as zeros so charts have no holes.

### 4. Customise the sports

1. Edit the list in `backend/app/sports.py` (your own vocabulary).
2. Edit `backend/app/providers/garmin_sports.py` to say which Garmin types belong to which sport.
3. Apply it to activities you already downloaded (shows what *would* change; add `--apply` to write):

```bash
docker compose run --rm backend python -m app.remap_sports
docker compose run --rm backend python -m app.remap_sports --apply
```

### Maintenance commands

| Command (run with `docker compose run --rm backend ...`) | What it does |
|---|---|
| `python -m app.garmin_login <athlete_id>` | One-time Garmin login |
| `python -m app.rebuild_details` | Rebuild charts' time series from the stored raw recordings (no Garmin needed) |
| `python -m app.remap_sports [--apply]` | Re-apply the sport mapping |
| `python -m app.seed` | Development only: fill the database with fake activities |
| `python -m app.auth_setup` | Generate login secrets (easier run on the host, see Quick start) |

## Configuration

Everything is configured with environment variables. For Docker Compose they live in `.env` (copied from `.env.example`).

| Variable | Required | Meaning |
|---|---|---|
| `POSTGRES_USER`, `POSTGRES_DB` | no (`tmo`) | Name of the user and database created in the local Postgres container |
| `POSTGRES_PASSWORD` | yes | Password of the local Postgres container |
| `DATABASE_URL` | yes | Where the backend finds its database: `postgresql+psycopg://USER:PASSWORD@HOST:5432/DB`. Locally the host is `db`. For a cloud database use its **direct** connection string, with the scheme changed to `postgresql+psycopg://`. |
| `APP_SECRET_KEY` | yes | Long random text used to sign login tokens (at least 32 characters). Changing it logs everybody out. |
| `APP_PASSWORD_HASH` | yes | Hash of the shared password. Create both secrets with `python3 -m app.auth_setup`. |
| `CORS_ORIGINS` | no | Addresses allowed to call the API, comma-separated. Compose sets `http://localhost:8080`; the default outside Compose is the Vite dev server `http://localhost:5173`. |
| `ENABLE_DOCS` | no | `1` serves the interactive API docs at `/docs`. Compose sets it for local use. Leave it off on a public server. |
| `GARMIN_TOKEN_DIR` | no | Where Garmin session tokens are stored (Compose: `/data/garmin_tokens`, i.e. `./data/garmin_tokens`) |
| `TOKEN_LIFETIME_HOURS` | no | How long a login lasts (default 168 = 7 days) |
| `VITE_API_URL` | build time | API address **baked into the frontend when it is built** (Compose build argument; default `http://localhost:8000`). Changing it requires rebuilding the frontend image. |
| `AUTH_DISABLED` | tests only | `1` switches the login off. Used by the automated tests. **Never set it on a reachable server.** |

The backend refuses to start if `APP_SECRET_KEY` or `APP_PASSWORD_HASH` is missing ("fail closed"), so a forgotten setting can't leave the API open.

## Databases: local, cloud, backups

PostgreSQL runs in its own container, with data in the named volume `pgdata`.

### Which database is the backend using?

```bash
docker compose exec backend python -c "from app.database import engine; print(engine.url.render_as_string(hide_password=True))"
```

The host is `db` for the local container, or something like `...neon.tech` for a cloud database. Check this before doing anything destructive.

### Using a cloud PostgreSQL (for example Neon)

Set `DATABASE_URL` in `.env` to the provider's **direct** (non-pooled) connection string, scheme `postgresql+psycopg://`, keeping `?sslmode=require`. Then `docker compose up -d`. The local `db` container still starts; it is simply unused.

Free tiers have size limits and may pause or sleep when idle; check your provider's current terms. Free plans often have no backups you control, so make your own (below).

### Switching between a cloud and a local database

Keep a second env file with the local `DATABASE_URL` (it is ignored by git) and pick one with a flag:

```bash
docker compose --env-file .env.local up -d    # LOCAL database (fast, for testing)
docker compose up -d                          # whatever .env points to (e.g. the cloud)
```

They are separate copies of the data: changes in one never reach the other.

### Backups

Local database:

```bash
docker compose exec -T db pg_dump -U tmo -Fc tmo > backup-$(date +%F).dump
```

Restore into the local database (stop the backend first so nothing holds the tables):

```bash
docker compose stop backend
docker compose exec -T db pg_restore --clean --if-exists --no-owner -U tmo -d tmo < backup-2026-01-01.dump
docker compose start backend
```

Cloud database: `pg_dump` must be **at least as new as the server**. Neon, for example, runs PostgreSQL 18 while the local container runs 17, so use a version 18 client. This one needs no installation (use the plain `postgresql://` form of the connection string, not `postgresql+psycopg://`):

```bash
docker run --rm postgres:18 pg_dump "postgresql://USER:PASSWORD@HOST/DB?sslmode=require" -Fc > cloud-backup-$(date +%F).dump
```

Dump files contain your GPS tracks and heart-rate data: keep them private and out of git (`*.dump` is in `.gitignore`).

### Coming from the older SQLite version?

Earlier versions stored everything in a SQLite file. To import it into PostgreSQL, put it at `./data/TraMeOut.db` and run:

```bash
docker compose run --rm backend python -m app.migrate_sqlite_to_postgres
```

It checks the data first (text lengths and foreign keys, which SQLite doesn't enforce), copies table by table, fixes the id counters, verifies row counts and prints the size of each table. It only reads the SQLite file. Add `--wipe` to start over from empty tables. **It writes to whatever `DATABASE_URL` points to**, so check the target first (see above).

## Development without Docker

**Backend** (Python 3.12):

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
AUTH_DISABLED=1 uvicorn app.main:app --reload      # SQLite file ./TraMeOut.db by default
```

`AUTH_DISABLED=1` is fine on your own laptop for development. Without it, set `APP_SECRET_KEY` and `APP_PASSWORD_HASH` as described above. With the default `DATABASE_URL` the backend uses a SQLite file, so you don't need PostgreSQL for development. Interactive API docs: http://localhost:8000/docs.

**Frontend** (Node 22):

```bash
cd frontend
npm ci
npm run dev                                         # http://localhost:5173
```

The frontend talks to `http://localhost:8000` unless `VITE_API_URL` is set. Other scripts: `npm run build`, `npm run lint` (oxlint), `npm run preview`.

## Tests

```bash
cd backend && pytest                 # API, sync/download, parsers, reports, thresholds, sport mapping, login
cd frontend && npm test              # utilities: dates, formatting, zones, series, GPS, reports
```

The backend tests use an in-memory SQLite database and the fake provider, so they need no network, no Garmin account and no running PostgreSQL. They run with the login switched off, except `tests/test_auth.py`, which tests the login itself.

## API overview

All routes except `/health` and `/auth/login` need the header `Authorization: Bearer <token>`. Get a token with `POST /auth/login` and body `{"password": "..."}`. With `ENABLE_DOCS=1`, `/docs` shows every route interactively.

| Method and path | Purpose |
|---|---|
| `POST /auth/login` | Check the password, return a token |
| `GET /health` | Liveness check (public) |
| `GET, POST /athletes` | List / create athletes |
| `GET, PUT, DELETE /athletes/{id}` | Read / update / delete an athlete |
| `GET /athletes/{id}/activities` | List activities (with filters) |
| `GET, PUT /activities/{id}` | Read / edit an activity |
| `GET /activities/{id}/details` | Time series (heart rate, position, ...) |
| `GET /activities/{id}/summary` | Full summary as downloaded from the source |
| `POST /athletes/{id}/sync`, `GET /athletes/{id}/sync/status` | Start a download / read its progress |
| `GET /athletes/{id}/reports/{weekly,monthly,quadrimesterly,yearly}` | Report rows for a time window |
| `POST /athletes/{id}/reports/all/recalculate` | Rebuild the report tables |

## Data model

| Table | Content |
|---|---|
| `athletes` | Name, sex, birth date, max HR, aerobic and anaerobic thresholds |
| `activities` | One row per activity: sport, start time, duration, distance, elevation, per-activity HR zone thresholds, ... |
| `activity_raw` | The original recording, gzip-compressed (**source of truth**) |
| `activity_details` | Time series derived from the raw recording (JSON; rebuildable) |
| `activity_summary` | The provider's complete summary of the activity (JSON) |
| `weeks`, `months`, `quadrimesters`, `years` | Precomputed report rows, about 70 numeric fields each (time, distance, elevation and zone times, in total and per sport) |

Tables are created automatically at start-up. There are no migrations yet: changing a column of an existing table needs a manual change.

Column names such as `elevationGain_m` contain capital letters. If you query them by hand in `psql`, put them in double quotes.

## Project structure

```
TraMeOut_v2.0/
├── docker-compose.yml          # db + backend + frontend
├── .env.example                # copy to .env and fill in (never commit .env)
├── data/                       # git-ignored: Garmin tokens, optional old SQLite file
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt        # runtime dependencies
│   ├── requirements-dev.txt    # + pytest, httpx
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py             # creates the FastAPI app, wires routers and login
│   │   ├── auth.py             # shared-password login, signed tokens
│   │   ├── passwords.py        # scrypt password hashing (standard library)
│   │   ├── database.py         # engine and session, reads DATABASE_URL
│   │   ├── models.py           # database tables (SQLAlchemy)
│   │   ├── schemas.py          # request/response shapes (Pydantic)
│   │   ├── sports.py           # YOUR sport vocabulary
│   │   ├── routers/            # HTTP endpoints: athletes, activities, sync, reports
│   │   ├── services/           # business logic, no HTTP: sync, download, details, reports, thresholds
│   │   ├── providers/          # data sources: base (contract), garmin, garmin_sports (mapping), fake
│   │   ├── parsers/            # recording formats: garmin_json, fake_json
│   │   └── *.py                # command-line tools: garmin_login, auth_setup, rebuild_details,
│   │                           #   remap_sports, seed, migrate_sqlite_to_postgres
│   └── tests/
└── frontend/
    ├── Dockerfile              # build with Node, serve with nginx
    ├── nginx.conf              # serves the app; unknown paths fall back to index.html
    └── src/
        ├── api/                # all calls to the backend (one request() function)
        ├── pages/              # one file per page
        ├── components/         # charts, tables, forms, map
        ├── hooks/              # useFetch
        ├── utils/              # pure helpers, with tests
        ├── App.jsx             # routes + login gate
        └── main.jsx
```

**Adding another data source** (Suunto, Polar, ...): implement the contract in `providers/base.py` (download the activity list and recordings, translate sport names into yours), add a parser in `parsers/` for its recording format, and register it. Nothing else in the app knows which provider an activity came from.


## Deploying to the cloud

The app can run on Google Cloud Run (backend and frontend as containers) with a managed PostgreSQL such as Neon. 
Open **https://tmo-frontend-juom5p4luq-ey.a.run.app**

The Garmin sync stays on your own computer and writes to the same cloud database.

Step-by-step guide: [docs/deploy-cloud-run.md](docs/deploy-cloud-run.md). 

After the first deployment, updates are one command: `scripts/deploy-cloud-run.sh`.



## Security and privacy

This app stores **GPS tracks and heart-rate data, which are personal health data**. Treat it accordingly.

- **One shared password, no accounts.** Anyone with the password sees and can change everything. Use a long passphrase: each wrong guess costs about a second, but guesses can be made in parallel. To cancel all sessions, change `APP_SECRET_KEY`; to change the password, run `python3 -m app.auth_setup` again and replace both lines.
- **Use HTTPS** if the app is reachable from the internet; otherwise the password and token travel unencrypted. `http://localhost` is fine for local use.
- **Secrets stay out of git:** `.env`, `.env.local`, `data/` and `*.dump` are in `.gitignore`. Check `git status` before every commit. If you ever commit a secret, treat it as leaked and replace it (rewriting git history alone is not enough).
- **Garmin passwords are never stored.** Only a session token is kept in `data/garmin_tokens/`, which gives access to the Garmin account: protect it like a password.
- **The login token is kept in the browser's `localStorage`.** React escapes what it renders, but any script running on the page could read it.
- **The map loads tiles from OpenStreetMap**, so the area you look at is visible to that service. See their tile usage policy if you expect heavy traffic.
- **Other people's data:** if you host data of other athletes, you are responsible for their consent and for the data protection rules that apply to you (for example the GDPR in the EU).
- Found a vulnerability? Please report it privately (for example through GitHub's "Report a vulnerability" in the Security tab) instead of opening a public issue.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `port is already allocated` / `address already in use` for 8000 or 8080 | Another program uses the port. Find it with `sudo ss -ltnp \| grep :8000` and stop it, or change the left-hand number in `ports:` of `docker-compose.yml`. If you change the API port, also change the `VITE_API_URL` build argument and rebuild. |
| Compose stops with `Run python3 -m app.auth_setup ...` or `Set DATABASE_URL in .env` | A required value is missing from `.env`. |
| Backend log says `Login is not configured` | `APP_SECRET_KEY` (at least 32 characters) or `APP_PASSWORD_HASH` is missing or empty. |
| Backend log says `password authentication failed for user "tmo"` | The Postgres container only reads `POSTGRES_PASSWORD` the **first** time it creates its volume, so editing `.env` later has no effect. Align the database with your file: `docker compose exec db psql -U tmo -d tmo -c "ALTER USER tmo PASSWORD 'the-password-in-.env'"`, then `docker compose restart backend`. |
| `dependency failed to start: container ... is unhealthy` | Read the reason: `docker compose logs --tail 30 backend`. After fixing it, `docker compose restart backend` and wait about 25 seconds for the health check. |
| Frontend shows "Request failed" or a CORS error in the browser console | `CORS_ORIGINS` doesn't contain the address you opened, or `VITE_API_URL` points to the wrong API (it is fixed at build time: rebuild with `docker compose up -d --build`). |
| Garmin sync stops with a rate-limit message | Garmin asked to slow down. Wait and start the sync again; it continues where it stopped. |
| Garmin login fails | Repeat `python -m app.garmin_login <id>`; check MFA. The library is unofficial and Garmin can change things without notice. |
| Docker build fails at `npm ci` with `EUSAGE` | `frontend/package-lock.json` is damaged (for instance leftover `<<<<<<<` git conflict markers). Search it with `grep -n '^<<<<<<<' frontend/package-lock.json`. |
| `pip install` fails with `No matching distribution found for pkg==x.y.z` | A pinned version in `requirements.txt` doesn't exist (typo?). Check it with `pip index versions <pkg>`. |

## Roadmap

- Run the Garmin sync as a separate job instead of a background task inside the API.
- Move raw recordings to object storage if the database grows past free-tier limits.
- Database migrations (Alembic) and automated backups.
- Continuous integration (tests and image builds on every push).

## License, credits and disclaimer

**License:** all rights are reserved.

**Disclaimer:** this project is not affiliated with, endorsed by or supported by Garmin. It uses the unofficial `garminconnect` library; using it may be against Garmin's terms of service and can stop working at any time. Use it at your own risk and only with your own data (or with explicit permission).

**Built with** [FastAPI](https://fastapi.tiangolo.com), [SQLAlchemy](https://www.sqlalchemy.org), [React](https://react.dev), [Vite](https://vite.dev), [Recharts](https://recharts.org), [Leaflet](https://leafletjs.com), [PostgreSQL](https://www.postgresql.org), the unofficial [garminconnect](https://pypi.org/project/garminconnect/) library, and map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors.
