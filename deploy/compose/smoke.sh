#!/usr/bin/env bash
# Smoke test of the compose reference: build, start, log in (the setup wizard closed, no
# setup code in any log), check probes and user,
# create a page with an attachment (the files volume), open its live-editing
# WebSocket with and without the session cookie, receive a posted message over the
# live stream (/api/stream: outbox, worker, NOTIFY, SSE), create a ticket and change its
# status and find the worker's two system entries in its thread, let a one-off automation
# come due (15 s) and find exactly one term, let an event's reminder come due (15 s) and
# find it fired once in the activity, read the page through /mcp with an access
# token (tools listed on node A, read_page called on node B), find the attachment by a word
# in it (no embedding model: full text, and the index says so), back up in the service backup
# and restore the archive into a second database, copy one with restic, tear down. Runs as its own
# compose project on its own ports, with throwaway volumes, so a running installation
# next to it is not touched. Ends with "SMOKE OK".
#
#   bash deploy/compose/smoke.sh            (SMOKE_PORT=18080 by default)
#   SMOKE_SKIP_BUILD=1 bash deploy/compose/smoke.sh   (use an image built beforehand,
#                                            tagged to-herd-cats-ai:${HERD_IMAGE_TAG:-local})
#   SMOKE_NODES=1 bash deploy/compose/smoke.sh        (compose.nodes.yml: two API nodes,
#       a worker, two collab instances and a migration run in place of role all; the
#       message is posted on node A and must arrive on a stream of node B,
#       SMOKE_PORT_B=18081 by default; at the end the demo is loaded on node A, into an
#       installation that is no longer fresh, and its progress arrives as backup.changed
#       on a stream of node B, which also reads the load's end; a demo person signs in)
# Every mode first asks the image for the final package: the demo's builders and the
# skill library with its LICENSE and NOTICE.
#   SMOKE_S3=1 bash deploy/compose/smoke.sh           (compose.s3.yml: attachments in
#       SeaweedFS; the file must not reach /data, `storage check` passes, the restore puts
#       the files under another prefix and `storage copy --to local` reads them back)
#   SMOKE_CONVERT=1 bash deploy/compose/smoke.sh      (compose.convert.yml: a PDF, a
#       scanned PDF and a DOCX become text through the role convert; then it ends,
#       without the steps below. The first start fetches the models from huggingface.co)
#   SMOKE_EMBEDDING=1 SMOKE_CONVERT=1 bash deploy/compose/smoke.sh   (besides, the embedding
#       model, 330 MB from huggingface.co: a question in other words finds the PDF)
set -euo pipefail
cd "$(dirname "$0")"

export HERD_HOST_PORT="${SMOKE_PORT:-18080}"
export HERD_HOST_PORT_B="${SMOKE_PORT_B:-18081}"
export HERD_BIND_ADDRESS=127.0.0.1
base="http://127.0.0.1:${HERD_HOST_PORT}"
work="$(mktemp -d)"
stream_pid=""

# One node in role all (app), or two API nodes, a worker and two collab instances
# (SMOKE_NODES=1).
project=to-herd-cats-ai-smoke
files=(-f compose.yml)
node_a=app
servers=(app)
worker=app
base_b="$base"
if [[ ${SMOKE_NODES:-0} == 1 ]]; then
  project=to-herd-cats-ai-smoke-nodes
  files+=(-f compose.nodes.yml)
  node_a=api-a
  servers=(api-a api-b worker)
  worker=worker
  base_b="http://127.0.0.1:${HERD_HOST_PORT_B}"
fi
s3=${SMOKE_S3:-0}
if [[ $s3 == 1 ]]; then
  [[ ${SMOKE_NODES:-0} == 1 ]] && { echo "SMOKE_S3 runs with role all only" >&2; exit 2; }
  project=to-herd-cats-ai-smoke-s3
  files+=(-f compose.s3.yml)
fi

convert=${SMOKE_CONVERT:-0}
wait_seconds=180
if [[ $convert == 1 ]]; then
  [[ ${SMOKE_NODES:-0} == 1 || $s3 == 1 ]] && { echo "SMOKE_CONVERT runs alone" >&2; exit 2; }
  project=to-herd-cats-ai-smoke-convert
  files+=(-f compose.convert.yml)
  servers+=(convert)
  wait_seconds=900
fi
embedding=${SMOKE_EMBEDDING:-0}
[[ $embedding == 1 && $convert != 1 ]] \
  && { echo "SMOKE_EMBEDDING runs with SMOKE_CONVERT=1 only" >&2; exit 2; }

# The secrets: .env if there is one, else a throwaway one (removed again below).
env_file=.env
if [[ ! -f "$env_file" ]]; then
  env_file="$work/env"
  {
    echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)"
    echo "HERD_BOOTSTRAP_ADMIN_EMAIL=admin@example.com"
    echo "HERD_BOOTSTRAP_ADMIN_PASSWORD=$(openssl rand -hex 24)"
    echo "HERD_INTERNAL_TOKEN=$(openssl rand -hex 32)"
    echo "HERD_S3_ACCESS_KEY_ID=herd$(openssl rand -hex 8)"
    echo "HERD_S3_SECRET_ACCESS_KEY=$(openssl rand -hex 24)"
  } >"$env_file"
