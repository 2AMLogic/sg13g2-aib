#!/usr/bin/env bash
# test_run_t19.sh -- offline self-test of sim/mc/capture_window/run_t19.sh's record contract.
#
# Run: sim/mc/capture_window/test_run_t19.sh
#
# No PDK, no klayout-tools and no network: PDK_ROOT points at an empty tree with the
# one directory sim/harness/env.sh probes for, and a stub `uvx` on PATH answers `klt sim`,
# `klt yield-samples` and `klt yield` from the request it is handed, logging every call.
# The run happens in a throwaway tree holding only the runner, the mc generators, benches
# and requests over an empty records/ (everything else is linked): nothing under
# sim/mc/records/ is written and no archived record is touched.
#
# What it pins down:
#   1. a clean run writes ONE record -- record.json with the measured fields, the two
#      scrubbed reports, samples.json and yield.json, the requests and benches beside
#      them -- with no plain report.json left over, no host path in any JSON, both legs on
#      the batch backend at 58 units per job and without --resume, and both klt yield
#      calls naming repo-relative paths;
#   2. a fleet refusal (a corner carrying `lost_shard` on klt's recordable exit 4) writes
#      no record and exits 6, naming the code and the retry; with T19_WORK set the work
#      tree is kept, and the printed retry passes --resume to both legs;
#   3. a leg whose jobs were submitted but never launched is refused the same way;
#   4. a tool exit (2) writes no record and exits 6;
#   5. --dry-run prints the configuration and touches nothing; an unknown argument exits 2.
set -euo pipefail
shopt -s nullglob

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "${HERE}/../../.." && pwd)"
FAILED=0

TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT

ok()   { echo "  ok   -- $1"; }
fail() { echo "  FAIL -- $1" >&2; FAILED=1; }
check() { if [[ "$2" == "$3" ]]; then ok "$1"; else fail "$1: expected '$3', got '$2'"; fi; }
want() { local m="$1"; shift; if "$@"; then ok "${m}"; else fail "${m}"; fi; }

# --- a throwaway tree: the mc tree staged, the rest linked ------------------------------
TREE="${TMP}/tree"
mkdir -p "${TREE}/sim/mc/records" "${TREE}/sim/harness" "${TREE}/signoff"
cp -r "${REPO}/sim/mc/." "${TREE}/sim/mc/"
rm -rf "${TREE}/sim/mc/records"/*
cp "${REPO}/sim/gen_common.py" "${REPO}/sim/pvt_full.py" "${REPO}/sim/pdk.json" "${TREE}/sim/"
cp "${REPO}/sim/harness/env.sh" "${REPO}/sim/harness/write_record.py" "${TREE}/sim/harness/"
cp "${REPO}/signoff/KLT_VERSION" "${TREE}/signoff/"
for f in "${REPO}"/sim/*; do
  n="${f##*/}"
  case "${n}" in mc|harness|gen_common.py|pvt_full.py|pdk.json) continue ;; esac
  [[ -e "${TREE}/sim/${n}" ]] || ln -s "${f}" "${TREE}/sim/${n}"
done
for d in design spec; do [[ -e "${TREE}/${d}" ]] || ln -s "${REPO}/${d}" "${TREE}/${d}"; done

# --- a fake PDK install, enough for sim/harness/env.sh to resolve --------------------
export PDK=ihp-sg13g2
export PDK_ROOT="${TMP}/pdk"
mkdir -p "${PDK_ROOT}/${PDK}/libs.tech/ngspice"

# --- a stub `uvx` standing in for klt sim, klt yield-samples and klt yield -----------
# Every call is logged to ${STUB_CALLS}. `klt sim` writes the report the runner asks for
# from the request it is handed -- one corner per (corner, draw) with a fleet block and a
# host path the scrub must remove -- and exits ${STUB_SIM_RC}; ${STUB_SIM_DIAG} puts that
# diagnostic code on the first corner, ${STUB_SIM_NO_LAUNCH} prints klt's summary sentence
# for jobs never launched, ${STUB_SIM_EMPTY} writes no report.
export PATH="${TMP}/bin:${PATH}"
mkdir -p "${TMP}/bin"
cat > "${TMP}/bin/uvx" <<'UVX'
#!/usr/bin/env bash
exec python3 -I - "$@" <<'PYTHON'
import gzip, hashlib, json, os, random, sys
from pathlib import Path

