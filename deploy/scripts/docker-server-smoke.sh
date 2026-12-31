#!/usr/bin/env bash
# Smoke test of the Docker server stack (root docker-compose.yml, docs/DOCKER-SERVER.md) the way
# the Docker Manager runs it: a folder holding only docker-compose.yml, with
# .env.example as .env, and a Traefik in the host's network in front.
#
#  1. `docker compose config -q` without .env and with .env.example as .env.
#  2. First deploy with that empty .env: init and db-owner end with 0, db, app and backup
#     run, no port is published; the app connects as herd_owner (no superuser); nobody
#     exists, so the app's log says the setup wizard is open and holds its code.
#  3. DOMAIN with https:// is refused by init with a clear message, and the stack stays
#     stopped (depends_on init restart: true stops db, app and backup first;
#     docs/DOCKER-SERVER.md says so).
#  4. DOMAIN fixed and nothing else, `up -d` again (plan Einrichtungsassistent, decision
#     15): everything runs again with the same secrets, init names the wizard at
#     https://DOMAIN/setup, a Traefik (docker provider, host network, the labels' entrypoint
#     and resolver names) routes https://DOMAIN to the app, the wizard is open, a wrong
#     code is 403, the code from the log of app is taken, completing it makes the owner
#     and signs her in with a __Host- cookie that is Secure; then the wizard is closed and
#     a second completion is 404. The live events (SSE) and the live editing's WebSocket
#     (101 for the right Origin, 403 for a foreign one) pass Traefik, and the backup
#     service is healthy and makes a good backup into its volume.
#  5. A restart prints no code and the wizard stays closed. ADMIN_EMAIL and
#     ADMIN_PASSWORD of another address, `up -d`: nobody is made (that address cannot
#     sign in), the owner still can; ADMIN_PASSWORD cleared, `up -d`: the password file is
#     empty again, the secrets stay the same. That the admin values make the first owner
#     on an empty installation the backend tests and deploy/compose/smoke.sh hold.
#  6. The demo (docs/DOCKER-SERVER.md, "Trying it out with demo data"): the installation counts
#     as fresh and has a backup directory, the owner loads the demo through
#     /api/admin/demo with a password for its people, a backup is made first (its archive
#     lands in the volume), the load ends `done` without agents (no model assigned), and
#     a demo person signs in with that password and sees "Team Nord". The image also
#     holds the skill library with its LICENSE and NOTICE.
#  7. COMPOSE_PROFILES=port (docs/INSTALLATION.md, a reverse proxy of one's own): its
#     Caddy starts (audit 5, AU5-1), publishes on 127.0.0.1 alone, and a request as such
#     a proxy sends it reaches the app.
#
# Needs the image ghcr.io/janschachtschabel/to-herd-cats-ai:$DOCKER_SERVER_SMOKE_TAG locally
# (CI tags the image it built), Docker with Compose v2, curl, openssl and python3. Uses the
# default network herd-web and host ports $DOCKER_SERVER_SMOKE_PORT (18443), 18081 and 18082;
# removes everything it made. Ends with "DOCKER SERVER SMOKE OK". The setup code is read from
# the log of app and never printed (a failure's log dump hides it too).
set -euo pipefail

root="$(cd "$(dirname "$0")/../.." && pwd)"
export HERD_IMAGE_TAG="${DOCKER_SERVER_SMOKE_TAG:-ci}"
port="${DOCKER_SERVER_SMOKE_PORT:-18443}"
domain=wiki.example.org
project=herd-docker-server-smoke
traefik="$project-traefik"
traefik_image="traefik:v3.7.19@sha256:aa942a00bce033c909bf1f7e861d93761be4b31a035f10d2410d33e38a8f41cf"
work="$(mktemp -d)"
cp "$root/docker-compose.yml" "$work/docker-compose.yml"
compose=(docker compose -p "$project" --project-directory "$work" -f "$work/docker-compose.yml")

cleanup() {
  status=$?
  if [[ $status -ne 0 ]]; then
    echo "DOCKER SERVER SMOKE FAILED; logs:" >&2
    "${compose[@]}" ps -a >&2 || true
    "${compose[@]}" logs --no-color --tail 60 2>&1 | sed 's/setup code: .*/setup code: (hidden)/' >&2 || true
    docker logs --tail 40 "$traefik" >&2 2>&1 || true
  fi
  docker rm -f "$traefik" >/dev/null 2>&1 || true
  "${compose[@]}" down -v --remove-orphans >/dev/null 2>&1 || true
  rm -rf "$work"
  exit $status
}
trap cleanup EXIT

