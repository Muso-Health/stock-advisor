# CLAUDE.md — stock-advisor

## What this is
Deterministic stock service exposing three tools to the supervision copilot: a reallocation
decision (pure domain logic) and two consumption predictors (ports, mocked for now). Package
`stock_advisor` (Python 3.12, FastAPI, pydantic-settings).

## Working rules
- TDD on every unit: write the failing test first, implement, run, iterate.
- Run `python scripts/gate.py` (ruff, ruff format --check, mypy --strict, pytest) before every
  commit; the full gate must be green before work is reported done. CI runs the same gate.
- Commit to the currently checked-out branch only. Never create a branch, never push.
- No commit attribution: no Co-Authored-By, no Claude-Session trailer; Claude is not the author.
- No gcloud, no deploys: agents write `scripts/deploy/*` but never run them for real; tests run
  them only as dry runs with gcloud/curl stubbed. Secret versions are pinned, never `latest`.
  See `docs/deploy.md`.
- Identifiers and filenames fully in English. Say CHW, never ASC.
- Minimal comments; names and tests carry the meaning.
- Tests never touch the network.
- Any API change: run `python scripts/dump_openapi.py`; a test fails while
  `contract/openapi.json` is stale.

## Architecture: strict hexagonal (ports & adapters)
```
src/stock_advisor/
  domain/
    reallocation   Holder, Assessment, Transfer, ReallocationPlan (value objects) and
                   plan_reallocation(): pure, deterministic, no port
    prediction     PredictionWindow, WindowUnit, ChwScope, PredictedQuantity, NoPrediction
  application/
    ports/         SupervisorResupplyPredictorPort, ChwConsumptionPredictorPort (ABC)
  adapters/mock/   MockSupervisorResupplyPredictor, MockChwConsumptionPredictor
  config/          Settings (env) and build_container (adapter selection, AdapterNotAvailable)
  api/             FastAPI app, routers (reallocation, predict, health, manifest), schemas, auth
  main.py          `app` for uvicorn
```
- Every external dependency is a PORT. Mock and real adapters implement the SAME port and are
  chosen by settings in `config/container.py`; swapping one never touches domain/application.
- Real adapters go in `adapters/<name>/` and register under `real` in `build_container`. Until
  built, selecting `real` raises `AdapterNotAvailable` at startup. Mocks stay the default.
- Mocks are deterministic; product id `no-prediction` yields a `NoPrediction`.
- Tactical DDD only where it pays: value objects, no aggregates or repositories.
- Dependencies point inward: domain imports nothing else; application imports only domain;
  adapters implement application ports; api maps typed Pydantic models to/from the domain.
- Every request/response is an explicit Pydantic model; inputs forbid extra fields.
- `TRIAL_CREDENTIAL` set → every POST requires `X-Api-Key`, compared with
  `hmac.compare_digest`; health and manifests stay public.
- Each tool has its own manifest at `/.well-known/ai-system-manifest/{tool}.json` declaring its
  trial endpoint (the matching POST), JSON in/out and the `X-Api-Key` credential header.