a = sys.argv[1:]
sub = a[a.index("klt") + 1]
log = {"sub": sub, "argv": a}


def corners(req):
    c = req["corners"]
    out = []
    for p in c["process"]:
        for v in c["supply_v"]:
            for volt in c["supply_v"][v]:
                for t in c["temperature_c"]:
                    out.append(f'{p["name"]}/{v}={volt:.3f}V/{t}C')
    return out


if sub == "sim":
    req_path = Path(a[a.index("sim") + 1])
    req = json.loads(req_path.read_text())
    log.update(resume="--resume" in a, backend=a[a.index("--backend") + 1],
               units=a[a.index("--max-units-per-job") + 1], request=req_path.name)
    out = Path(a[a.index("--report-out") + 1])
    diag = os.environ.get("STUB_SIM_DIAG")
    if not os.environ.get("STUB_SIM_EMPTY"):
        n = req["monte_carlo"]["n"]
        cs = []
        rng = random.Random(req["monte_carlo"]["seed"])
        for i, c in enumerate(corners(req)):
            for k in range(n):
                d = [{"code": diag}] if (diag and i == 0 and k == 0) else []
                cs.append({"corner_id": f"{c}/mc{k}", "status": "pass" if not d else "error",
                           "diagnostics": d})
        report = {
            "status": "pass", "corners": cs,
            "environment": {"client_ngspice_binary": "/home/u/.local/bin/ngspice",
                            "remote": {"fleet": [{"job_id": "klt-sim-stub00000001", "state": "done",
                                                  "elapsed_seconds": 12,
                                                  "runner_compatibility": "match"}]}},
        }
        with open(out, "wb") as f:
            f.write(gzip.compress(json.dumps(report).encode(), mtime=0))
    if os.environ.get("STUB_SIM_NO_LAUNCH"):
        print("klt sim: 1 of 1 batch job(s) were submitted but never launched", file=sys.stderr)
elif sub == "yield-samples":
    nom = Path(a[a.index("yield-samples") + 1])
    ctl = Path(a[a.index("--negative-control") + 1])
    log.update(nominal=str(nom), control=str(ctl), description=a[a.index("--description") + 1],
               measurement=a[a.index("--measurement") + 1])
    seed = int(hashlib.sha256(nom.read_bytes()).hexdigest()[:8], 16)
    draws = lambda mu: [round(random.Random(seed + i).gauss(mu, 12), 4) for i in range(900)]
    doc = {"schema_version": 1,
           "provenance": {"seed": 4430, "draws_per_population": 20},
           "measurements": [{"name": log["measurement"], "unit": "ps", "samples": draws(140),
                             "errored": 0, "inconclusive": 0, "failed_unmeasurable": 0, "censored": 0,
                             "limits": {"max": 150.0, "target_sigma": 7.0},
                             "negative_control": {"samples": draws(30), "errored": 0,
                                                  "failed_unmeasurable": 0, "censored": 0,
                                                  "description": log["description"]}}],
           "derivation": {"nominal": {"path": str(nom), "content_hash": "sha256:" + hashlib.sha256(nom.read_bytes()).hexdigest()},
                          "negative_control": {"path": str(ctl), "content_hash": "sha256:" + hashlib.sha256(ctl.read_bytes()).hexdigest(),
                                               "description": log["description"]}}}
    print(json.dumps(doc, indent=2))
