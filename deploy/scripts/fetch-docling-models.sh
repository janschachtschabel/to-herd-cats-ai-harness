#!/usr/bin/env bash
# Fetches the two models Docling reads PDFs with (layout and tables, Apache-2.0) into a
# Docker volume or a directory, for the role `convert` (docs/INSTALLATION.md):
#
#   bash deploy/scripts/fetch-docling-models.sh VOLUME_OR_ABSOLUTE_DIRECTORY [IMAGE]
#
# The pinned revisions, sizes and hashes are in the code
# (backend/app/modules/conversion/docling_models.py): every file is checked before it
# takes its place, the card's licence too, and the manifest is written last; what is
# there already is left as it is. Mount the result read-only at /models. The Compose
# overlay and the chart run the same command by themselves; this is for a host that has
# the network when the installation does not (copy the directory over). A directory must
# be writable by the user id 10001.
set -euo pipefail
if [[ $# -lt 1 || $# -gt 2 ]]; then
  sed -n '2,/^set /p' "$0" | sed '$d; s/^# \{0,1\}//' >&2
  exit 2
fi
exec docker run --rm --read-only --tmpfs /tmp --cap-drop ALL \
  --security-opt no-new-privileges:true \
  --env HTTPS_PROXY \
  --volume "$1:/models" --entrypoint /usr/bin/tini \
  "${2:-to-herd-cats-ai-convert:local}" -- \
  python -m app.stack fetch-docling-models --into /models
