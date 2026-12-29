#!/usr/bin/env bash
# run_t19.sh -- the T-19 (receiver capture window) mismatch Monte Carlo, on the batch fleet.
#
#   sim/mc/capture_window/run_t19.sh             # both legs, joined and graded; one record
#   sim/mc/capture_window/run_t19.sh --dry-run   # print the resolved configuration; touch nothing
#
# This is sim/mc/README.md "Method" for the T-19 row, as a script. gen_mc.py and
# gen_t19.py are checked for staleness; request_t19.json (the nominal, 45 corners x 20
# draws, seed 4430) and request_t19_ctl.json (the negative control, seed 4431) each go to
# the fleet with `--backend batch --max-units-per-job 58` (900 units in 16 shards each;
# the requests' own batch.capacity_wait_s 1800 governs the capacity wait, which is the
# form the host rules name beside --wait-for-capacity, and their max_concurrent_jobs 6
# paces the launches); the two reports are scrubbed of host paths (#437) BEFORE they are
# joined, so the content hashes `klt yield-samples` records are of the bytes that get
# committed; `klt yield-samples` joins them and `klt yield` grades the sample set; the
# record is scrubbed again to cover samples.json and yield.json. Writes one append-only
# record under sim/mc/records/<UTC>-t19/ whose record.json carries the measured fields;
# the row's prose (design_commit, note, per_corner) is added to it by hand before it is
# committed, as for every mc record.
#
# There is no local loop and no fallback. A leg the fleet refused -- a shard submitted
# but never launched, or lost to a job that failed, timed out or was interrupted -- is not
# a reading of the design: no record is written, the script exits 6, and the work tree is
# kept so the retry it prints (T19_WORK=... T19_RESUME=1) re-attaches to the shards that
# finished and re-dispatches only the lost ones. T19_WORK names a kept work tree
# (created if missing); unset, a scratch directory is used and removed on success.
# Needs PDK_ROOT (see sim/README.md) and uvx.
#
# Exit codes: 2 bad usage, 4 stale generated files or an existing record dir, 6 a tool or
# fleet error (no record), otherwise 0. klt sim's own 0 (every limit met) and 3 (a limit
# failed) are results and are carried per leg as record.json's klt_exit_code; klt yield's
# verdict (pass or fail) is the row's result, not an error.
set -Eeuo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MC="$(cd "${HERE}/.." && pwd)"
REPO="$(cd "${MC}/../.." && pwd)"
ROW=t19
MEASUREMENT=t19_aperture_ps
UNITS_PER_JOB=58
CTL_DESCRIPTION="the flop clock edge ramps over 1500 ps instead of 100 ps (capture_window tb_t19_ctl.cir), degrading the aperture itself"

case "${1:-}" in
  "") ;;
  --dry-run) DRY=1 ;;
  -h|--help) sed -n '2,33p' "${BASH_SOURCE[0]}"; exit 0 ;;
  *) echo "run_t19.sh: unknown argument '${1}' (expected --dry-run)" >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || { echo "run_t19.sh: one argument at most" >&2; exit 2; }

if [[ "${DRY:-0}" -eq 1 ]]; then
  python3 -I -c 'import json, sys
k = ("self", "record", "row", "measurement", "requests", "reports", "max_units_per_job",
     "env_prefix", "negative_control_description")
cfg = dict(zip(k, sys.argv[1:1 + len(k)]))
cfg["requests"] = json.loads(cfg["requests"]); cfg["reports"] = json.loads(cfg["reports"])
cfg["klt_version"] = open(sys.argv[1 + len(k)]).read().strip()
print(json.dumps(cfg, indent=2))' \
    run_t19.sh mc-"${ROW}" "T-19" "${MEASUREMENT}" '["request_t19.json", "request_t19_ctl.json"]' \
    '["report.json.gz", "report_ctl.json.gz"]' "${UNITS_PER_JOB}" T19 "${CTL_DESCRIPTION}" \
    "${REPO}/signoff/KLT_VERSION"
  exit 0
