#!/usr/bin/env bash
# batch_record.sh -- run ONE `klt sim` request and write ONE append-only record
# under <family dir>/records/.
#
# This is the shared procedure behind the sim/<family>/run_<family>.sh entry points
# (channel-eye, channel-model, clock-path, dc-static, esd-transient, redundancy-mux);
# those stay the entry points and pass only what really differs. Never called directly.
#
# Two backends are supported:
#   --backend batch (default): submit to the batch fleet with `--wait-for-capacity 600`.
#     There is no local loop and no fallback: a failed submit is reported and the script
#     exits non-zero. `--wait-for-capacity 600` is mandatory on this fleet (it is
#     vCPU-budgeted): without it a burst is refused for capacity and the jobs are left
#     `pending`, which is what stalled the 2026-10-27 run of the clock-path request.
#   --backend local: narrowly scoped single-corner local path (T-25's esd-transient
#     single-configuration bench, where the grid column is n/a). Runs `klt sim --backend
#     local` with no fleet flags, requires a complete 1-corner report via
#     sim/harness/check_report_complete.py (accepting a measured limit failure, rejecting
#     an incomplete analysis with exit 6), and discards its temporary work directory.
#
# Needs PDK_ROOT (see sim/README.md) and uvx.
#
# Usage (all paths bar --env-prefix are relative to --dir):
#   batch_record.sh --dir DIR --record NAME --request FILE --generator FILE
#                   --post-label LABEL [--backend batch|local]
#                   [--max-units-per-job N --env-prefix PREFIX]
#                   [--self NAME] [--record-suffix SUFFIX] [--copy FILE]...
#                   [--fields-head JSON] [--fields-tail JSON] [--row-map JSON]
#                   [--report-only-ranges] [--allow-empty-rows] [--plain-report]
#
#   --dir                family directory (sim/channel-eye, sim/clock-path, sim/dc-static, ...)
#   --record             the record.json "record" field
#   --request            the klt sim request, copied into the record as request.json
#   --generator          python generator run with --check before anything is submitted
#   --post-label         --label handed to sim/harness/row_summary.py
#   --backend            `batch` (default) or `local` (single-corner local path)
#   --max-units-per-job  corners per batch job (required for batch; forbidden for local)
#   --env-prefix         PREFIX_WORK / PREFIX_RESUME: reuse a work dir and pass --resume;
#                        PREFIX_MAX_JOBS: pass --max-concurrent-jobs, pacing this run below
#                        the request's own batch.max_concurrent_jobs (required for batch;
#                        forbidden for local)
#   --self               name used in messages (defaults to the caller's basename)
#   --record-suffix      appended to the UTC stamp in the record dir name
#   --copy               extra bench file copied into the record (repeatable); the
#                        request's own "netlist" is always copied
#   --fields-head        JSON object of family record.json fields, placed after "kind"
#   --fields-tail        JSON object of family record.json fields, placed after "rows"
#   --row-map            JSON object of measurement-name PREFIX -> spec row (or [rows]),
#                        for a family whose graded measurements carry no `spec_row` and
#                        so cannot be grouped from the request (dc-static, esd-transient:
#                        a report names a step measurement `<step>.<name>`, the request
#                        declares it `<name>`, and the committed request declares no row).
#                        It only reaches `rows`; `--report-only-ranges` still takes its
#                        `spec_row` from the request, which is correct as long as a prefix
#                        map names only graded measurements
#   --report-only-ranges record the min/max over the grid of every ungraded measurement
#   --allow-empty-rows   pass --allow-empty-rows to the post-processor: a summary that
#                        grades nothing is written as `rows: {}` instead of being refused
#                        (#267). Only for a leg ungraded by construction -- dc-static's
#                        esd-diode extraction -- and stated by that leg's entry point,
#                        never inferred from the emptiness itself (#281)
#   --plain-report       emit a decompressed report.json from the scrubbed report.json.gz
#                        after write_record.py finishes (for manifest citations of the
#                        plain file)
#   --dry-run            print the resolved configuration as JSON and exit, touching nothing
#                        (needs no PDK and no fleet; this is what the self-tests check the
#                        entry points with)
#
# Exit codes: 2 bad usage, 3 missing PDK on local, 4 stale files or an existing record dir,
# 6 a tool/fleet error or (on local) an incomplete 1-corner report (no record is written),
# otherwise 0. klt sim's own 0 (every limit met) and 3 (some limit failed) are results on
# both backends and carry the code as record.json's `klt_exit_code`. On batch, exit 4
# (unmeasurable corners) is also a result unless a corner carries `batch_job_failed` or
# `lost_shard` (exit 6, #526, #570). On local, check_report_complete.py validates that
# the single corner ran completely (exit 6 if incomplete). A failure after record creation
# (the post-processor, write_record.py) aborts with that command's exit code and removes
# the partial directory; on batch its scrubbed klt.stderr is kept under sim/.work/aborted-*/
# (gitignored) rather than left committable with no record.json (#276).
set -euo pipefail

