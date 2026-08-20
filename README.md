# Claims Backend — Bug Fix Documentation

FastAPI backend for the **Seven-Step Inpatient Discharge and Cashless Claims** workflow.

---

## What Was Fixed

### 1. Critical Logic Bugs

#### `app/routers/intake.py` — `blocking_conditions` indentation
The allergy-check `break` statement was mis-indented, causing it to exit the outer function instead of the inner loop. Discharge blocking was never correctly evaluated.

#### `app/routers/intake.py` — `_next_seq` ID generation
Sequence IDs (`ST-`, `AUD-`) were generated using `ORDER BY column DESC LIMIT 1` with string sorting on prefixed IDs — `"ST-PAT-10482-009"` sorts *before* `"ST-PAT-10482-010"`. Replaced with a `COUNT(*)` row-count approach that is correct and collision-safe.

#### `app/routers/billing.py` — `unmatched_amount` hardcoded to `0.0`
`ledger_reconciler` always returned `unmatched_amount: 0.0` regardless of actual unmatched ledger entries. Now correctly sums amounts of charge entries with no matching order.

#### `app/routers/billing.py` — O(n²) membership test
`unmatched_amount` iterated entries testing `entry_id in unmatched_entries` against a **list**, making it O(n²). Converted to a `set` for O(1) lookups.

#### `app/routers/intake.py` — `create_audit` timestamp drift
`utc_now()` was called twice — once for the DB INSERT and once for the JSON response — so the two timestamps could differ. Captured once into `now` and reused.

---

### 2. API & Schema Bugs

#### `app/routers/claims.py` — `resource_types` schema mismatch
`fhir_payload_builder` returned `resource_types` as a list but the OpenAPI schema declared it as a `string`. Schema and response are now aligned as `array`.

#### `app/routers/queries.py` — 404 returned HTTP 200
`nhcx_query_gateway` returned a custom error dict with HTTP 200 when a query ID was missing. Changed to `raise HTTPException(status_code=404)`.

---

### 3. Configuration & Security

#### `app/routers/trigger.py` + `app/config.py` — Hardcoded secrets
`YOXA_TRIGGER_URL` and `YOXA_SECRET` were hardcoded inside `trigger.py`. Moved to `app/config.py` with `os.getenv()` fallbacks so they can be overridden via environment variables in production.

#### `app/routers/trigger.py` — Import after module-level statement
`from ..config import ...` appeared *after* `router = APIRouter()`. Moved to the top of the file.

---

### 4. Application Startup

#### `app/main.py` — Deprecated `@app.on_event("startup")`
FastAPI deprecated `on_event` in v0.93. Replaced with the modern `@asynccontextmanager` `lifespan` function.

#### `app/main.py` — Unused import
`API_TOKEN` was imported but never used. Removed.

---

### 5. Dead & Broken Code Removed

| Location | Dead code | Why removed |
|---|---|---|
| `app/db.py` | `next_sequence()` function | Unused; used broken string-sort approach already replaced by `_next_seq` |
| `app/routers/queries.py` | `seq = int(...)` | Computed but never used in the receipt string (extra DB query for nothing) |
| `app/seed.py` | `_ = credits` | No-op linter-suppressor line |
| `app/routers/clinical.py` | `import json as _json` inside functions | Re-imported on every HTTP request; hoisted to module level |

---

### 6. OpenAPI Specifications

#### `tools/generate_openapi.py` — Missing `patient-lookup` endpoint
`GET /api/patients/{patient_id}` was absent from the generation script. Added to the `OPS` list.

All **19 OpenAPI specs** under `yoxa/openapi/` were regenerated to reflect corrected schemas.

---

### 7. Test Suite (Added)

#### `tests/test_api.py` — 22-test pytest suite
Complete pytest coverage of all API endpoints using FastAPI `TestClient` and an in-memory SQLite database. All 22 tests pass.

#### `tests/test_api.py` — Test isolation
The `app.db._conn` global singleton leaked state between tests. The `setup_db` fixture now resets `_conn = None` before each test, giving every test a fresh database.

---

## Running Locally

```bash
pip install -r requirements.txt
python -m app.main
```

## Running Tests

```bash
pip install pytest
python -m pytest tests/test_api.py -v
```

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_PATH` | `./claims.db` | SQLite database path |
| `API_TOKEN` | *(empty)* | Bearer token — auth disabled if empty |
| `APP_HOST` | `0.0.0.0` | Uvicorn bind host |
| `APP_PORT` | `8000` | Uvicorn bind port |
| `YOXA_TRIGGER_URL` | *(see config.py)* | Yoxa workflow trigger URL |
| `YOXA_SECRET` | *(see config.py)* | Yoxa deployment secret |