fail() { echo "FAIL: $*" >&2; exit 1; }
started() { docker inspect -f '{{.State.StartedAt}}' "$("${compose[@]}" ps -q app)" 2>/dev/null || true; }
secrets() {
  "${compose[@]}" exec -T app sh -c 'cat /secrets/secret_key /secrets/internal_token /secrets/db_owner_password | sha256sum'
  "${compose[@]}" exec -T db sh -c 'sha256sum < /run/herd-db/db_password'
}

# Wait until app runs a container started after $1 (empty: any) and reports healthy.
wait_app() {
  local before="$1" health
  for _ in $(seq 1 120); do
    id="$("${compose[@]}" ps -q app || true)"
    if [[ -n $id && "$(started)" != "$before" ]]; then
      health="$(docker inspect -f '{{.State.Health.Status}}' "$id")"
      [[ $health == healthy ]] && return 0
    fi
    sleep 2
  done
  fail "app did not become healthy (started before: ${before:-none})"
}

# init has ended with 0; every other service runs; nothing is published.
check_states() {
  local states
  states="$("${compose[@]}" ps -a --format '{{.Service}} {{.State}} {{.ExitCode}}')"
  grep -qx 'init exited 0' <<<"$states" || fail "init did not end with 0: $states"
  grep -qx 'db-owner exited 0' <<<"$states" || fail "db-owner did not end with 0: $states"
  for service in db app backup; do
    grep -q "^$service running" <<<"$states" || fail "$service is not running: $states"
  done
  local ports
  ports="$("${compose[@]}" ps --format '{{.Ports}}')"
  if grep -q -- '->' <<<"$ports"; then
    fail "a port is published: $ports"
  fi
}

# Wait until a service's container reports healthy.
wait_healthy() {
  local id
  for _ in $(seq 1 60); do
    id="$("${compose[@]}" ps -q "$1" || true)"
    [[ -n $id && "$(docker inspect -f '{{.State.Health.Status}}' "$id")" == healthy ]] && return 0
    sleep 2
  done
  fail "$1 did not become healthy"
}

# The status of a WebSocket handshake on the live editing's path with Origin $1.
collab_handshake() {
  curl -sk --http1.1 --max-time 5 --resolve "$domain:$port:127.0.0.1" -o /dev/null \
    -w '%{http_code}' -H 'Connection: Upgrade' -H 'Upgrade: websocket' \
    -H 'Sec-WebSocket-Version: 13' -H 'Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==' \
    -H "Origin: $1" \
    "https://$domain:$port/collab/00000000-0000-4000-8000-000000000000?generation=1" || true
}

# A person edits the page $1 (generation $2) live through Traefik: the relay's WebSocket
# opens with the owner's cookie and the collab process answers "authenticated" and then
# sends the document (what the visual editor waits for before it lets anybody type). Run
# with the app image's Python in the host's network: the runner's has no WebSocket client.
collab_opens() {
  docker run --rm -i --network host --entrypoint python \
    -e COOKIE="$(awk '$6 ~ /herd_session$/ {print $6 "=" $7}' "$work/jar")" \
    -e DOMAIN="$domain" -e PORT="$port" -e PAGE="$1" -e GENERATION="$2" \
    "$(docker inspect -f '{{.Image}}' "$("${compose[@]}" ps -q app)")" - <<'PY'
import os
import socket
import ssl

from websockets.sync.client import connect


def varstring(text: str) -> bytes:
    data = text.encode()
    return bytes([len(data)]) + data  # lengths below 128: one varuint byte


page, domain = os.environ["PAGE"], os.environ["DOMAIN"]
tls = ssl.create_default_context()  # Traefik's own certificate: nobody vouches for it here
tls.check_hostname = False
tls.verify_mode = ssl.CERT_NONE
name = varstring(f"page:{page}")
with connect(
    f"wss://{domain}:{os.environ['PORT']}/collab/{page}?generation={os.environ['GENERATION']}",
    sock=socket.create_connection(("127.0.0.1", int(os.environ["PORT"])), timeout=10),
    ssl=tls,
    origin=f"https://{domain}",
    additional_headers={"Cookie": os.environ["COOKIE"]},
) as ws:
    # Hocuspocus: document name, message type 2 (auth), 0 (token), the token.
    ws.send(name + bytes([2, 0]) + varstring("session-cookie"))
    # Then type 0 (sync), 0 (step 1) with an empty state vector: everything, please.
    ws.send(name + bytes([0, 0, 1, 0]))
    seen = set()
    while seen != {"authenticated", "document"}:
        reply = ws.recv(timeout=10)
        assert isinstance(reply, bytes)
        rest = reply[len(name) :]
        assert rest[:2] != bytes([2, 1]), "permission denied"
        if rest[:2] == bytes([2, 2]):
            seen.add("authenticated")
        elif rest[:2] == bytes([0, 1]):  # sync step 2: the document
            seen.add("document")
PY
}

