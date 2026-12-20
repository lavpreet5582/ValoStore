# ValoStore

A VALORANT personal store companion — daily store offers, Night Market, bundles, wishlist tracking, offer history, and a VP→INR calculator, alongside weapon/skin browsing and player lookup.

> Fan project — not affiliated with or endorsed by Riot Games. Store offers shown by the default `mock` provider are **sample data** built from real skin catalog data — they are not your actual in-game store.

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
│   │   ├── api/v1/           # Route handlers (auth, items, valorant, store, wishlist, notifications, settings)
│   │   ├── core/             # Config, DB client, security/JWT
│   │   ├── models/           # DB models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # riot.py, valorant_api.py, store_provider.py, store_service.py, wishlist_service.py
│   │   └── main.py           # App entrypoint + CORS
│   ├── .env.example          # Environment template
│   └── requirements.txt
└── frontend/                 # Next.js application
    ├── app/                  # Routes: /, /dashboard, /store, /night-market, /wishlist, /history, /bundles, /settings, /valorant, ...
    ├── components/           # UI components (shadcn + store/* + app shell)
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
| `JWT_SECRET` | Token signing secret — **required when `DEBUG=false`** | — |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT lifetime | `1440` |
| `STORE_PROVIDER` | Store data provider: `mock`, `manual`, or `riot` (stub) | `mock` |
| `STORE_DAILY_RESET_HOUR_UTC` | UTC hour when daily offers rotate | `0` |
| `STORE_NIGHT_MARKET_RESET_WEEKDAY` | Weekly Night Market reset weekday (0=Mon) | `3` |
| `STORE_NIGHT_MARKET_RESET_HOUR_UTC` | UTC hour for weekly reset | `0` |
| `CORS_ORIGINS` | Comma-separated allowed browser origins (never `*` — credentials are used) | `http://localhost:3000` |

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
| `NEXT_PUBLIC_API_URL` | Backend base URL — `http://localhost:8000` on desktop; `http://<LAN-IP>:8000` for phones on the same Wi-Fi (also add that origin to backend `CORS_ORIGINS`); your Render URL in production | `http://localhost:8000` |

## Features

- **Personal dashboard** — `/dashboard` overview with provider status, wallet placeholder, wishlist stats, and store rotation countdown
- **Store offers** — daily store (4 offers), Night Market (6 offers), featured bundles; offers carry skin UUID, name, weapon, icon, tier, prices, discount %, currency, expiration, and source
- **Wishlist** — per-user wishlist persisted in MongoDB with duplicate prevention, search, skin preview, and matching against recorded offers
- **Offer history** — record manual offers or save entries; powers the `manual` provider
- **VP → INR calculator** — user-configured regional VP pack prices (stored in `user_settings`) with proportional value, minimum purchase cost, and leftover VP
- **Storefront** — product grid backed by MongoDB `items` collection
- **Auth** — email/password signup & login, JWT sessions (`/api/v1/auth/*`); all personal endpoints derive the user from the JWT
- **Valorant catalog** — weapons → skins → chroma variants & upgrade levels, with images and in-game style videos
- **Player lookup** — resolve `name#tag` Riot IDs and view recent match history
- **PWA** — installable service worker; `/api/` responses are never cached
- **Responsive** — mobile-first layout, desktop sidebar + mobile bottom nav, skeleton loading states

## API endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Liveness check |
| `GET` | `/health/db` | Database readiness probe (pings MongoDB) |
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
| `GET` | `/api/v1/store/daily` | Daily store offers (JWT) |
| `GET` | `/api/v1/store/night-market` | Night Market offers (JWT) |
| `GET` | `/api/v1/store/bundles` | Featured bundle offers (JWT) |
| `GET` | `/api/v1/store/history?market_type=&date_from=&date_to=&page=` | Paginated offer snapshots (JWT) |
| `POST` | `/api/v1/store/entries` | Add a manual offer (JWT) |
| `DELETE` | `/api/v1/store/entries/{id}` | Delete a recorded offer (JWT) |
| `GET` | `/api/v1/store/wallet` | Wallet info from provider (JWT) |
| `GET` | `/api/v1/store/inventory` | Inventory from provider (JWT) |
| `GET` | `/api/v1/wishlist?q=` | List wishlist, optional name/uuid filter (JWT) |
| `POST` | `/api/v1/wishlist` | Add skin to wishlist (JWT, 409 on duplicate) |
| `DELETE` | `/api/v1/wishlist/{skin_uuid}` | Remove skin from wishlist (JWT) |
| `GET` | `/api/v1/notifications/preferences` | Notification preferences (JWT) |
| `PUT` | `/api/v1/notifications/preferences` | Update notification preferences (JWT) |
| `GET` | `/api/v1/settings` | User settings incl. VP packs (JWT) |
| `PUT` | `/api/v1/settings` | Update user settings (JWT) |