elif sub == "yield":
    src = Path(a[a.index("yield") + 1])
    log.update(samples=str(src))
    m = json.loads(src.read_text())["measurements"][0]
    s = m["samples"]
    mean = sum(s) / len(s)
    sd = (sum((x - mean) ** 2 for x in s) / (len(s) - 1)) ** 0.5
    doc = {"schema_version": 1, "samples": str(src), "status": "fail",
           "confidence": 0.95, "target_ci_halfwidth": 0.01, "min_samples": 2,
           "measurement_count": 1, "warnings": [],
           "measurements": [{"name": m["name"], "unit": m["unit"], "n": len(s), "errored": 0,
                             "failed_unmeasurable": 0, "censored": 0, "inconclusive": 0,
                             "limits": m["limits"],
                             "distribution": {"model": "normal", "mean": mean, "stddev": sd,
                                              "min": min(s), "max": max(s),
                                              "normality": {"test": "anderson-darling", "verdict": "rejected"}},
                             "capability": {"cpk": 1.0, "sigma_to_spec": 3.0,
                                            "sigma_to_spec_confidence_interval": {"low": 2.5, "high": 3.5},
                                            "limiting_side": "upper"},
                             "sample_size": {"n": len(s), "verdict": "sufficient", "required_n": 183},
                             "negative_control": {"description": "stub", "n": 900, "errored": 0,
                                                  "failed_unmeasurable": 0, "censored": 0,
                                                  "yield": {"empirical": {"method": "clopper-pearson",
                                                                          "estimate": 0.5,
                                                                          "confidence": 0.95,
                                                                          "confidence_interval": {"low": 0.4, "high": 0.6},
                                                                          "n": 900}},
                                                  "nominal_empirical_estimate": 1.0,
                                                  "degradation_detected": True, "verdict": "detected"},
                             "status": "fail"}]}
    print(json.dumps(doc, indent=2))
else:
    sys.exit(f"stub uvx: unexpected subcommand {sub!r}")
with open(os.environ["STUB_CALLS"], "a") as f:
    f.write(json.dumps(log) + "\n")
sys.exit(int(os.environ.get("STUB_SIM_RC", "0")) if sub == "sim" else 0)
PYTHON
UVX
chmod +x "${TMP}/bin/uvx"

