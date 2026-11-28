#!/usr/bin/env bash
set -eu

if [[ "${1:-}" != "" && "${1:-}" != "--config-only" ]]; then
  printf 'Usage: %s [--config-only]\n' "$0" >&2
  exit 2
fi
repo=$(git rev-parse --show-toplevel)
scratch=$(mktemp -d)
project="u3t01-fresh-$$"

cleanup() {
  local result=$?
  if [[ -d "$scratch/checkout/.git" && "${stack_started:-}" == "yes" ]]; then
    (cd "$scratch/checkout" && docker compose -p "$project" down) || true
  fi
  rm -rf -- "$scratch"
  if [[ $result -eq 0 ]]; then printf 'RESULT: PASS\n'; else printf 'RESULT: FAIL\n'; fi
}
trap cleanup EXIT

git clone --quiet --no-local "$repo" "$scratch/checkout"
cd "$scratch/checkout"
cp .env.example .env
test ! -e corpus
test ! -e SimSCE_supervised_full
docker compose config --quiet
git check-ignore -q .env
git check-ignore -q .cache/own-model/model.safetensors
printf 'Fresh clone and Compose configuration validated.\n'

if [[ "${1:-}" == "--config-only" ]]; then exit 0; fi
docker info --format '{{.ServerVersion}}' >/dev/null
export API_PORT=18200 POSTGRES_PORT=18201 REDIS_PORT=18202 MINIO_PORT=18203 MINIO_CONSOLE_PORT=18204 FLOWER_PORT=18205
if [[ -f "$repo/.cache/own-model/model.safetensors" ]]; then
  export OWN_MODEL_DIR="$repo/.cache/own-model"
fi
stack_started=yes
docker compose -p "$project" up --build -d --wait --wait-timeout 180
mkdir -p analysis/out
docker compose -p "$project" run --rm --no-deps -v ./analysis/out:/app/analysis/out api \
  python -m scripts.smoke_retrieval --url http://api:8000
