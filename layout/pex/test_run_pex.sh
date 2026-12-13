#!/usr/bin/env bash
# test_run_pex.sh -- offline self-test of layout/pex/run_pex.sh's abort contract.
#
# Run: layout/pex/test_run_pex.sh
#
# No PDK, no klayout-tools and no network: PDK_ROOT points at an empty tree with the
# one directory sim/harness/env.sh probes for, and a stub `uvx` on PATH answers every
# `klt pex` call. The run happens in a throwaway tree holding only the runner, the
# generator and the benches out of layout/pex, over an empty records/ (everything
# else is linked): nothing under layout/pex/records/ is written and no archived
# record is copied (#476).
#
# What it pins down (issue #315; the reproduction in the issue is the shape of case 2):
#   1. a clean extract run writes ONE record -- record.json plus the four reports --
#      and the EXIT trap leaves a completed record alone;
#   2. a recordable klt exit (4) whose report file came back EMPTY is refused with
#      exit 6 before the record-writing python runs, and no records/<stamp>/ is left
#      behind -- before the guard that run json.load-ed the empty file, crashed, and
#      abandoned the partial directory to the append-only freeze;
#   3. a tool/usage exit (2) stops the run with exit 6 and leaves no record either;
#   4. `delta links` hands `klt pex` the committed link request in place, one --top
#      per drawn cell and the one --pins set for all of them, without
#      --tie-declared-pins (refused with two or more --top), on the batch backend
#      with the fleet's mandatory capacity wait -- and records both link legs.
set -euo pipefail
shopt -s nullglob

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "${HERE}/../.." && pwd)"
FAILED=0

TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT

ok()   { echo "  ok   -- $1"; }
fail() { echo "  FAIL -- $1" >&2; FAILED=1; }
check() { if [[ "$2" == "$3" ]]; then ok "$1"; else fail "$1: expected '$3', got '$2'"; fi; }
want() { local m="$1"; shift; if "$@"; then ok "${m}"; else fail "${m}"; fi; }

# --- a throwaway tree: runner, generator and benches staged, the rest linked ---------
TREE="${TMP}/tree"
mkdir -p "${TREE}/layout/pex/records"
cp "${REPO}/layout/pex/run_pex.sh" "${REPO}/layout/pex/gen_pex_benches.py" "${TREE}/layout/pex/"
cp -r "${REPO}/layout/pex/benches" "${TREE}/layout/pex/benches"
ln -s "${REPO}/sim" "${TREE}/sim"
ln -s "${REPO}/design" "${TREE}/design"
ln -s "${REPO}/spec" "${TREE}/spec"   # the declared channel the link benches inline
ln -s "${REPO}/layout/lvs" "${TREE}/layout/lvs"
ln -s "${REPO}/layout/aib_io_column.gds" "${TREE}/layout/aib_io_column.gds"
ln -s "${REPO}/signoff" "${TREE}/signoff"

# --- a fake PDK install, enough for sim/harness/env.sh to resolve --------------------
export PDK=ihp-sg13g2
export PDK_ROOT="${TMP}/pdk"
mkdir -p "${PDK_ROOT}/${PDK}/libs.tech/ngspice"

# --- a stub `uvx` standing in for klt pex --------------------------------------------
# Writes ${STUB_REPORT} (if set) to stdout -- which run_pex.sh redirects into the
# report file -- and exits ${STUB_RC}.
export PATH="${TMP}/bin:${PATH}"
mkdir -p "${TMP}/bin"
cat > "${TMP}/bin/uvx" <<'UVX'
#!/usr/bin/env bash
[[ -z "${STUB_REPORT:-}" ]] || printf '%s\n' "${STUB_REPORT}"
exit "${STUB_RC:-0}"
UVX
chmod +x "${TMP}/bin/uvx"