login() {
  curl -sk --resolve "$domain:$port:127.0.0.1" -o /dev/null -D "$work/headers" -c "$work/jar" \
    -w '%{http_code}' \
    -X POST "https://$domain:$port/api/auth/login" \
    -H 'Content-Type: application/json' -H 'X-Requested-With: herd' \
    --data "{\"email\": \"$owner_email\", \"password\": \"$owner_password\"}"
}

# The app's log since its current container started (a restart's own lines only).
app_log() { docker logs --since "$(started)" "$("${compose[@]}" ps -q app)" 2>&1; }

# Wait until Traefik routes https://$domain to the app's current container: the app's
# own 401 on /api/auth/me. Right after a restart or redeploy Traefik answers its
# plain-text "404 page not found" until its docker provider has seen the new container
# (and 502 while it still names the old one), though the container is already healthy.
wait_routed() {
  local code=""
  for _ in $(seq 1 60); do
    code="$(curl -sk --resolve "$domain:$port:127.0.0.1" -o /dev/null -w '%{http_code}' \
      "https://$domain:$port/api/auth/me" || true)"
    [[ $code == 401 ]] && return 0
    sleep 1
  done
  fail "Traefik does not route https://$domain to the app (/api/auth/me answered ${code:-nothing})"
}

# The setup wizard's status through Traefik: True or False. JSON is read only from a 200
# (asked again for up to 30 s, so a router not yet in place never reaches the parser).
setup_open() {
  local answer="" status="" body=""
  for _ in $(seq 1 30); do
    answer="$(curl -sk --resolve "$domain:$port:127.0.0.1" -w '\n%{http_code}' \
      -H 'X-Requested-With: herd' "https://$domain:$port/api/setup/status" || true)"
    status="${answer##*$'\n'}"
    body="${answer%$'\n'*}"
    [[ $status == 200 ]] && break
    sleep 1
  done
  [[ $status == 200 ]] \
    || fail "/api/setup/status through Traefik answered ${status:-nothing}: ${body:0:200}"
  json 'd["open"]' "$body" 2>/dev/null \
    || fail "/api/setup/status through Traefik answered 200 without its JSON: ${body:0:200}"
}

# POST the JSON $2 to /api/setup$1 into a jar of its own ($work/setup-jar, copied to the
# owner's jar once she is made); prints the status, the answer in $work/setup.json (it
# never holds the code).
setup_post() {
  curl -sk --resolve "$domain:$port:127.0.0.1" -o "$work/setup.json" -D "$work/headers" \
    -c "$work/setup-jar" -w '%{http_code}' -X POST "https://$domain:$port/api/setup$1" \
    -H 'Content-Type: application/json' -H 'X-Requested-With: herd' --data "$2"
}

# The wizard's body with the code $1 (the owner's values below).
setup_body() {
  printf '{"code": "%s", "org_name": "Smoke GmbH", "name": "Chefin Smoke", "email": "%s", "password": "%s", "locale": "de", "time_zone": "Europe/Berlin"}' \
    "$1" "$owner_email" "$owner_password"
}

# Sign in as $1 with password $2 into the cookie jar $3; prints the status.
sign_in() {
  curl -sk --resolve "$domain:$port:127.0.0.1" -o /dev/null -c "$3" -w '%{http_code}' \
    -X POST "https://$domain:$port/api/auth/login" \
    -H 'Content-Type: application/json' -H 'X-Requested-With: herd' \
    --data "{\"email\": \"$1\", \"password\": \"$2\"}"
}