fi
compose=(docker compose -p "$project" --env-file "$env_file" "${files[@]}")

cleanup() {
  status=$?
  if [[ -n $stream_pid ]]; then kill "$stream_pid" 2>/dev/null || true; fi
  if [[ $status -ne 0 ]]; then
    echo "SMOKE FAILED; logs:" >&2
    "${compose[@]}" logs --no-color --tail 80 >&2 || true
  fi
  "${compose[@]}" down -v --remove-orphans >/dev/null 2>&1 || true
  rm -rf "$work"
  exit $status
}
trap cleanup EXIT

fail() { echo "FAIL: $*" >&2; exit 1; }
value() { grep -E "^$1=" "$env_file" | tail -1 | cut -d= -f2-; }

build=(--build)
[[ ${SMOKE_SKIP_BUILD:-0} == 1 ]] && build=()
if [[ $embedding == 1 ]]; then  # as docs/AI.md says: fetched once, then the directory named
  [[ ${SMOKE_SKIP_BUILD:-0} == 1 ]] || "${compose[@]}" build app
  "${compose[@]}" --profile embedding run --rm fetch-embedding-model \
    || fail "the embedding model was not fetched"
  export HERD_MODEL_DIR=/models
fi
"${compose[@]}" up -d "${build[@]}" --wait --wait-timeout "$wait_seconds"

email="$(value HERD_BOOTSTRAP_ADMIN_EMAIL)"
password="$(value HERD_BOOTSTRAP_ADMIN_PASSWORD)"
jar="$work/cookies"
code=$(curl -s -o /dev/null -w '%{http_code}' -c "$jar" -X POST "$base/api/auth/login" \
  -H 'Content-Type: application/json' -H 'X-Requested-With: herd' \
  --data "{\"email\": \"${email:-admin@example.com}\", \"password\": \"$password\"}")
[[ $code == 200 ]] || fail "login answered $code"

for url in "$base" "$base_b"; do
  code=$(curl -s -o /dev/null -w '%{http_code}' -b "$jar" "$url/api/auth/me")
  [[ $code == 200 ]] || fail "$url/api/auth/me answered $code"
done

# The first owner came from HERD_BOOTSTRAP_ADMIN_* (plan Einrichtungsassistent, Task 5):
# the setup wizard is closed on every node, and no start printed a setup code.
for url in "$base" "$base_b"; do
  status="$(curl -s -H 'X-Requested-With: herd' "$url/api/setup/status")"
  [[ "$(python3 -c 'import json, sys; print(json.loads(sys.argv[1]))' "$status" 2>/dev/null)" \
    == "{'open': False}" ]] || fail "$url/api/setup/status answered $status"
done
if grep -q 'setup code' <<<"$("${compose[@]}" logs --no-color "${servers[@]}")"; then
  fail "a start printed a setup code although the first owner came from the environment"
fi

# Every process of the app answers /ready on its internal port (a worker only while its
# loop reaches the database) and runs as 10001.
for service in "${servers[@]}"; do
  "${compose[@]}" exec -T "$service" python -c \
    "import urllib.request; urllib.request.urlopen('http://127.0.0.1:9090/ready', timeout=5)" \
    || fail "/ready on 9090 of $service is not 200"
  uid="$("${compose[@]}" exec -T "$service" id -u | tr -d '\r')"
  [[ $uid == 10001 ]] || fail "$service runs as uid $uid"
done

# The image holds the final package (plan Schlusspaket Task 11): the demo's builders and
# its load, the skill library with its licence and notice; never `scripts`.
"${compose[@]}" exec -T "$node_a" python -c \
  "import importlib.util, app.demo.build, app.demo.runner; from app.modules.skills.library import library; assert library().entries(); assert importlib.util.find_spec('scripts') is None" \
  || fail "the image lacks the demo or the skill library, or carries scripts"
"${compose[@]}" exec -T "$node_a" sh -c 'test -s /app/app/skill_library/NOTICE && test -s /app/app/skill_library/LICENSE && test -s /app/LICENSE && test -s /app/NOTICE && test -s /app/licenses/inter-OFL-1.1.txt && test -s /app/static/obsidian/main.js' \
  || fail "the image lacks a LICENSE or NOTICE (its own, the skill library's or the font's)"

# Only the API nodes publish a port, and only 8080.
ports="$("${compose[@]}" ps "$node_a" --format '{{.Ports}}')"
grep -q -- '->8080/tcp' <<<"$ports" || fail "port 8080 is not published ($ports)"
for service in $("${compose[@]}" ps --services); do
  ports="$("${compose[@]}" ps "$service" --format '{{.Ports}}')"
  if grep -q -- '->9090\|->1234\|->5432' <<<"$ports"; then fail "$service publishes $ports"; fi
done

headers="$(curl -s -D - -o "$work/index.html" "$base/spaces")"
grep -q 'id="root"' "$work/index.html" || fail "/spaces did not serve the SPA"
grep -qi '^content-security-policy: default-src' <<<"$headers" || fail "no CSP on the SPA"

