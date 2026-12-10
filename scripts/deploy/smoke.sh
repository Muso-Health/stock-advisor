#!/usr/bin/env bash
# Smoke check of a deployed environment: health, readiness and the three tool manifests, then
# one call to each tool's POST endpoint with a small sample body.
#   [DRY_RUN=1] scripts/deploy/smoke.sh test|prod [URL]
# Without URL the Cloud Run service URL is looked up. The trial credential is read from Secret
# Manager at its pinned version, sent on stdin, and never printed; when it is empty or cannot be
# read, the POST checks are skipped. DRY_RUN=1 prints every command, runs none.
set -euo pipefail

usage() {
  printf 'usage: [DRY_RUN=1] %s test|prod [URL]\n' "$0" >&2
  exit 2
}

ENVIRONMENT="${1:-}"
case "${ENVIRONMENT}" in
  test|prod) ;;
  *) usage ;;
esac

DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DRY_RUN="${DRY_RUN:-0}"
# shellcheck source=/dev/null
source "${DEPLOY_DIR}/config/${ENVIRONMENT}.env"
URL="${2:-}"
MANIFESTS=(reallocation supervisor-resupply-predictor chw-consumption-predictor)

step() { printf '\n==> %s\n' "$*"; }

run() {
  printf '    $'
  printf ' %q' "$@"
  printf '\n'
  if [[ "${DRY_RUN}" != "1" ]]; then
    "$@"
  fi
}

service_url() {
  if [[ -n "${URL}" ]]; then printf '%s' "${URL%/}"; return; fi
  if [[ "${DRY_RUN}" == "1" ]]; then printf 'https://<%s-url>' "${SERVICE}"; return; fi
  gcloud run services describe "${SERVICE}" --region="${REGION}" \
    --project="${PROJECT_ID}" --format='value(status.url)'
}

# Writes the trial credential to stdout without echoing it; a dry run yields a placeholder.
read_credential() {
  if [[ "${DRY_RUN}" == "1" ]]; then
    printf '<redacted>'
    return
  fi
  gcloud secrets versions access "${TRIAL_CREDENTIAL_SECRET_VERSION}" --secret="${TRIAL_CREDENTIAL_SECRET}" \
    --project="${PROJECT_ID}"
}

public_checks() {
  run curl --fail --silent --show-error --max-redirs 0 "${url}/health"
  printf '\n'
  run curl --fail --silent --show-error --max-redirs 0 "${url}/health/ready"
  printf '\n'
  local tool
  for tool in "${MANIFESTS[@]}"; do
    run curl --fail --silent --show-error --max-redirs 0 \
      "${url}/.well-known/ai-system-manifest/${tool}.json"
    printf '\n'
  done
}

# post_check <path> <json body> <python expression on the decoded body b> <expected shape>
post_check() {
  local path="$1" body="$2" check="$3" shape="$4" out status json
  printf '    $ curl --silent --show-error --max-redirs 0 --request POST'
  printf ' --header %q --header %q --data %q --write-out %q %q\n' \
    "X-Api-Key: <redacted>" "Content-Type: application/json" "${body}" \
    '\n%{http_code}' "${url}${path}"
  printf '    then: HTTP 200 and %s\n' "${shape}"
  if [[ "${DRY_RUN}" == "1" ]]; then
    return 0
  fi
  out="$(curl --silent --show-error --max-redirs 0 --request POST \
    --header @- --header "Content-Type: application/json" --data "${body}" \
    --write-out '\n%{http_code}' "${url}${path}" <<<"X-Api-Key: ${credential}")"
  status="${out##*$'\n'}"
  json="${out%$'\n'*}"
  if [[ "${status}" != "200" ]]; then
    printf 'ERROR: %s returned HTTP %s, expected 200 without redirect\n' "${path}" "${status}" >&2
    exit 1
  fi
  if ! python3 -c "
import json, sys
b = json.load(sys.stdin)
sys.exit(0 if isinstance(b, dict) and ${check} else 1)
" <<<"${json}"; then
    printf 'ERROR: %s did not return %s\n' "${path}" "${shape}" >&2
    exit 1
  fi
  printf '    %s OK: HTTP 200 with %s\n' "${path}" "${shape}"
}

tool_checks() {
  local credential
  printf '    $ gcloud secrets versions access %q --secret=%q --project=%q\n' \
    "${TRIAL_CREDENTIAL_SECRET_VERSION}" "${TRIAL_CREDENTIAL_SECRET}" "${PROJECT_ID}"
  credential="$(read_credential 2>/dev/null)" || credential=""
  if [[ -z "${credential}" ]]; then
    printf '    SKIP tool checks: the trial credential secret is empty or unreadable\n'
    return 0
  fi
  post_check /v1/reallocation \
    '{"product_id":"ors","required_quantity":5,"candidates":[{"chw_id":"smoke-a","on_hand":10,"need":2},{"chw_id":"smoke-b","on_hand":4,"need":3}]}' \
    'isinstance(b.get("transfers"), list) and isinstance(b.get("covered"), bool)' \
    'transfers and covered'
  post_check /v1/predict/supervisor-resupply \
    '{"window":{"unit":"week","count":1},"products":["ors"]}' \
    'isinstance(b.get("predictions"), list)' \
    'a predictions array'
  post_check /v1/predict/chw-consumption \
    '{"window":{"unit":"week","count":1},"products":["ors"],"scope":{"all":true}}' \
    'isinstance(b.get("predictions"), list)' \
    'a predictions array'
}

step "Smoke-check ${SERVICE} (${ENVIRONMENT})"
url="$(service_url)"
public_checks
tool_checks