# A request through Traefik with the owner's cookies (the jar login() fills).
api() {
  curl -sk --resolve "$domain:$port:127.0.0.1" -b "$work/jar" \
    -H 'Content-Type: application/json' -H 'X-Requested-With: herd' "$@"
}

# A Python expression $1 over the JSON document $2 (as d), printed.
json() { python3 -c "import json, sys; d = json.loads(sys.argv[1]); print($1)" "$2"; }

# 1. The configuration without .env and with .env.example as .env.
"${compose[@]}" config -q
cp "$root/.env.example" "$work/.env"
"${compose[@]}" config -q
echo "config ok: without .env and with .env.example"

# 2. The first deploy with nothing filled in.
"${compose[@]}" up -d --pull never
wait_app ""
check_states
grep -q 'DOMAIN is empty: skipped' <<<"$("${compose[@]}" logs init)" || fail "init did not skip DOMAIN"
first_secrets="$(secrets)"
# The app's role (review M9b F2-1): herd_owner owns the database and is no superuser; the
# app container has no file of the superuser's password.
owner="$("${compose[@]}" exec -T db psql -tA -U herd -d herd -c \
  "SELECT rolsuper, pg_get_userbyid(datdba) FROM pg_roles, pg_database WHERE rolname = 'herd_owner' AND datname = 'herd'" | tr -d '\r')"
[[ $owner == "f|herd_owner" ]] || fail "herd_owner is not the database's owner without superuser: $owner"
if "${compose[@]}" exec -T app test -e /db-secret/db_password; then fail "app sees the superuser's password"; fi
grep -q 'ADMIN_PASSWORD is empty: the setup wizard at https://<DOMAIN>/setup' <<<"$("${compose[@]}" logs init)" \
  || fail "init did not name the setup wizard"
for _ in $(seq 1 30); do
  grep -q 'setup: Einrichtung offen / setup is open: https://localhost/setup' <<<"$(app_log)" && break
  sleep 1
done
grep -q 'setup: Einrichtung offen / setup is open: https://localhost/setup' <<<"$(app_log)" \
  || fail "the app's log does not say the setup wizard is open"
grep -q 'setup code: ' <<<"$(app_log)" || fail "the app's log holds no setup code"
echo "first deploy ok: every container runs or ended with 0, the wizard is open"

# 3. A URL in DOMAIN stops the deploy with a clear message.
cp "$root/.env.example" "$work/.env"
sed -i "s|^DOMAIN=$|DOMAIN=https://$domain|" "$work/.env"
if "${compose[@]}" up -d --pull never >"$work/refused.log" 2>&1; then
  fail "a DOMAIN with https:// was accepted"
fi
grep -q 'DOMAIN must be a bare host name' <<<"$("${compose[@]}" logs init)" \
  || fail "init did not explain the DOMAIN"
states="$("${compose[@]}" ps -a --format '{{.Service}} {{.State}} {{.ExitCode}}')"
grep -qx 'init exited 2' <<<"$states" || fail "init did not end with 2: $states"
if grep -qE '^(db|app|backup) running' <<<"$states"; then
  fail "a service still runs after the refusal; docs/DOCKER-SERVER.md says the stack stops: $states"
fi
echo "DOMAIN with https:// refused with a clear message; the stack stays stopped"

# 4. DOMAIN alone, then Traefik in front and the setup wizard through it.
owner_email=chef@example.org
owner_password="$(openssl rand -hex 16)"
cp "$root/.env.example" "$work/.env"
sed -i "s|^DOMAIN=$|DOMAIN=$domain|" "$work/.env"
before="$(started)"
"${compose[@]}" up -d --pull never
wait_app "$before"
check_states
[[ "$(secrets)" == "$first_secrets" ]] || fail "the secrets changed on the second deploy"
grep -q "ADMIN_PASSWORD is empty: the setup wizard at https://$domain/setup makes the first person if nobody has been set up yet (code: log of app)" \
  <<<"$("${compose[@]}" logs init)" || fail "init did not name the setup wizard at https://$domain/setup"
echo "the value fixed: everything runs again with the same secrets"

# Hostinger's Traefik: host network, docker provider, exposedbydefault=false, entrypoints
# web and websecure, resolver letsencrypt (here without a reachable CA: default cert).
docker run -d --name "$traefik" --network host \
  -v /var/run/docker.sock:/var/run/docker.sock:ro "$traefik_image" \
  --providers.docker=true --providers.docker.exposedbydefault=false \
  --entrypoints.web.address=:18081 --entrypoints.websecure.address=":$port" \
  --certificatesresolvers.letsencrypt.acme.storage=/tmp/acme.json \
  --certificatesresolvers.letsencrypt.acme.httpchallenge.entrypoint=web \
  --certificatesresolvers.letsencrypt.acme.caserver=https://127.0.0.1:1/directory >/dev/null
