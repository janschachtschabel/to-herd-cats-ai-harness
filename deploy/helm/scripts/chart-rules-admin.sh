# Chart rules for the backups in the administration (plan M9 Task 13): the upload limit
# reaches the API pods alone; the API and worker pods mount the backups claim only where
# it can be shared (ReadWriteMany, or an existing claim), never the default ReadWriteOnce
# claim of 1.0, whose modes cannot change. Sourced by check-chart-rules.sh (uses its
# render, doc and fail).

out=$(render)
api=$(doc Deployment t-to-herd-cats-ai-api "$out")
grep -A1 -- "- name: HERD_BACKUP_UPLOAD_MAX_BYTES" <<<"$api" | grep -q 'value: "2147483648"' \
  || fail "the API lacks HERD_BACKUP_UPLOAD_MAX_BYTES (2 GiB by default)"
for name in worker collab; do
  grep -q "HERD_BACKUP_UPLOAD_MAX_BYTES" <<<"$(doc Deployment "t-to-herd-cats-ai-$name" "$out")" \
    && fail "the $name gets the upload limit"
done
for kind_name in "CronJob t-to-herd-cats-ai-backup" "Job t-to-herd-cats-ai-migrate"; do
  # shellcheck disable=SC2086
  grep -q "HERD_BACKUP_UPLOAD_MAX_BYTES" <<<"$(doc $kind_name "$out")" && fail "the ${kind_name%% *} gets the upload limit"
done
out=$(render --set backup.uploadMaxBytes=5368709120)
grep -A1 -- "- name: HERD_BACKUP_UPLOAD_MAX_BYTES" <<<"$(doc Deployment t-to-herd-cats-ai-api "$out")" \
  | grep -q 'value: "5368709120"' || fail "backup.uploadMaxBytes is not passed on (or not as an integer)"
if out=$(render --set backup.uploadMaxBytes=0); then fail "backup.uploadMaxBytes=0 rendered"; fi

# The demo's load (final package, decision 9): HERD_DEMO_ENABLED reaches the API pods
# alone, true by default, false when demo.enabled is off.
out=$(render)
grep -A1 -- "- name: HERD_DEMO_ENABLED" <<<"$(doc Deployment t-to-herd-cats-ai-api "$out")" \
  | grep -q 'value: "true"' || fail "the API lacks HERD_DEMO_ENABLED (true by default)"
for name in worker collab; do
  grep -q "HERD_DEMO_ENABLED" <<<"$(doc Deployment "t-to-herd-cats-ai-$name" "$out")" \
    && fail "the $name gets HERD_DEMO_ENABLED"
done
grep -A1 -- "- name: HERD_DEMO_ENABLED" \
  <<<"$(doc Deployment t-to-herd-cats-ai-api "$(render --set demo.enabled=false)")" \
  | grep -q 'value: "false"' || fail "demo.enabled=false is not passed on"

# The setup wizard (plan Einrichtungsassistent, decision 13): HERD_SETUP_ENABLED reaches
# the API pods alone, true by default, "false" (a string) when setup.enabled is off; no
# other workload gets it.
out=$(render)
grep -A1 -- "- name: HERD_SETUP_ENABLED" <<<"$(doc Deployment t-to-herd-cats-ai-api "$out")" \
  | grep -q 'value: "true"' || fail "the API lacks HERD_SETUP_ENABLED (true by default)"
for name in worker collab; do
  grep -q "HERD_SETUP_ENABLED" <<<"$(doc Deployment "t-to-herd-cats-ai-$name" "$out")" \
    && fail "the $name gets HERD_SETUP_ENABLED"
done
for kind_name in "CronJob t-to-herd-cats-ai-backup" "Job t-to-herd-cats-ai-migrate"; do
  # shellcheck disable=SC2086
  grep -q "HERD_SETUP_ENABLED" <<<"$(doc $kind_name "$out")" && fail "the ${kind_name%% *} gets HERD_SETUP_ENABLED"
done
grep -A1 -- "- name: HERD_SETUP_ENABLED" \
  <<<"$(doc Deployment t-to-herd-cats-ai-api "$(render --set setup.enabled=false)")" \
  | grep -q 'value: "false"' || fail "setup.enabled=false is not passed on"

# Calendar imports and subscriptions (plan M10 Tasks 7b, 8b): size and CPU limits and
# the private hosts reach the API and the worker (which fetches and reads
# subscriptions), the interval the worker alone; collab gets none.
out=$(render)
api=$(doc Deployment t-to-herd-cats-ai-api "$out")
worker=$(doc Deployment t-to-herd-cats-ai-worker "$out")
for pod in api worker; do
  env=${!pod}
  grep -A1 -- "- name: HERD_CALENDAR_IMPORT_MAX_BYTES" <<<"$env" | grep -q 'value: "5242880"' \
    || fail "the $pod lacks HERD_CALENDAR_IMPORT_MAX_BYTES (5 MiB by default)"
  grep -A1 -- "- name: HERD_CALENDAR_PARSE_CPU_SECONDS" <<<"$env" | grep -q 'value: "20"' \
    || fail "the $pod lacks HERD_CALENDAR_PARSE_CPU_SECONDS (20 by default)"
  grep -A1 -- "- name: HERD_CALENDAR_ALLOWED_HOSTS" <<<"$env" | grep -q 'value: ""' \
    || fail "the $pod lacks HERD_CALENDAR_ALLOWED_HOSTS (empty by default)"