RUNNER="${TREE}/sim/mc/capture_window/run_t19.sh"
export STUB_CALLS="${TMP}/calls"
calls() { python3 -I - "${STUB_CALLS}" "$@" <<'PY'
import json, sys
calls = [json.loads(l) for l in open(sys.argv[1])]
print(json.dumps(eval(sys.argv[2])))
PY
}
run_t19() {
  rc=0
  "${RUNNER}" > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
  records=("${TREE}/sim/mc/records"/*-t19/)
}

# --- 1. a clean run writes one record ---------------------------------------------------
echo "case 1: clean run"
: > "${STUB_CALLS}"
run_t19
check "exit code is 0" "${rc}" "0"
check "exactly one record directory was written" "${#records[@]}" "1"
if (( ${#records[@]} == 1 )); then
  REC="${records[0]}"
  host_paths_absent() { ! grep -rl '/home/u' "${REC}" >/dev/null; }
  # shellcheck disable=SC2317  # invoked indirectly, through want() below
  record_is_complete() { python3 -I - "${REC}" "$(cat "${REPO}/signoff/KLT_VERSION")" <<'PY'
import gzip, json, os, sys
rec, klt_pin = sys.argv[1:3]
r = json.loads(open(f"{rec}/record.json").read())
assert r["record"] == "mc-t19" and r["row"] == "T-19" and r["pdk"]["release_tag"], r
assert r["utc_stamp"] in rec and rec.rstrip("/").endswith("-t19"), rec
mc = r["monte_carlo"]
assert (mc["corners"], mc["samples_per_corner"], mc["seed"], mc["samples"]) == (45, 20, 4430, 900), mc
assert (mc["negative_control_seed"], mc["negative_control_samples"]) == (4431, 900), mc
res = r["result"]
assert res["status"] == "fail" and res["unit"] == "ps" and res["n"] == 900, res
assert res["draws_total"] == 900 and 0 < res["draws_over_limit"] < 900, res
assert abs(res["mean"] - 140) < 5 and 5 < res["sigma"] < 25, res
assert (res["sigma_to_spec"], res["sigma_to_spec_lower_bound"]) == (3.0, 2.5), res
assert res["sample_size_verdict"] == "sufficient" and res["required_n"] == 183, res
assert r["limits"] == {"t19_aperture_ps": {"max": 150.0, "target_sigma": 7.0}}, r["limits"]
nc = r["negative_control"]
assert nc["status"] == "detected" and nc["degradation_detected"] is True, nc
assert nc["yield_estimate"] == 0.5 and nc["n"] == 900, nc
assert r["klt_exit_code"] == {"nominal": 0, "negative_control": 0}, r["klt_exit_code"]
for leg in ("nominal", "negative_control"):
    f = r["fleet"][leg]
    assert f["jobs"] == ["klt-sim-stub00000001"] and f["states"] == ["done"], f
    assert f["runner_compatibility"] == "match" and f["elapsed_s"] == [12], f
assert r["fleet"]["klt_version"] == klt_pin, r["fleet"]
for name in ("report.json.gz", "report_ctl.json.gz", "samples.json", "yield.json",
             "request_t19.json", "request_t19_ctl.json", "tb_t19.cir", "tb_t19_ctl.cir",
             "sg13g2_dfrbpq_1.inc", "klt.stderr", "klt_ctl.stderr"):
    assert os.path.isfile(f"{rec}/{name}"), name
assert not os.path.exists(f"{rec}/report.json") and not os.path.exists(f"{rec}/report_ctl.json")
y = json.loads(open(f"{rec}/yield.json").read())
assert y["samples"].startswith("sim/mc/records/") and y["samples"].endswith("/samples.json"), y["samples"]
s = json.loads(open(f"{rec}/samples.json").read())
draws = s["measurements"][0]["samples"]
assert res["draws_over_limit"] == sum(1 for x in draws if x > 150), res
assert nc["draws_in_limit"] == 900, nc
d = s["derivation"]
assert d["nominal"]["path"].startswith("sim/mc/records/") and d["nominal"]["path"].endswith("/report.json"), d
assert d["negative_control"]["path"].endswith("/report_ctl.json"), d
with gzip.open(f"{rec}/report.json.gz", "rt") as fh:
    env = json.load(fh)["environment"]
assert env["client_ngspice_binary"] == "/usr/local/bin/ngspice", env
PY
  }
  want "record.json carries the measured fields and the record is complete" record_is_complete
  want "no JSON in the record holds a host home path" host_paths_absent
  want "the run says it wrote the record" grep -q "wrote sim/mc/records/" "${TMP}/stdout"
fi
check "two klt sim calls, both batch, 58 per job, no --resume" \
  "$(calls '[c for c in calls if c["sub"] == "sim"] and sorted((c["request"], c["backend"], c["units"], c["resume"]) for c in calls if c["sub"] == "sim")')" \
  '[["request_t19.json", "batch", "58", false], ["request_t19_ctl.json", "batch", "58", false]]'
check "yield-samples names the measurement and the description" \
  "$(calls '[(c["measurement"], c["description"][:19]) for c in calls if c["sub"] == "yield-samples"]')" \
  '[["t19_aperture_ps", "the flop clock edge"]]'
check "both klt yield calls name repo-relative paths" \
  "$(calls '[p for c in calls if c["sub"] in ("yield-samples", "yield") for k, p in c.items() if k in ("nominal", "control", "samples") and not p.startswith("sim/mc/records/")]')" \
  '[]'
rm -rf "${TREE}/sim/mc/records"/*

# --- 2. a fleet refusal writes no record, keeps the tree, and the retry resumes ---------
echo "case 2: lost_shard on exit 4"
: > "${STUB_CALLS}"
KEPT="${TMP}/kept"
rc=0
T19_WORK="${KEPT}" STUB_SIM_RC=4 STUB_SIM_DIAG=lost_shard "${RUNNER}" > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
records=("${TREE}/sim/mc/records"/*-t19/)
check "exit code is 6" "${rc}" "6"
check "no record directory is left behind" "${#records[@]}" "0"
want "the refusal names the diagnostic" grep -q "lost_shard" "${TMP}/stderr"
want "the refusal prints the retry with the kept tree" grep -q "T19_WORK=${KEPT} T19_RESUME=1" "${TMP}/stderr"
want "the work tree is kept" test -d "${KEPT}/nominal"
check "the run stopped at the nominal leg" "$(calls '[c["request"] for c in calls if c["sub"] == "sim"]')" '["request_t19.json"]'
: > "${STUB_CALLS}"
rc=0
T19_WORK="${KEPT}" T19_RESUME=1 "${RUNNER}" > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
records=("${TREE}/sim/mc/records"/*-t19/)
check "the retry lands" "${rc}" "0"
check "the retry writes one record" "${#records[@]}" "1"
check "the retry passes --resume to both legs" \
  "$(calls 'sorted((c["request"], c["resume"]) for c in calls if c["sub"] == "sim")')" \
  '[["request_t19.json", true], ["request_t19_ctl.json", true]]'
rm -rf "${TREE}/sim/mc/records"/*

# --- 3. jobs never launched ---------------------------------------------------------------
echo "case 3: submitted but never launched"
: > "${STUB_CALLS}"
rc=0
STUB_SIM_RC=4 STUB_SIM_NO_LAUNCH=1 "${RUNNER}" > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
records=("${TREE}/sim/mc/records"/*-t19/)
check "exit code is 6" "${rc}" "6"
check "no record directory is left behind" "${#records[@]}" "0"
want "the refusal names the launch failure" grep -q "never launched" "${TMP}/stderr"

# --- 4. a tool exit writes no record ------------------------------------------------------
echo "case 4: tool exit (2), and an empty report on a recordable exit"
: > "${STUB_CALLS}"
rc=0
STUB_SIM_RC=2 "${RUNNER}" > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
records=("${TREE}/sim/mc/records"/*-t19/)
check "exit code is 6" "${rc}" "6"
check "no record directory is left behind" "${#records[@]}" "0"
check "no klt yield call followed" "$(calls '[c["sub"] for c in calls if c["sub"] != "sim"]')" '[]'
rc=0
STUB_SIM_RC=4 STUB_SIM_EMPTY=1 "${RUNNER}" > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
records=("${TREE}/sim/mc/records"/*-t19/)
check "an empty report is refused with exit 6" "${rc}" "6"
check "no record directory is left behind" "${#records[@]}" "0"

# --- 5. --dry-run and the usage guard -----------------------------------------------------
echo "case 5: --dry-run and an unknown argument"
: > "${STUB_CALLS}"
rc=0
"${RUNNER}" --dry-run > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
check "exit code is 0" "${rc}" "0"
check "the configuration names the legs, 58 per job and the pin" \
  "$(python3 -I -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["record"], json.dumps(d["requests"]), d["max_units_per_job"], d["measurement"], d["klt_version"])' "${TMP}/stdout")" \
  'mc-t19 ["request_t19.json", "request_t19_ctl.json"] 58 t19_aperture_ps '"$(cat "${REPO}/signoff/KLT_VERSION")"
check "nothing was run" "$(calls 'calls')" '[]'
rc=0
"${RUNNER}" --bogus > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
check "an unknown argument exits 2" "${rc}" "2"
rc=0
"${RUNNER}" --dry-run extra > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
check "two arguments exit 2" "${rc}" "2"
check "no record directory was ever written under records/" "$(find "${TREE}/sim/mc/records" -mindepth 1 -maxdepth 1 | wc -l)" "0"

if (( FAILED )); then echo "test_run_t19.sh: FAIL" >&2; exit 1; fi
echo "test_run_t19.sh: ok"
