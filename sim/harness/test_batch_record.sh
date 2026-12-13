#!/usr/bin/env bash
# test_batch_record.sh -- offline self-test of sim/harness/batch_record.sh.
#
# Run: sim/harness/test_batch_record.sh
#
# No PDK, no ngspice, no fleet and no network: PDK_ROOT points at an empty tree with the
# one directory sim/harness/env.sh probes for, and a stub `uvx` on PATH answers the
# `klt sim` submit by copying a committed report.json.gz to --report-out. The family
# directory is a throwaway under $TMPDIR, so nothing under sim/**/records/ is written.
#
# What it pins down (the four fleet behaviours the channel-eye copy was missing before the
# two runners were merged onto this one procedure -- see issue #189):
#   1. a clean submit writes the record, scrubs the bucket name and leaves no work dir;
#   2. klt's summary sentence "N of M batch job(s) were submitted but never launched"
#      means NO record (exit 6) -- a partial grid is not a result;
#   3. a successful --resume, which prints "had been submitted but never launched;
#      launched it" per shard it RECOVERS, still writes the record;
#   4. a tool/fleet exit code is exit 6 with the record directory removed, and the
#      PREFIX_WORK / PREFIX_RESUME retry line names a work directory that still exists;
# plus: klt's own exit 3 (a limit failed) is a result and is still recorded, a stale
# generator refuses to submit anything at all, a post-processor refusal (#267's
# designed abort, issue #276) leaves no record directory behind and keeps the aborted
# run's klt.stderr outside records/, and `--allow-empty-rows` (#281) is what lets a leg
# ungraded by construction -- dc-static's esd-diode -- write its deliberately empty rows.
# Cases 11 and 12 tell apart the two exit-4 reports that differ in nothing a count can see
# (#526): a corner carrying a `batch_job_failed` diagnostic never ran -- the batch job failed
# before any simulation -- and writes no record (exit 6, work dir kept), while the same
# all-error shape with an ordinary measurement error ran an engine and is still a result.
#
# Cases 13 to 17 cover the narrowly scoped single-corner local path (`--backend local`,
# used by sim/esd-transient/run_esd_transient.sh for T-25, #573): dry-run configuration and
# flag validation, local-only simulator arguments, complete T-25 record matching the
# committed record (plus scrubbed plain report.json), acceptance of a measured limit failure
# (klt exit 3), exit 6 without a record for an incomplete report or tool error, and local
# post-processing abort cleanup (no record, no work dir, no sim/.work/aborted-* left behind).
#
# Cases 7 and 8 cover the dc-static entry point (#228), the third family on this procedure
# and the one that needs `--row-map`: 7 is its resolved `--dry-run` configuration, 8 drives
# the whole procedure over a real committed dc-static report and checks that the prefix map
# reproduces the six spec rows that record asserts by hand. The other two entry points'
# dry-run cases live in sim/harness/test_write_record.py, where each is compared against a
# committed record of its own family; every dc-static record predates this harness, so there
# is no harness-shaped record there to compare against -- hence the case belongs here.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SIM_DIR="$(cd "${HERE}/.." && pwd)"
SRC_REC="${SIM_DIR}/clock-path/records/20261113T095936Z"
FAILED=0

TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT
# cases 2 and 4 deliberately leave the work dir behind for a --resume; keep those inside
# ${TMP} so the trap still collects them.
export TMPDIR="${TMP}"

ok()   { echo "  ok   -- $1"; }
fail() { echo "  FAIL -- $1" >&2; FAILED=1; }
check() { if [[ "$2" == "$3" ]]; then ok "$1"; else fail "$1: expected '$3', got '$2'"; fi; }
# want "<message>" <command...>  /  want_not "<message>" <command...>
want()     { local m="$1"; shift; if "$@"; then ok "${m}"; else fail "${m}"; fi; }
want_not() { local m="$1"; shift; if "$@"; then fail "${m}"; else ok "${m}"; fi; }

# --- a fake PDK install, enough for sim/harness/env.sh to resolve --------------------
export PDK=ihp-sg13g2
export PDK_ROOT="${TMP}/pdk"
mkdir -p "${PDK_ROOT}/${PDK}/libs.tech/ngspice"

# --- a throwaway family directory, borrowing a committed request and bench ----------
FAM="${TMP}/fam"
mkdir -p "${FAM}"
cp "${SRC_REC}/request.json" "${SIM_DIR}/clock-path/tb_clock_path.cir" \
   "${SIM_DIR}/clock-path/clock_stim.inc" "${FAM}/"
printf '%s\n' 'import sys; sys.exit(0)' > "${FAM}/gen_stub.py"

# --- a stub `uvx` standing in for the fleet ------------------------------------------
export PATH="${TMP}/bin:${PATH}"
mkdir -p "${TMP}/bin"
cat > "${TMP}/bin/uvx" <<'UVX'
#!/usr/bin/env bash
set -euo pipefail
out="" ; prev=""
for a in "$@"; do [[ "${prev}" == "--report-out" ]] && out="${a}" ; prev="${a}" ; done
printf '%s\n' "$@" > "${STUB_ARGV}"
[[ -z "${out}" ]] || cp "${STUB_REPORT}" "${out}"
# klt's progress lines name the fleet bucket (an account id)
echo "uploading units to s3://2am-fleet-012345678901/klt-sim-abc" >&2
[[ -z "${STUB_STDERR_EXTRA:-}" ]] || printf '%s\n' "${STUB_STDERR_EXTRA}" >&2
exit "${STUB_RC:-0}"
UVX
chmod +x "${TMP}/bin/uvx"
export STUB_REPORT="${SRC_REC}/report.json.gz"
export STUB_ARGV="${TMP}/argv"