wait_routed
spa="$(curl -sk --resolve "$domain:$port:127.0.0.1" "https://$domain:$port/setup")" \
  || fail "https://$domain/setup did not answer through Traefik"
grep -q 'id="root"' <<<"$spa" || fail "the SPA is not served through Traefik"
[[ "$(setup_open)" == True ]] || fail "the setup wizard is not open on an installation without anyone"
for _ in $(seq 1 30); do
  grep -q "setup is open: https://$domain/setup" <<<"$(app_log)" && break
  sleep 1
done
grep -q "setup: Einrichtung offen / setup is open: https://$domain/setup" <<<"$(app_log)" \
  || fail "the app's log does not name https://$domain/setup"
echo "wizard ok: open through Traefik, its address in the log of app"

# The code: read from the log of app, never printed (no trace, no message holds it).
{ set +x; } 2>/dev/null
setup_code="$(app_log | tr -d '\r' | sed -n 's/^.*setup code: //p' | tail -1)"
[[ $setup_code =~ ^[A-Z2-7]{5}(-[A-Z2-7]{5}){3}$ ]] || fail "the log of app holds no setup code of the right form"
[[ "$(setup_post /code '{"code": "AAAAA-AAAAA-AAAAA-AAAAA"}')" == 403 ]] \
  || fail "a wrong setup code was not refused with 403: $(cat "$work/setup.json")"