### Store providers

`app/services/store_provider.py` defines the `StoreProvider` interface (`get_daily_store`, `get_night_market`, `get_featured_bundles`, `get_wallet`, `get_inventory`) with three implementations:

- **`MockStoreProvider`** (default) — deterministic daily-rotating sample offers built from real valorant-api.com skin data (real UUIDs, icons, tiers). Clearly labelled `source: "mock"` / `is_mock_data: true` in API responses and badged "Sample" in the UI.
- **`ManualStoreProvider`** — serves offers the user entered via `POST /api/v1/store/entries`, filtered to the authenticated user, market type, current UTC rotation, and unexpired offers. Limits: 4 daily / 6 Night Market per rotation, enforced atomically via `store_counters`.
- **`RiotStoreProvider`** — stub returning `501`; reserved for a future **authorized** Riot integration. The app never collects Riot passwords, cookies, or session credentials.

Store rotations are computed in UTC (`app/services/rotation.py`): daily offers reset at `STORE_DAILY_RESET_HOUR_UTC`, Night Market weekly at `STORE_NIGHT_MARKET_RESET_WEEKDAY`/`_HOUR_UTC`. Manual entries default their `expiration_time` to the next rotation boundary; explicit expiration times must be timezone-aware and in the future.

`GET /api/v1/store/history` returns paginated immutable offer snapshots (`user_id`, `rotation_id`, `market_type`, `provider`, `offers`, `captured_at`, `expiration_time`) with `market_type`, `date_from`/`date_to`, `page`, and `page_size` filters. Mock and manual snapshots are distinguishable via `provider`/`is_mock_data`.

### Database collections

Created/indexed at startup (`app/main.py` lifespan — startup fails if required indexes cannot be created): `wishlists` (unique `user_id+skin_uuid`), `store_entries` (unique `user_id+skin_uuid+source+market_type+rotation_id`, plus `user_id+created_at`), `store_history` (unique `user_id+market_type+rotation_id+provider`, plus `user_id+captured_at`), `store_counters` (unique per user/market/rotation — enforces offer limits), `skin_catalogue` (unique `skin_uuid`, reserved for a synced catalogue), `notification_preferences` (unique `user_id`), `user_settings` (unique `user_id`).

#### Index migration

The legacy `store_entries` unique index `(user_id, skin_uuid, source)` prevented the same skin appearing in later rotations. `backend/app/services/migrations.py` backfills `market_type`/`rotation_id` on existing documents (derived from `created_at`, no data deleted) and swaps in the rotation-aware compound indexes — idempotent and safe to re-run. **It is never run automatically.** Apply it manually when ready:

```powershell
cd backend
python migrate.py
```

### Security notes

- `JWT_SECRET` has no fallback outside `DEBUG=true`; `settings.validate()` runs at startup and rejects missing secrets and wildcard CORS origins.
- The frontend clears expired/invalid sessions on any `401` and redirects to `/login`.
- CORS origins come from `CORS_ORIGINS` (comma-separated). Use explicit dev/LAN/production origins — never `*` with credentials.

### Testing

```powershell
cd backend
python -m pytest tests -q
```

51 unit tests cover providers, rotation boundaries, offer limits (incl. concurrent creation), cross-user isolation, JWT expiry, CORS config, history snapshots, and the index migration (in-memory fakes, no database required). Frontend: `cd frontend && npx tsc --noEmit && npm run build`.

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