# The wiki: a page in the first space, an attachment on the files volume (/data).
api() {
  curl -s -b "$jar" -H 'Content-Type: application/json' -H 'X-Requested-With: herd' "$@"
}
space_id="$(api "$base/api/spaces" | python3 -c 'import json, sys; print(json.load(sys.stdin)["items"][0]["id"])')"
page="$(api -X POST "$base/api/spaces/$space_id/pages" --data '{"title": "Smoke", "content_md": "# Smoke"}')"
read -r page_id generation < <(python3 -c \
  'import json, sys; p = json.loads(sys.argv[1]); print(p["id"], p["collab_generation"])' "$page") \
  || fail "creating a page answered $page"
code=$(curl -s -o /dev/null -w '%{http_code}' -b "$jar" -X POST -H 'X-Requested-With: herd' \
  -H 'Content-Type: application/octet-stream' --data-binary 'smoke' \
  "$base/api/pages/$page_id/attachments?filename=smoke.txt")
[[ $code == 201 ]] || fail "uploading an attachment answered $code"
if [[ $s3 == 1 ]]; then
  stored="$("${compose[@]}" exec -T app find /data -path '*/attachments/*' -type f | wc -l)"
  (( stored == 0 )) || fail "the attachment went to /data, not to S3"
  checked="$("${compose[@]}" exec -T app python -m app.ops storage check | tr -d '\r' | tail -1)"
  [[ $checked == "ok s3" ]] || fail "storage check printed: $checked"
fi

sql() { "${compose[@]}" exec -T db psql -tA -U herd -d herd -c "$1" | tr -d '\r'; }

# The names of the files a search on node $1 for $2 finds; the index's state on it.
found_files() {
  curl -s -b "$jar" --get --data-urlencode "q=$2" --data types=file "$1/api/search" \
    | python3 -c 'import json, sys; print(*sorted(h["filename"] for h in json.load(sys.stdin)["items"]))'
}
index_state() {
  api "$1/api/ai/embedding-index" | python3 -c \
    'import json, sys; d = json.load(sys.stdin); print(d["model_present"], d["semantic"])'
}

# PDF and Office files (plan M5 rest, task 8): the samples of scripts/convert_samples.py,
# made in the image, uploaded like any file, each with its German words found again.
if [[ $convert == 1 ]]; then
  samples="$work/samples"
  mkdir -m 0777 "$samples"
  docker run --rm --network none --entrypoint /app/convert/bin/python \
    -v "$PWD/../../backend/scripts/convert_samples.py:/convert_samples.py:ro" -v "$samples:/samples" \
    "to-herd-cats-ai-convert:${HERD_IMAGE_TAG:-local}" /convert_samples.py /samples \
    || fail "the image cannot make the samples"
  for name in bericht.pdf scan.pdf brief.docx; do
    code=$(curl -s -o /dev/null -w '%{http_code}' -b "$jar" -X POST -H 'X-Requested-With: herd' \
      -H 'Content-Type: application/octet-stream' --data-binary "@$samples/$name" \
      "$base/api/pages/$page_id/attachments?filename=$name")
    [[ $code == 201 ]] || fail "uploading $name answered $code"
  done
  row="FROM attachment_conversion c JOIN attachment a ON a.id = c.attachment_id"
  for _ in $(seq 1 120); do
    [[ $(sql "SELECT count(*) $row WHERE c.state = 'queued'") == 0 ]] && break
    sleep 5
  done
  for name in bericht.pdf scan.pdf brief.docx; do
    found="$(sql "SELECT c.state, c.error_code, c.markdown LIKE '%Prüfbericht%' $row WHERE a.filename = '$name'")"
    [[ $found == "done||t" ]] || fail "$name was not converted: $found"
  done
  found="$(found_files "$base" Prüfbericht)"
  for name in bericht.pdf scan.pdf brief.docx; do
    [[ " $found " == *" $name "* ]] || fail "the search for a word of $name found: $found"
  done
  if [[ $embedding == 1 ]]; then
    # In other words than the samples' (convert_samples.py): by meaning alone. A changed
    # text rests a minute before it is embedded.
    question="Welche Mängel wurden im Gebäude festgestellt?"
    for _ in $(seq 1 60); do
      [[ $(index_state "$base") == "True True" && $(found_files "$base" "$question") == *bericht.pdf* ]] && break
      sleep 5
    done
    [[ $(index_state "$base") == "True True" ]] || fail "no semantic index: $(index_state "$base")"
    found="$(found_files "$base" "$question")"
    [[ $found == *bericht.pdf* ]] || fail "the question in other words found: $found"
    echo "in other words found: $found"
  fi
  holds="$("${compose[@]}" exec -T convert sh -c 'test -s /app/licenses/convert/INDEX.txt && ls -A /tmp/herd-convert | wc -l' || true | tr -d '\r')"
  [[ $holds == 0 ]] || fail "the role left a job directory behind, or the image lacks its licences: $holds"
  # Its network has no way out (review M5 RA8-5); the database it reached all along.
  "${compose[@]}" exec -T convert python -c '