SELF="$(basename "${0}")"
DIR="" ; RECORD="" ; REQUEST="" ; GENERATOR="" ; POST_LABEL="" ; MAX_UNITS="" ; ENV_PREFIX=""
BACKEND="batch" ; PLAIN_REPORT=0
SUFFIX="" ; FIELDS_HEAD="{}" ; FIELDS_TAIL="{}" ; ROW_MAP="{}" ; RANGES=0 ; ALLOW_EMPTY=0 ; DRY=0
COPY=()
while [[ $# -gt 0 ]]; do
  case "${1}" in
    --dir) DIR="${2}"; shift 2 ;;
    --record) RECORD="${2}"; shift 2 ;;
    --request) REQUEST="${2}"; shift 2 ;;
    --generator) GENERATOR="${2}"; shift 2 ;;
    --post-label) POST_LABEL="${2}"; shift 2 ;;
    --backend) BACKEND="${2}"; shift 2 ;;
    --max-units-per-job) MAX_UNITS="${2}"; shift 2 ;;
    --env-prefix) ENV_PREFIX="${2}"; shift 2 ;;
    --self) SELF="${2}"; shift 2 ;;
    --record-suffix) SUFFIX="${2}"; shift 2 ;;
    --copy) COPY+=("${2}"); shift 2 ;;
    --fields-head) FIELDS_HEAD="${2}"; shift 2 ;;
    --fields-tail) FIELDS_TAIL="${2}"; shift 2 ;;
    --row-map) ROW_MAP="${2}"; shift 2 ;;
    --report-only-ranges) RANGES=1; shift ;;
    --allow-empty-rows) ALLOW_EMPTY=1; shift ;;
    --plain-report) PLAIN_REPORT=1; shift ;;
    --dry-run) DRY=1; shift ;;
    -h|--help) sed -n '2,79p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "${SELF}: unknown argument '${1}'" >&2; exit 2 ;;
  esac
done
case "${BACKEND}" in
  batch|local) ;;
  *) echo "${SELF}: unknown --backend '${BACKEND}' (expected batch or local)" >&2; exit 2 ;;
esac
for need in "DIR:--dir" "RECORD:--record" "REQUEST:--request" "GENERATOR:--generator" \
            "POST_LABEL:--post-label"; do
  var="${need%%:*}"
  [[ -n "${!var}" ]] || { echo "${SELF}: ${need##*:} is required" >&2; exit 2; }
done
if [[ "${BACKEND}" == "batch" ]]; then
  for need in "MAX_UNITS:--max-units-per-job" "ENV_PREFIX:--env-prefix"; do
    var="${need%%:*}"
    [[ -n "${!var}" ]] || { echo "${SELF}: ${need##*:} is required for --backend batch" >&2; exit 2; }
  done
