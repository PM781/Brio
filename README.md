# Brio — Stone Crushing Unit Production Management

A production, materials, and finance management system for a stone crushing
unit. The real company name, staff roster and machine list are kept out of
this repo on purpose: `backend/seed.py`, `backend/seed_staff.py` and
`frontend/src/config.js` are gitignored. Copy the matching `.example` file
(`seed.example.py`, `seed_staff.example.py`, `config.example.js`) to the
non-`.example` name and fill in the real details locally.

## Architecture

- **Site server** (deployed on a mini PC at the crusher site): FastAPI +
  Postgres, serves the app to every device over the site LAN/WiFi. Works
  fully offline day-to-day.
- **Cloud**: same schema, a second Postgres instance. Receives one-directional
  syncs from the site server whenever internet is available — a read
  replica for remote viewing, not a second writer.
- **Frontend**: a single React (Vite) PWA, served by whichever backend it's
  pointed at (site server during normal use, cloud if ever needed for remote
  admin).

See `backend/README.md` and `frontend/README.md` for setup.

## Repo layout

```
Brio/
  backend/     FastAPI app, models, migrations, sync job
  frontend/    React PWA
```

## Status

Schema and folder structure are in place; API routes are stubs (`# TODO`)
being filled in incrementally. See `backend/app/models/` for the full data
model — it mirrors the real weighbridge report and expense workbook
structures the business already uses, so column names should look familiar
rather than invented.