import socket, sys
try:
    socket.create_connection(("1.1.1.1", 443), 5).close()
except OSError:
    sys.exit(0)
sys.exit(1)' || fail "the role convert reaches the internet"
  # Whether this host has Landlock (docs/WIKI.md) is said, not demanded.
  "${compose[@]}" logs convert 2>/dev/null >"$work/convert.log" || true
  if grep -q convert.landlock_missing "$work/convert.log"; then echo "Landlock: no"; else echo "Landlock: yes"; fi
  echo "SMOKE OK (convert)"
  exit 0
fi

# The search (plan M5 rest, task 13): the worker turned the uploaded text file into
# Markdown, and a word of it finds the file on node B. No model was fetched: the index
# says so, the search is full text; its runtime is in the image all the same.
for _ in $(seq 60); do [[ $(found_files "$base_b" smoke) == smoke.txt ]] && break; sleep 0.5; done
found="$(found_files "$base_b" smoke)"
[[ $found == smoke.txt ]] || fail "the search for a word of smoke.txt on $base_b found: $found"
[[ $(index_state "$base_b") == "False False" ]] || fail "an index without a model: $(index_state "$base_b")"
"${compose[@]}" exec -T "$worker" python -c 'import onnxruntime, tokenizers' \
  || fail "the image lacks the embedding model's runtime"

# Collab instances (plan M9 task 15): role all announces its one child, the nodes
# setup collab-a and collab-b. `up --wait` means healthy, not announced: an instance
# announces itself every 5 s from its start, and one that started before the API
# listened is unknown to the relay (4502) until its next heartbeat after that. So the
# WebSocket below waits until every instance is live (at most 30 s: several heartbeats).
# The app's role (db-owner, review M9b F2-1): owner of the database, no superuser.
[[ $(sql "SELECT rolsuper FROM pg_roles WHERE rolname = 'herd_owner'") == f ]] \
  || fail "herd_owner is missing or a superuser"
[[ $(sql "SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = 'herd'") == herd_owner ]] \
  || fail "herd_owner does not own the database"
[[ $(sql "SELECT count(*) FROM pg_tables WHERE schemaname = 'public' AND tableowner <> 'herd_owner'") == 0 ]] \
  || fail "a table is not herd_owner's"
live_instances() {
  sql "SELECT count(*) FROM collab_instance WHERE heartbeat_at > now() - interval '15 seconds'"
}
want_instances=$([[ ${SMOKE_NODES:-0} == 1 ]] && echo 2 || echo 1)
for _ in $(seq 60); do [[ $(live_instances) == "$want_instances" ]] && break; sleep 0.5; done
instances=$(live_instances)
[[ $instances == "$want_instances" ]] || fail "$instances live collab instances announced themselves"

# Live editing: the WebSocket through the API's relay to the collab process. With the
# owner's cookie the relay hands the collab process a grant for the page, which
# authenticates the Hocuspocus client (answer: Auth/Authenticated); without a cookie
# the relay closes with 4401.
cookie="$(awk '$6 == "herd_session" {print $6 "=" $7}' "$jar")"
origin="$(value HERD_PUBLIC_URL || true)"
"${compose[@]}" exec -T -e COOKIE="$cookie" -e PAGE="$page_id" -e GENERATION="$generation" \
  -e ORIGIN="${origin:-http://127.0.0.1:8080}" "$node_a" python - <<'PY' \
  || fail "the live-editing WebSocket did not behave"
import os
from websockets.exceptions import ConnectionClosed
from websockets.sync.client import connect


def varstring(text: str) -> bytes:
    data = text.encode()
    return bytes([len(data)]) + data  # lengths below 128: one varuint byte


url = f"ws://127.0.0.1:8080/collab/{os.environ['PAGE']}?generation={os.environ['GENERATION']}"
origin = {"Origin": os.environ["ORIGIN"]}
name = f"page:{os.environ['PAGE']}"
# Hocuspocus: document name, message type 2 (auth), 0 (token), the token.
auth = varstring(name) + bytes([2, 0]) + varstring("session-cookie")
with connect(url, additional_headers={**origin, "Cookie": os.environ["COOKIE"]}) as ws:
    ws.send(auth)
    for _ in range(10):
        reply = ws.recv(timeout=10)
        assert isinstance(reply, bytes)
        rest = reply[1 + reply[0] :]
        if rest[:2] == bytes([2, 2]):  # auth, authenticated
            break
        assert rest[:2] != bytes([2, 1]), "permission denied"
    else:
        raise AssertionError("not authenticated")
with connect(url, additional_headers=origin) as ws:
    try:
        ws.recv(timeout=10)
        raise AssertionError("a frame without a cookie")
    except ConnectionClosed as closed:
        assert closed.rcvd is not None and closed.rcvd.code == 4401, closed.rcvd
