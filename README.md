# TraMeOut_v2.0

coach-dashboard/
├── backend/
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── main.py            # creates the FastAPI app, wires everything
│       ├── database.py        # SQLite connection + session
│       ├── models.py          # database tables (SQLAlchemy)
│       ├── schemas.py         # request/response shapes (Pydantic)
│       ├── routers/           # HTTP endpoints, grouped by topic
│       │   ├── __init__.py
│       │   ├── athletes.py
│       │   ├── activities.py  # (step 5)
│       │   └── stats.py       # (step 7)
│       ├── services/          # business logic, no HTTP code
│       │   └── stats.py       # (step 7)
│       └── providers/         # one file per data source (step 9)
│           ├── base.py        # abstract interface
│           └── garmin.py
└── frontend/                  # created by Vite
    └── src/
        ├── api/               # all fetch calls live here
        ├── pages/             # one file per page
        ├── components/        # reusable pieces
        ├── App.jsx
        └── main.jsx





Neon has no backups you control on the free plan, so make a fresh dump from time to time. Remember that Neon runs PostgreSQL 18, so use a version 18 pg_dump for that, as I mentioned.

docker compose --env-file .env.local up -d    # LOCAL database (fast)
docker compose up -d                          # Neon (the default .env)


Before doing anything destructive, confirm where the backend points. This prints the address with the password hidden:

docker compose exec backend python -c "from app.database import engine; 
print(engine.url.render_as_string(hide_password=True))"

The host should be db for local, or an ...neon.tech address for the cloud.