else
  if [[ -n "${MAX_UNITS}" || -n "${ENV_PREFIX}" ]]; then
    echo "${SELF}: --max-units-per-job and --env-prefix are not used with --backend local" >&2
    exit 2
  fi
fi

if [[ ${DRY} -eq 1 ]]; then
  # also the only validation of --fields-head / --fields-tail / --row-map: json.loads
  # rejects a typo.
  python3 -I -c 'import json,sys
k = ("self", "dir", "record", "request", "generator", "post_label", "record_suffix",
     "backend", "max_units_per_job", "env_prefix")
cfg = dict(zip(k, sys.argv[1:1 + len(k)]))
cfg["report_only_ranges"] = sys.argv[1 + len(k)] == "1"
cfg["allow_empty_rows"] = sys.argv[2 + len(k)] == "1"
cfg["plain_report"] = sys.argv[3 + len(k)] == "1"
cfg["fields_head"] = json.loads(sys.argv[4 + len(k)])
cfg["fields_tail"] = json.loads(sys.argv[5 + len(k)])
cfg["row_map"] = json.loads(sys.argv[6 + len(k)])
cfg["copy"] = sys.argv[7 + len(k):]
print(json.dumps(cfg, indent=2))' \
    "${SELF}" "${DIR}" "${RECORD}" "${REQUEST}" "${GENERATOR}" "${POST_LABEL}" "${SUFFIX}" \
    "${BACKEND}" "${MAX_UNITS}" "${ENV_PREFIX}" "${RANGES}" "${ALLOW_EMPTY}" "${PLAIN_REPORT}" \
    "${FIELDS_HEAD}" "${FIELDS_TAIL}" "${ROW_MAP}" ${COPY[@]+"${COPY[@]}"}
  exit 0
fi

HARNESS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SIM_DIR="$(cd "${HARNESS}/.." && pwd)"
REPO="$(cd "${SIM_DIR}/.." && pwd)"
DIR="$(cd "${DIR}" && pwd)"
# shellcheck source=/dev/null
source "${HARNESS}/env.sh" >/dev/null
if [[ "${BACKEND}" == local && -z "${PDK_ROOT:-}" ]]; then
  echo "${SELF}: no PDK install (run fetch-pdk.sh)" >&2
  exit 3
fi
: "${PDK_ROOT:?${SELF}: no PDK install resolved; see sim/README.md}"
KLT=(uvx --from "klayout-tools==$(cat "${REPO}/signoff/KLT_VERSION")" klt)

python3 -I "${DIR}/${GENERATOR}" --check || { echo "${SELF}: generated files are stale" >&2; exit 4; }

# An aborted run must not leave a half-written directory under records/: it carries no
# record.json, so check_evidence_format.py skips it, a git add freezes it append-only,
# and nothing graded is in it (#276). On batch its klt.stderr is kept under sim/.work/
# (the gitignored harness scratch) instead of being discarded with the directory, and
# ${WORK} is left alone so `klt sim --resume` can reuse it (RETRY below). On local the
# partial record and its temporary work directory are both discarded.
preserve_stderr() {
  local aside="${SIM_DIR}/.work/aborted-${DIR##*/}-${STAMP}${SUFFIX}" st=0
  mkdir -p "${aside}" || st=$?
  if [[ -f "${REC}/klt.stderr" ]]; then
    cp "${REC}/klt.stderr" "${aside}/klt.stderr" || st=$?
  fi
  echo "${SELF}: the run's klt.stderr is kept at ${aside}/klt.stderr" >&2
  return "${st}"
}
cleanup_abort() {
  local rc=$?
  trap - ERR
  if [[ -d "${REC}" ]]; then
    if [[ "${BACKEND}" == "batch" ]]; then
      preserve_stderr || true
    fi
    echo "${SELF}: aborted (exit ${rc}); no record written" >&2
    rm -rf "${REC}"
  fi
  exit "${rc}"
}

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
REC="${DIR}/records/${STAMP}${SUFFIX}"
mkdir -p "$(dirname "${REC}")"
mkdir "${REC}" || { echo "${SELF}: ${REC} could not be reserved (records are append-only)" >&2; exit 4; }
trap cleanup_abort ERR