PY
# Still every instance live, and the page just opened bound to exactly one of them.
instances=$(live_instances)
[[ $instances == "$want_instances" ]] || fail "$instances live collab instances after the WebSocket"
[[ $(sql "SELECT count(*) FROM collab_page_owner WHERE page_id = '$page_id' AND epoch = 1") == 1 ]] \
  || fail "the page is not bound to one collab instance"

# Messages, live: a stream on node B (the one node without SMOKE_NODES), a message in
# #allgemein posted on node A. The worker hands the outbox event to publish_live, which
# NOTIFYs every node; node B's hub finds the stream and sends `message.created`.
channel_id="$(api "$base/api/channels" | python3 -c \
  'import json, sys; print(next(c["id"] for c in json.load(sys.stdin)["items"] if c["name"] == "allgemein"))')" \
  || fail "no channel #allgemein"
stream="$work/stream"
curl -sN -b "$jar" --max-time 120 "$base_b/api/stream" >"$stream" 2>/dev/null &
stream_pid=$!
for _ in $(seq 50); do grep -q '^retry: ' "$stream" && break; sleep 0.2; done
grep -q '^retry: ' "$stream" || fail "the live stream on $base_b did not open"
message="$(api -X POST "$base/api/conversations/$channel_id/messages" --data '{"body_md": "Smoke"}')"
message_id="$(python3 -c 'import json, sys; print(json.loads(sys.argv[1])["id"])' "$message")" \
  || fail "posting a message answered $message"
received() {
  python3 - "$stream" "$message_id" <<'PY'
import json
import sys

for frame in open(sys.argv[1], encoding="utf-8").read().split("\n\n"):
    fields = dict(line.split(": ", 1) for line in frame.splitlines() if ": " in line)
    if fields.get("event") == "message.created":
        if json.loads(fields["data"]).get("message_id") == sys.argv[2]:
            sys.exit(0)
sys.exit(1)
PY
}
for _ in $(seq 100); do received && break; sleep 0.2; done
received || fail "message $message_id did not arrive on the live stream of $base_b"
kill "$stream_pid" 2>/dev/null || true
stream_pid=""

# Tickets: one created and moved on node A. The worker writes a system entry for each
# change into the ticket's thread, read on node B; #allgemein still holds only "Smoke".
json() { python3 -c "import json, sys; d = json.loads(sys.argv[1]); print($1)" "$2"; }
ticket="$(api -X POST "$base/api/spaces/$space_id/tickets" --data '{"title": "Smoke"}')"
read -r number version < <(json 'd["number"], d["version"]' "$ticket") \
  || fail "creating a ticket answered $ticket"
active="$(json 'next(s["id"] for s in d["items"] if s["category"] == "active")' \
  "$(api "$base/api/spaces/$space_id/ticket-statuses")")" || fail "no status of category active"
moved="$(api -X PATCH "$base/api/tickets/$number" \
  --data "{\"status_id\": \"$active\", \"version\": $version}")"
[[ "$(json 'd["status"]["category"]' "$moved" 2>/dev/null)" == active ]] \
  || fail "changing the ticket's status answered $moved"
thread_id="$(json 'd["id"]' "$(api "$base_b/api/tickets/$number/thread")")" \
  || fail "no thread for ticket $number on $base_b"
timeline() {
  json '" ".join(sorted(m["system"]["key"] for m in d["items"] if m["kind"] == "system"))' \
    "$(api "$base_b/api/conversations/$thread_id/messages?limit=100")"
}
for _ in $(seq 100); do
  [[ "$(timeline)" == "ticket.created ticket.status_changed" ]] && break
  sleep 0.2
done
[[ "$(timeline)" == "ticket.created ticket.status_changed" ]] \
  || fail "ticket $number's thread holds \"$(timeline)\", not its two system entries"
in_channel="$(json 'len(d["items"])' "$(api "$base/api/conversations/$channel_id/messages")")"
[[ $in_channel == 1 ]] || fail "#allgemein holds $in_channel messages after the ticket changes"

# MCP: the organisation's switch on, a read token through the API (its clear text shown
# once), then stateless JSON-RPC over POST /mcp: the tools listed on node A, the wiki's
# page (published: a token never reads drafts) read with read_page on node B. Without a
# token: 401 in the MCP form.
shown="$(api "$base/api/pages/$page_id")"
published="$(api -X POST "$base/api/pages/$page_id/publish" --data "{\"version\": $(json 'd["version"]' "$shown")}")"
[[ "$(json 'd["status"]' "$published" 2>/dev/null)" == published ]] || fail "publishing the page answered $published"
settings="$(api "$base/api/ai/mcp")"
switched="$(api -X PUT "$base/api/ai/mcp" --data \
  "{\"enabled\": true, \"data_location\": \"external\", \"version\": $(json 'd["version"]' "$settings")}")"
