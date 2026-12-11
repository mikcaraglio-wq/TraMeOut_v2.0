#!/usr/bin/env bash
# Build, push and deploy new versions of TraMeOut to Google Cloud Run.
#
#   scripts/deploy-cloud-run.sh            # backend + frontend
#   scripts/deploy-cloud-run.sh backend    # only the API
#   scripts/deploy-cloud-run.sh frontend   # only the web pages
#
# This only UPDATES existing services. The one-time setup (project, secrets,
# first deployment) is described in docs/deploy-cloud-run.md.
# `gcloud run deploy --image=...` keeps every other setting of the service
# (secrets, scaling limits, service account), so nothing else is touched.
#
# Optional environment variables: PROJECT_ID, REGION (default europe-west3),
# REPO (default tmo), TAG (default: the current git commit).
set -euo pipefail
cd "$(dirname "$0")/.."

TARGET="${1:-all}"
PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null)}"
REGION="${REGION:-europe-west3}"
REPO="${REPO:-tmo}"
# Every image gets a tag naming the exact code it contains, e.g. "3f2a9c1".
# "-dirty" means there were uncommitted changes when it was built.
TAG="${TAG:-$(git rev-parse --short HEAD)$(git diff --quiet HEAD -- || echo -dirty)}"

for tool in gcloud docker git; do
  command -v "$tool" >/dev/null || { echo "Missing tool: $tool" >&2; exit 1; }
done
[ -n "$PROJECT_ID" ] || { echo "No project set. Run: gcloud config set project <id>" >&2; exit 1; }

REGISTRY="$REGION-docker.pkg.dev/$PROJECT_ID/$REPO"
echo "Project: $PROJECT_ID   Region: $REGION   Tag: $TAG"

deploy_backend() {
  local image="$REGISTRY/backend:$TAG"
  docker build --platform linux/amd64 -t "$image" ./backend
  docker push "$image"
  gcloud run deploy tmo-backend --image="$image" --region="$REGION"
}

deploy_frontend() {
  # The backend's address is written INTO the frontend when it is built.
  local backend_url image
  backend_url=$(gcloud run services describe tmo-backend --region="$REGION" --format='value(status.url)')
  image="$REGISTRY/frontend:$TAG"
  docker build --platform linux/amd64 --build-arg VITE_API_URL="$backend_url" -t "$image" ./frontend
  docker push "$image"
  gcloud run deploy tmo-frontend --image="$image" --region="$REGION"
}

case "$TARGET" in
  backend)  deploy_backend ;;
  frontend) deploy_frontend ;;
  all)      deploy_backend; deploy_frontend ;;
  *) echo "Usage: $0 [backend|frontend|all]" >&2; exit 1 ;;
esac
echo "Done. Check the app, and see docs/deploy-cloud-run.md for how to roll back."
