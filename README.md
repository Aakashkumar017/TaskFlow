# TaskFlow – AI-Powered Project Management Tool

A Trello-style Kanban board built with FastAPI, SQLAlchemy and vanilla JavaScript, with an AI board summary powered by LangChain and Groq.

**Live demo:** _add your URL_

## Features

- Multiple boards with names and descriptions
- Create, rename and delete lists; create, edit and delete cards
- Drag and drop between and within lists, saved to the database
- Each list counts as To do, In progress or Done, which drives the progress bar
- AI board summary: progress, status, blockers and three recommendations
- Rule-based fallback summary when the AI service is unavailable
- Responsive layout; on touch screens, cards can be moved from the Edit dialog

## Screenshots

![Board on desktop](docs/board.png)

<img src="docs/mobile.png" alt="Board on mobile" width="300">

## Technology

| Layer | Tools |
|---|---|
| Frontend | HTML, CSS, JavaScript, HTML5 Drag and Drop, Fetch API |
| Backend | Python 3.13, FastAPI, Pydantic |
| Database | SQLite (development), PostgreSQL (production), SQLAlchemy ORM |
| AI | LangChain, Groq (`openai/gpt-oss-120b` by default) |

## Architecture

```
Browser (frontend/) --JSON over HTTP--> routes/ --> crud.py --> models.py --> database
                                          |
                                          +--> ai_summary.py --> Groq
```

```
backend/
  main.py         app setup, CORS, static files
  database.py     engine and session
  models.py       tables
  schemas.py      request and response validation
  crud.py         database logic
  ai_summary.py   task counting, prompt, fallback
  routes/         boards, lists, cards
frontend/         index.html, style.css, app.js, config.js
tests/            API tests
```

## Database design

| Table | Columns |
|---|---|
| `boards` | id, name, description, created_at |
| `lists` | id, board_id → boards, name, status, position |
| `cards` | id, list_id → lists, title, description, position |

One board has many lists and one list has many cards. Deleting a parent deletes its children.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
uvicorn backend.main:app --reload
```

Open http://127.0.0.1:8000.

## Environment variables

| Name | Purpose |
|---|---|
| `GROQ_API_KEY` | Groq key. Without it the basic summary is used. |
| `GROQ_MODEL` | Model ID, default `openai/gpt-oss-120b` |
| `DATABASE_URL` | SQLite or PostgreSQL connection string |
| `FRONTEND_ORIGINS` | Frontend addresses allowed by CORS |

## API

Interactive documentation is at `/docs`.

| Method | Path | Body |
|---|---|---|
| GET, POST | `/api/boards` | `name`, `description` |
| GET, PUT, DELETE | `/api/boards/{id}` | `name`, `description` |
| POST | `/api/boards/{id}/lists` | `name`, `status` |
| POST | `/api/boards/{id}/summary` | none |
| PUT, DELETE | `/api/lists/{id}` | `name`, `status` |
| POST | `/api/lists/{id}/cards` | `title`, `description` |
| PUT, DELETE | `/api/cards/{id}` | `title`, `description` |
| PUT | `/api/cards/{id}/move` | `list_id`, `position` |

`status` is `todo`, `in_progress` or `done`.

## Tests

```bash
pytest
```

The tests replace the AI call, so they need no key or network.

## Deployment

### Single-service deployment (recommended)

The FastAPI app serves both the API and the frontend, so one Render Web Service is enough.

1. Create a PostgreSQL database (for example, on Neon) and copy its connection string.
2. In Render, create a Blueprint from this repository. Render reads `render.yaml`.
3. Set the prompted `DATABASE_URL` to the PostgreSQL connection string and `GROQ_API_KEY` to a Groq key. Keep secrets in Render's environment settings, not in Git.
4. Deploy. The same Render URL serves the app and API; no CORS or frontend URL configuration is needed.

The SQLite default is for local development. Use PostgreSQL in production because a hosted service's local filesystem may be temporary.

### Separate Netlify frontend (optional)

1. Deploy the backend to Render with `DATABASE_URL`, `GROQ_API_KEY`, and `GROQ_MODEL`.
2. Set `window.TASKFLOW_API_URL` in `frontend/config.js` to the Render URL.
3. Deploy `frontend/` to Netlify. Set `FRONTEND_ORIGINS` on Render to the Netlify origin, then redeploy the backend.

A free Render service may sleep when idle, so the first request can take about a minute.

## Limitations and future improvements

- No sign-in: anyone with the URL can edit or delete boards. Next step: accounts with owner, member and viewer roles.
- No rate limit on the summary endpoint.
- Alembic database migrations.
- Real-time updates between users.
- Due dates, labels and card search.
