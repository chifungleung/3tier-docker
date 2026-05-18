# 3-Tier Task Manager — Docker

A containerized 3-tier web application demonstrating separation of concerns across a presentation layer, application/API layer, and data layer — all orchestrated with Docker Compose.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Browser                              │
└───────────────────────────┬─────────────────────────────────┘
                            │ HTTP :5000
┌───────────────────────────▼─────────────────────────────────┐
│              Web Tier  (taskapp-frontend)                    │
│              Flask · Python 3.12                             │
│              Renders HTML, handles form submissions          │
│              Network: frontend                               │
└───────────────────────────┬─────────────────────────────────┘
                            │ HTTP :5001  (internal)
┌───────────────────────────▼─────────────────────────────────┐
│              API Tier  (taskapp-api)                         │
│              Flask · Python 3.12                             │
│              REST endpoints: GET/POST/PUT/DELETE /tasks      │
│              Networks: frontend + backend                    │
└───────────────────────────┬─────────────────────────────────┘
                            │ TCP :5432  (internal)
┌───────────────────────────▼─────────────────────────────────┐
│              DB Tier  (taskapp-db)                           │
│              PostgreSQL 16                                   │
│              Persistent volume: db_data                      │
│              Network: backend                                │
└─────────────────────────────────────────────────────────────┘
```

### Network isolation

| Network    | Members               | Purpose                            |
|------------|-----------------------|------------------------------------|
| `frontend` | frontend, api         | Web tier → API communication       |
| `backend`  | api, db               | API → DB communication             |

The database is **not** reachable from the frontend container — only the API tier can talk to it.

---

## Project structure

```
3tier-docker/
├── frontend/
│   ├── app.py              # Flask web app (UI logic)
│   ├── requirements.txt
│   ├── Dockerfile
│   └── templates/
│       ├── base.html
│       ├── index.html      # Task list page
│       └── form.html       # Create / edit task form
├── api/
│   ├── app.py              # Flask REST API
│   ├── requirements.txt
│   └── Dockerfile
├── db/
│   └── init.sql            # Schema + seed data
├── docker-compose.yml
└── README.md
```

---

## Prerequisites

| Tool | Minimum version | Check |
|------|----------------|-------|
| Docker Desktop (or Engine + CLI) | 24.x | `docker --version` |
| Docker Compose | v2 (bundled with Desktop) | `docker compose version` |

---

## Local deployment

### 1. Clone / enter the project

```bash
cd 3tier-docker
```

### 2. Build and start all services

```bash
docker compose up --build
```

Add `-d` to run in detached (background) mode:

```bash
docker compose up --build -d
```

Docker Compose will:
1. Pull `postgres:16-alpine`
2. Build the `api` image from `./api/Dockerfile`
3. Build the `frontend` image from `./frontend/Dockerfile`
4. Start `db` first, wait for its healthcheck to pass
5. Start `api` (which waits for the DB to accept connections)
6. Start `frontend`

### 3. Open the app

| Service  | URL |
|----------|-----|
| Web UI   | http://localhost:8080 |
| REST API | http://localhost:5001 |

### 4. Stop the app

```bash
docker compose down
```

To also delete the database volume (all data):

```bash
docker compose down -v
```

---

## API reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | API + DB health check |
| `GET` | `/tasks` | List all tasks (optional `?status=pending\|in_progress\|done`) |
| `GET` | `/tasks/:id` | Get a single task |
| `POST` | `/tasks` | Create a task `{title, description?, status?}` |
| `PUT` | `/tasks/:id` | Update a task (any subset of fields) |
| `DELETE` | `/tasks/:id` | Delete a task |

Example — create a task:

```bash
curl -s -X POST http://localhost:5001/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"My task","description":"Details here","status":"pending"}' | jq
```

---

## Useful commands

```bash
# View logs for a specific service
docker compose logs -f api

# Open a psql shell against the DB
docker compose exec db psql -U postgres -d tasksdb

# Rebuild a single service after code changes
docker compose up --build frontend

# List running containers
docker compose ps
```

---

## Configuration

Environment variables are set in `docker-compose.yml`. Key values:

| Variable | Service | Default | Description |
|----------|---------|---------|-------------|
| `POSTGRES_PASSWORD` | db | `postgres` | DB superuser password |
| `DB_PASSWORD` | api | `postgres` | Must match above |
| `SECRET_KEY` | frontend | `change-me-in-production` | Flask session signing key |
| `API_URL` | frontend | `http://api:5001` | Internal API base URL |

> For production, move secrets to a `.env` file or a secrets manager and never commit them.
