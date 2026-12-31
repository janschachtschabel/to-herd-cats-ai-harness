# Chart rules for Google Drive and e-mail (plan M11 Task 21, decision 26), for the
# conversion of attachments (plan M5 rest, decision 11: the worker alone, but for the switch
# of PDF and Office files, which the API reads too) and for the
# semantic index's model (task 11, at the end): the settings
# the API and the worker both read reach both with one value, the worker's own (the
# intake's interval, an agent run's caps) the worker alone, collab and the migration job
# none; with networkPolicy.enabled the API and the worker reach the mail ports through a
# policy of their own (mail.egress). Sourced by check-chart-rules.sh (uses its render,
# doc and fail).

out=$(render)
api=$(doc Deployment t-to-herd-cats-ai-api "$out")
worker=$(doc Deployment t-to-herd-cats-ai-worker "$out")
both=(
  "HERD_DRIVE_READ_MAX_BYTES:5242880" "HERD_MAIL_ALLOWED_HOSTS:" "HERD_MAIL_MAX_BYTES:26214400"
  "HERD_MAIL_TEXT_FETCH_BYTES:2097152" "HERD_MAIL_PARSE_CPU_SECONDS:10" "HERD_MAIL_SEND_PER_DAY:200"
  "HERD_CONVERT_DOCLING:false"
)
worker_only=(
  "HERD_DRIVE_MAX_READS_PER_RUN:30" "HERD_MAIL_POLL_MINUTES:5" "HERD_MAIL_MAX_READS_PER_RUN:50"
  "HERD_MAIL_MAX_SENDS_PER_RUN:5" "HERD_CONVERT_MAX_BYTES:5242880" "HERD_CONVERT_CPU_SECONDS:20"
)
for pair in "${both[@]}"; do
  name=${pair%%:*} value=${pair#*:}
  for pod in api worker; do
    pod_env=$api
    [[ $pod == worker ]] && pod_env=$worker
    grep -A1 -- "- name: $name\$" <<<"$pod_env" | grep -q "value: \"$value\"" \
      || fail "the $pod lacks $name (\"$value\" by default)"
  done
done
for pair in "${worker_only[@]}"; do
  name=${pair%%:*} value=${pair#*:}
  grep -A1 -- "- name: $name\$" <<<"$worker" | grep -q "value: \"$value\"" \
    || fail "the worker lacks $name (\"$value\" by default)"
  grep -q "$name" <<<"$api" && fail "the API gets $name"
done
grep -q "HERD_MAIL_\|HERD_DRIVE_\|HERD_CONVERT_" <<<"$(doc Deployment t-to-herd-cats-ai-collab "$out")" \
  && fail "collab gets mail, Drive or conversion settings"
grep -q "HERD_MAIL_\|HERD_DRIVE_\|HERD_CONVERT_" <<<"$(doc Job t-to-herd-cats-ai-migrate "$out")$(doc Job t-to-herd-cats-ai-migrate-1 "$out")" \
  && fail "the migration job gets mail or Drive settings"

out=$(render --set drive.readMaxBytes=10485760 --set drive.maxReadsPerRun=7 \
  --set 'mail.allowedHosts={mail.intern.example,10.30.0.0/16}' --set mail.maxBytes=20971520 \
  --set mail.textFetchBytes=1048576 --set mail.parseCpuSeconds=15 --set mail.sendPerDay=100 \
  --set mail.pollMinutes=10 --set mail.maxReadsPerRun=40 --set mail.maxSendsPerRun=3 \
  --set convert.maxBytes=10485760 --set convert.cpuSeconds=30 \
  --set convert.docling.enabled=true)
api=$(doc Deployment t-to-herd-cats-ai-api "$out")
worker=$(doc Deployment t-to-herd-cats-ai-worker "$out")
for pod_env in "$api" "$worker"; do
  grep -A1 -- "- name: HERD_DRIVE_READ_MAX_BYTES" <<<"$pod_env" | grep -q 'value: "10485760"' \
    || fail "drive.readMaxBytes is not passed on (or not as an integer)"
  grep -A1 -- "- name: HERD_MAIL_ALLOWED_HOSTS" <<<"$pod_env" \
    | grep -q 'value: "mail.intern.example,10.30.0.0/16"' || fail "mail.allowedHosts is not passed on"
  grep -A1 -- "- name: HERD_MAIL_MAX_BYTES" <<<"$pod_env" | grep -q 'value: "20971520"' \
    || fail "mail.maxBytes is not passed on"
  grep -A1 -- "- name: HERD_MAIL_TEXT_FETCH_BYTES" <<<"$pod_env" | grep -q 'value: "1048576"' \
    || fail "mail.textFetchBytes is not passed on"
  grep -A1 -- "- name: HERD_MAIL_PARSE_CPU_SECONDS" <<<"$pod_env" | grep -q 'value: "15"' \
    || fail "mail.parseCpuSeconds is not passed on"
  grep -A1 -- "- name: HERD_MAIL_SEND_PER_DAY" <<<"$pod_env" | grep -q 'value: "100"' \
    || fail "mail.sendPerDay is not passed on"
  grep -A1 -- "- name: HERD_CONVERT_DOCLING" <<<"$pod_env" | grep -q 'value: "true"' \
    || fail "convert.docling.enabled is not passed on"
done
grep -A1 -- "- name: HERD_DRIVE_MAX_READS_PER_RUN" <<<"$worker" | grep -q 'value: "7"' \
  || fail "drive.maxReadsPerRun is not passed on"
grep -A1 -- "- name: HERD_MAIL_POLL_MINUTES" <<<"$worker" | grep -q 'value: "10"' \
  || fail "mail.pollMinutes is not passed on"
grep -A1 -- "- name: HERD_MAIL_MAX_READS_PER_RUN" <<<"$worker" | grep -q 'value: "40"' \
  || fail "mail.maxReadsPerRun is not passed on"
grep -A1 -- "- name: HERD_MAIL_MAX_SENDS_PER_RUN" <<<"$worker" | grep -q 'value: "3"' \
  || fail "mail.maxSendsPerRun is not passed on"
grep -A1 -- "- name: HERD_CONVERT_MAX_BYTES" <<<"$worker" | grep -q 'value: "10485760"' \
  || fail "convert.maxBytes is not passed on"
grep -A1 -- "- name: HERD_CONVERT_CPU_SECONDS" <<<"$worker" | grep -q 'value: "30"' \
  || fail "convert.cpuSeconds is not passed on"
if out=$(render --set convert.maxBytes=1024); then fail "convert.maxBytes=1024 rendered"; fi
if out=$(render --set convert.cpuSeconds=301); then fail "convert.cpuSeconds=301 rendered"; fi
if out=$(render --set drive.readMaxBytes=1024); then fail "drive.readMaxBytes=1024 rendered"; fi
if out=$(render --set drive.maxReadsPerRun=0); then fail "drive.maxReadsPerRun=0 rendered"; fi
if out=$(render --set mail.maxBytes=41943040); then fail "mail.maxBytes=40 MiB rendered"; fi
if out=$(render --set mail.textFetchBytes=1024); then fail "mail.textFetchBytes=1024 rendered"; fi
if out=$(render --set mail.parseCpuSeconds=0); then fail "mail.parseCpuSeconds=0 rendered"; fi
if out=$(render --set mail.sendPerDay=0); then fail "mail.sendPerDay=0 rendered"; fi
if out=$(render --set mail.pollMinutes=0); then fail "mail.pollMinutes=0 rendered"; fi
if out=$(render --set mail.maxSendsPerRun=101); then fail "mail.maxSendsPerRun=101 rendered"; fi

# The mail ports (decision 26): the API and the worker alone, egress only, the four ports
# by default; nothing without networkPolicy.enabled or with mail.egress empty, and the
# rules never leak into the general policies.
out=$(render --set networkPolicy.enabled=true)
policy=$(doc NetworkPolicy t-to-herd-cats-ai-mail-egress "$out")
[[ -n $policy ]] || fail "no NetworkPolicy for the mail servers"
grep -q "values: \[api, worker\]" <<<"$policy" || fail "mail egress is not for exactly the API and the worker"
grep -q "policyTypes: \[Egress\]" <<<"$policy" || fail "the mail egress policy restricts more than egress"
for port in 993 143 465 587; do
  grep -q "port: $port$" <<<"$policy" || fail "mail egress lacks port $port by default"
done
grep -q "port: 993\|port: 587" <<<"$(doc NetworkPolicy t-to-herd-cats-ai "$out")$(doc NetworkPolicy t-to-herd-cats-ai-worker "$out")" \
  && fail "the mail ports leak into the general policies (the migration job)"
out=$(render --set networkPolicy.enabled=true --set 'mail.egress[0].to[0].ipBlock.cidr=192.0.2.0/24' \
  --set 'mail.egress[0].ports[0].port=2525')
policy=$(doc NetworkPolicy t-to-herd-cats-ai-mail-egress "$out")
grep -q "cidr: 192.0.2.0/24" <<<"$policy" && grep -q "port: 2525" <<<"$policy" || fail "mail.egress is not passed on"
out=$(render --set networkPolicy.enabled=true --set-json 'mail.egress=[]')
[[ -z $(doc NetworkPolicy t-to-herd-cats-ai-mail-egress "$out") ]] || fail "an empty mail.egress renders a policy"
out=$(render)
grep -q "^kind: NetworkPolicy" <<<"$out" && fail "mail.egress renders a policy without networkPolicy.enabled"
# Review M5 rest task 3, RA3-2 (proof; fails until fixed): the conversion loop spools
# each file to HERD_DATA_DIR/tmp (/data/tmp) on a read-only root filesystem, so every
# worker needs a writable /data, also where the files are not local (s3.enabled, no
# persistence): as the API pod has one for its uploads.
for where in "s3" "none"; do
  case $where in
    s3) out=$(render --set s3.enabled=true --set s3.existingSecret=herd-s3 \
          --set s3.endpoint=http://seaweedfs.storage.svc:8333 --set s3.bucket=herd) ;;
    none) out=$(render --set persistence.enabled=false --set backup.enabled=false) ;;
  esac
  worker=$(doc Deployment t-to-herd-cats-ai-worker "$out")
  grep -q "readOnlyRootFilesystem: true" <<<"$worker" || fail "the worker's root is writable ($where)"
  grep -q "mountPath: /data$" <<<"$worker" \
    || fail "the worker converts attachments but has no writable /data for its spool files ($where)"
  grep -q "sizeLimit: 85983232$" <<<"$worker" \
    || fail "the worker's spool emptyDir is not twice the 25 MiB of a PDF or Office file and 32 MiB ($where)"
done
worker=$(doc Deployment t-to-herd-cats-ai-worker "$(render --set persistence.enabled=false \
  --set backup.enabled=false --set convert.maxBytes=65536)")
grep -q "sizeLimit: 85983232$" <<<"$worker" || fail "a small convert.maxBytes leaves no room for PDF and Office files"
worker=$(doc Deployment t-to-herd-cats-ai-worker "$(render --set 'persistence.accessModes={ReadWriteMany}')")
grep -q "claimName: t-to-herd-cats-ai-data" <<<"$worker" || fail "a shared files claim is no longer the worker's /data"
grep -q "emptyDir" <<<"$worker" && grep -q "sizeLimit" <<<"$worker" && fail "the worker has a spool emptyDir beside its files claim"
true

# The semantic index (plan M5 rest, task 11): without embedding.existingClaim no pod gets
# HERD_MODEL_DIR or the claim; the worker always gets HERD_INDEX_BATCH, the API never.
out=$(render)
api=$(doc Deployment t-to-herd-cats-ai-api "$out")
worker=$(doc Deployment t-to-herd-cats-ai-worker "$out")
grep -q "HERD_MODEL_DIR\|name: models" <<<"$api$worker" && fail "a pod gets the model without embedding.existingClaim"
grep -A1 -- "- name: HERD_INDEX_BATCH\$" <<<"$worker" | grep -q 'value: "8"' \
  || fail "the worker lacks HERD_INDEX_BATCH (\"8\" by default)"
grep -q "HERD_INDEX_BATCH" <<<"$api" && fail "the API gets HERD_INDEX_BATCH"
with_model=(--set embedding.existingClaim=herd-models --set worker.resources.limits.memory=2Gi
  --set api.resources.limits.memory=2Gi)
out=$(render "${with_model[@]}" --set embedding.indexBatch=32)
for pod in api worker; do
  pod_env=$(doc Deployment "t-to-herd-cats-ai-$pod" "$out")
  grep -A1 -- "- name: HERD_MODEL_DIR\$" <<<"$pod_env" | grep -q 'value: /models' \
    || fail "the $pod lacks HERD_MODEL_DIR=/models with embedding.existingClaim"
  grep -A2 -- "- name: models\$" <<<"$pod_env" | grep -q "claimName: herd-models" \
    || fail "the $pod does not mount embedding.existingClaim"
  grep -A2 -- "- name: models\$" <<<"$pod_env" | grep -q "readOnly: true" \
    || fail "the $pod mounts the model writable"
  grep -q "fetch-embedding-model" <<<"$pod_env" && fail "the $pod fetches without embedding.fetch"
done
grep -A1 -- "- name: HERD_INDEX_BATCH\$" <<<"$(doc Deployment t-to-herd-cats-ai-worker "$out")" \
  | grep -q 'value: "32"' || fail "embedding.indexBatch is not passed on"
grep -q "HERD_MODEL_DIR" <<<"$(doc Deployment t-to-herd-cats-ai-collab "$out")" \
  && fail "collab gets the model"
out=$(render "${with_model[@]}" --set embedding.fetch=true \
  --set worker.env.HTTPS_PROXY=http://proxy:3128 --set worker.env.HERD_LOG_LEVEL=debug)
worker=$(doc Deployment t-to-herd-cats-ai-worker "$out")
init=$(sed -n '/initContainers:/,/containers:/p' <<<"$worker")
grep -q "fetch-embedding-model" <<<"$init" || fail "embedding.fetch adds no init container"
grep -q -- '"--optional"' <<<"$init" || fail "a failed fetch keeps the worker from starting"
grep -q "HTTPS_PROXY" <<<"$init" || fail "the fetch does not get the worker's proxy"
grep -q "HERD_LOG_LEVEL\|HERD_DATABASE" <<<"$init" && fail "the fetch gets more of the worker's environment"
grep -q "fetch-embedding-model" <<<"$(doc Deployment t-to-herd-cats-ai-api "$out")" \
  && fail "the API fetches the model"
out=$(render --set embedding.fetch=true || true)
grep -q "embedding.fetch needs embedding.existingClaim" <<<"$out" \
  || fail "embedding.fetch without a claim is not refused"
# The model took 997 MiB at its peak while indexing, beside the worker's own share (review
# M5 RA11-11; 8 bits since 25 December 2026): with the model, a worker limit below 1.5Gi is refused, in every spelling; no limit at all is the operator's choice.
for limit in 512Mi 1Gi 1500Mi 1.4Gi 1600M 1600000000; do
  out=$(render --set embedding.existingClaim=herd-models --set api.resources.limits.memory=1.5Gi \
    --set-string worker.resources.limits.memory=$limit || true)
  grep -q "worker.resources.limits.memory of at least 1.5Gi" <<<"$out" \
    || fail "the model with a worker memory limit of $limit is not refused"
done
for limit in 1.5Gi 1536Mi 2Gi 2G 2147483648 null; do
  out=$(render --set embedding.existingClaim=herd-models --set api.resources.limits.memory=1.5Gi \
    --set worker.resources.limits.memory=$limit || true)
  grep -q "claimName: herd-models" <<<"$(doc Deployment t-to-herd-cats-ai-worker "$out")" \
    || fail "the model with a worker memory limit of $limit is refused"
done
# Each API pod loads the model for the search (review M5 RA12-3: 770 MiB beside its own).
for limit in 512Mi 1Gi 1500Mi 1.4Gi 1.6G; do
  out=$(render --set embedding.existingClaim=herd-models --set worker.resources.limits.memory=2Gi \
    --set-string api.resources.limits.memory=$limit || true)
  grep -q "api.resources.limits.memory of at least 1.5Gi" <<<"$out" \
    || fail "the model with an API memory limit of $limit is not refused"
done
out=$(render --set embedding.existingClaim=herd-models --set worker.resources.limits.memory=2Gi \
  --set api.resources.limits.memory=null || true)
grep -q "claimName: herd-models" <<<"$(doc Deployment t-to-herd-cats-ai-api "$out")" \
  || fail "the model without an API memory limit is refused"
