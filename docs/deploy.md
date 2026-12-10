# Deploy

Cloud Run, project `musohealth`, region `europe-west1`, one service per environment
(`stock-advisor-test`, `stock-advisor-prod`). The image is built by Cloud Build from the
`Dockerfile` and tagged with the commit (`git rev-parse --short=12 HEAD`).

```bash
DRY_RUN=1 scripts/deploy/promote.sh test        # print every command, run none
scripts/deploy/promote.sh test                  # build (unless already built) -> deploy -> smoke
CONFIRM_PROD=yes scripts/deploy/promote.sh prod
scripts/deploy/smoke.sh test [URL]              # smoke only
```

Non-secret settings live in `scripts/deploy/config/{test,prod}.env`. Both environments run the
mock predictors (`SUPERVISOR_RESUPPLY_PREDICTOR_ADAPTER=mock`,
`CHW_CONSUMPTION_PREDICTOR_ADAPTER=mock`) and `DEFAULT_REALLOCATION_MARGIN=0`. The trial
credential is mounted as `TRIAL_CREDENTIAL` from `stock-advisor-trial-credential:1`; versions are
always pinned, never `latest`.

## Provisioned by hand (once, before the first deploy)

1. **Runtime service account** `stock-advisor-run@musohealth.iam.gserviceaccount.com`, with
   `roles/secretmanager.secretAccessor` on the `stock-advisor-trial-credential` secret (nothing
   else: the service calls no other Google API).
2. **Artifact Registry** Docker repository `services` in `europe-west1`
   (`europe-west1-docker.pkg.dev/musohealth/services`), if it does not exist yet.
3. **Secret** `stock-advisor-trial-credential` in Secret Manager with a version `1` holding the
   trial key. A new key means a new version and a config change to pin it.
4. **Deployer IAM** for whoever runs `promote.sh`: submit Cloud Build builds
   (`roles/cloudbuild.builds.editor`) and read/write the registry
   (`roles/artifactregistry.writer`), deploy Cloud Run (`roles/run.admin`, needed for
   `--allow-unauthenticated`), act as the runtime account
   (`roles/iam.serviceAccountUser` on it), and read the secret for the smoke step
   (`roles/secretmanager.secretAccessor` on it). The Cloud Build service account needs push
   access to the `services` repository.

## Smoke check
Public GETs (`curl --fail --max-redirs 0`): `/health`, `/health/ready` and the three tool
manifests under `/.well-known/ai-system-manifest/`. Then one POST per tool with a sample body
and the `X-Api-Key` read from the pinned secret version and sent on stdin (never printed): HTTP
200 with `transfers`/`covered` for reallocation and `predictions` for each predictor. If the
secret is empty or unreadable, the POST checks are skipped with a `SKIP` notice.