cd "${DIR}"
rc=0
if [[ "${BACKEND}" == "local" ]]; then
  WORK="$(mktemp -d)"
  trap 'rm -rf "${WORK}"' EXIT
  "${KLT[@]}" sim "${REQUEST}" --backend local -o "${WORK}/out" \
    --report-out "${REC}/report.json.gz" --format json > "${WORK}/stdout" 2> "${WORK}/stderr" || rc=$?
else
  WORK_VAR="${ENV_PREFIX}_WORK" ; RESUME_VAR="${ENV_PREFIX}_RESUME"
  WORK="${!WORK_VAR:-$(mktemp -d)}"   # kept on a batch error so `klt sim --resume` can reuse it
  RESUME="${!RESUME_VAR:-}"
  RETRY="${SELF}: retry the same batch jobs with ${WORK_VAR}=${WORK} ${RESUME_VAR}=1"
  # A caller-named work directory need not exist yet: the redirections below need it.
  mkdir -p "${WORK}"
  # PREFIX_MAX_JOBS lowers the request's batch.max_concurrent_jobs for this run alone.
  JOBS_VAR="${ENV_PREFIX}_MAX_JOBS" ; JOBS="${!JOBS_VAR:-}"
  # A resume passes --hosts 1: klt splits what is left over max(remote.hosts, the unit cap), so a
  # request that states remote.hosts would spread its last few units over that many one-unit jobs.
  # shellcheck disable=SC2086  # ${RESUME:+--resume --hosts 1} is a deliberate word-split expansion
  "${KLT[@]}" sim "${REQUEST}" --backend batch --max-units-per-job "${MAX_UNITS}" --wait-for-capacity 600 \
    ${JOBS:+--max-concurrent-jobs "${JOBS}"} \
    -o "${WORK}/out" ${RESUME:+--resume --hosts 1} \
    --report-out "${REC}/report.json.gz" --format json > "${WORK}/stdout" 2> "${WORK}/stderr" || rc=$?
fi
# progress lines name the fleet bucket (an account id): keep them out of the record
sed -E 's#s3://[^ /]+#s3://<bucket>#g' "${WORK}/stderr" > "${REC}/klt.stderr"
if [[ "${BACKEND}" == "local" ]]; then
  # exit 0 = every limit met, 3 = some limit failed (a result), 4 = unmeasurable corners;
  # the completeness check below decides whether 4 is a result. Anything else is a tool
  # error: report it, no record.
  if [[ "${rc}" -ne 0 && "${rc}" -ne 3 && "${rc}" -ne 4 ]] || [[ ! -s "${REC}/report.json.gz" ]]; then
    echo "${SELF}: klt sim failed (exit ${rc}); tool error, no record:" >&2
    tail -5 "${REC}/klt.stderr" >&2
    rm -rf "${REC}"
    exit 6
  fi
  # klt exit 4 (and a report of errored corners) means no analysis ran -- an unknown
  # subcircuit, a missing include -- which is not a measured failure: refuse it, no record.
  # A measured limit violation (exit 3) passes here and stays a failed row.
  if ! python3 -I "${HARNESS}/check_report_complete.py" "${REC}/report.json.gz" \
       --request "${REQUEST}" --corners 1 2> "${WORK}/complete"; then
    echo "${SELF}: analysis incomplete (klt exit ${rc}); no record:" >&2
    head -8 "${WORK}/complete" >&2
    rm -rf "${REC}"
    exit 6
  fi
