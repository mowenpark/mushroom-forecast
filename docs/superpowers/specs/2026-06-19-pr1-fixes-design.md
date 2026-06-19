# PR #1 fix sweep + boot verification

**Date:** 2026-06-19
**PR:** https://github.com/mowenpark/mushroom-forecast/pull/1
**Scope:** Fix the 14 correctness/boot-blocking review comments from Copilot on PR #1. Prove the app boots and a real endpoint works against Postgres+Redis. Defer three quality-only items to follow-up issues.

## Bugs grouped by failure mode

### Group A — Boot blockers (TypeError at startup)
- `app/db/session.py` — `pool_size` / `max_overflow` passed unconditionally; `NullPool` rejects them. Fix: build engine kwargs conditionally on the chosen pool class.
- `app/api/deps.py:get_redis` — second `yield` in `except` violates FastAPI's dependency protocol. Fix: try/except around Redis init, yield `None` on failure, single yield per branch.

### Group B — Runtime errors when endpoints are hit
- `app/services/geospatial/spatial_queries.py`, `app/api/v1/endpoints/observations.py`, `app/api/v1/endpoints/weather.py` — `location` is PostGIS `Geography`, but `ST_X`/`ST_Y` and `ST_DWithin` get raw geometry. Fix: cast column to `Geometry` for `ST_X`/`ST_Y`; cast query point to `Geography` for `ST_DWithin` (geography↔geography, meters work naturally).
- `app/services/geospatial/spatial_queries.py` — `import numpy as np` at bottom of file but referenced above. Move to top.
- `app/api/v1/endpoints/observations.py` — `start_date`/`end_date` typed `str`; `source` regex is lowercase but stored enum names are uppercase (`INATURALIST`). Fix: use `date` for query params; convert source string to `ObservationSource(source)` enum before filtering.
- `app/models/database/observation.py` — `coordinate_uncertainty_meters` mapped as `Integer`; migration is `Float`. Change mapping to `Float`.
- `app/models/database/weather.py` — `date` column annotated `datetime`; should be `date`.

### Group C — Correctness bugs that don't crash but produce wrong behavior
- `app/services/data_ingestion/cache.py` — `redis_client` included in cache-key generation produces unstable keys (object repr has memory address). Fix: drop service-object kwargs (`redis_client`, `db`) before hashing.
- `app/services/data_ingestion/weather_api.py` — `daily` passed as Python list serializes to `daily=a&daily=b`; Open-Meteo expects `daily=a,b,c`. Fix: `",".join(...)` in both historical and forecast.
- `tests/conftest.py` — overrides `get_db` but routes depend on `get_db_session`; the override never fires and tests would hit the real DB. Fix: override `get_db_session`.
- `app/schemas/common.py` — `error_code: str = None`, `task_id: str = None` should be `Optional[str] = None`.

### Group D — Deferred to follow-up GitHub issues
- `cache.py` `KEYS` → `SCAN` (perf, not correctness)
- `inaturalist.py` semaphore → real token-bucket rate limiter (semantic mismatch; current code still throttles concurrency)
- Cache decorator unit tests

## Verification plan (the bar: real end-to-end against the actual stack)

1. `docker-compose up -d db redis` — stack healthy.
2. `alembic upgrade head` — migrations apply (proves PostGIS extension + schema land).
3. Boot the API (uvicorn directly or via docker compose) — proves Group A fixes.
4. `GET /health` → 200 + `database: healthy`.
5. Run `scripts/seed_species.py`, then `GET /api/v1/species/` — returns seeded rows (proves DB session wiring + the conftest-discovered override target is correct in real routes).
6. Direct SQL insert of one observation with a geography point, then `GET /api/v1/observations/?bbox=-180,-90,180,90` — returns the observation. This is the canary for Group B PostGIS casts.

If any step fails, fix root cause before continuing.

## Branching & commit hygiene

- All work on existing `initial-commit` branch (the PR branch).
- One commit per bug group (A, B, C) — reviewable chunks.
- Update PR description with a checklist mapping each Copilot comment → commit.
- File 3 follow-up issues for Group D before requesting re-review.

## Out of scope

- Rewriting the `cached()` decorator beyond the key-stability fix.
- Implementing the iNaturalist token bucket.
- New tests beyond what's needed for the conftest fix to make existing tests pass.
- ML / prediction code (not flagged, not on boot path).