run_extract() {
  rc=0
  "${TREE}/layout/pex/run_pex.sh" extract > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
  records=("${TREE}/layout/pex/records"/*/)
}

# --- 1. a clean run writes one record, and the trap leaves it alone -------------------
echo "case 1: clean extract run"
STUB_REPORT='{}' STUB_RC=0 run_extract
check "exit code is 0" "${rc}" "0"
check "exactly one record directory was written" "${#records[@]}" "1"
if (( ${#records[@]} == 1 )); then
  REC="${records[0]}"
  want "the completed record keeps its record.json" test -f "${REC}/record.json"
  # shellcheck disable=SC2317  # invoked indirectly, through want() below
  record_is_complete() { python3 -I - "${REC}" <<'PY'
import json, os, sys
rec = sys.argv[1]
r = json.loads(open(f"{rec}/record.json").read())
assert r["record"] == "pex" and r["mode"] == "extract", r
assert len(r["reports"]) == 4, r["reports"]
assert all(os.path.isfile(os.path.join(rec, f)) for f in r["reports"]), r["reports"]
PY
  }
  want "the record lists the four report files, all present" record_is_complete
  want "the run says it wrote the record" grep -q "wrote layout/pex/records" "${TMP}/stdout"
fi
rm -rf "${TREE}/layout/pex/records"

# --- 2. an empty report on a recordable exit is refused, nothing left behind ----------
echo "case 2: recordable exit (4) with an empty report"
STUB_RC=4 run_extract
check "exit code is 6" "${rc}" "6"
check "no record directory is left behind" "${#records[@]}" "0"
want "the refusal names the empty report" grep -q "empty report" "${TMP}/stderr"
rm -rf "${TREE}/layout/pex/records"

# --- 3. a tool/usage exit stops the run with no record --------------------------------
echo "case 3: tool exit (2)"
STUB_RC=2 run_extract
check "exit code is 6" "${rc}" "6"
check "no record directory is left behind" "${#records[@]}" "0"

# --- 4. the link legs: one multi-top run per family, the committed request in place --
echo "case 4: delta links"
rm -rf "${TREE}/layout/pex/records"
cat > "${TMP}/bin/uvx" <<'UVX'
#!/usr/bin/env bash
python3 -I -c 'import json,sys;print(json.dumps(sys.argv[1:]))' "$@" >> "${STUB_ARGV}"
[[ -z "${STUB_REPORT:-}" ]] || printf '%s\n' "${STUB_REPORT}"
exit "${STUB_RC:-0}"
UVX
rc=0
STUB_REPORT='{}' STUB_RC=3 STUB_ARGV="${TMP}/argv.jsonl" \
  "${TREE}/layout/pex/run_pex.sh" delta links > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
records=("${TREE}/layout/pex/records"/*/)
check "exit code is 0" "${rc}" "0"
check "exactly one record directory was written" "${#records[@]}" "1"
if (( ${#records[@]} == 1 )); then
  REC="${records[0]}"
  # shellcheck disable=SC2317  # invoked indirectly, through want() below
  link_contract() { python3 -I - "${TREE}" "${REC}" "${TMP}/argv.jsonl" <<'PY'
import hashlib, json, os, sys
tree, rec, argv_path = sys.argv[1:4]
ex = json.load(open(f"{tree}/layout/pex/benches/extraction.json"))["links"]
calls = [json.loads(ln) for ln in open(argv_path) if ln.strip()]
assert len(calls) == len(ex), f"{len(calls)} klt pex calls for {len(ex)} link legs"
for a in calls:
    i = a.index("pex")
    layout, request, rest = a[i + 1], a[i + 2], a[i + 3:]
    name = os.path.basename(request).removeprefix("request_link_").removesuffix(".json")
    assert name in ex, request
    assert request == f"{tree}/layout/pex/benches/request_link_{name}.json", request
    assert os.path.isfile(request), "the committed request was not handed over in place"
    assert os.path.realpath(layout).endswith("/layout/aib_io_column.gds"), layout
    assert [rest[k + 1] for k, v in enumerate(rest) if v == "--top"] == ex[name]["tops"], rest
    assert rest.count("--pins") == 1, rest
    assert rest[rest.index("--pins") + 1] == ",".join(ex[name]["pins"]), rest
    assert "--rename-declared-pins" in rest and "--tie-declared-pins" not in rest, rest
    for flag, want in (("--backend", "batch"), ("--wait-for-capacity", "600"),
                       ("--max-units-per-job", "3")):
        assert rest[rest.index(flag) + 1] == want, (flag, rest)
r = json.loads(open(f"{rec}/record.json").read())
assert r["mode"] == "delta" and r["legs"] == "links", r
assert r["reports"] == ["channel_eye.pex.report.json", "clock_path.pex.report.json"], r["reports"]
assert all(os.path.isfile(os.path.join(rec, f)) for f in r["reports"]), r["reports"]
assert set(r["link_extraction"]) == set(ex), r["link_extraction"]
for name in ex:
    want = hashlib.sha256(open(f"{tree}/layout/pex/benches/request_link_{name}.json", "rb").read()).hexdigest()
    got = open(f"{rec}/request_{name}.json.sha256").read().strip()
    assert got == want, (name, got, want)
    for f in (f"request_link_{name}.json", f"tb_link_{name}.cir"):
        assert os.path.isfile(os.path.join(rec, f)), f
assert os.path.isfile(os.path.join(rec, "link.dut.spice"))
assert not os.path.exists(os.path.join(rec, "aib_io_tx.pex.report.json")), "a pin leg ran"
PY
  }
  want "each klt pex call and the record match the link-leg contract" link_contract
fi

echo
if [[ "${FAILED}" -eq 0 ]]; then echo "test_run_pex.sh: OK"; else echo "test_run_pex.sh: FAILED" >&2; fi
exit "${FAILED}"