else
  # exit 0 = every limit met, 3 = some limit failed (a result), 4 = unmeasurable corners (a result);
  # anything else is a tool/fleet error: report it, do not fall back to a local run.
  if [[ "${rc}" -ne 0 && "${rc}" -ne 3 && "${rc}" -ne 4 ]] || [[ ! -s "${REC}/report.json.gz" ]]; then
    echo "${SELF}: klt sim ${POST_LABEL} failed (exit ${rc}); batch error, no local fallback:" >&2
    tail -5 "${REC}/klt.stderr" >&2
    echo "${RETRY}" >&2
    rm -rf "${REC}"
    exit 6
  fi
  # a request whose jobs were submitted but never launched reports every corner as an error: not a result.
  # Match klt's summary sentence only ("N of M batch job(s) were submitted but never launched"): a
  # --resume prints "had been submitted but never launched; launched it" per shard it RECOVERS, and a
  # bare 'never launched' grep throws away the record of a successful resume.
  if grep -q 'were submitted but never launched' "${REC}/klt.stderr"; then
    echo "${SELF}: batch jobs were submitted but never launched; no record written." >&2
    echo "${RETRY}" >&2
    rm -rf "${REC}"
    exit 6
  fi
  # Klt uses exit 4 for both unmeasurable results and corners that never ran. For unrun
  # corners it emits `batch_job_failed` (#525, #526) or `lost_shard` (#564, #570).
  # A single corner with either diagnostic means the grid is incomplete and can be resumed.
  unrun_codes="$(python3 -I -c 'import gzip, json, sys
with gzip.open(sys.argv[1], "rt", encoding="utf-8") as fh:
    corners = json.load(fh).get("corners") or []
codes = sorted({d.get("code") for c in corners for d in c.get("diagnostics") or []
                if d.get("code") in {"batch_job_failed", "lost_shard"}})
if codes:
    print(",".join(codes))' "${REC}/report.json.gz")"
  if [[ -n "${unrun_codes}" ]]; then
    echo "${SELF}: batch job failed before running; no record written (${unrun_codes})." >&2
    echo "${RETRY}" >&2
    rm -rf "${REC}"
    exit 6
  fi
  rm -rf "${WORK}"
fi

cp "${DIR}/${REQUEST}" "${REC}/request.json"
for f in ${COPY[@]+"${COPY[@]}"}; do cp "${DIR}/${f}" "${REC}/"; done
cp "${DIR}/$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["netlist"])' "${DIR}/${REQUEST}")" "${REC}/"
POST=(python3 -I "${HARNESS}/row_summary.py" "${REC}/report.json.gz"
      --request "${REQUEST}" --label "${POST_LABEL}")
[[ "${ROW_MAP}" == "{}" ]] || POST+=(--row-map "${ROW_MAP}")
# only a leg whose entry point states it (dc-static's esd-diode) passes the flag through:
# an accidentally empty `rows` must still be refused here (#267, #281)
[[ ${ALLOW_EMPTY} -eq 1 ]] && POST+=(--allow-empty-rows)
"${POST[@]}" > "${REC}/rows.json"

PDKTAG="$(grep -o '"release_tag": *"[^"]*"' "${SIM_DIR}/pdk.json" | head -1 | cut -d'"' -f4)"
WRITE=(python3 -I "${HARNESS}/write_record.py" "${REC}" --record "${RECORD}" --stamp "${STAMP}"
       --pdk-tag "${PDKTAG}" --klt-exit-code "${rc}"
       --fields-head "${FIELDS_HEAD}" --fields-tail "${FIELDS_TAIL}")
[[ ${RANGES} -eq 1 ]] && WRITE+=(--report-only-ranges)
"${WRITE[@]}"
if [[ ${PLAIN_REPORT} -eq 1 ]]; then
  # The manifest cites the plain copy of the report scrubbed by write_record.py.
  gzip -dc "${REC}/report.json.gz" > "${REC}/report.json"
fi
if [[ "${BACKEND}" == "local" ]]; then
  echo "${SELF}: record ${REC} (klt exit ${rc})"
fi