[[ "$(json 'd["enabled"]' "$switched")" == True ]] || fail "switching MCP on answered $switched"
token="$(api -X POST "$base/api/tokens" --data '{"name": "Smoke", "mode": "read", "expires_in_days": 1}')"
secret="$(json 'd["secret"]' "$token")" || fail "creating an access token answered $token"
mcp() {
  curl -s -X POST "$1/mcp" -H "Authorization: Bearer $secret" -H 'Content-Type: application/json' \
    -H 'Accept: application/json, text/event-stream' -H 'MCP-Protocol-Version: 2025-06-18' --data "$2"
}
listed="$(mcp "$base" '{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}')"
[[ "$(json '" ".join(sorted(t["name"] for t in d["result"]["tools"]))' "$listed" 2>/dev/null)" \
  == "list_boards list_calendars list_events list_tree list_versions read_attachment read_board read_event read_page read_ticket search search_tickets" ]] \
  || fail "/mcp on $base listed $listed"
read_call="{\"jsonrpc\": \"2.0\", \"id\": 2, \"method\": \"tools/call\", \"params\": {\"name\": \"read_page\", \"arguments\": {\"page_id\": \"$page_id\"}}}"
called="$(mcp "$base_b" "$read_call")"
[[ "$(json 'd["result"]["isError"] is False and "# Smoke" in d["result"]["content"][0]["text"]' "$called" 2>/dev/null)" == True ]] \
  || fail "read_page through /mcp on $base_b answered $called"
code=$(curl -s -o /dev/null -w '%{http_code}' -X POST "$base_b/mcp" -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' --data '{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}')
[[ $code == 401 ]] || fail "/mcp without a token answered $code"

# Automations: a one-off automation due in 15 s fires exactly once, from the worker's due
# loop (with SMOKE_NODES the worker service alone), read on node B. The agent's connection
# points at a closed local port: the term and its run count here, not an answer.
connection="$(api -X POST "$base/api/ai/connections" --data \
  '{"name": "Smoke", "kind": "local", "base_url": "http://127.0.0.1:9/v1", "models": ["smoke"]}')"
connection_id="$(json 'd["id"]' "$connection")" || fail "creating an AI connection answered $connection"
assignments="$(api "$base/api/ai/assignments")"
assigned="$(api -X PUT "$base/api/ai/assignments/default" --data \
  "{\"target\": {\"connection_id\": \"$connection_id\", \"model\": \"smoke\"}, \"version\": $(json 'd["version"]' "$assignments")}")"
json 'd["default"]["connection_id"]' "$assigned" >/dev/null || fail "the standard assignment answered $assigned"
me_id="$(json 'd["user"]["id"]' "$(api "$base/api/auth/me")")"
agent="$(api -X POST "$base/api/agents" --data "{\"name\": \"Smoke\", \"intro\": \"Smoke.\", \"instructions\": \"Smoke.\", \"connection_id\": \"$connection_id\", \"model\": \"smoke\", \"responsible_user_id\": \"$me_id\", \"status\": \"active\"}")"
agent_id="$(json 'd["id"]' "$agent")" || fail "creating an agent answered $agent"
at="$(python3 -c 'import datetime as t; print((t.datetime.now(t.UTC) + t.timedelta(seconds=15)).isoformat())')"
automation="$(api -X POST "$base/api/automations" --data "{\"agent_id\": \"$agent_id\", \"place\": {\"type\": \"dm\"}, \"instruction\": \"Smoke.\", \"schedule\": {\"kind\": \"once\", \"at\": \"$at\"}}")"
automation_id="$(json 'd["id"]' "$automation")" || fail "creating an automation answered $automation"
terms() {
  json '" ".join(f["outcome"] for f in d["items"])' \
    "$(api "$base_b/api/automations/$automation_id/firings?limit=100")"
}
for _ in $(seq 150); do [[ -n "$(terms)" ]] && break; sleep 0.2; done
sleep 6 # one more pass of every due loop (every 5 s): nothing more may come
[[ "$(terms)" == started ]] || fail "automation $automation_id logged \"$(terms)\", not one started term"
state="$(json 'd["state"]' "$(api "$base_b/api/automations/$automation_id")")"
[[ $state == done ]] || fail "automation $automation_id is $state after its one term"

# Calendar (plan M10 task 21): an event in 10 min 15 s in one's own default calendar; its
# default reminder (10 min before, for its organiser) comes due in 15 s and the worker's
# due loop fires it once: the activity on node B holds one event_reminder for it.
calendar_id="$(json 'd["items"][0]["id"]' "$(api "$base/api/calendars")")" \
  || fail "no calendar listed"
read -r starts ends < <(python3 -c 'import datetime as t; n = t.datetime.now(t.UTC).replace(microsecond=0); print((n + t.timedelta(minutes=10, seconds=15)).isoformat(), (n + t.timedelta(minutes=40)).isoformat())')
event="$(api -X POST "$base/api/calendars/$calendar_id/events" --data \
  "{\"title\": \"Smoke\", \"starts_at\": \"$starts\", \"ends_at\": \"$ends\"}")"
event_id="$(json 'd["id"]' "$event")" || fail "creating an event answered $event"
reminded() {
  json "sum(1 for e in d['items'] if e['reason'] == 'event_reminder' and (e.get('calendar_event') or {}).get('id') == '$event_id')" \
    "$(api "$base_b/api/activity?limit=100")"
}
for _ in $(seq 150); do [[ "$(reminded)" == 1 ]] && break; sleep 0.2; done
sleep 6 # one more pass of every due loop: nothing more may come
[[ "$(reminded)" == 1 ]] || fail "event $event_id has \"$(reminded)\" reminders in the activity, not one"

# The worker delivered both (with SMOKE_NODES the worker service is the only dispatcher).
# Its /metrics is read whole before grep looks at it: `... | grep -q` under pipefail fails
# when grep stops at the match and the exec loses the rest of the text (over 8 KiB).
worker_metrics() {
  "${compose[@]}" exec -T "$worker" python -c \
    "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:9090/metrics', timeout=5).read().decode())"
}
dispatched() {
  local metrics
  metrics="$(worker_metrics)" || return 1
  grep -Eq "^herd_outbox_dispatch_total\\{handler=\"$1\",result=\"ok\"\\} [1-9]" <<<"$metrics"
}
for handler in publish_live ticket_timeline; do
  for _ in $(seq 10); do dispatched "$handler" && break; sleep 0.5; done
  dispatched "$handler" || fail "$worker reports no $handler delivery"
done
metrics="$(worker_metrics)" || fail "$worker does not answer /metrics"
grep -Eq '^herd_automation_firings_total\{outcome="started"\} 1(\.0)?$' <<<"$metrics" \
  || fail "$worker does not report exactly one fired term"
grep -Eq '^herd_calendar_reminders_total\{outcome="sent"\} 1(\.0)?$' <<<"$metrics" \
  || fail "$worker does not report exactly one sent reminder"

# Backups (docs/BACKUP.md): one run in the service backup (as 10001, offsite off), the
# worker's gauge of it, and the archive restored into a second, empty database with the
# attachments into the container's /tmp; the restored page and its file are there.
uid="$("${compose[@]}" exec -T backup id -u | tr -d '\r')"
[[ $uid == 10001 ]] || fail "backup runs as uid $uid"
made="$("${compose[@]}" exec -T backup python -m app.ops backup run | tr -d '\r' | tail -1)"
[[ $made == *" offsite=off" ]] || fail "backup run printed: $made"
archive="${made%% *}"
runs="$("${compose[@]}" exec -T backup python -m app.ops backup list)" || fail "backup list failed"
grep -q $'\tok\t' <<<"$runs" || fail "backup list shows no good run: $runs"
backed_up() {
  local metrics
  metrics="$(worker_metrics)" || return 1
  grep -Eq '^herd_backup_last_success_timestamp_seconds [1-9]' <<<"$metrics"
}
for _ in $(seq 1 30); do backed_up && break; sleep 1; done
backed_up || fail "$worker does not export the backup's gauge"
"${compose[@]}" exec -T db psql -q -U herd -d herd -c 'CREATE DATABASE herd_restore OWNER herd_owner' \
  >/dev/null
# The vector extension in its schema, as docs/BACKUP.md makes it by hand (superuser).
"${compose[@]}" exec -T db psql -q -v ON_ERROR_STOP=1 -U herd -d herd_restore \
  -c 'CREATE SCHEMA herd_vector' -c 'CREATE EXTENSION vector SCHEMA herd_vector' \
  -c 'GRANT USAGE ON SCHEMA herd_vector TO PUBLIC' >/dev/null
target=(-e HERD_DATABASE_URL=postgresql+asyncpg://herd_owner@db:5432/herd_restore
  -e HERD_DATA_DIR=/tmp/restore-data)
[[ $s3 == 1 ]] && target+=(-e HERD_S3_PREFIX=restored)
applied="$("${compose[@]}" exec -T "${target[@]}" backup python -m app.ops restore apply "$archive" \
  | tr -d '\r' | tail -1)" || fail "restore apply into herd_restore failed"
[[ $applied == "restored "* ]] || fail "restore apply into herd_restore printed: $applied"
if [[ $s3 == 1 ]]; then  # the restored files are under the prefix `restored`: read them back
  copied="$("${compose[@]}" exec -T "${target[@]}" backup python -m app.ops storage copy --to local \
    | tr -d '\r' | tail -1)" || fail "storage copy from S3 failed"
  [[ $copied == "copied "[1-9]* ]] || fail "storage copy from S3 printed: $copied"
fi
pages="$("${compose[@]}" exec -T db psql -tA -U herd -d herd_restore \
  -c "SELECT count(*) FROM page WHERE id = '$page_id'" | tr -d '\r')"
[[ $pages == 1 ]] || fail "the restored database lacks the page"
restored="$("${compose[@]}" exec -T backup find /tmp/restore-data -type f | wc -l)"
(( restored >= 1 )) || fail "the restore wrote no attachment file"

# restic, for real (the image's binary): a second run with a repository on the backup
# container's /tmp (offsite=ok), its snapshot read back with the same password.
offsite_password="$(openssl rand -hex 16)"
made="$("${compose[@]}" exec -T -e HERD_BACKUP_OFFSITE_REPOSITORY=/tmp/offsite \
  -e HERD_BACKUP_OFFSITE_PASSWORD="$offsite_password" backup python -m app.ops backup run \
  | tr -d '\r' | tail -1)"
[[ $made == *" offsite=ok" ]] || fail "backup run with restic printed: $made"
"${compose[@]}" exec -T -e RESTIC_REPOSITORY=/tmp/offsite -e RESTIC_PASSWORD="$offsite_password" \
  backup restic snapshots --tag herd --json \
  | python3 -c "import json, sys; sys.exit(0 if len(json.load(sys.stdin)) == 1 else 1)" \
  || fail "the restic repository holds no snapshot of the backup"

# The demo across nodes (plan Schlusspaket Task 11; docs/BACKUP.md "Demo data"): a
# stream on node B, the load asked on node A. The installation holds the smoke's content,
# so it is not fresh: the typed word is needed and a backup comes first (the worker makes
# it). The load runs in node A's process; its row in Postgres is what node B reads, and
# its steps reach node B's stream as backup.changed without a run id. A model is
# assigned to everyone (above), so the two agents come with the library's skills.
if [[ ${SMOKE_NODES:-0} == 1 ]]; then
  demo="$(api "$base/api/admin/demo")"
  [[ "$(json 'd["fresh"], d["backup_possible"], d["load"]' "$demo" 2>/dev/null)" == "False True None" ]] \
    || fail "node A's demo section answered $demo"
  stream="$work/demo-stream"
  curl -sN -b "$jar" --max-time 600 "$base_b/api/stream" >"$stream" 2>/dev/null &
  stream_pid=$!
  for _ in $(seq 50); do grep -q '^retry: ' "$stream" && break; sleep 0.2; done
  grep -q '^retry: ' "$stream" || fail "the live stream on $base_b did not open"
  people_password="$(openssl rand -hex 12)"
  refused="$(api -X POST "$base/api/admin/demo" --data "{\"people_password\": \"$people_password\"}")"
  [[ "$(json 'd["error"]["code"]' "$refused" 2>/dev/null)" == demo.confirm_required ]] \
    || fail "loading the demo into a used installation without the typed word answered $refused"
  started_load="$(api -X POST "$base/api/admin/demo" \
    --data "{\"people_password\": \"$people_password\", \"confirm\": \"demo.example\"}")"
  [[ "$(json 'd["state"]' "$started_load" 2>/dev/null)" == running ]] \
    || fail "loading the demo on $base answered $started_load"
  state=running
  for _ in $(seq 1 300); do
    demo="$(api "$base_b/api/admin/demo")"
    state="$(json 'd["load"]["state"]' "$demo" 2>/dev/null || echo unreadable)"
    [[ $state != running ]] && break
    sleep 2
  done
  [[ $state == done ]] \
    || fail "the demo load read on $base_b ended $state: $(json '(d["load"] or {}).get("step"), (d["load"] or {}).get("error_code")' "$demo" 2>/dev/null)"
  [[ "$(json 'd["load"]["agents"]' "$demo")" == made ]] \
    || fail "the demo made no agents though a model is assigned: $demo"
  archive="$(json 'd["load"]["archive"]' "$demo")"
  [[ $archive == herd-*.tar ]] || fail "the demo load names no backup before it: $archive"
  "${compose[@]}" exec -T backup test -s "/backups/$archive" \
    || fail "the backup before the demo is not in the volume: $archive"
  told() {
    python3 - "$stream" <<'PY'
import json
import sys

frames = open(sys.argv[1], encoding="utf-8").read().split("\n\n")
told = 0
for frame in frames:
    fields = dict(line.split(": ", 1) for line in frame.splitlines() if ": " in line)
    if fields.get("event") == "backup.changed" and json.loads(fields["data"])["backup_id"] is None:
        told += 1
print(told)
PY
  }
  for _ in $(seq 50); do (( $(told) >= 3 )) && break; sleep 0.2; done
  (( $(told) >= 3 )) || fail "node B's stream heard the demo's progress $(told) times, not at least 3"
  kill "$stream_pid" 2>/dev/null || true
  stream_pid=""
  agents="$(api "$base_b/api/agents?limit=100")"
  [[ "$(json '" ".join(sorted(a["name"] for a in d["items"] if a["name"] in ("Hilda", "Otto")))' "$agents" 2>/dev/null)" == "Hilda Otto" ]] \
    || fail "the demo's agents are not listed on $base_b: $agents"
  ben="$work/ben"
  code=$(curl -s -o /dev/null -w '%{http_code}' -c "$ben" -X POST "$base_b/api/auth/login" \
    -H 'Content-Type: application/json' -H 'X-Requested-With: herd' \
    --data "{\"email\": \"ben.berg@demo.example\", \"password\": \"$people_password\"}")
  [[ $code == 200 ]] || fail "a demo person cannot sign in on $base_b ($code)"
  spaces="$(curl -s -b "$ben" "$base_b/api/spaces?limit=100")"
  [[ "$(json 'any(s["name"] == "Team Nord" for s in d["items"])' "$spaces" 2>/dev/null)" == True ]] \
    || fail "the demo person does not see Team Nord: $spaces"
  echo "demo ok: loaded on $base after a backup ($archive), progress and end seen on $base_b"
fi

echo "SMOKE OK"
