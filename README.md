# Concert Tracker

Production-oriented MVP personal concert tracking backend built with FastAPI, SQLAlchemy, SQLite, Spotify, Ticketmaster, and SendGrid.

## Features

- Spotify OAuth import for followed artists, top artists, and recently played artists
- Spotify import is capped to 10 artists per source by default for a manageable MVP
- Tiered artist prioritization with manual watchlist support
- Ticketmaster-based event discovery with normalized concert storage
- Email alerts for newly discovered events plus a daily digest
- California-first geo filtering with optional US-wide tracking for tier-1 artists
- Deduplicated reminders and a scheduler that runs discovery every 6 hours

## Folder structure

```text
.
├── app
│   ├── agents
│   ├── api
│   │   └── routes
│   ├── clients
│   ├── core
│   ├── db
│   ├── models
│   ├── repositories
│   ├── scheduler
│   ├── schemas
│   └── services
├── tests
├── .env.example
├── requirements.txt
└── README.md
```

## Quick start

1. Create a virtual environment and install dependencies.
2. Copy `.env.example` to `.env` and fill in your credentials.
3. Run `uvicorn app.main:app`.
4. Open `http://127.0.0.1:8000/`.

## Project layout

- `app/agents`: ingestion, discovery, and notification agents
- `app/api`: FastAPI routes
- `app/clients`: provider and delivery adapters
- `app/core`: settings, logging, and shared HTTP helpers
- `app/db`: engine, session, and metadata bootstrap
- `app/models`: SQLAlchemy models
- `app/repositories`: data access helpers
- `app/services`: orchestration and digest logic
- `app/scheduler`: cron-compatible scheduled jobs
- `tests`: unit tests for prioritization, normalization, deduplication, and reminders

## API key setup

- Spotify: create an app at the Spotify Developer Dashboard, add `http://127.0.0.1:8000/api/v1/auth/spotify/callback` as a redirect URI, and set `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, and `SPOTIFY_REDIRECT_URI`.
- Ticketmaster: create a Discovery API app and set `TICKETMASTER_API_KEY`.
- SendGrid: create a sender identity, then set `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, and `ALERT_EMAIL_TO`.

## Local testing

- Create a virtual environment: `python3 -m venv .venv && source .venv/bin/activate`
- Install dependencies: `pip install -r requirements.txt`
- Start the API: `uvicorn app.main:app`
- Connect Spotify: `GET /api/v1/auth/spotify/connect`, finish OAuth, then call `POST /api/v1/sync/full`
- Run tests: `python3 -m pytest`
- Use `/api/v1/sync/full` after Spotify OAuth is connected to perform a manual sync.
- Run `python -m app.scheduler.runner` to execute the scheduled workflow once.

## MVP scope

- Provider support: Spotify + Ticketmaster
- Delivery: email only
- Core alerts: new event discovery and daily digest
- Presale/general sale fields are stored when Ticketmaster exposes them

## Deployment recommendation

Deploy the API as a container on Render, Fly.io, or Railway, move to managed PostgreSQL before production traffic, and run scheduling as a separate worker or platform cron. For the MVP, keep the service small: one web service for FastAPI and one scheduled worker for sync/digest processing.
