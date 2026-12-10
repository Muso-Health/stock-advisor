#!/usr/bin/env bash
# Release: build -> deploy -> smoke, one environment at a time.
#   scripts/deploy/promote.sh test
#   CONFIRM_PROD=yes scripts/deploy/promote.sh prod
# DRY_RUN=1 prints every command and runs none. prod refuses to start without
# CONFIRM_PROD=yes, even for a dry run. No secret value is ever printed: the trial credential is
# mounted by Secret Manager name at the version pinned in the config; smoke.sh does the smoke step.
# The image tag is the commit, so prod at the commit test ran reuses test's image.
set -euo pipefail

usage() {
  printf 'usage: [DRY_RUN=1] [CONFIRM_PROD=yes] %s test|prod\n' "$0" >&2
  exit 2
}

ENVIRONMENT="${1:-}"
case "${ENVIRONMENT}" in
  test|prod) ;;
  *) usage ;;
esac

if [[ "${ENVIRONMENT}" == "prod" && "${CONFIRM_PROD:-}" != "yes" ]]; then
  printf 'ERROR: prod needs CONFIRM_PROD=yes\n' >&2
  exit 1
fi

DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(git -C "${DEPLOY_DIR}" rev-parse --show-toplevel)"
DRY_RUN="${DRY_RUN:-0}"
export DRY_RUN
# shellcheck source=/dev/null
source "${DEPLOY_DIR}/config/${ENVIRONMENT}.env"

TAG="$(git -C "${REPO_ROOT}" rev-parse --short=12 HEAD)"
IMAGE="${REGISTRY}/${IMAGE_NAME}:${TAG}"

step() { printf '\n==> %s\n' "$*"; }

run() {
  printf '    $'
  printf ' %q' "$@"
  printf '\n'
  if [[ "${DRY_RUN}" != "1" ]]; then
    "$@"
  fi
}

build() {
  step "Build ${IMAGE}"
  if [[ "${DRY_RUN}" != "1" ]] && gcloud artifacts docker images describe "${IMAGE}" \
      --project="${PROJECT_ID}" >/dev/null 2>&1; then
    printf '    already built\n'
    return
  fi
  run gcloud builds submit "${REPO_ROOT}" --tag="${IMAGE}" --project="${PROJECT_ID}"
}

deploy() {
  step "Deploy ${SERVICE} (${ENVIRONMENT})"
  local env_vars
  env_vars="SUPERVISOR_RESUPPLY_PREDICTOR_ADAPTER=${SUPERVISOR_RESUPPLY_PREDICTOR_ADAPTER}"
  env_vars+=",CHW_CONSUMPTION_PREDICTOR_ADAPTER=${CHW_CONSUMPTION_PREDICTOR_ADAPTER}"
  env_vars+=",DEFAULT_REALLOCATION_MARGIN=${DEFAULT_REALLOCATION_MARGIN}"
  run gcloud run deploy "${SERVICE}" \
    --image="${IMAGE}" \
    --region="${REGION}" \
    --project="${PROJECT_ID}" \
    --service-account="${SERVICE_ACCOUNT}" \
    --allow-unauthenticated \
    --set-env-vars="${env_vars}" \
    --set-secrets="TRIAL_CREDENTIAL=${TRIAL_CREDENTIAL_SECRET}:${TRIAL_CREDENTIAL_SECRET_VERSION}"
}

smoke() {
  "${DEPLOY_DIR}/smoke.sh" "${ENVIRONMENT}"
}

build
deploy
smoke
step "${SERVICE} runs ${IMAGE}"
