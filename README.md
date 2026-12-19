# Szam — AI App Builder

A Lovable-style AI app builder: describe an app idea in chat, and Szam's agent pipeline **plans → codes → reviews → builds** a real, runnable React app — with a live preview, an editable code view, project history, one-click publish, and ZIP export.

> Works **with or without an LLM API key**: with a key (DeepSeek/Groq/Gemini/OpenRouter/OpenAI/Ollama) it generates bespoke code; without one, the built-in template engine still produces a complete interactive app (todo apps, shops with carts, restaurants, portfolios, SaaS pages, dashboards…).

## ✨ Features

- **Lovable-style home** — big prompt box, one-click template chips, your projects grid
- **Chat-to-app generation** — follow-up prompts iterate on the same project (“make it light”, “add a cart”…)
- **Live agent steps** — watch Planner → Coder → Reviewer → Tester run in the chat
- **Real preview** — generated apps are actually built with `npm run build` and served in the preview pane (desktop/mobile toggle, refresh, open-in-new-tab); falls back to a lightweight single-file preview when Node is unavailable
- **Code tab** — file tree + editor with line numbers, explicit Save (Ctrl+S), Rebuild button
- **Publish** — one click marks the project published and serves its preview URL
- **Export** — download the generated project as a ZIP
- **Persistent projects & chat history** — stored in SQLite (`backend/workspace/szam.db`), survive restarts
- **Template engine** — domain-aware generators (todo, shop, restaurant, portfolio, SaaS, dashboard, landing) produce genuinely interactive apps even offline/no-key

## 🛠️ Architecture

```
User prompt ──► Planner ──► Coder ──► Reviewer ──► Tester (npm build / Docker)
                    │           │            │              │
                    └──── feedback loop (max 3 passes) ────┘
                                  │
                    Project files (backend/workspace/projects/<id>)
                    Preview = built dist/  or  preview.html fallback
```

- **Frontend:** React 19 + Vite (`frontend/`) — hash-routed Home & Builder pages
- **Backend:** Flask (`backend/`) — projects/chat store (SQLite), agent pipeline, file service, preview server, optional Docker sandbox (`SANDBOX_ENABLED=true`, needs the `ai-builder-node` image from `docker/Dockerfile`)

## 🚀 Setup Guide

### Prerequisites

- Python 3.10+
- Node.js 18+ (for the frontend **and** for building generated-app previews)
- Optional: an LLM API key (see `.env.example`) — Groq/Gemini free tiers are enough

### 1. Backend

```powershell
git clone https://github.com/bhnandan313-pixel/Szam.git
cd Szam\backend
python -m venv venv
venv\Scripts\activate        # Windows; macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env` from the repo-root `.env.example` and add **one** key, e.g.:

```ini
LLM_PROVIDER=groq
GROQ_API_KEY=your_key_here
```

(No key? Skip this — template mode still builds complete apps.)

```powershell
python app.py
# → http://localhost:5000/api/health  (shows provider + node availability)
```

### 2. Frontend (new terminal)

```powershell
cd Szam\frontend
npm install
npm run dev
```

Open http://localhost:5173 — describe an app (or tap a template chip) and watch it build.

### Production-ish run

```powershell
# frontend
npm run build
npm run preview
```

## 📁 Project Structure

```
Szam/
├── backend/
│   ├── app.py                  # Flask app + /api/health
│   ├── config.py               # Paths, .env loading (backend + repo root), build timeout
│   ├── agents/
│   │   ├── orchestrator.py     # Planner→Coder→Reviewer→Tester loop with live events
│   │   ├── planner.py          # LLM plan or keyword-smart local plan (with domain)
│   │   ├── coder.py            # LLM codegen (robust parse + required-file fill) or templates
│   │   ├── templates.py        # Domain template generators (todo/shop/…)
│   │   ├── reviewer.py         # Deterministic local checks + optional LLM review
│   │   └── tester.py           # Required-file checks → real build
│   ├── services/
│   │   ├── llm_service.py      # Multi-provider LLM client (stdlib urllib)
│   │   ├── execution_service.py# Real npm build (+ Docker / fallback validation)
│   │   ├── file_service.py     # Safe project file IO (excludes node_modules/dist)
│   │   ├── preview_service.py  # Built-dist vs preview.html resolution
│   │   └── project_store.py    # SQLite store: projects + chat messages
│   ├── routes/
│   │   ├── project_routes.py   # CRUD, publish, build, export ZIP, templates
│   │   ├── agent_routes.py     # POST /agent/run (async + polling), persists chat
│   │   └── preview_routes.py   # Serves built app + assets under /preview/<id>/
│   ├── sandbox/                # Optional Docker build sandbox
│   └── workspace/              # Generated projects + szam.db (git-ignored)
├── frontend/
│   ├── src/
│   │   ├── App.jsx             # Hash router: #/ home · #/projects/<id> builder
│   │   ├── pages/Home.jsx      # Prompt hero, template chips, projects grid
│   │   ├── pages/Builder.jsx   # Chat + Preview/Code tabs, publish/export
│   │   ├── components/         # ChatPanel (agent steps), CodePanel, PreviewPanel
│   │   └── services/api.js     # API client
│   └── vite.config.js
├── docker/Dockerfile           # ai-builder-node sandbox image
└── .env.example                # Backend env template
```

## 🔌 API

| Endpoint | Description |
| --- | --- |
| `GET /api/health` | LLM provider/model configured?, Node available? |
| `GET /api/templates` | Template prompt suggestions for the home page |
| `POST /api/projects` | Create project (+ starter files) |
| `GET /api/projects` | List projects (newest first) |
| `GET /api/projects/<id>` | Project + chat messages + files |
| `PATCH /api/projects/<id>` | Rename |
| `DELETE /api/projects/<id>` | Delete project + files |
| `POST /api/agent/run` | `{prompt, project_id?}` — start generation (async), persists chat |
| `GET /api/agent/status/<id>` | Live agent steps + result (polling) |
| `GET /api/projects/<id>/files` / `.../files/content?path=` | File tree / file content |
| `PUT /api/projects/<id>/files` | Save a file edit |
| `POST /api/projects/<id>/build` | Rebuild preview from current code |
| `POST /api/projects/<id>/publish` | Publish (returns preview URL) |
| `GET /api/projects/<id>/export` | Download project ZIP |
| `GET /api/preview/<id>/page` | Preview entry (built app or preview.html) |
| `GET /api/preview/<id>/assets/...` | Built-app assets |

## ⚙️ Configuration

See `.env.example`. Highlights:

- `LLM_PROVIDER` + one of `DEEPSEEK_API_KEY` / `GROQ_API_KEY` / `GEMINI_API_KEY` / `OPENROUTER_API_KEY` / `OPENAI_API_KEY` (auto-detected; Ollama works keyless at `localhost:11434`)
- `SZAM_DISABLE_NPM_BUILD=true` — skip real builds, always use the lightweight preview
- `SZAM_BUILD_TIMEOUT=300` — npm build timeout in seconds
- `SANDBOX_ENABLED=true` — build generated apps inside Docker instead of locally

---

*Built by [Nandan B H](https://github.com/bhnandan313-pixel) — Szam: describe it, preview it, publish it.*
