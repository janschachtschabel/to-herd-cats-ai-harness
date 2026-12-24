# Chart rules for PDF and Office files (plan M5 rest, decisions 12 and 13, task 8): by
# default nothing of the role `convert` is rendered; with convert.docling.enabled one pod
# of the convert image reads files and models without being able to change them, and
# reaches nothing but the database (and the S3 store); a Job of its own, which holds no
# secret, fetches the models. Sourced by check-chart-rules.sh (uses its render, doc, fail).

name=t-to-herd-cats-ai-convert
out=$(render --set networkPolicy.enabled=true)
grep -q "$name\|HERD_CONVERT_DOCLING_\|docling-models" <<<"$out" && fail "the role convert is rendered by default"

on=(--set convert.docling.enabled=true)
out=$(render "${on[@]}" --set image.repository=ghcr.io/x/herd --set image.tag=1.2.3)
pod=$(doc Deployment "$name" "$out")
[[ -n $pod ]] || fail "no Deployment of the role convert"
grep -q 'image: "ghcr.io/x/herd-convert:1.2.3"' <<<"$pod" || fail "convert does not run the image's sibling"
grep -A1 -- "- name: HERD_ROLE" <<<"$pod" | grep -q "value: convert" || fail "the role convert is not set"
grep -q "type: Recreate" <<<"$pod" || fail "convert is not replaced with Recreate (its claim is ReadWriteOnce)"
for pair in HERD_CONVERT_DOCLING_MAX_BYTES:26214400 HERD_CONVERT_DOCLING_SECONDS:300 \
  HERD_CONVERT_DOCLING_MEMORY_MB:4096 HERD_CONVERT_OCR:true; do
  grep -A1 -- "- name: ${pair%%:*}\$" <<<"$pod" | grep -q "value: \"${pair#*:}\"" \
    || fail "convert lacks ${pair%%:*} (\"${pair#*:}\" by default)"
  for other in api worker; do
    grep -q -- "- name: ${pair%%:*}\$" <<<"$(doc Deployment "t-to-herd-cats-ai-$other" "$out")" \
      && fail "the $other has ${pair%%:*}, which only the role convert reads"
  done
done
for mount in "mountPath: /models" "mountPath: /data"; do
  grep -A1 "$mount\$" <<<"$pod" | grep -q "readOnly: true" || fail "convert can write to ${mount#*: }"
done
grep -q "readOnlyRootFilesystem: true" <<<"$pod" || fail "convert's root is writable"
grep -q "memory: 5Gi" <<<"$pod" || fail "convert has no memory limit above its child's address space"
grep -q "HERD_SECRET_KEY\|internal-token\|envFrom" <<<"$pod" && fail "convert holds a secret it never needs"
grep -q "name: wait-for-models" <<<"$pod" || fail "convert does not wait for the models"
once=$(render "${on[@]}" --set api.replicas=1 --set 'persistence.accessModes={ReadWriteOnce}')
grep -q "requiredDuringSchedulingIgnoredDuringExecution" <<<"$(doc Deployment "$name" "$once")" \
  || fail "convert is not placed beside the API pod that holds the ReadWriteOnce files"
grep -q "podAffinity" <<<"$pod" && fail "convert is bound to the API pod's node although any node can mount the files"
job=$(awk '/^---/{if (hit) exit; buf=""; next} {buf=buf $0 "\n"} /^  name: .*-docling-models-[0-9a-f]+$/{hit=1} END{if (hit) printf "%s", buf}' <<<"$out")
grep -q "^kind: Job" <<<"$job" || fail "no Job fetches the models"
grep -q "fetch-docling-models" <<<"$job" || fail "the Job does not fetch the models"
grep -q "database\|mountPath: /data\|HERD_" <<<"$job" && fail "the Job that has the network holds more than the models"
claim=$(doc PersistentVolumeClaim t-to-herd-cats-ai-docling-models "$out")
[[ -n $claim ]] || fail "no claim for the models"

# With NetworkPolicies: convert reaches DNS and the database alone, the Job https alone.
out=$(render "${on[@]}" --set networkPolicy.enabled=true --set postgresql.enabled=true)
policy=$(doc NetworkPolicy "$name" "$out")
grep -q "port: 5432" <<<"$policy" || fail "convert cannot reach the database"
grep -q "port: 443\|port: 9090\|port: 8080" <<<"$policy" && fail "convert reaches more than the database"
fetch=$(doc NetworkPolicy t-to-herd-cats-ai-docling-models "$out")
grep -q "port: 443" <<<"$fetch" || fail "the models' Job cannot reach huggingface.co"
grep -q "port: 5432" <<<"$fetch" && fail "the models' Job reaches the database"
grep -q "values: \[api, migrate, worker, backup, convert\]" <<<"$(doc NetworkPolicy t-to-herd-cats-ai-postgresql "$out")" \
  || fail "the bundled PostgreSQL does not let convert in"
for policy in ai-egress mail-egress; do
  grep -q "convert" <<<"$(doc NetworkPolicy "t-to-herd-cats-ai-$policy" "$out")" && fail "$policy opens convert"
done

# A claim of your own, filled by hand: no Job, no claim, no waiting.
out=$(render "${on[@]}" --set convert.docling.models.existingClaim=mine --set convert.docling.models.fetch=false)
grep -q "docling-models-\|wait-for-models\|name: t-to-herd-cats-ai-docling-models" <<<"$out" && fail "models.fetch=false still fetches"
grep -q "claimName: mine" <<<"$(doc Deployment "$name" "$out")" || fail "models.existingClaim is not mounted"

if out=$(render "${on[@]}" --set convert.docling.memoryMb=8192); then
  fail "a child's address space above the pod's memory limit rendered"
fi
grep -q "convert.docling.resources.limits.memory" <<<"$out" || fail "unexpected error: $out"
if out=$(render "${on[@]}" --set api.replicas=1 --set worker.enabled=false --set 'persistence.accessModes={ReadWriteOncePod}'); then
  fail "convert rendered although only the API pod can mount the files"
fi
if out=$(render "${on[@]}" --set convert.docling.seconds=10); then fail "convert.docling.seconds=10 rendered"; fi

# RA8-8 (review M5 task 8): a Job's pod template cannot be changed, so whatever changes it
# must change the Job's name, or `helm upgrade` fails for the whole release.
job() { render "${on[@]}" --show-only templates/job-docling-models.yaml "$@"; }
job_name() { grep -m1 -o 'name: .*-docling-models-[0-9a-f]*' <<<"$1"; }
before=$(job)
for change in image.pullPolicy=Always 'imagePullSecrets[0].name=registry' \
  convert.docling.models.env.HTTPS_PROXY=http://proxy:3128 convert.docling.models.existingClaim=mine; do
  after=$(job --set "$change") || fail "$change does not render"
  [[ $after == "$before" || $(job_name "$after") != "$(job_name "$before")" ]] \
    || fail "$change changes the models' Job under its old name"
done
[[ -n $before && -n $(job_name "$before") ]] || fail "no Job of the models to compare"
# The other way round: what is no part of the template keeps the name, a chart's version too.
template=$(awk '/^  template:$/ {on = 1} on' <<<"$before")
grep -q "helm.sh/chart\|app.kubernetes.io/version" <<<"$template" && fail "the models' pod carries the chart's version"
[[ $(job_name "$(job --set convert.docling.seconds=600)") == "$(job_name "$before")" ]] \
  || fail "a setting of the role convert makes a new models' Job"