fi

# shellcheck source=/dev/null
source "${REPO}/sim/harness/env.sh" >/dev/null
: "${PDK_ROOT:?run_t19.sh: no PDK install resolved; see sim/README.md}"
KLT_VERSION="$(cat "${REPO}/signoff/KLT_VERSION")"
KLT=(uvx --from "klayout-tools==${KLT_VERSION}" klt)
KLT_YIELD=(uvx --from "klayout-tools[yield]==${KLT_VERSION}" klt)   # klt yield needs the extra

python3 -I "${MC}/gen_mc.py" --check || { echo "run_t19.sh: sim/mc requests are stale" >&2; exit 4; }
python3 -I "${HERE}/gen_t19.py" --check || { echo "run_t19.sh: capture_window benches are stale" >&2; exit 4; }

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
REL="sim/mc/records/${STAMP}-${ROW}"   # REC relative to the repo: what yield-samples records
REC="${REPO}/${REL}"
mkdir -p "${MC}/records"
mkdir "${REC}" || { echo "run_t19.sh: ${REC} could not be reserved (records are append-only)" >&2; exit 4; }
# An aborted run must not leave a half-written directory under records/ (#276): it carries
# no record.json, so a git add would freeze it append-only with nothing graded in it.
cleanup_abort() {
  local rc=$?
  trap - ERR
  rm -rf "${REC}"
  echo "run_t19.sh: aborted (exit ${rc}); no record written" >&2
  exit "${rc}"
}
trap cleanup_abort ERR

WORK="${T19_WORK:-$(mktemp -d)}"
mkdir -p "${WORK}"
RESUME="${T19_RESUME:-}"
RETRY="run_t19.sh: retry the same batch jobs with T19_WORK=${WORK} T19_RESUME=1"

# leg <request> <report-out> <stderr-out> <work-subdir>: one `klt sim` on the fleet, refused
# (exit 6, no record) unless every unit ran: klt's 4 covers both unmeasurable results and
# units that never ran, so the report's own diagnostics decide which it was (#526, #570).
leg() {
  local rc=0
  mkdir -p "${WORK}/$4"
  cd "${HERE}"
  # shellcheck disable=SC2086  # ${RESUME:+--resume} is a deliberate single-word expansion
  "${KLT[@]}" sim "$1" --backend batch --max-units-per-job "${UNITS_PER_JOB}" \
    -o "${WORK}/$4" ${RESUME:+--resume} --report-out "${REC}/$2" --format json \
    > "${WORK}/$4.stdout" 2> "${WORK}/$4.stderr" || rc=$?
  cd "${REPO}"
  # progress lines name the fleet bucket (an account id): keep them out of the record
  sed -E 's#s3://[^ /]+#s3://<bucket>#g' "${WORK}/$4.stderr" > "${REC}/$3"
  if [[ "${rc}" -ne 0 && "${rc}" -ne 3 && "${rc}" -ne 4 ]] || [[ ! -s "${REC}/$2" ]]; then
    echo "run_t19.sh: klt sim $4 failed (exit ${rc}); tool or batch error, no local fallback:" >&2
    tail -5 "${REC}/$3" >&2
    echo "${RETRY}" >&2
    rm -rf "${REC}"; exit 6
  fi
  if grep -q 'were submitted but never launched' "${REC}/$3"; then
    echo "run_t19.sh: $4 batch jobs were submitted but never launched; no record written." >&2
    echo "${RETRY}" >&2
    rm -rf "${REC}"; exit 6
  fi
  local unrun
  unrun="$(python3 -I -c 'import gzip, json, sys
with gzip.open(sys.argv[1], "rt", encoding="utf-8") as fh:
    corners = json.load(fh).get("corners") or []
codes = sorted({d.get("code") for c in corners for d in c.get("diagnostics") or []
                if d.get("code") in {"batch_job_failed", "lost_shard"}})
print(",".join(codes))' "${REC}/$2")"
  if [[ -n "${unrun}" ]]; then
    echo "run_t19.sh: $4 batch job failed before running; no record written (${unrun})." >&2
    echo "${RETRY}" >&2
    rm -rf "${REC}"; exit 6
  fi
  echo "${rc}" > "${WORK}/$4.exit"
}

