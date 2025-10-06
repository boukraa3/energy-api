# Energy API (FastAPI + SQLite) — No-install, free hosting (Render)

This repository is a minimal API that serves your dashboard V0.3.2.
It runs on Render.com free tier with a **persistent disk** at `/data`.

## Files
- `main.py`: FastAPI app exposing `/api/health`, `/api/meters`, `/api/readings`, and two admin ingestion endpoints.
- `requirements.txt`: Python dependencies.
- `render.yaml`: Render blueprint to deploy with **one click**.
- `meters_sample.json`, `readings_sample.json`: example payloads for ingestion via the Swagger UI (`/docs`).

## Deploy (browser-only)
1. Create a new GitHub repo (empty).
2. Upload these files (Add file → Upload files).
3. On Render.com → New → Blueprint → connect your repo → Render reads `render.yaml`.
4. Create the service; it provisions a 1GB disk at `/data` and starts the API.
5. When live, open `/api/health` → `{"ok":true}` and `/docs` to ingest data.

## Ingest examples
- POST `/api/admin/upsert_meters` with `meters_sample.json`
- POST `/api/admin/ingest_readings` with `readings_sample.json`

## Front-end (V0.3.2) configuration
In your dashboard page console:
```js
window.__API_BASE__ = "https://YOUR-RENDER-URL.onrender.com/api";
```
Then click “Recharger depuis l'API”.
