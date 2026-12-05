# ValoStore

A Valorant-themed digital storefront — browse weapons, skins, chroma variants, and upgrade levels with live data, look up player stats, and buy items.

> Fan project — not affiliated with or endorsed by Riot Games.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 15 (App Router) + TypeScript |
| Styling | Tailwind CSS v4 + shadcn/ui |
| PWA | Web manifest + service worker |
| Backend | Python + FastAPI |
| Database | MongoDB Atlas (PyMongo Async) |
| Validation | Pydantic |
| Auth | JWT (bcrypt-hashed passwords) |
| Game data | Riot Games API + valorant-api.com |
| Hosting | Vercel (frontend) + Render (backend) |

## Project structure

```
ValoStore/
├── backend/                  # FastAPI application
│   ├── app/
│   │   ├── api/v1/           # Route handlers (auth, items, valorant)
│   │   ├── core/             # Config, DB client, security/JWT
│   │   ├── models/           # DB models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # riot.py, valorant_api.py integrations
│   │   └── main.py           # App entrypoint + CORS
│   ├── .env.example          # Environment template
│   └── requirements.txt
└── frontend/                 # Next.js application
    ├── app/                  # Routes: /, /login, /signup, /valorant, ...
    ├── components/           # UI components (shadcn + custom)
    ├── lib/api.ts            # Typed API client
    └── public/sw.js          # Service worker (PWA)
```

## Prerequisites

- Python 3.11+
- Node.js 20+
- MongoDB Atlas cluster (or local MongoDB)
- Riot Games API key (optional — see [Valorant data](#valorant-data))

## Backend setup

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env   # then fill in values
.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

### Environment variables (`backend/.env`)

| Variable | Description | Default |
|---|---|---|
| `MONGODB_URL` | MongoDB connection string (Atlas `mongodb+srv://...`) | `mongodb://localhost:27017` |
| `DATABASE_NAME` | Database name | `valostore` |
| `RIOT_API_KEY` | Riot Games API key | — |
| `RIOT_PLATFORM` | Account API platform (`americas`/`asia`/`europe`) | `asia` |
| `VALORANT_REGION` | Valorant shard (`na1`, `eu`, `ap`, `kr`, `br`, `latam`) | `ap` |
| `JWT_SECRET` | Token signing secret (**change in production**) | `dev-secret-change-me` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT lifetime | `1440` |

## Frontend setup

```powershell
cd frontend
npm install
copy .env.example .env   # optional: NEXT_PUBLIC_API_URL
npm run dev
```

App: http://localhost:3000

| Variable | Description | Default |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | Backend base URL | `http://localhost:8000` |

## Features

- **Storefront** — product grid backed by MongoDB `items` collection
- **Auth** — email/password signup & login, JWT sessions (`/api/v1/auth/*`)
- **Valorant catalog** — weapons → skins → chroma variants & upgrade levels, with images and in-game style videos
- **Player lookup** — resolve `name#tag` Riot IDs and view recent match history
- **PWA** — installable, offline-capable service worker
- **Responsive** — mobile-first layout with skeleton loading states

## API endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/auth/register` | Create account → JWT |
| `POST` | `/api/v1/auth/login` | Login → JWT |
| `GET` | `/api/v1/auth/me` | Current user (Bearer token) |
| `GET` | `/api/v1/items/` | List store items |
| `GET` | `/api/v1/valorant/status` | Diagnose Riot key permissions |
| `GET` | `/api/v1/valorant/player?riot_id=name#tag` | Resolve Riot ID → puuid |
| `GET` | `/api/v1/valorant/matches?riot_id=name#tag` | Recent matches |
| `GET` | `/api/v1/valorant/weapons` | All weapons + their skins |
| `GET` | `/api/v1/valorant/skins` | All skins (Riot → community fallback) |
| `GET` | `/api/v1/valorant/skins/{uuid}` | Skin detail: chromas, levels, videos |

## Valorant data

Two sources are used:

- **Riot Games API** (`app/services/riot.py`) — player lookup and match history via the shared Account API. Requires `RIOT_API_KEY` from [developer.riotgames.com](https://developer.riotgames.com). Dev keys expire every 24h.
- **valorant-api.com** (`app/services/valorant_api.py`) — weapons, skins, chromas, levels, tier info. No key required; responses are cached for 5 minutes.

> **Note:** Riot does not grant VALORANT (`/val/*`) endpoints to development keys — those return `403` until an approved production key is issued. The app automatically falls back to valorant-api.com for catalog data, so everything works with just a dev key.

VP prices shown are **estimates** derived from content tiers (Select 875 → Ultra 2475 VP).

## Deployment

- **Frontend → Vercel**: import the repo, set root directory to `frontend`, add `NEXT_PUBLIC_API_URL` env var.
- **Backend → Render**: create a Web Service from `backend/`, start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, add env vars from `.env.example`.
- Add the Render URL to the frontend's `NEXT_PUBLIC_API_URL` and to the backend's CORS allowed origins.

## License

MIT — fan project, not affiliated with Riot Games.
