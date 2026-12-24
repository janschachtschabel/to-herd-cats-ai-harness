#!/usr/bin/env bash
# The chart's `version` and `appVersion` must equal the service version in
# backend/pyproject.toml, and the Docker server stack (root docker-compose.yml and
# .env.example) must default to the image tag `latest`, which a release publishes
# besides X.Y.Z and X.Y, so every redeploy takes the newest release (Jan, 18 Dec 2026;
# before: X.Y, review G5-1). With an argument (a release tag such as v1.2.3), the tag
# must match as well. Exits non-zero on any mismatch.
#
#   bash deploy/helm/scripts/check-chart-version.sh [vX.Y.Z]
set -euo pipefail
root="$(cd "$(dirname "$0")/../../.." && pwd)"
chart="$root/deploy/helm/to-herd-cats-ai/Chart.yaml"
pyproject="$root/backend/pyproject.toml"
stack="$root/docker-compose.yml"
env_example="$root/.env.example"

[[ -f $chart ]] || { echo "FAIL: $chart is missing" >&2; exit 1; }

# `version = "..."` inside the [project] table of pyproject.toml.
service=$(awk '
  /^\[/ { in_project = ($0 == "[project]") }
  in_project && /^version[[:space:]]*=/ { gsub(/^version[[:space:]]*=[[:space:]]*"|"[[:space:]]*$/, ""); print; exit }
' "$pyproject")
# Top-level `version:` / `appVersion:` of Chart.yaml, quotes removed.
field() { sed -n -E "s/^$1:[[:space:]]*\"?([^\"[:space:]]+)\"?[[:space:]]*$/\1/p" "$chart" | head -1; }
version=$(field version)
app_version=$(field appVersion)

status=0
[[ -n $service ]] || { echo "FAIL: no [project] version in $pyproject" >&2; exit 1; }
[[ $version == "$service" ]] || { echo "FAIL: Chart.yaml version '$version' != pyproject version '$service'" >&2; status=1; }
[[ $app_version == "$service" ]] || { echo "FAIL: Chart.yaml appVersion '$app_version' != pyproject version '$service'" >&2; status=1; }
tags=$(grep -oE 'to-herd-cats-ai:\$\{HERD_IMAGE_TAG:-[^}]*\}' "$stack" | sed -E 's/.*:-([^}]*)\}/\1/' | sort -u)
[[ -n $tags ]] || { echo "FAIL: no image default in $stack" >&2; status=1; }
for tag in $tags; do
  [[ $tag == latest ]] || { echo "FAIL: docker-compose.yml image default '$tag' != 'latest'" >&2; status=1; }
done
grep -qF "Empty: latest," "$env_example" || { echo "FAIL: .env.example does not name 'Empty: latest,' for HERD_IMAGE_TAG" >&2; status=1; }
grep -qF 'docker push "$IMAGE:latest"' "$root/.github/workflows/release.yml" || { echo "FAIL: release.yml does not publish :latest" >&2; status=1; }
if [[ $# -gt 0 ]]; then
  [[ $1 == "v$service" ]] || { echo "FAIL: tag '$1' != v$service" >&2; status=1; }
fi
[[ $status -eq 0 ]] && echo "chart version OK: $service"
exit $status