grep -q '"setup.code_invalid"' "$work/setup.json" || fail "a wrong setup code is not setup.code_invalid"
[[ "$(setup_post /code "{\"code\": \"$setup_code\"}")" == 204 ]] \
  || fail "the code from the log of app was refused: $(cat "$work/setup.json")"
[[ "$(setup_post "" "$(setup_body "$setup_code")")" == 201 ]] \
  || fail "completing the setup failed: $(cat "$work/setup.json")"
[[ "$(json 'd["user"]["email"], "backup.manage" in d["permissions"]' "$(cat "$work/setup.json")")" \
  == "$owner_email True" ]] || fail "the setup did not make the owner: $(cat "$work/setup.json")"
cp "$work/setup-jar" "$work/jar"
session_cookie="$(grep -i '^set-cookie: __Host-herd_session=' "$work/headers" || true)"
grep -qiE ';[[:space:]]*secure' <<<"$session_cookie" \
  || fail "the session cookie is not a Secure __Host- cookie: $(grep -i '^set-cookie' "$work/headers" | cut -d= -f1)"
[[ "$(api -o /dev/null -w '%{http_code}' "https://$domain:$port/api/auth/me")" == 200 ]] \
  || fail "the owner the wizard made is not signed in"
[[ "$(setup_open)" == False ]] || fail "the setup wizard is still open after it was completed"
[[ "$(setup_post "" "$(setup_body "$setup_code")")" == 404 ]] \
  || fail "a second completion was not 404: $(cat "$work/setup.json")"
grep -q '"setup.not_found"' "$work/setup.json" || fail "a second completion is not setup.not_found"
[[ "$(setup_post /code "{\"code\": \"$setup_code\"}")" == 404 ]] || fail "the code is still checked once closed"
setup_code=""
echo "wizard ok: a wrong code 403, the logged code made the owner (__Host-, Secure), then closed (404)"

# The live events: an SSE stream through Traefik (curl ends it after 3 s).
curl -sk --resolve "$domain:$port:127.0.0.1" --max-time 3 -b "$work/jar" -o /dev/null \
  -D "$work/sse" "https://$domain:$port/api/stream" || true
grep -qi '^content-type: text/event-stream' "$work/sse" \
  || fail "no event stream through Traefik: $(head -1 "$work/sse")"
# The live editing: the relay's WebSocket handshake, by Origin.
code="$(collab_handshake "https://$domain")"
[[ $code == 101 ]] || fail "the collab WebSocket with the right Origin answered $code"
code="$(collab_handshake "https://elsewhere.example.net")"
[[ $code == 403 ]] || fail "the collab WebSocket with a foreign Origin answered $code"
# In the owner's personal space: a page anywhere else ends the fresh installation that
# the demo data below is loaded into.
space="$(json '[s["id"] for s in d["items"] if s["kind"] == "personal"][0]' \
  "$(api "https://$domain:$port/api/spaces")")"
page="$(api -X POST "https://$domain:$port/api/spaces/$space/pages" \
  --data '{"title": "Live", "content_md": "Hallo."}')"
collab_opens "$(json 'd["id"]' "$page")" "$(json 'd["collab_generation"]' "$page")" \
  || fail "a page does not open for live editing through Traefik"
echo "live events (SSE) and live editing (WebSocket 101/403, a page opened) pass Traefik"

# The backup service: healthy, and a backup now lands in its volume.
wait_healthy backup
made="$("${compose[@]}" exec -T backup python -m app.ops backup run | tr -d '\r' | tail -1)"
[[ $made == *" offsite=off" ]] || fail "backup run printed: $made"
runs="$("${compose[@]}" exec -T backup python -m app.ops backup list)" || fail "backup list failed"
grep -q $'\tok\t' <<<"$runs" || fail "backup list shows no good run: $runs"
"${compose[@]}" exec -T backup sh -c 'ls /backups/herd-*.tar /backups/herd-*.manifest.json' \
  >/dev/null || fail "no archive with its manifest in the volume"
echo "backup ok: healthy, a good backup with its manifest in the volume"

# 5. A restart prints no code; admin values set later make nobody; cleared, nothing is left.
before="$(started)"
"${compose[@]}" restart app
wait_app "$before"
wait_routed
if grep -q 'setup code' <<<"$(app_log)"; then fail "a restart after the setup printed a setup code"; fi
[[ "$(setup_open)" == False ]] || fail "the setup wizard opened again after a restart"
echo "wizard ok: closed after a restart, no code in its log"

other_password="$(openssl rand -hex 16)"
sed -i -e 's|^ADMIN_EMAIL=.*$|ADMIN_EMAIL=andere@example.org|' \
  -e "s|^ADMIN_PASSWORD=.*\$|ADMIN_PASSWORD=$other_password|" "$work/.env"
before="$(started)"
"${compose[@]}" up -d --pull never
wait_app "$before"
wait_routed
check_states
if grep -q 'setup code' <<<"$(app_log)"; then
  fail "a start with admin values after the setup printed a setup code"
fi
[[ "$(setup_open)" == False ]] || fail "the setup wizard opened again with admin values"
for _ in $(seq 1 30); do
  code="$(login || true)"
  [[ $code == 200 ]] && break
  sleep 1
done
[[ $code == 200 ]] || fail "the owner cannot sign in after admin values were set ($code)"
[[ "$(sign_in andere@example.org "$other_password" "$work/other")" == 401 ]] \
  || fail "admin values set after the setup made a person"
echo "wizard ok: admin values set after the setup make nobody, the owner still signs in"

sed -i -e 's|^ADMIN_EMAIL=.*$|ADMIN_EMAIL=|' -e 's|^ADMIN_PASSWORD=.*$|ADMIN_PASSWORD=|' "$work/.env"
before="$(started)"
"${compose[@]}" up -d --pull never
wait_app "$before"
wait_routed
check_states
"${compose[@]}" exec -T app sh -c 'test -f /secrets/bootstrap_admin_password && test ! -s /secrets/bootstrap_admin_password' \
  || fail "the bootstrap password file is not empty"
[[ "$(secrets)" == "$first_secrets" ]] || fail "the secrets changed on a later deploy"
for _ in $(seq 1 30); do
  code="$(login || true)"
  [[ $code == 200 ]] && break
  sleep 1
done
[[ $code == 200 ]] || fail "the owner cannot sign in after the admin values were cleared ($code)"
echo "later deploys ok: password file empty again, the owner still signs in"

# 6. The demo, as docs/DOCKER-SERVER.md walks the owner through it: fresh, a backup first,
# loaded by the app itself (role all: API and worker in one container).
"${compose[@]}" exec -T app python -c \
  "import app.demo.build; from app.modules.skills.library import library; assert len(library().entries()) > 0" \
  || fail "the image lacks the demo's builders or the skill library"
"${compose[@]}" exec -T app sh -c 'test -s /app/app/skill_library/NOTICE && test -s /app/app/skill_library/LICENSE && test -s /app/LICENSE && test -s /app/NOTICE && test -s /app/licenses/inter-OFL-1.1.txt && test -s /app/static/obsidian/main.js' \
  || fail "the image lacks a LICENSE or NOTICE (its own, the skill library's or the font's)"
demo="$(api "https://$domain:$port/api/admin/demo")"
[[ "$(json 'd["fresh"], d["backup_possible"], d["load"]' "$demo" 2>/dev/null)" == "True True None" ]] \
  || fail "the first deploy does not count as fresh with a backup directory: $demo"
people_password="$(openssl rand -hex 12)"
started_load="$(api -X POST "https://$domain:$port/api/admin/demo" \
  --data "{\"people_password\": \"$people_password\"}")"
[[ "$(json 'd["state"]' "$started_load" 2>/dev/null)" == running ]] \
  || fail "loading the demo answered $started_load"
state=running
for _ in $(seq 1 300); do
  demo="$(api "https://$domain:$port/api/admin/demo")"
  state="$(json 'd["load"]["state"]' "$demo" 2>/dev/null || echo unreadable)"
  [[ $state != running ]] && break
  sleep 2
done
[[ $state == done ]] \
  || fail "the demo load ended $state: $(json '(d["load"] or {}).get("step"), (d["load"] or {}).get("error_code")' "$demo" 2>/dev/null)"
[[ "$(json 'd["load"]["agents"]' "$demo")" == skipped ]] \
  || fail "the demo made agents without a model assigned: $demo"
[[ "$(json 'sorted((p["email"], p["active"]) for p in d["people"])' "$demo")" \
  == "[('anna.nord@demo.example', True), ('ben.berg@demo.example', True), ('clara.klein@demo.example', True), ('david.demir@demo.example', True), ('eva.engel@demo.example', True), ('farid.faris@demo.example', True)]" ]] \
  || fail "the demo people are not the six active ones: $demo"
archive="$(json 'd["load"]["archive"]' "$demo")"
[[ $archive == herd-*.tar ]] || fail "the demo load names no backup before it: $archive"
"${compose[@]}" exec -T backup test -s "/backups/$archive" \
  || fail "the backup before the demo is not in the volume: $archive"
[[ "$(sign_in anna.nord@demo.example "$people_password" "$work/anna")" == 200 ]] \
  || fail "a demo person cannot sign in with the password typed for the demo"
spaces="$(curl -sk --resolve "$domain:$port:127.0.0.1" -b "$work/anna" "https://$domain:$port/api/spaces?limit=100")"
[[ "$(json 'any(s["name"] == "Team Nord" for s in d["items"])' "$spaces" 2>/dev/null)" == True ]] \
  || fail "the demo person does not see Team Nord: $spaces"
echo "demo ok: loaded after a backup ($archive), a demo person signs in and sees Team Nord"

# 7. The profile `port`, as someone with a reverse proxy of their own fills in .env.
sed -i -e 's|^COMPOSE_PROFILES=.*$|COMPOSE_PROFILES=port|' -e 's|^APP_PORT=.*$|APP_PORT=18082|' "$work/.env"
# Its image is not part of the first deploys (--pull never below), so it is fetched here.
"${compose[@]}" pull -q port
"${compose[@]}" up -d --pull never
status=""
for _ in $(seq 1 60); do
  status="$(curl -s --max-time 5 -o "$work/port.json" -w '%{http_code}' -H "Host: $domain" \
    -H 'X-Forwarded-For: 203.0.113.7' -H 'X-Forwarded-Proto: https' \
    http://127.0.0.1:18082/api/setup/status || true)"
  [[ $status == 200 ]] && break
  sleep 2
done
[[ $status == 200 ]] \
  || fail "the profile port does not serve the app on 127.0.0.1:18082 (${status:-nothing}): $("${compose[@]}" ps -a --format '{{.Service}} {{.State}} {{.ExitCode}}')"
[[ "$(json 'd["open"]' "$(cat "$work/port.json")")" == False ]] \
  || fail "the profile port answered something else than the app: $(cat "$work/port.json")"
published="$("${compose[@]}" port port 8080 | tr -d '\r')"
[[ $published == 127.0.0.1:18082 ]] || fail "the profile port publishes $published, not 127.0.0.1 alone"
echo "profile port ok: the app as plain HTTP on 127.0.0.1 only"

echo "DOCKER SERVER SMOKE OK"