echo "run_t19.sh: klt=${KLT_VERSION} record=${REL}"
leg "request_${ROW}.json" "report.json.gz" klt.stderr nominal
leg "request_${ROW}_ctl.json" "report_ctl.json.gz" klt_ctl.stderr control

cp "${HERE}/request_${ROW}.json" "${REC}/request_${ROW}.json"
cp "${HERE}/request_${ROW}_ctl.json" "${REC}/request_${ROW}_ctl.json"
cp "${HERE}/tb_${ROW}.cir" "${HERE}/tb_${ROW}_ctl.cir" "${HERE}/sg13g2_dfrbpq_1.inc" "${REC}/"
# host paths out of the two reports BEFORE they are joined (#437): the hashes klt
# yield-samples records are of the bytes that get committed.
python3 -I "${REPO}/sim/harness/write_record.py" "${REC}" --scrub-only
gzip -dc "${REC}/report.json.gz" > "${REC}/report.json"
gzip -dc "${REC}/report_ctl.json.gz" > "${REC}/report_ctl.json"
"${KLT_YIELD[@]}" yield-samples "${REL}/report.json" --negative-control "${REL}/report_ctl.json" \
  --description "${CTL_DESCRIPTION}" --measurement "${MEASUREMENT}" --format json > "${REC}/samples.json"
rm "${REC}/report.json" "${REC}/report_ctl.json"
# both klt yield calls name repo-relative paths: yield.json's `samples` and samples.json's
# `derivation` carry the path as given, and an absolute one would be a host path (#437)
"${KLT_YIELD[@]}" yield "${REL}/samples.json" --format json > "${REC}/yield.json"
python3 -I "${REPO}/sim/harness/write_record.py" "${REC}" --scrub-only

