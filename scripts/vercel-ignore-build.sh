#!/bin/bash
# Vercel: exit 0 skips the build, exit 1 runs it.
set -euo pipefail
if [ -z "${VERCEL_GIT_PREVIOUS_SHA:-}" ]; then
  exit 1
fi
if git diff --quiet "$VERCEL_GIT_PREVIOUS_SHA" "${VERCEL_GIT_COMMIT_SHA:-HEAD}" -- \
  web data/charts data/processed/deflators_annual.json data/processed/CHART_REGISTRY.csv catalog vercel.json
then
  exit 0
fi
exit 1