run_harness() {  # run_harness [extra harness args] -> prints the exit code, leaves ${TMP}/stderr
  local rc=0
  "${HERE}/batch_record.sh" --self test-family --dir "${FAM}" --record test-family \
    --request request.json --generator gen_stub.py --post-label clock-path \
    --max-units-per-job 3 --env-prefix TESTFAM --copy clock_stim.inc \
    --fields-head '{"claim_scope": "test"}' --fields-tail '{"note": "offline stub"}' \
    --report-only-ranges "$@" > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
  echo "${rc}"
}
# shellcheck disable=SC2012  # the names are UTC stamps this script just created
latest_record() { ls -1d "${FAM}"/records/*/ 2>/dev/null | tail -1; }

# --- 1. a clean submit writes the record ---------------------------------------------
echo "case 1: clean submit"
rc="$(run_harness)"
check "exit code is 0" "${rc}" "0"
REC="$(latest_record)"
if [[ -z "${REC}" ]]; then
  fail "a record directory was written"
else
  ok "a record directory was written"
  for f in record.json report.json.gz rows.json request.json klt.stderr clock_stim.inc tb_clock_path.cir; do
    want "record holds ${f}" test -f "${REC}/${f}"
  done
  check "the fleet bucket is scrubbed" \
    "$(grep -c 's3://<bucket>' "${REC}/klt.stderr")" "1"
  if grep -q '2am-fleet-012345678901' "${REC}/klt.stderr"; then
    fail "the account id leaked into klt.stderr"
  else
    ok "no account id in klt.stderr"
  fi
  # shellcheck disable=SC2317  # invoked indirectly, through want() below
  record_matches() { python3 -I - "${REC}" "${SRC_REC}" <<'PY'
import json, sys
got = json.loads(open(f"{sys.argv[1]}/record.json").read())
want = json.loads(open(f"{sys.argv[2]}/record.json").read())
assert got["record"] == "test-family", got["record"]
assert got["claim_scope"] == "test" and got["note"] == "offline stub"
assert got["batch_job_ids"] == want["batch_job_ids"], got["batch_job_ids"]
assert got["runner_klt_version"] == want["runner_klt_version"], got["runner_klt_version"]
assert want["rows"]["T-17"]["binding"]["corner"] == "mos_sf/mixed/-40C", want["rows"]["T-17"]
want["rows"]["T-17"]["binding"]["corner"] = "mos_sf/1.080V/-40C"
assert got["rows"] == want["rows"], got["rows"]
assert got["report_only_ranges"] == want["report_only_ranges"]
assert got["corners"] == want["corners"]
PY
  }
  want "job ids, runner version and rows match the committed report" record_matches
  want_not "no --resume without TESTFAM_RESUME" grep -q -- '--resume' "${STUB_ARGV}"
  want "--wait-for-capacity is always passed (the fleet is vCPU-budgeted)" \
    grep -q -- '--wait-for-capacity' "${STUB_ARGV}"
  rm -rf "${FAM}/records"
fi

# --- 2. klt's summary sentence: no record ---------------------------------------------
echo "case 2: jobs submitted but never launched"
rc="$(STUB_STDERR_EXTRA='3 of 15 batch job(s) were submitted but never launched' run_harness)"
check "exit code is 6" "${rc}" "6"
check "no record directory is left behind" "$(latest_record)" ""
want "the retry line names the work dir and resume flag" \
  grep -q 'TESTFAM_WORK=.* TESTFAM_RESUME=1' "${TMP}/stderr"
WORKDIR="$(sed -n 's/.*TESTFAM_WORK=\([^ ]*\) .*/\1/p' "${TMP}/stderr" | tail -1)"
want "the work dir survives for the retry" test -d "${WORKDIR}"

# --- 3. a successful --resume says the same words per recovered shard -----------------
echo "case 3: a successful --resume (the bug the bare 'never launched' grep caused)"
rc="$(STUB_STDERR_EXTRA='job klt-sim-abc had been submitted but never launched; launched it' \
      TESTFAM_RESUME=1 run_harness)"
check "exit code is 0" "${rc}" "0"
want "the recovered run still writes its record" test -n "$(latest_record)"
want "TESTFAM_RESUME passes --resume" grep -q -- '--resume' "${STUB_ARGV}"
rm -rf "${FAM}/records"

# --- 4. a tool/fleet error: no record, no local fallback ------------------------------
echo "case 4: a fleet error exit code"
rc="$(STUB_RC=70 run_harness)"
check "exit code is 6" "${rc}" "6"
check "no record directory is left behind" "$(latest_record)" ""
want "the error names the no-fallback rule" grep -q 'no local fallback' "${TMP}/stderr"

# --- 5. klt exit 3 is a RESULT, not an error -------------------------------------------
echo "case 5: some limit failed (klt exit 3)"
rc="$(STUB_RC=3 run_harness)"
check "the script still exits 0" "${rc}" "0"
REC="$(latest_record)"
if [[ -z "${REC}" ]]; then
  fail "a failing limit is still a record"
else
  ok "a failing limit is still a record"
  check "klt_exit_code is recorded" \
    "$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["klt_exit_code"])' "${REC}/record.json")" "3"
fi
rm -rf "${FAM}/records"

# --- 6. a stale generator refuses to submit anything ----------------------------------
echo "case 6: stale generated files"
printf '%s\n' 'import sys; sys.exit(1)' > "${FAM}/gen_stub.py"
rc="$(run_harness)"
check "exit code is 4" "${rc}" "4"
check "no record directory is left behind" "$(latest_record)" ""

# --- 7. the dc-static entry point's resolved configuration ----------------------------
echo "case 7: the dc-static entry point (--dry-run, no PDK and no fleet)"
DC_RUNNER="${SIM_DIR}/dc-static/run_dc_static.sh"
dc_dry() { "${DC_RUNNER}" "$1" --dry-run; }
# shellcheck disable=SC2317  # invoked indirectly, through want() below
dc_dry_quiet() { dc_dry "$1" >/dev/null; }
for kind in nominal 2kv esd-diode; do
  want "the ${kind} kind resolves a configuration" dc_dry_quiet "${kind}"
done
# shellcheck disable=SC2317  # invoked indirectly, through want() below
dc_config_matches() { python3 -I - "$(dc_dry nominal)" <<'PY'
import json, sys
cfg = json.loads(sys.argv[1])
assert cfg["record"] == "dc-static", cfg["record"]
assert cfg["record_suffix"] == "", cfg["record_suffix"]
assert cfg["request"] == "request.json", cfg["request"]
assert cfg["generator"] == "gen_dc_static.py", cfg["generator"]
assert cfg["env_prefix"] == "DC_STATIC", cfg["env_prefix"]
# one unsharded job: options.timeout_s 60 puts the fleet's own ceiling at 58 units
assert cfg["max_units_per_job"] == "45", cfg["max_units_per_job"]
assert cfg["report_only_ranges"] is True
assert cfg["allow_empty_rows"] is False, "a graded leg must not opt out of #267"
# the three sub-benches tb_dc_static.cir .includes; the netlist itself is always copied
assert set(cfg["copy"]) == {"tb_drive.cir", "tb_pin.cir", "tb_rx_hyst.cir"}, cfg["copy"]
# the committed request declares no spec_row, so rows come from the prefix map
assert set(cfg["row_map"]) == {"t06_", "t07_", "t07_t28_", "t08_", "t11_", "t24_", "t28_"}, cfg["row_map"]
assert cfg["row_map"]["t07_"] == "T-07", "receiver leakage grades T-07"
assert cfg["row_map"]["t07_t28_"] == ["T-07", "T-28"], "one measurement grades T-07 and T-28"
PY
}
want "the nominal configuration is the dc-static one" dc_config_matches
# shellcheck disable=SC2317  # invoked indirectly, through want() below
dc_esd_claims_nothing() { python3 -I - "$(dc_dry esd-diode)" <<'PY'
import json, sys
cfg = json.loads(sys.argv[1])
assert cfg["record_suffix"] == "-esd-diode", cfg["record_suffix"]
assert cfg["row_map"] == {}, "extraction only: nothing is graded, so no row is claimed"
assert cfg["fields_head"]["claim_scope"].startswith("none:"), cfg["fields_head"]
assert cfg["allow_empty_rows"] is True, "the extraction leg states its empty rows itself (#281)"
PY
}
want "the esd-diode kind grades no row and claims none" dc_esd_claims_nothing
rc=0
"${DC_RUNNER}" nope --dry-run >/dev/null 2>&1 || rc=$?
check "an unknown kind is refused with exit 2" "${rc}" "2"

# --- 8. the row map, over a real committed dc-static report ----------------------------
echo "case 8: --row-map groups a real dc-static report by spec row"
# sim/dc-static/records/20261112T001207Z/ is the record signoff/block-manifest.json cited for
# item 5 / analog until #408 re-cited the harness-written 20261123T001034Z. It was built by
# hand and holds no record.json, so this is also the first
# check that the harness reproduces the six rows that manifest asserts on its own word.
SRC_DC="${SIM_DIR}/dc-static/records/20261112T001207Z/report.json"
FAM2="${TMP}/dcfam"
mkdir -p "${FAM2}"
cp "${SIM_DIR}/dc-static/request.json" "${SIM_DIR}/dc-static/tb_dc_static.cir" \
   "${SIM_DIR}/dc-static/tb_drive.cir" "${SIM_DIR}/dc-static/tb_pin.cir" \
   "${SIM_DIR}/dc-static/tb_rx_hyst.cir" "${FAM2}/"
printf '%s\n' 'import sys; sys.exit(0)' > "${FAM2}/gen_stub.py"
gzip -c "${SRC_DC}" > "${TMP}/dc-static-report.json.gz"
# read the map out of the entry point rather than restating it, so this cannot drift from
# what the runner actually passes.
DC_ROW_MAP="$(python3 -I -c 'import json,sys; print(json.dumps(json.loads(sys.argv[1])["row_map"]))' "$(dc_dry nominal)")"
rc=0
STUB_REPORT="${TMP}/dc-static-report.json.gz" "${HERE}/batch_record.sh" \
  --self test-dc-static --dir "${FAM2}" --record test-dc-static \
  --request request.json --generator gen_stub.py --post-label nominal \
  --max-units-per-job 45 --env-prefix TESTDC \
  --copy tb_drive.cir --copy tb_pin.cir --copy tb_rx_hyst.cir \
  --row-map "${DC_ROW_MAP}" --report-only-ranges \
  > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
check "exit code is 0" "${rc}" "0"
# shellcheck disable=SC2012  # the names are UTC stamps this script just created
REC2="$(ls -1d "${FAM2}"/records/*/ 2>/dev/null | tail -1)"
if [[ -z "${REC2}" ]]; then
  fail "a dc-static record directory was written"
else
  ok "a dc-static record directory was written"
  for f in record.json rows.json request.json tb_dc_static.cir tb_drive.cir tb_pin.cir tb_rx_hyst.cir; do
    want "the record holds ${f}" test -f "${REC2}/${f}"
  done
  # shellcheck disable=SC2317  # invoked indirectly, through want() below
  dc_rows_match() { python3 -I - "${REC2}" <<'PY'
import json, sys
rec = json.loads(open(f"{sys.argv[1]}/record.json").read())
rows = rec["rows"]
# exactly the six rows sim/dc-static/README.md and the manifest name for this family
assert set(rows) == {"T-06", "T-07", "T-08", "T-11", "T-24", "T-28"}, sorted(rows)
assert all(r["verdict"] == "pass" for r in rows.values()), rows
# the 45/45-corner counts: 4 T-06 measurements, 2 T-08, 3 pin-current, 3 cap, 1 hysteresis,
# and T-28 takes the 3 pin-current ones plus its own 2 weak-pull ones.
assert [rows[k]["pass"] for k in ("T-06", "T-07", "T-08", "T-11", "T-24", "T-28")] == \
    [180, 135, 90, 45, 135, 225], {k: rows[k]["pass"] for k in rows}
# one measurement counted into BOTH of the rows it grades
rj = json.loads(open(f"{sys.argv[1]}/rows.json").read())["rows"]
assert "lk_0.t07_t28_ipin_a" in rj["T-07"]["measurements"]
assert "lk_0.t07_t28_ipin_a" in rj["T-28"]["measurements"]
assert "pu_on.t28_rpu_ohm" in rj["T-28"]["measurements"]
assert "pu_on.t28_rpu_ohm" not in rj["T-07"]["measurements"]
# the binding corner the hand-written record 20261108T004350Z noted for T-24:
# "96.42 fF (pad=VDDIO/2, fs/1.32V/125C)"
b = rows["T-24"]["binding"]
assert b["measurement"] == "cap_5.t24_cpin_ff", b
assert abs(b["value"] - 96.41907) < 1e-5, b
assert b["corner"] == "fs/1.320V/125C", b
# the three ungraded receiver trip points grade no row and land in the ranges instead
assert set(rec["report_only_ranges"]) == {"rx_dn.vth_dn", "rx_up.vddio_v", "rx_up.vth_up"}, \
    sorted(rec["report_only_ranges"])
PY
  }
  want "the prefix map reproduces the six rows the cited record asserts" dc_rows_match
fi

# --- 9. a refused post-processor leaves no record directory (#276) ---------------------
echo "case 9: a post-processor refusal leaves no record and keeps klt.stderr"
printf '%s\n' 'import sys; sys.exit(0)' > "${FAM}/gen_stub.py"
python3 -I - "${TMP}/grades-nothing.json.gz" <<'PY'
import gzip, json, sys
# A report whose measurement echoes no spec_row and whose name is declared nowhere:
# row_summary.py refuses the summary with exit 2 (#267). This aborts the harness
# after the record directory exists -- the leftover used to stay behind committable,
# with no record.json in it.
rep = {"corners": [{"corner_id": "mos_tt/1.20V/27C",
                    "measurements": [{"name": "unmapped.no_such_row", "status": "pass"}]}]}
with gzip.open(sys.argv[1], "wt") as f:
    json.dump(rep, f)
PY
rc="$(STUB_REPORT="${TMP}/grades-nothing.json.gz" run_harness)"
check "exit code is the post-processor's refusal (2)" "${rc}" "2"
check "no record directory is left behind" "$(latest_record)" ""
want "the abort names the kept stderr location" grep -q 'kept at' "${TMP}/stderr"
want "nothing was written to stdout" test ! -s "${TMP}/stdout"
ASIDE="$(sed -n 's/^.*kept at //p' "${TMP}/stderr" | tail -1)"
if [[ -z "${ASIDE}" || ! -f "${ASIDE}" ]]; then
  fail "the aborted run's klt.stderr is kept outside records/"
else
  ok "the aborted run's klt.stderr is kept outside records/"
  check "the kept stderr is scrubbed like the record's" \
    "$(grep -c 's3://<bucket>' "${ASIDE}")" "1"
  want_not "the kept stderr is not under the family's records/" \
    test -e "${FAM}/records/$(basename "$(dirname "${ASIDE}")")"
fi
if [[ -n "${ASIDE}" ]]; then rm -rf "$(dirname "${ASIDE}")"; fi

# --- 10. the esd-diode opt-out reaches the post-processor (#281) ------------------------
echo "case 10: --allow-empty-rows lets a leg ungraded by construction write its record"
# The same grades-nothing report case 9 refused: the flag is the only difference, so
# exit 0 here is the proof the flag reaches row_summary.py and nothing else changed.
printf '%s\n' 'import sys; sys.exit(0)' > "${FAM}/gen_stub.py"
rc="$(STUB_REPORT="${TMP}/grades-nothing.json.gz" run_harness --allow-empty-rows)"
check "exit code is 0" "${rc}" "0"
REC3="$(latest_record)"
if [[ -z "${REC3}" ]]; then
  fail "the ungraded-by-construction run still wrote no record"
else
  ok "the ungraded-by-construction run wrote its record"
  # shellcheck disable=SC2317  # invoked indirectly, through want() below
  empty_rows_are_deliberate() { python3 -I - "${REC3}" <<'PY'
import json, sys
rows = json.loads(open(f"{sys.argv[1]}/rows.json").read())["rows"]
assert rows == {}, rows
rec = json.loads(open(f"{sys.argv[1]}/record.json").read())
assert rec["rows"] == {}, rec["rows"]
assert rec["claim_scope"] == "test", rec["claim_scope"]
PY
  }
  want "rows is empty, by the caller's statement and not by accident" empty_rows_are_deliberate
  rm -rf "${FAM}/records"
fi

# --- 11. a batch job that failed before running is not a result (#526) ------------------
echo "case 11: klt exit 4 with batch_job_failed corners (the batch job failed before running)"
# klt reports a job that failed before any simulation ran as exit 4 with every corner an error:
# the same exit code and the same all-error shape as a genuine unmeasurable result, which ran
# an engine and is still a result (case 12). Only the per-corner diagnostic tells them apart
# (sim_remote._unrun_corner_report: status error, engine_exit_code null, runtime_s 0.0, one
# batch_job_failed diagnostic), so the two reports differ in nothing but that.
python3 -I - "${SRC_REC}/report.json.gz" "${TMP}" <<'PY'
import gzip, json, sys
rep = json.load(gzip.open(sys.argv[1], "rt"))
def errored(corner, code, message, engine_exit_code, runtime_s):
    c = json.loads(json.dumps(corner))
    c.update(status="error", engine_exit_code=engine_exit_code, runtime_s=runtime_s)
    c["diagnostics"] = [{"severity": "error", "code": code, "message": message}]
    for m in c["measurements"]:
        m.update(status="error", value=None, margin=None)
    return c
def report(corners):
    out = dict(rep, corners=corners)
    out["errored"] = sum(c["status"] == "error" for c in corners)
    out["passed"] = len(corners) - out["errored"]
    out["status"] = "error" if out["passed"] == 0 else "fail"
    return out
FAILED = ("batch_job_failed", "batch job klt-sim-abc finished 'failed' without a usable report")
docs = {
    "unrun.json.gz": report([errored(c, *FAILED, None, 0.0) for c in rep["corners"]]),
    # one failed shard of the 15 (--max-units-per-job 3): a partial grid is not a result either
    "partly-unrun.json.gz": report([errored(c, *FAILED, None, 0.0) for c in rep["corners"][:3]]
                                   + rep["corners"][3:]),
    # every corner ran ngspice and could not measure: an ordinary error, still a result
    "ran-errored.json.gz": report([errored(c, "missing_include", "could not open tb_clock_path.cir", 1, 0.5)
                                   for c in rep["corners"]]),
}
for name, doc in docs.items():
    with gzip.open(f"{sys.argv[2]}/{name}", "wt") as f:
        json.dump(doc, f)
PY
unrun_is_refused() {  # unrun_is_refused <report>: exit 6, no record directory, the work dir kept
  local what="${1##*/}" rc workdir
  # a regressed guard leaves a record behind, and the next run would then collide with it on
  # the one-second STAMP (exit 4) instead of reporting its own behaviour
  rm -rf "${FAM}/records"
  rc="$(STUB_RC=4 STUB_REPORT="$1" run_harness)"
  check "${what}: exit code is 6" "${rc}" "6"
  check "${what}: no record directory is left behind" "$(latest_record)" ""
  want "${what}: the error says the batch job failed before running" \
    grep -q 'batch job failed before running; no record written' "${TMP}/stderr"
  want "${what}: the retry line names the work dir and resume flag" \
    grep -q 'TESTFAM_WORK=.* TESTFAM_RESUME=1' "${TMP}/stderr"
  workdir="$(sed -n 's/.*TESTFAM_WORK=\([^ ]*\) .*/\1/p' "${TMP}/stderr" | tail -1)"
  want "${what}: the work dir survives for the retry" test -d "${workdir}"
}
unrun_is_refused "${TMP}/unrun.json.gz"
unrun_is_refused "${TMP}/partly-unrun.json.gz"

# --- 12. a genuine exit 4 (an engine ran, nothing could be measured) is a result --------
echo "case 12: klt exit 4 with ordinary measurement errors still records"
rm -rf "${FAM}/records"
rc="$(STUB_RC=4 STUB_REPORT="${TMP}/ran-errored.json.gz" run_harness)"
check "exit code is 0" "${rc}" "0"
REC4="$(latest_record)"
if [[ -z "${REC4}" ]]; then
  fail "an unmeasurable run is still a record"
else
  ok "an unmeasurable run is still a record"
  check "klt_exit_code is recorded" \
    "$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["klt_exit_code"])' "${REC4}/record.json")" "4"
  # shellcheck disable=SC2317  # invoked indirectly, through want() below
  rows_are_all_error() { python3 -I - "${REC4}" <<'PY'
import json, sys
rows = json.loads(open(f"{sys.argv[1]}/record.json").read())["rows"]
assert rows, rows
# the very shape that must not be the discriminator: every row all-error, nothing passed
assert all(r["verdict"] == "fail" and r["pass"] == 0 and r["fail"] == 0 and r["error"] > 0
           for r in rows.values()), rows
PY
  }
  want "every row is an all-error fail, and it is a record: the diagnostic was the discriminator" \
    rows_are_all_error
  rm -rf "${FAM}/records"
fi

# --- 13. the esd-transient entry point and --backend local flag checks (#573) -----------
echo "case 13: the esd-transient entry point (--dry-run) and --backend local validation"
ESD_RUNNER="${SIM_DIR}/esd-transient/run_esd_transient.sh"
ESD_DRY="$("${ESD_RUNNER}" --dry-run)"
# shellcheck disable=SC2317  # invoked indirectly, through want() below
esd_config_matches() { python3 -I - "${ESD_DRY}" <<'PY'
import json, sys
cfg = json.loads(sys.argv[1])
assert cfg["self"] == "run_esd_transient.sh", cfg["self"]
assert cfg["record"] == "esd-transient", cfg["record"]
assert cfg["request"] == "request.json", cfg["request"]
assert cfg["generator"] == "gen_esd_transient.py", cfg["generator"]
assert cfg["post_label"] == "esd-transient", cfg["post_label"]
assert cfg["backend"] == "local", cfg["backend"]
assert cfg["max_units_per_job"] == "", cfg["max_units_per_job"]
assert cfg["env_prefix"] == "", cfg["env_prefix"]
assert cfg["plain_report"] is True, cfg["plain_report"]
assert cfg["report_only_ranges"] is False, cfg["report_only_ranges"]
assert cfg["allow_empty_rows"] is False, cfg["allow_empty_rows"]
assert cfg["copy"] == ["pad_sensed.inc"], cfg["copy"]
assert cfg["row_map"] == {"t25_": "T-25"}, cfg["row_map"]
PY
}
want "the esd-transient dry-run configuration uses --backend local and --plain-report" esd_config_matches
rc=0
"${HERE}/batch_record.sh" --dir "${FAM}" --record test --request request.json \
  --generator gen_stub.py --post-label test --backend nope --dry-run >/dev/null 2>&1 || rc=$?
check "an unknown --backend is refused with exit 2" "${rc}" "2"
rc=0
"${HERE}/batch_record.sh" --dir "${FAM}" --record test --request request.json \
  --generator gen_stub.py --post-label test --backend local --max-units-per-job 1 \
  --dry-run >/dev/null 2>&1 || rc=$?
check "--backend local refuses --max-units-per-job with exit 2" "${rc}" "2"
rc=0
"${HERE}/batch_record.sh" --dir "${FAM}" --record test --request request.json \
  --generator gen_stub.py --post-label test --backend local --env-prefix TESTLOCAL \
  --dry-run >/dev/null 2>&1 || rc=$?
check "--backend local refuses --env-prefix with exit 2" "${rc}" "2"

# --- 14. local single-corner path on the T-25 fixture (complete report) ----------------
echo "case 14: --backend local writes a complete T-25 record and scrubbed plain report"
SRC_T25="${SIM_DIR}/esd-transient/records/20261205T073253Z"
FAM_T25="${TMP}/sim/esd-transient"
mkdir -p "${FAM_T25}"
# Run the public entry point in a throwaway tree so its records stay in the fixture.
ln -s "${HERE}" "${SIM_DIR}/pdk.json" "${TMP}/sim/"
ln -s "${SIM_DIR}/../signoff" "${TMP}/signoff"
cp "${ESD_RUNNER}" "${SIM_DIR}/esd-transient/request.json" \
   "${SIM_DIR}/esd-transient/tb_esd_transient.cir" "${SIM_DIR}/esd-transient/pad_sensed.inc" "${FAM_T25}/"
printf '%s\n' 'import sys; sys.exit(0)' > "${FAM_T25}/gen_esd_transient.py"

run_local_t25() {  # run_local_t25 -> prints exit code
  local rc=0
  "${FAM_T25}/run_esd_transient.sh" "$@" > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
  echo "${rc}"
}
# shellcheck disable=SC2012  # the names are UTC stamps this script just created
latest_t25_record() { ls -1d "${FAM_T25}"/records/*/ 2>/dev/null | tail -1; }
stub_work_dir() {
  local out_path
  out_path="$(awk 'prev == "-o" { print; exit } { prev = $0 }' "${STUB_ARGV}")"
  [[ -n "${out_path}" ]] && dirname "${out_path}"
}

# Inject a host path into a copy of the cited T-25 report so we verify both completeness
# and that report.json is decompressed from the scrubbed report.json.gz.
python3 -I - "${SRC_T25}/report.json.gz" "${TMP}/t25-with-hostpath.json.gz" <<'PY'
import gzip, json, sys
rep = json.load(gzip.open(sys.argv[1], "rt", encoding="utf-8"))
rep.setdefault("environment", {})["client_ngspice_binary"] = "/home/ubuntu/.local/bin/ngspice"
with gzip.open(sys.argv[2], "wt", encoding="utf-8") as fh:
    json.dump(rep, fh)
PY

rc="$(STUB_REPORT="${TMP}/t25-with-hostpath.json.gz" run_local_t25)"
check "exit code is 0" "${rc}" "0"
REC_T25="$(latest_t25_record)"
if [[ -z "${REC_T25}" ]]; then
  fail "a local T-25 record directory was written"
else
  ok "a local T-25 record directory was written"
  for f in record.json report.json report.json.gz rows.json request.json klt.stderr tb_esd_transient.cir pad_sensed.inc; do
    want "local record holds ${f}" test -f "${REC_T25}/${f}"
  done
  want "local klt sim passes --backend local" \
    grep -Fxq -- '--backend' "${STUB_ARGV}"
  check "the argument after --backend is local" \
    "$(awk 'prev == "--backend" { print; exit } { prev = $0 }' "${STUB_ARGV}")" "local"
  want_not "local klt sim does not pass --wait-for-capacity" \
    grep -Fxq -- '--wait-for-capacity' "${STUB_ARGV}"
  want_not "local klt sim does not pass --max-units-per-job" \
    grep -Fxq -- '--max-units-per-job' "${STUB_ARGV}"
  want_not "local klt sim does not pass --resume" \
    grep -Fxq -- '--resume' "${STUB_ARGV}"
  check "local klt.stderr scrubs any s3 bucket name" \
    "$(grep -c 's3://<bucket>' "${REC_T25}/klt.stderr")" "1"
  want "plain report.json matches decompressed scrubbed report.json.gz" \
    cmp -s <(gzip -dc "${REC_T25}/report.json.gz") "${REC_T25}/report.json"
  want_not "plain report.json carries no host home path" \
    grep -q '/home/ubuntu/' "${REC_T25}/report.json"
  want "plain report.json carries the scrubbed ngspice placeholder" \
    grep -q '/usr/local/bin/ngspice' "${REC_T25}/report.json"
  want "local stdout logs the record path and klt exit code" \
    grep -q 'run_esd_transient.sh: record .* (klt exit 0)' "${TMP}/stdout"
  T25_WORK="$(stub_work_dir)"
  want "stub recorded a work directory path" test -n "${T25_WORK}"
  want_not "local temporary work dir is discarded on exit" test -e "${T25_WORK}"
  # shellcheck disable=SC2317  # invoked indirectly, through want() below
  t25_record_matches() { python3 -I - "${REC_T25}" "${SRC_T25}" <<'PY'
import json, sys
got = json.loads(open(f"{sys.argv[1]}/record.json").read())
want = json.loads(open(f"{sys.argv[2]}/record.json").read())
assert list(got.keys()) == list(want.keys()), (list(got.keys()), list(want.keys()))
assert want["rows"]["T-25"]["binding"]["corner"] == "tt/mixed/27C", want["rows"]["T-25"]
want["rows"]["T-25"]["binding"]["corner"] = "tt/novdd/27C"
got["utc_stamp"] = want["utc_stamp"] = "STAMP"
assert got == want, (got, want)
PY
  }
  want "generated T-25 record matches the committed record (bar utc_stamp and short_corner)" \
    t25_record_matches
  rm -rf "${FAM_T25}/records"
fi

# --- 15. local single-corner path accepts a measured limit failure (klt exit 3) --------
echo "case 15: --backend local accepts a measured limit failure (klt exit 3)"
python3 -I - "${SRC_T25}/report.json.gz" "${TMP}/t25-limit-fail.json.gz" <<'PY'
import gzip, json, sys
rep = json.load(gzip.open(sys.argv[1], "rt", encoding="utf-8"))
rep["status"] = "fail"
rep["passed"] = 0
rep["failed"] = 1
rep["errored"] = 0
c = rep["corners"][0]
c["status"] = "fail"
for m in c["measurements"]:
    if m["name"] == "pwr.t25_vadi_pos_pk_v":
        m["value"] = 6.346
        m["margin"] = -2.846
        m["status"] = "fail"
        break
else:
    raise AssertionError("expected pwr.t25_vadi_pos_pk_v in fixture")
with gzip.open(sys.argv[2], "wt", encoding="utf-8") as fh:
    json.dump(rep, fh)
PY
rc="$(STUB_RC=3 STUB_REPORT="${TMP}/t25-limit-fail.json.gz" run_local_t25)"
check "exit code is 0" "${rc}" "0"
REC_T25_FAIL="$(latest_t25_record)"
if [[ -z "${REC_T25_FAIL}" ]]; then
  fail "a measured limit violation still writes a T-25 record"
else
  ok "a measured limit violation still writes a T-25 record"
  # shellcheck disable=SC2317  # invoked indirectly, through want() below
  t25_fail_recorded() { python3 -I - "${REC_T25_FAIL}" <<'PY'
import json, sys
rec = json.loads(open(f"{sys.argv[1]}/record.json").read())
assert rec["klt_exit_code"] == 3, rec["klt_exit_code"]
row = rec["rows"]["T-25"]
assert row["verdict"] == "fail", row
assert row["pass"] == 15 and row["fail"] == 1 and row["error"] == 0, row
PY
  }
  want "the failing T-25 verdict and klt_exit_code 3 are recorded" t25_fail_recorded
  want "plain report.json matches scrubbed report.json.gz on limit fail" \
    cmp -s <(gzip -dc "${REC_T25_FAIL}/report.json.gz") "${REC_T25_FAIL}/report.json"
  want_not "local temporary work dir is discarded on limit fail" test -e "$(stub_work_dir)"
  rm -rf "${FAM_T25}/records"
fi

# --- 16. local single-corner path refuses incomplete reports and tool errors (exit 6) --
echo "case 16: --backend local exits 6 with no record for incomplete reports or tool errors"
python3 -I - "${SRC_T25}/report.json.gz" "${TMP}/t25-missing-meas.json.gz" "${TMP}/t25-errored.json.gz" <<'PY'
import gzip, json, sys
rep = json.load(gzip.open(sys.argv[1], "rt", encoding="utf-8"))

missing = json.loads(json.dumps(rep))
missing["corners"][0]["measurements"] = [
    m for m in missing["corners"][0]["measurements"] if m["name"] != "pwr.t25_vadi_pos_pk_v"
]
with gzip.open(sys.argv[2], "wt", encoding="utf-8") as fh:
    json.dump(missing, fh)

errored = json.loads(json.dumps(rep))
errored["status"] = "error"
errored["passed"] = 0
errored["errored"] = 1
errored["corners"][0]["status"] = "error"
for m in errored["corners"][0]["measurements"]:
    m.update(status="error", value=None, margin=None)
with gzip.open(sys.argv[3], "wt", encoding="utf-8") as fh:
    json.dump(errored, fh)
PY
rc="$(STUB_RC=0 STUB_REPORT="${TMP}/t25-missing-meas.json.gz" run_local_t25)"
check "missing measurement: exit code is 6" "${rc}" "6"
check "missing measurement: no record directory is left behind" "$(latest_t25_record)" ""
want "missing measurement: stderr reports incomplete analysis" \
  grep -q 'analysis incomplete' "${TMP}/stderr"
want_not "missing measurement: local temporary work dir is discarded" test -e "$(stub_work_dir)"

rc="$(STUB_RC=4 STUB_REPORT="${TMP}/t25-errored.json.gz" run_local_t25)"
check "errored corner (klt exit 4): exit code is 6" "${rc}" "6"
check "errored corner: no record directory is left behind" "$(latest_t25_record)" ""
want "errored corner: stderr reports incomplete analysis" \
  grep -q 'analysis incomplete' "${TMP}/stderr"
want_not "errored corner: local temporary work dir is discarded" test -e "$(stub_work_dir)"

rc="$(STUB_RC=70 STUB_REPORT="${SRC_T25}/report.json.gz" run_local_t25)"
check "tool error (klt exit 70): exit code is 6" "${rc}" "6"
check "tool error: no record directory is left behind" "$(latest_t25_record)" ""
want "tool error: stderr reports local tool error" \
  grep -q 'tool error, no record' "${TMP}/stderr"
want_not "tool error: no batch resume advice on local" \
  grep -q 'RESUME=1' "${TMP}/stderr"
want_not "tool error: local temporary work dir is discarded" test -e "$(stub_work_dir)"

rc="$(unset PDK_ROOT; PDK="missing-${TMP##*/}" STUB_ARGV="${TMP}/missing-pdk-argv" run_local_t25)"
check "missing PDK: entry point exits 3" "${rc}" "3"
want "missing PDK: stderr names the setup failure" grep -q 'no PDK install' "${TMP}/stderr"
want_not "missing PDK: simulator was never invoked" test -e "${TMP}/missing-pdk-argv"
check "missing PDK: no record directory is left behind" "$(latest_t25_record)" ""

rc="$(STUB_ARGV="${TMP}/override-argv" STUB_REPORT="${TMP}/t25-missing-meas.json.gz" \
  run_local_t25 --backend batch --max-units-per-job 1 --env-prefix ESD)"
check "backend override: entry point rejects batch options with exit 2" "${rc}" "2"
want_not "backend override: simulator was never invoked" test -e "${TMP}/override-argv"
check "backend override: no incomplete T-25 record was written" "$(latest_t25_record)" ""

# --- 17. local post-processing abort deletes partial record and work dir ---------------
echo "case 17: --backend local post-processing abort discards record and work dir"
FAM_T25_ABORT="${TMP}/t25abort"
mkdir -p "${FAM_T25_ABORT}"
cp "${SIM_DIR}/esd-transient/tb_esd_transient.cir" "${FAM_T25_ABORT}/"
printf '%s\n' 'import sys; sys.exit(0)' > "${FAM_T25_ABORT}/gen_stub.py"
python3 -I - "${FAM_T25_ABORT}/request.json" "${TMP}/t25-unmapped-complete.json.gz" <<'PY'
import gzip, json, sys
req = {"netlist": "tb_esd_transient.cir", "measurements": [{"name": "unmapped_probe"}]}
open(sys.argv[1], "w").write(json.dumps(req))
rep = {"corner_count": 1, "passed": 1, "failed": 0, "errored": 0, "inconclusive": 0,
       "corners": [{"corner_id": "mos_tt/1.20V/27C", "status": "pass", "steps": [],
                    "diagnostics": [],
                    "measurements": [{"name": "unmapped_probe", "status": "pass", "value": 1.0}]}]}
with gzip.open(sys.argv[2], "wt", encoding="utf-8") as fh:
    json.dump(rep, fh)
PY
rc=0
STUB_REPORT="${TMP}/t25-unmapped-complete.json.gz" "${HERE}/batch_record.sh" \
  --self run_esd_transient.sh --dir "${FAM_T25_ABORT}" --record esd-transient \
  --request request.json --generator gen_stub.py --post-label esd-transient \
  --backend local > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
check "local abort: exit code is row_summary refusal (2)" "${rc}" "2"
# shellcheck disable=SC2012  # the names are UTC stamps this script just created
check "local abort: no record directory is left behind" \
  "$(ls -1d "${FAM_T25_ABORT}"/records/*/ 2>/dev/null | tail -1)" ""
want "local abort: stderr reports abort without record" \
  grep -q 'aborted (exit 2); no record written' "${TMP}/stderr"
want_not "local abort: does not keep aborted stderr under sim/.work" \
  grep -q 'kept at' "${TMP}/stderr"
want_not "local abort: temporary work dir is discarded" test -e "$(stub_work_dir)"

echo
if [[ "${FAILED}" -eq 0 ]]; then echo "test_batch_record.sh: OK"; else echo "test_batch_record.sh: FAILED" >&2; fi
exit "${FAILED}"