done
grep -A1 -- "- name: HERD_CALENDAR_SUBSCRIPTION_MINUTES" <<<"$worker" | grep -q 'value: "60"' \
  || fail "the worker lacks HERD_CALENDAR_SUBSCRIPTION_MINUTES (60 by default)"
grep -q "HERD_CALENDAR_SUBSCRIPTION_MINUTES" <<<"$api" && fail "the API gets the subscription interval"
grep -A1 -- "- name: HERD_CALENDAR_SYNC_MINUTES" <<<"$worker" | grep -q 'value: "5"' \
  || fail "the worker lacks HERD_CALENDAR_SYNC_MINUTES (5 by default)"
grep -q "HERD_CALENDAR_SYNC_MINUTES" <<<"$api" && fail "the API gets the sync interval"
grep -q "HERD_CALENDAR_" <<<"$(doc Deployment t-to-herd-cats-ai-collab "$out")" \
  && fail "collab gets calendar settings"
out=$(render --set calendar.importMaxBytes=10485760 --set calendar.parseCpuSeconds=40 \
  --set 'calendar.allowedHosts={cal.intern.example,10.20.0.0/16}' --set calendar.subscriptionMinutes=30 \
  --set calendar.syncMinutes=10)
api=$(doc Deployment t-to-herd-cats-ai-api "$out")
worker=$(doc Deployment t-to-herd-cats-ai-worker "$out")
grep -A1 -- "- name: HERD_CALENDAR_IMPORT_MAX_BYTES" <<<"$api" | grep -q 'value: "10485760"' \
  || fail "calendar.importMaxBytes is not passed on (or not as an integer)"
grep -A1 -- "- name: HERD_CALENDAR_PARSE_CPU_SECONDS" <<<"$worker" | grep -q 'value: "40"' \
  || fail "calendar.parseCpuSeconds is not passed on to the worker"
grep -A1 -- "- name: HERD_CALENDAR_ALLOWED_HOSTS" <<<"$worker" \
  | grep -q 'value: "cal.intern.example,10.20.0.0/16"' || fail "calendar.allowedHosts is not passed on"
grep -A1 -- "- name: HERD_CALENDAR_SUBSCRIPTION_MINUTES" <<<"$worker" | grep -q 'value: "30"' \
  || fail "calendar.subscriptionMinutes is not passed on"
grep -A1 -- "- name: HERD_CALENDAR_SYNC_MINUTES" <<<"$worker" | grep -q 'value: "10"' \
  || fail "calendar.syncMinutes is not passed on"
if out=$(render --set calendar.importMaxBytes=100); then fail "calendar.importMaxBytes=100 rendered"; fi
if out=$(render --set calendar.parseCpuSeconds=0); then fail "calendar.parseCpuSeconds=0 rendered"; fi
if out=$(render --set calendar.subscriptionMinutes=5); then fail "calendar.subscriptionMinutes=5 rendered"; fi
if out=$(render --set calendar.syncMinutes=0); then fail "calendar.syncMinutes=0 rendered"; fi

# The default ReadWriteOnce claim stays the CronJob's: no API or worker pod mounts it.
out=$(render)
for name in api worker; do
  grep -q "claimName: t-to-herd-cats-ai-backups" <<<"$(doc Deployment "t-to-herd-cats-ai-$name" "$out")" \
    && fail "the $name mounts the ReadWriteOnce backups claim"
done
# ReadWriteMany: both mount it on /backups, the CronJob still does.
out=$(render --set "backup.persistence.accessModes={ReadWriteMany}")
for name in api worker; do
  workload=$(doc Deployment "t-to-herd-cats-ai-$name" "$out")
  grep -q "claimName: t-to-herd-cats-ai-backups" <<<"$workload" || fail "the $name does not mount a ReadWriteMany backups claim"
  grep -B1 -A1 -- "- name: backups$" <<<"$workload" | grep -q "mountPath: /backups" || fail "the $name's archives are not at /backups"
done
grep -q "claimName: t-to-herd-cats-ai-backups" <<<"$(doc CronJob t-to-herd-cats-ai-backup "$out")" \
  || fail "the CronJob lost the backups claim"
# An existing claim is the operator's: mounted as named.
out=$(render --set backup.persistence.existingClaim=archives)
for name in api worker; do
  grep -q "claimName: archives$" <<<"$(doc Deployment "t-to-herd-cats-ai-$name" "$out")" \
    || fail "the $name does not mount backup.persistence.existingClaim"
done
# Without backups, nothing to mount.
out=$(render --set backup.enabled=false --set "backup.persistence.accessModes={ReadWriteMany}")
grep -q "mountPath: /backups" <<<"$out" && fail "a pod mounts /backups with backup.enabled false"
true
