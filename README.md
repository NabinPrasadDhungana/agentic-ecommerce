# E-commerce Project

## Introduction
An e-commerce application with an integrated **AI shopping assistant**. Customers can browse products, manage a cart, check out, and review their order history, all of it conversable through an AI agent that can search the catalog, manipulate the cart, place orders, and answer store-policy questions. The project is built with React on the frontend and FastAPI on the backend, backed by PostgreSQL, with CI/CD via GitHub Actions, containerization through Docker, and automatic server updates with Watchtower.

## Technologies Used
- **Frontend**: React (Create React App), MaterialUI, Tailwind CSS
- **Backend**: FastAPI (Python), SQLAlchemy, Alembic
- **AI Agent**: LangChain, LangGraph, OpenRouter (LLM + embeddings)
- **Database**: PostgreSQL
- **Tooling**: pre-commit (ruff, mypy), pytest
- **Containerization**: Docker, Nginx
- **CI/CD**: GitHub Actions, Docker Hub
- **Automatic Updates**: Watchtower

## Features
- **User Registration and Authentication**: Register and log in with JWT-based auth.
- **Product Catalog**: Browse and search products, pick sizes with live stock counts, and read/write reviews.
- **Shopping Cart**: Add, update, and remove items; see subtotal, tax, and total before checkout.
- **Order History**: A dedicated page listing every order newest-first, with product thumbnails, quantities, and totals, item prices are **frozen at purchase time** and never drift when catalog prices change.
- **AI Shopping Assistant (customer mode)**: A chat widget backed by a LangGraph agent with tools for product search, product details, cart view/add/remove, checkout, order history, and **store-policy Q&A** (RAG over `store_policies.md` using embeddings with a BM25 fallback). Product links in replies navigate the storefront, responses stream live, and an off-topic **guardrail node** refuses non-shopping prompts.
- **AI Store Analytics (admin mode)**: Users listed in `ADMIN_EMAILS` get admin tools in the same widget, sales summary, top-selling products, and low-stock alerts.
- **MCP Server**: Authenticated Streamable HTTP MCP endpoint exposing the same product, cart, order, policy, and admin tools to MCP clients.

## Architecture Overview
- **Frontend**: React SPA talking to the backend API over HTTP; the agent chat widget supports both plain and streaming responses.
- **Backend**: FastAPI serving REST endpoints for products, cart, checkout, orders, auth, the agent (`/agent/chat`, `/agent/chat/stream`), and the MCP server (`/mcp`, or `/api/mcp` through Nginx).
- **Agent graph**: A guardrail node first classifies the prompt, unrelated input is refused; otherwise an agent node loops over tools (products, cart, orders, policies) until it can answer, with answers grounded in retrieved tool output.
- **Policy RAG**: `backend/app/agent/knowledge/store_policies.md` is split into sections, embedded via OpenRouter, and retrieved by cosine similarity, falling back to BM25 if the embedding API is unavailable.
- **Database**: PostgreSQL stores products, users, carts, and orders. Schema is created by `seed.py`/`create_all`, with Alembic migrations available under `backend/alembic/`.
- **Deployment**: GitHub Actions runs CI on pushes to `main` and can manually build Docker images for the frontend, backend, and Nginx, push them to Docker Hub, and let Watchtower on a self-hosted host pull updates and restart containers.

## Getting Started

### Prerequisites
- Python 3.14+
- Node.js 22+
- PostgreSQL running locally, or Docker Compose (which runs PostgreSQL in a container)

