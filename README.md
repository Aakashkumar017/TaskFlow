# TaskFlow – AI-Powered Project Management Tool

TaskFlow is a Trello-style Kanban board for organizing projects, tracking cards through customizable lists, and generating AI-assisted board summaries from task data.

![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![Vanilla JavaScript](https://img.shields.io/badge/Frontend-Vanilla%20JavaScript-F7DF1E?logo=javascript&logoColor=black)
![SQLAlchemy](https://img.shields.io/badge/ORM-SQLAlchemy-D71F00)
![SQLite and PostgreSQL](https://img.shields.io/badge/Database-SQLite%20%7C%20PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![LangChain and Groq](https://img.shields.io/badge/AI-LangChain%20%7C%20Groq-111827)

## Live Demo

[![Live Demo](https://img.shields.io/badge/Live-Demo-2ea44f?style=for-the-badge)](https://taskflow-s505.onrender.com)

Open the deployed application: **[taskflow-s505.onrender.com](https://taskflow-s505.onrender.com)**

## Screenshots

![TaskFlow Kanban dashboard](docs/screenshots/taskflow-dashboard.png)

*The Kanban dashboard with a project card in progress.*

![TaskFlow dashboard showing its AI-generated summary](docs/screenshots/taskflow-ai-summary.png)

*The board summary displays progress, current status, potential blockers, and three recommendations.*

## Project Overview

TaskFlow is a single-page Kanban application. The browser UI is built with HTML, CSS, and vanilla JavaScript; a FastAPI backend exposes a JSON API and also serves the frontend. SQLAlchemy stores boards, lists, and cards in SQLite locally or PostgreSQL in a hosted deployment.

For boards with cards, the summary endpoint uses LangChain's `ChatGroq` integration when `GROQ_API_KEY` is configured. If no key is configured or the AI call fails, it returns a local rule-based summary instead.

## Key Features

- Create, edit, and delete boards, lists, and cards.
- Move cards between lists and reorder them with drag and drop; on touch devices, use the card edit dialog's list selector.
- Track To do, In progress, and Done statuses with a board progress indicator.
- Generate a summary with progress, current status, text-detected blockers, and exactly three recommendations.
- Fall back to a local summary if the AI service is unavailable.
- Use the interface on desktop and mobile screen sizes.

## Technology Stack

| Area | Technologies |
|---|---|
| Frontend | HTML, CSS, vanilla JavaScript, Fetch API |
| Backend | Python 3.13, FastAPI, Uvicorn, Pydantic |
| Persistence | SQLAlchemy ORM, SQLite for local development, PostgreSQL for hosted deployments |
| AI summaries | LangChain Core, `langchain-groq`, Groq API (`openai/gpt-oss-120b` by default) |
| Tests | pytest, FastAPI `TestClient`, HTTPX |

## System Architecture

```mermaid
flowchart LR
    Browser["Browser UI<br/>HTML, CSS, JavaScript"] -->|"GET /"| Static["FastAPI static frontend"]
    Browser -->|"JSON requests: /api/*"| Routers["FastAPI routers"]
    Routers --> CRUD["CRUD operations"]
    CRUD --> ORM["SQLAlchemy models"]
    ORM --> DB[("SQLite or PostgreSQL")]
    Routers --> Summary["Board summary service"]
    Summary -->|"Key configured"| LangChain["LangChain ChatGroq"]
    LangChain --> Groq["Groq API"]
    Summary -->|"No key or AI error"| Fallback["Rule-based fallback"]
```

## Project Folder Structure

```text
.
├── backend/
│   ├── routes/
│   │   ├── boards.py
│   │   ├── cards.py
│   │   └── lists.py
│   ├── ai_summary.py
│   ├── crud.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   └── schemas.py
├── docs/
│   ├── screenshots/
│   │   ├── taskflow-dashboard.png
│   │   └── taskflow-ai-summary.png
│   ├── board.png
│   └── mobile.png
├── frontend/
│   ├── app.js
│   ├── config.js
│   ├── index.html
│   └── style.css
├── tests/
│   └── test_api.py
├── .env.example
├── .python-version
├── netlify.toml
├── render.yaml
└── requirements.txt
```

## Database Design

| Table | Columns |
|---|---|
| `boards` | `id`, `name`, `description`, `created_at` |
| `lists` | `id`, `board_id` (foreign key), `name`, `status`, `position` |
| `cards` | `id`, `list_id` (foreign key), `title`, `description`, `position` |

A board owns ordered lists, and each list owns ordered cards. Deleting a board or list cascades to its child records. List status is `todo`, `in_progress`, or `done`.

## Installation and Setup

### Prerequisites

- Python 3.13
- Git

Clone the repository:

```bash
git clone https://github.com/Aakashkumar017/TaskFlow.git
cd TaskFlow
```

Create and activate a virtual environment, then install dependencies.

**Windows PowerShell**

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

**Linux / macOS**

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` locally if you want AI summaries. Set `GROQ_API_KEY` to a Groq API key and, optionally, choose a model with `GROQ_MODEL`. Never commit `.env` or paste a key into source files; `.env` is ignored by Git.

## Environment Variables

| Variable | Purpose | Default |
|---|---|---|
| `GROQ_API_KEY` | Enables Groq-powered summaries when non-empty. | Empty; local fallback is used |
| `GROQ_MODEL` | Groq model identifier. | `openai/gpt-oss-120b` |
| `DATABASE_URL` | SQLAlchemy database connection string. | `sqlite:///./taskflow.db` |
| `FRONTEND_ORIGINS` | Comma-separated allowed origins for a separately hosted frontend. | Empty |

The `.env.example` file is a safe template with no key. The FastAPI app loads `.env` for local development. When using the single-service Render deployment, configure secrets in Render's environment settings instead.

## Running Locally

With the virtual environment activated, run:

```bash
python -m uvicorn backend.main:app --reload
```

Open **[http://127.0.0.1:8000](http://127.0.0.1:8000)**. FastAPI serves both the frontend and API. Without `GROQ_API_KEY`, the board summary uses the local fallback.

## API Documentation

Interactive OpenAPI documentation is available at **`/docs`** (locally: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)).

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `GET`, `POST` | `/api/boards` | List boards; create a board |
| `GET`, `PUT`, `DELETE` | `/api/boards/{board_id}` | Read, update, or delete a board |
| `POST` | `/api/boards/{board_id}/lists` | Add a list to a board |
| `POST` | `/api/boards/{board_id}/summary` | Generate an AI or fallback summary |
| `PUT`, `DELETE` | `/api/lists/{list_id}` | Update or delete a list |
| `POST` | `/api/lists/{list_id}/cards` | Add a card to a list |
| `PUT`, `DELETE` | `/api/cards/{card_id}` | Update or delete a card |
| `PUT` | `/api/cards/{card_id}/move` | Move or reorder a card |

Request bodies are JSON. Board fields are `name` and `description`; list fields are `name` and `status`; card fields are `title` and `description`. Card moves use `list_id` and `position`.

## Testing

Run the API test suite from the repository root:

```bash
python -m pytest
```

The tests use a separate SQLite test database and replace the AI call with a test double; they do not require a Groq key.

## Deployment on Render

The repository includes `render.yaml` for a single Render Web Service. The service runs FastAPI and serves the frontend from the same origin.

1. Create a PostgreSQL database (for example, on Neon) and copy its connection string.
2. In Render, choose **New → Blueprint** and connect this GitHub repository.
3. Provide `DATABASE_URL` with the PostgreSQL connection string and `GROQ_API_KEY` in Render's environment settings. `GROQ_MODEL` defaults to `openai/gpt-oss-120b`.
4. Deploy. The health check uses `/api/health`; the deployed application is available at the Render service URL.

Use PostgreSQL for persistent hosted data; the local SQLite database is intended for development. For a separate Netlify frontend, set `window.TASKFLOW_API_URL` in `frontend/config.js` to the Render API origin and configure `FRONTEND_ORIGINS` on Render with the Netlify origin.

## Future Improvements

- Add authentication and board-level access controls.
- Add database migrations instead of relying on table creation at startup.
- Add rate limiting for the AI summary endpoint.
- Add real-time collaboration, due dates, labels, and card search.

## Author and Contact

Maintained by [@Aakashkumar017](https://github.com/Aakashkumar017). For questions or feedback, open an issue in the [TaskFlow GitHub repository](https://github.com/Aakashkumar017/TaskFlow/issues).
