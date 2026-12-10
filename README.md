# stock-advisor

Deterministic stock service behind three tools the supervision copilot calls:

| Tool | Endpoint | Kind |
|---|---|---|
| reallocation | `POST /v1/reallocation` | pure domain logic |
| supervisor-resupply-predictor | `POST /v1/predict/supervisor-resupply` | port, mock adapter |
| chw-consumption-predictor | `POST /v1/predict/chw-consumption` | port, mock adapter |

Also: `GET /health`, `GET /health/ready`, a manifest index at
`/.well-known/ai-system-manifest.json` and one manifest per tool at
`/.well-known/ai-system-manifest/{tool}.json`. The contract is published in
`contract/openapi.json`.

## Reallocation
For each candidate: `floor = need + margin` (margin defaults to
`DEFAULT_REALLOCATION_MARGIN`), `removable = max(0, on_hand - floor)`. The required quantity is
pulled from the largest `removable` first (ties by `chw_id`) until covered; otherwise the
response reports `covered: false` and the `shortfall`.

```json
POST /v1/reallocation
{"product_id": "ors", "required_quantity": 10,
 "candidates": [{"chw_id": "chw-a", "on_hand": 20, "need": 5, "margin": 2}]}
```

## Predictors
Request: `{"window": {"unit": "day|week|month", "count": n}, "products": ["ors", ...]}`, plus
`"scope": {"chw_ids": [...]}` or `"scope": {"all": true}` for CHW consumption. Each product
comes back as `{"status": "predicted", quantity, lower, upper}` or
`{"status": "no_prediction", reason}`. The mocks return canned figures and `no_prediction` for
the product id `no-prediction`.

## Settings (environment)
| Variable | Default | |
|---|---|---|
| `SUPERVISOR_RESUPPLY_PREDICTOR_ADAPTER` | `mock` | `mock` or `real` (`real` is not built: startup fails with `AdapterNotAvailable`) |
| `CHW_CONSUMPTION_PREDICTOR_ADAPTER` | `mock` | same |
| `DEFAULT_REALLOCATION_MARGIN` | `0` | margin used when a candidate gives none |
| `TRIAL_CREDENTIAL` | unset | when set, every POST requires a matching `X-Api-Key` header |
| `PUBLIC_BASE_URL` | unset | base of the trial endpoints in manifests (else `https://<Host>`) |

## Development
```bash
pip install -e ".[dev]"
python scripts/gate.py            # ruff, ruff format --check, mypy --strict, pytest
python scripts/dump_openapi.py    # refresh contract/openapi.json after API changes
uvicorn stock_advisor.main:app --reload
docker build -t stock-advisor .   # --build-arg *_PREDICTOR_ADAPTER=mock|real
```

## Deploy
Cloud Run via `scripts/deploy/promote.sh test|prod` (`DRY_RUN=1` to preview,
`CONFIRM_PROD=yes` for prod). See [docs/deploy.md](docs/deploy.md) for the config and what must be
provisioned by hand.