### Docker Compose
Configure the existing `frontend/.env` with the frontend build-time variables (`REACT_APP_BACKEND_URL`, `REACT_APP_AWS_S3_BASE_URL`), and `backend/.env` (or `backend/.env.docker`, starting from `backend/.env.example`) with the database and LLM variables listed under [Backend](#backend). Then start the stack:
```bash
docker compose up -d --build
```

The frontend Docker build reads `frontend/.env`, while the backend and PostgreSQL containers load `backend/.env` (with Compose overriding `POSTGRES_HOST=postgres` and `POSTGRES_PORT=5432` for the backend). This starts PostgreSQL (`postgres:16-alpine`), the backend, frontend, Nginx, pgAdmin, and Watchtower. PostgreSQL waits for a healthy database before the backend starts. On the host, PostgreSQL is exposed on `localhost:5433` by default so it does not conflict with a local PostgreSQL instance; override this with `POSTGRES_HOST_PORT`. You can also override the pgAdmin login with `PGADMIN_DEFAULT_EMAIL` and `PGADMIN_DEFAULT_PASSWORD`.

### Backend
```bash
cd backend
python -m venv env
env/bin/pip install -r requirements/dev.txt
# Optional: install the Laya intent router (adds PyTorch/Transformers)
# env/bin/pip install -r requirements/laya.txt
```

`requirements/base.txt` contains shared runtime dependencies, `requirements/prod.txt` adds production runtime dependencies, `requirements/dev.txt` adds test/lint tooling, and `requirements/laya.txt` adds the optional Laya router. The backend Docker image installs `requirements/prod.txt`. Without the optional Laya dependency, the app logs a warning and falls back to pass-through routing unless `ENABLE_LAYA_ROUTER=false` is set explicitly.

Create `backend/.env` from `backend/.env.example`:
```bash
cp backend/.env.example backend/.env
```

| Variable | Purpose |
|---|---|
| `POSTGRES_USER` | Database username |
| `POSTGRES_PASSWORD` | Database password |
| `POSTGRES_HOST` | Database host (e.g. `localhost`; Compose overrides to `postgres`) |
| `POSTGRES_PORT` | Database port (defaults to `5432`; Compose overrides to `5432`) |
| `POSTGRES_DB` | Database name |
| `POSTGRES_SSLMODE` | Optional PostgreSQL SSL mode (e.g. `require` for Neon/Supabase) |
| `SECRET_KEY` | Required secret used to sign and verify JWTs; use a long random value |
| `CORS_ORIGINS` | Comma-separated frontend origins allowed to call the API (defaults to localhost origins) |
| `LLM_API_KEY` | OpenRouter API key for the agent |
| `LLM_BASE_URL` | LLM gateway base URL (e.g. `https://openrouter.ai/api/v1`) |
| `LLM_MODEL` | Chat model for the agent |
| `EMBEDDING_MODEL` | Embedding model for policy RAG |
| `ADMIN_EMAILS` | Comma-separated emails that get admin agent tools |
| `MCP_ENABLE_CHECKOUT` | Set to `true` to expose the customer `checkout_cart` MCP tool (disabled by default) |
| `MCP_ALLOWED_HOSTS` | Optional comma-separated allowed Host headers for MCP DNS-rebinding protection |
| `MCP_ALLOWED_ORIGINS` | Optional comma-separated allowed Origin headers for MCP DNS-rebinding protection |

Seed demo data (optional, products, users, reviews, carts):
```bash
env/bin/python seed.py
```
Seeded demo users share the password `Password123!` (e.g. `alex.morgan@example.com`).

Run the API (http://localhost:8000, auto-reloads on change):
```bash
env/bin/python main.py
```

### Frontend
```bash
cd frontend
npm ci
```

Ensure `frontend/.env` points at the API and optional image host:
```
REACT_APP_BACKEND_URL=http://localhost:8000
REACT_APP_AWS_S3_BASE_URL=https://amazonaws.com
```

Start the dev server (http://localhost:3000):
```bash
npm start
```

### Code Quality
Pre-commit hooks (ruff check/format, mypy, whitespace) run on every commit:
```bash
pre-commit install
pre-commit run --all-files
```

## API Overview
| Method | Endpoint | Description |
|---|---|---|
| POST | `/register` | Create an account |
| POST | `/token` | Log in, returns a JWT |
| GET | `/products` | List/search products |
| GET | `/products/{slug}` | Product details with sizes and stock |
| GET/POST | `/product/{slug}/review` | Read/write reviews |
| GET | `/cart` | Current user's cart |
| POST | `/cart` | Add an item |
| PUT/DELETE | `/cart/{item_id}` | Update quantity / remove |
| GET | `/cart/price` | Subtotal, tax, total |
| POST | `/checkout` | Convert cart to an order (stock validated) |
| GET | `/orders` | Order history, newest first |
| POST | `/agent/chat` | Chat with the AI agent |
| POST | `/agent/chat/stream` | Streaming agent responses |
| POST/GET/DELETE | `/mcp` | Authenticated MCP Streamable HTTP endpoint (Bearer JWT; `/api/mcp` through Nginx) |

### MCP Server
The MCP endpoint uses the MCP Streamable HTTP transport at `/mcp` (locally `http://localhost:8000/mcp`; through Nginx `http://localhost/api/mcp`). Every tool call must include the JWT returned by `POST /token` as `Authorization: Bearer <token>`. The server resolves the user and role from the token, exposes customer tools only to customer accounts and admin analytics tools only to admin accounts, and leaves `checkout_cart` unregistered unless `MCP_ENABLE_CHECKOUT=true`.

## Deployment

### Self-Hosted Docker Compose
To publish images for the self-hosted stack, manually run the **Build and Push Docker Images** workflow in GitHub Actions:
1. The workflow runs CI and builds the Docker images for the frontend, backend, and Nginx.
2. It pushes them to Docker Hub.
3. Watchtower on the host server pulls the new images and restarts the containers.

The host server must have Docker and Watchtower installed. Runtime configuration can live in `backend/.env.docker` (or `backend/.env`) and is referenced by `docker-compose.yml`; PostgreSQL runs as the `postgres` container with a health check. Set a production `SECRET_KEY`, `CORS_ORIGINS` to the public frontend origin, and `MCP_ALLOWED_HOSTS` to the public API hostname.

The default backend image excludes the heavy Laya router dependencies. To build it with Laya enabled, run `docker compose build --build-arg INSTALL_LAYA=true backend` before starting the stack.

### Free / Managed Hosting
The frontend and backend can be deployed separately without Nginx, pgAdmin, or Watchtower:

1. **Database:** create a managed PostgreSQL database (for example Neon, Supabase, or Render PostgreSQL), set `POSTGRES_*` on the backend, and run `env/bin/python seed.py` once against it.
2. **Backend:** deploy the repository's `backend/` directory as a Docker web service (for example Render or Railway). Set:
   - `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, and `POSTGRES_SSLMODE=require` when the provider requires SSL
   - `SECRET_KEY` (long random value), `CORS_ORIGINS=https://<frontend-domain>`
   - `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, `EMBEDDING_MODEL`, `ADMIN_EMAILS`
   - `MCP_ALLOWED_HOSTS=<backend-hostname>` (and `MCP_ALLOWED_ORIGINS` only for browser-based MCP clients)
   - `MCP_ENABLE_CHECKOUT=false` unless the customer checkout MCP tool is intentionally enabled
   - optionally `ENABLE_LAYA_ROUTER=false` on low-memory or cold-start-limited instances
3. **Frontend:** deploy the repo root to Vercel (the root `vercel.json` builds `frontend/` and configures SPA rewrites) or deploy `frontend/` to Netlify or Cloudflare Pages with build command `npm run build`, output directory `build`, and an SPA fallback to `/index.html`. Set `REACT_APP_BACKEND_URL` to the public backend URL and `REACT_APP_AWS_S3_BASE_URL` if images use the S3 base path.

For Render free web services, set the GitHub Actions repository variable `RENDER_BACKEND_URL` to the backend base URL (for example `https://<backend-hostname>`). The `Keep Render Backend Awake` workflow pings `/health` every 5 minutes to prevent the service from spinning down after 15 minutes of inactivity. Scheduled workflows run only from the default branch, and an always-awake free service consumes most of Render's 750 monthly free instance hours.

The MCP endpoint is available directly on the hosted backend at `/mcp` (for example `https://<backend-hostname>/mcp`).
