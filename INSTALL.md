# Installing and running Pantrykeep Household Stock Keeper

**Pantrykeep Household Stock Keeper** is a single Python service: FastAPI + Jinja2
serving pages, SQLite for storage. There is no frontend build, no database server
and no network access required at runtime.

## Prerequisites

- **Python 3.11 or newer** with `pip` (`python3 --version`).
- A shell. Nothing else — `sqlite3` support ships with Python.
- No `sudo` is required: everything installs into the current Python environment.

## 1. Install dependencies and create the database

```bash
sh install.sh
```

`install.sh` is non-interactive and exits when it is done. It:

1. upgrades `pip`, `setuptools` and `wheel`;
2. installs `requirements.txt`;
3. writes a `.env` with a freshly generated `PANTRYKEEP_SECRET_KEY` (only if
   `.env` does not exist yet);
4. creates the SQLite schema and seeds the demo household;
5. imports the application once as a self-check.

It never starts the web server — that is step 3.

## 2. (Optional) Seed again, or point at another database

Seeding is idempotent: it skips everything when the demo household already
exists.

```bash
python3 -m seed                                              # default ./pantrykeep.db
PANTRYKEEP_DB_PATH=/tmp/pantrykeep-demo.db python3 -m seed    # a scratch database
```

## 3. Run the app

```bash
uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}"
```

Open <http://localhost:8000>. Signed-out visitors are redirected to `/login`.

Sign in with the seeded demo household:

| Email | Role | Password |
| --- | --- | --- |
| cenius@cenius.ai | Household owner (demo data) | cenius |

The same credential is printed on the sign-in card. The app also creates the
schema and seeds the demo household on the normal boot path, so a bare
`uvicorn main:app` on a fresh clone works even if you skipped step 2.

## Environment variables

| Variable | Default | Notes |
| --- | --- | --- |
| `PANTRYKEEP_DB_PATH` | `./pantrykeep.db` | SQLite file, relative to the project root. Its directory is created if missing. |
| `PANTRYKEEP_SECRET_KEY` | random value written by `install.sh`, otherwise a development-only key | Signs the session cookie. Set a long random value in production. |
| `DATABASE_URL` | *(unset)* | Full SQLAlchemy URL; takes precedence over `PANTRYKEEP_DB_PATH`. |
| `PORT` | `8000` | Only used by the documented `uvicorn` command. |

`cp .env.example .env` and then the documented start command also works: every
value has a working default in code.

## 4. Run the tests

```bash
python3 -m pytest
```

The suite uses a temporary SQLite file, needs no network and no services.

## Troubleshooting

- **`ModuleNotFoundError` on start** — dependencies are not installed; run
  `sh install.sh` (or `python3 -m pip install -r requirements.txt`).
- **`Address already in use`** — another process owns the port; stop it or use
  `--port 8001`.
- **Signed out on every request** — the session cookie is signed with
  `PANTRYKEEP_SECRET_KEY`; if it changes between requests the cookie is rejected.
  Keep the value stable (the generated `.env` value is stable).
- **Empty pages** — the database file is elsewhere. Check `PANTRYKEEP_DB_PATH`
  and whether `pantrykeep.db` exists in the project root.
- **Start over** — stop the server, delete `pantrykeep.db`, and start again; the
  schema and demo household are recreated automatically.

## Production notes

- Set a strong `PANTRYKEEP_SECRET_KEY` (the installer's generated value is fine)
  and keep `.env` out of version control (it is git-ignored).
- Put the app behind a TLS-terminating reverse proxy and then flip the session
  cookie to secure by serving over HTTPS.
- Remove or re-password the demo account before using the instance for a real
  household.
- Back up the single SQLite file — that is the entire household state.
