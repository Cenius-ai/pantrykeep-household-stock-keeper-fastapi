# Using Pantrykeep Household Stock Keeper

## Overview

This is **Pantrykeep Household Stock Keeper** — an HTTP API + web UI. This document covers the surface area you can use, with copy-pasteable examples for each entry point. For setup, see `INSTALL.md`.

## Quickstart

After completing the install steps in `INSTALL.md`:

```bash
uvicorn app.main:app --reload    # start the server
# in another terminal:
curl http://localhost:8000/
```

## Endpoints

Every endpoint below was extracted from the source by the route scanner (Next.js / FastAPI / Flask / Django / Express).

| Method | Path | Source file |
|--------|------|-------------|
| `GET` | `/` | `main.py` |
| `GET` | `/chores` | `pantrykeep/routers/chores.py` |
| `GET` | `/chores/new` | `pantrykeep/routers/chores.py` |
| `GET` | `/chores/{chore_id}/edit` | `pantrykeep/routers/chores.py` |
| `GET` | `/dashboard` | `pantrykeep/routers/dashboard.py` |
| `GET` | `/health` | `main.py` |
| `GET` | `/login` | `pantrykeep/routers/auth.py` |
| `GET` | `/pantry` | `pantrykeep/routers/pantry.py` |
| `GET` | `/pantry/new` | `pantrykeep/routers/pantry.py` |
| `GET` | `/pantry/{product_id}/edit` | `pantrykeep/routers/pantry.py` |
| `GET` | `/register` | `pantrykeep/routers/auth.py` |
| `GET` | `/shopping-list` | `pantrykeep/routers/shopping.py` |
| `POST` | `/chores` | `pantrykeep/routers/chores.py` |
| `POST` | `/chores/{chore_id}/complete` | `pantrykeep/routers/chores.py` |
| `POST` | `/chores/{chore_id}/delete` | `pantrykeep/routers/chores.py` |
| `POST` | `/chores/{chore_id}/edit` | `pantrykeep/routers/chores.py` |
| `POST` | `/login` | `pantrykeep/routers/auth.py` |
| `POST` | `/logout` | `pantrykeep/routers/auth.py` |
| `POST` | `/pantry` | `pantrykeep/routers/pantry.py` |
| `POST` | `/pantry/{product_id}/consume` | `pantrykeep/routers/pantry.py` |
| `POST` | `/pantry/{product_id}/delete` | `pantrykeep/routers/pantry.py` |
| `POST` | `/pantry/{product_id}/edit` | `pantrykeep/routers/pantry.py` |
| `POST` | `/pantry/{product_id}/open` | `pantrykeep/routers/pantry.py` |
| `POST` | `/register` | `pantrykeep/routers/auth.py` |

### curl examples

#### `GET /`

```bash
curl http://localhost:8000/
```

#### `GET /chores`

```bash
curl http://localhost:8000/chores
```

#### `GET /chores/new`

```bash
curl http://localhost:8000/chores/new
```

#### `GET /chores/{chore_id}/edit`

```bash
curl http://localhost:8000/chores/1/edit
```

#### `GET /dashboard`

```bash
curl http://localhost:8000/dashboard
```

## Worked example

1. Boot the server (`uvicorn app.main:app --reload`).
2. Hit a smoke-test endpoint:

```bash
curl -sS http://localhost:8000/
```

3. If you get a JSON / HTML response, the server is healthy. Inspect `.env` if it errors with an auth/config failure.

## Reference

### Entry points

_No explicit entry points declared in this project's manifests._

### Surface index (auto-extracted)

| Kind | Title | Source file |
|------|-------|-------------|
| route | `GET /` | `main.py` |
| route | `GET /chores` | `pantrykeep/routers/chores.py` |
| route | `GET /chores/new` | `pantrykeep/routers/chores.py` |
| route | `GET /chores/{chore_id}/edit` | `pantrykeep/routers/chores.py` |
| route | `GET /dashboard` | `pantrykeep/routers/dashboard.py` |
| route | `GET /health` | `main.py` |
| route | `GET /login` | `pantrykeep/routers/auth.py` |
| route | `GET /pantry` | `pantrykeep/routers/pantry.py` |
| route | `GET /pantry/new` | `pantrykeep/routers/pantry.py` |
| route | `GET /pantry/{product_id}/edit` | `pantrykeep/routers/pantry.py` |
| route | `GET /register` | `pantrykeep/routers/auth.py` |
| route | `GET /shopping-list` | `pantrykeep/routers/shopping.py` |
| route | `POST /chores` | `pantrykeep/routers/chores.py` |
| route | `POST /chores/{chore_id}/complete` | `pantrykeep/routers/chores.py` |
| route | `POST /chores/{chore_id}/delete` | `pantrykeep/routers/chores.py` |
| route | `POST /chores/{chore_id}/edit` | `pantrykeep/routers/chores.py` |
| route | `POST /login` | `pantrykeep/routers/auth.py` |
| route | `POST /logout` | `pantrykeep/routers/auth.py` |
| route | `POST /pantry` | `pantrykeep/routers/pantry.py` |
| route | `POST /pantry/{product_id}/consume` | `pantrykeep/routers/pantry.py` |
| route | `POST /pantry/{product_id}/delete` | `pantrykeep/routers/pantry.py` |
| route | `POST /pantry/{product_id}/edit` | `pantrykeep/routers/pantry.py` |
| route | `POST /pantry/{product_id}/open` | `pantrykeep/routers/pantry.py` |
| route | `POST /register` | `pantrykeep/routers/auth.py` |

## Next steps

- Read [INSTALL.md](./INSTALL.md) if anything in the Quickstart didn't work.
- Inspect `.env.example` for the full list of environment variables this project understands.
- See [README.md](./README.md) for the architecture diagram + feature list.