PDKTAG="$(grep -o '"release_tag": *"[^"]*"' "${REPO}/sim/pdk.json" | head -1 | cut -d'"' -f4)"
python3 -I - "${REC}" "${STAMP}" "${PDKTAG}" "${KLT_VERSION}" "${CTL_DESCRIPTION}" \
  "${WORK}/nominal.exit" "${WORK}/control.exit" <<'PY'
import gzip, hashlib, json, os, sys
rec, stamp, pdktag, klt_version, ctl_description, nom_exit, ctl_exit = sys.argv[1:8]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
req = json.load(open(os.path.join(rec, "request_t19.json")))
ctl = json.load(open(os.path.join(rec, "request_t19_ctl.json")))
netlist = os.path.join(rec, "tb_t19.cir")
yield_doc = json.load(open(os.path.join(rec, "yield.json")))
samples = json.load(open(os.path.join(rec, "samples.json")))
proc = req["corners"]["process"]
sup = {k: v for k, v in req["corners"]["supply_v"].items()}
temps = req["corners"]["temperature_c"]
mc = req["monte_carlo"]
corners = len(proc) * sum(len(v) for v in sup.values()) * len(temps)


def fleet(report_name):
    with gzip.open(os.path.join(rec, report_name), "rt", encoding="utf-8") as fh:
        jobs = (json.load(fh).get("environment") or {}).get("remote", {}).get("fleet") or []
    compat = sorted({j.get("runner_compatibility") for j in jobs if j.get("runner_compatibility")})
    return {
        "jobs": [j["job_id"] for j in jobs],
        "states": sorted({str(j.get("state")) for j in jobs}),
        "elapsed_s": [j.get("elapsed_seconds") for j in jobs],
        "runner_compatibility": compat[0] if len(compat) == 1 else compat,
    }


def reads(values):
    return [v for v in values if isinstance(v, (int, float))]


m = yield_doc["measurements"][0]
dist = m.get("distribution") or {}
cap = m.get("capability") or {}
nc = m.get("negative_control") or {}
ss = m.get("sample_size") or {}
sample_set = samples["measurements"][0]
nominal_draws = reads(sample_set.get("samples") or [])
control_draws = reads((sample_set.get("negative_control") or {}).get("samples") or [])
limit = m["limits"]["max"]
nom, ctl_fleet = fleet("report.json.gz"), fleet("report_ctl.json.gz")
record = {
    "record": "mc-t19",
    "utc_stamp": stamp,
    "kind": "simulated, pre-layout",
    "pdk": {"release_tag": pdktag},
    "row": "T-19",
    "claim_scope": "BOTH (receiver + capture flop; no channel model)",
    "requests": {"nominal": "request_t19.json", "negative_control": "request_t19_ctl.json"},
    "reports": {"nominal": "report.json.gz", "negative_control": "report_ctl.json.gz"},
    "yield_report": "yield.json",
    "sample_set": "samples.json",
    "monte_carlo": {
        "vary": mc.get("vary"),
        "corners": corners,
        "samples_per_corner": mc.get("n"),
        "seed": mc.get("seed"),
        "samples": corners * mc.get("n"),
        "negative_control_seed": ctl["monte_carlo"].get("seed"),
        "negative_control_samples": corners * ctl["monte_carlo"].get("n"),
        "negative_control_defect": ctl_description,
    },
    "netlist_sha256": sha(netlist),
    "limits": {m["name"]: m["limits"]},
    "result": {
        "status": yield_doc.get("status"),
        "unit": m.get("unit"),
        "n": m.get("n"),
        "errored": m.get("errored"),
        "failed_unmeasurable": m.get("failed_unmeasurable"),
        "censored": m.get("censored"),
        "mean": dist.get("mean"),
        "sigma": dist.get("stddev"),
        "min": dist.get("min"),
        "max": dist.get("max"),
        "draws_over_limit": sum(1 for s in nominal_draws if s > limit),
        "draws_total": len(sample_set.get("samples") or []),
        "sigma_to_spec": cap.get("sigma_to_spec"),
        "sigma_to_spec_lower_bound": (cap.get("sigma_to_spec_confidence_interval") or {}).get("low"),
        "cpk": cap.get("cpk"),
        "normality": dist.get("normality"),
        "sample_size_verdict": ss.get("verdict"),
        "required_n": ss.get("required_n"),
    },
    "negative_control": {
        "status": nc.get("verdict"),
        "degradation_detected": nc.get("degradation_detected"),
        "yield_estimate": ((nc.get("yield") or {}).get("empirical") or {}).get("estimate"),
        "nominal_empirical_estimate": nc.get("nominal_empirical_estimate"),
        "n": nc.get("n"),
        "draws_in_limit": sum(1 for s in control_draws if s <= limit),
    },
    "klt_exit_code": {"nominal": int(open(nom_exit).read()), "negative_control": int(open(ctl_exit).read())},
    "fleet": {
        "klt_version": klt_version,
        "flags": "--backend batch --max-units-per-job 58; the requests' own capacity_wait_s and max_concurrent_jobs",
        "nominal": nom,
        "negative_control": ctl_fleet,
    },
}
open(os.path.join(rec, "record.json"), "w").write(json.dumps(record, indent=2) + "\n")
print(json.dumps({"status": record["result"]["status"], "mean_ps": record["result"]["mean"],
                  "sigma_ps": record["result"]["sigma"], "max_ps": record["result"]["max"],
                  "draws_over_limit": record["result"]["draws_over_limit"],
                  "negative_control": record["negative_control"]["status"],
                  "nominal_jobs": len(nom["jobs"]), "control_jobs": len(ctl_fleet["jobs"])}))
PY
[[ -n "${T19_WORK:-}" ]] || rm -rf "${WORK}"
echo "run_t19.sh: wrote ${REL} (add the row's prose to record.json before committing)"
