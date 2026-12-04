#!/usr/bin/env bash
# A throwaway Radicale CalDAV server for backend/tests/test_caldav_compatible_server.py
# (plan M10 task 15, decision 19, J7): Radicale is GPL-3.0, so it runs only as a test
# process of its own (uv's tool cache), never in the image and never as a dependency.
#
#   bash deploy/scripts/radicale-test-server.sh DIR PORT
#
# writes its config, a user and a calendar into DIR (made, must be empty or absent),
# starts the server on 127.0.0.1:PORT in the background (pid in DIR/pid, log in
# DIR/log), waits until it answers, makes the calendar and prints the test's
# environment (HERD_TEST_CALDAV_URL, _USER, _PASSWORD) as `export` lines. Stop it
# with `kill "$(cat DIR/pid)"`.
set -euo pipefail

dir=${1:?directory}
port=${2:?port}
version=${RADICALE_VERSION:-3.9.2}
# What Radicale depends on is pinned by date (uv resolves nothing uploaded later).
exclude_newer=${RADICALE_EXCLUDE_NEWER:-2026-11-20T00:00:00Z}
user=herd
password=$(head -c 18 /dev/urandom | base64 | tr -d '/+=')

mkdir -p "$dir"
if [ -n "$(ls -A "$dir")" ]; then
  echo "radicale-test-server: $dir is not empty" >&2
  exit 2
fi
dir=$(cd "$dir" && pwd)
mkdir "$dir/collections"
printf '%s:%s\n' "$user" "$password" > "$dir/users"
chmod 600 "$dir/users"
cat > "$dir/config" <<EOF
[server]
hosts = 127.0.0.1:$port

[auth]
type = htpasswd
htpasswd_filename = $dir/users
htpasswd_encryption = plain

[storage]
filesystem_folder = $dir/collections

[logging]
level = warning
EOF

uv tool run --exclude-newer "$exclude_newer" --from "radicale==$version" radicale --config "$dir/config" > "$dir/log" 2>&1 &
echo $! > "$dir/pid"

base="http://127.0.0.1:$port"
for _ in $(seq 1 100); do
  if curl -fsS --noproxy '*' -o /dev/null -u "$user:$password" -X PROPFIND -H 'Depth: 0' "$base/$user/" 2>/dev/null; then
    break
  fi
  if ! kill -0 "$(cat "$dir/pid")" 2>/dev/null; then
    echo "radicale-test-server: the server ended; see $dir/log" >&2
    exit 1
  fi
  sleep 0.2
done

curl -fsS --noproxy '*' -o /dev/null -u "$user:$password" -X MKCALENDAR \
  -H 'Content-Type: application/xml' --data-binary @- "$base/$user/work/" <<'EOF'
<?xml version="1.0" encoding="utf-8"?>
<C:mkcalendar xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">
  <D:set><D:prop>
    <D:displayname>Work</D:displayname>
    <C:supported-calendar-component-set><C:comp name="VEVENT"/></C:supported-calendar-component-set>
  </D:prop></D:set>
</C:mkcalendar>
EOF

echo "export HERD_TEST_CALDAV_URL=$base/"
echo "export HERD_TEST_CALDAV_USER=$user"
echo "export HERD_TEST_CALDAV_PASSWORD=$password"
