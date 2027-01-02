#!/usr/bin/env bash
# test_run_pex.sh -- offline self-test of layout/pex/run_pex.sh's abort contract.
#
# Run: layout/pex/test_run_pex.sh
#
# No PDK, no klayout-tools and no network: PDK_ROOT points at an empty tree with the
# one directory sim/harness/env.sh probes for, and a stub `uvx` on PATH answers every
# `klt pex` call. The run happens in a throwaway tree holding only the runner, its
# argument module, the generator, the column probe the generator builds the column leg
# from, and the benches out of layout/pex, over an empty
# records/ (everything else is linked): nothing under layout/pex/records/ is written
# and no archived record is copied (#476).
#
# What it pins down (issue #315; the reproduction in the issue is the shape of case 2):
#   1. a clean extract run writes ONE record -- record.json plus the four reports --
#      and the EXIT trap leaves a completed record alone;
#   2. a recordable klt exit (4) whose report file came back EMPTY is refused with
#      exit 6 before the record-writing python runs, and no records/<stamp>/ is left
#      behind -- before the guard that run json.load-ed the empty file, crashed, and
#      abandoned the partial directory to the append-only freeze;
#   3. a tool/usage exit (2) stops the run with exit 6 and leaves no record either;
#   4. `delta` hands `klt pex` the committed request in place for every leg, pin,
#      link and column alike, and stages nothing: a pin leg with its own --top, --pins
#      and --tie-declared-pins; a link or column leg with one --top per drawn cell
#      behind the one --pins set and no --tie-declared-pins (refused with two or more
#      --top); both on the batch backend with the fleet's mandatory capacity wait -- and
#      records every leg, its request pin being the committed file's own sha256 and its
#      request, bench and DUT archived beside the reports;
#   5. `probe` alone stages, one call per leg: each request narrowed to the one typical
#      corner and the local backend, its bench and DUT beside it, no batch flag on the command line, and each staged
#      request pinned in the record by the sha256 of the bytes `klt pex` was handed;
#   6. a pin leg of `probe` and `delta`, and every call of `extract`, hands `klt pex`
#      the manifest's single-top arguments whole and in order -- the stream
#      benches/extraction.json names, --deck, --pdk, --top, one --label-layer per
#      role, --pins in the manifest's order, --tie-declared-pins and
#      --rename-declared-pins -- and a link leg of both its link arguments the same
#      way -- --deck, --pdk, one --label-layer per role, the leg's one --pins set,
#      --rename-declared-pins and one --top per drawn cell in the manifest's order,
#      no --tie-declared-pins -- with the request, where there is one, after the
#      stream; an `extract` record pins `layout_sha256` to that stream. Both lists
#      are derived here from the manifest alone, as run_pex.sh derives them through
#      extraction_args.py, which test_pex_benches.py checks against the two probes.
#   7. a single-top argument failure stops extract, probe and delta before klt runs
#      or a record is written, even when the helper emitted a partial argument list.
#   8. a link argument failure stops probe and delta before klt runs on that leg or
#      a record is written, partial list or no: the pin legs ahead of it in `all`
#      run as they do, and still no record is written.
#   9. the legs are the manifest's (#619): a link family the generator adds -- one
#      more entry, regenerated here -- runs under `links` and under `all`, in the
#      manifest's order, with no list in run_pex.sh naming it, and stays out of
#      `pins` and `column`; every call and record still meets the contracts of 4-6.
#  10. a leg list that cannot be read from the manifest stops extract, probe and
#      delta before klt runs or a record is written, and so does a manifest without
#      the column leg, the one leg the runner still names.
#  11. fleet refusals stop delta with exit 7. Pin legs can resume in PEX_WORK.
#      Only this run's results are published when a tree is reused or another
#      process is running, including when two runs choose the same timestamp.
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

# --- a throwaway tree: runner, argument module, generator and benches staged, the rest linked
TREE="${TMP}/tree"
mkdir -p "${TREE}/layout/pex/records"
cp "${REPO}/layout/pex/run_pex.sh" "${REPO}/layout/pex/extraction_args.py" \
   "${REPO}/layout/pex/gen_pex_benches.py" "${REPO}/layout/pex/column_rail_probe.py" "${TREE}/layout/pex/"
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

# --- 4. `delta`: every leg runs its committed request in place ------------------------
# A stub that also records each call: its argv, and the request it was handed -- the
# sha256 of the bytes, the parsed content and the files beside it. The work tree is
# deleted before the record is read, so a staged request can be inspected only here.
echo "case 4: delta pins, links, column and all"
rm -rf "${TREE}/layout/pex/records"
cat > "${TMP}/bin/uvx" <<'UVX'
#!/usr/bin/env bash
exec python3 -I - "$@" <<'PYTHON'
import hashlib, json, os, sys, time
from pathlib import Path

a = sys.argv[1:]
i = a.index("pex")
call = {"argv": a, "request": None}
if i + 2 < len(a) and a[i + 2].endswith(".json"):
    req = Path(a[i + 2])
    raw = req.read_bytes()
    call["request"] = {"path": str(req), "sha256": hashlib.sha256(raw).hexdigest(),
                       "content": json.loads(raw), "beside": sorted(os.listdir(req.parent))}
leg = None
if "--outdir" in a:
    out = Path(a[a.index("--outdir") + 1])
    out.mkdir(exist_ok=True, parents=True)
    leg = out.name
    shard_map = out / "batch-shards.json"
    call.update(outdir=str(out), retained=shard_map.is_file())
    shard_map.write_text("{}\n")
with open(os.environ["STUB_CALLS"], "a") as f:
    print(json.dumps(call), file=f)

if leg == "clock_path" and "STUB_PAUSE" in os.environ:
    pause = Path(os.environ["STUB_PAUSE"])
    (pause / "ready").touch()
    deadline = time.monotonic() + 30
    while not (pause / "release").exists():
        if time.monotonic() >= deadline:
            sys.exit("timed out waiting to release clock_path")
        time.sleep(0.05)
if leg and os.environ.get("STUB_LOST") in {leg, "all"}:
    print(os.environ["STUB_REFUSAL"])
    print("klt pex: stderr names the --resume rerun", file=sys.stderr)
    sys.exit(4)
print(os.environ["STUB_REPORT"])
sys.exit(int(os.environ["STUB_RC"]))
PYTHON
UVX

PASS_REPORT='{"status":"pass","unfinished":[],"backend_failure":null,"delta":[{"status":"pass","schematic_value":1.2,"extracted_value":1.19}]}'
LIMIT_FAIL='{"status":"fail","unfinished":[],"backend_failure":null,"delta":[{"status":"fail","schematic_value":1.2,"extracted_value":0.8}]}'

run_pex() {
  rm -rf "${TREE}/layout/pex/records"
  rm -f "${TMP}/calls.jsonl"
  rc=0
  STUB_REPORT="${LIMIT_FAIL}" STUB_RC=3 STUB_CALLS="${TMP}/calls.jsonl" \
    "${TREE}/layout/pex/run_pex.sh" "$@" > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
  records=("${TREE}/layout/pex/records"/*/)
}

# shellcheck disable=SC2317  # invoked indirectly, through want() below
leg_contract() { python3 -I - "${TREE}" "${REC}" "${TMP}/calls.jsonl" "$1" "$2" <<'PY'
import hashlib, json, os, sys
tree, rec, calls_path, mode, legset = sys.argv[1:6]
BENCHES = f"{tree}/layout/pex/benches"
ex = json.load(open(f"{BENCHES}/extraction.json"))
stream = os.path.realpath(f"{tree}/layout/pex/{ex['layout']}")
pins = [t for t, s in ex["tops"].items() if s["rows"]]
# The multi-top legs: the link families with a scalar analysis, the column leg with steps.
multi = list(ex["links"])
# The fleet rule over each link request's own timeout_s: floor((3600 - 120) / timeout_s).
LINK_UNITS = {n: (3600 - 120) // json.load(open(f"{BENCHES}/request_link_{n}.json"))["options"]["timeout_s"]
              for n in multi}
column = [n for n in multi if "analysis_steps" in json.load(open(f"{BENCHES}/request_link_{n}.json"))]
links = [n for n in multi if n not in column]
assert len(column) == 1, column
legs = {"pins": pins, "links": links, "column": column, "all": pins + links + column}[legset]


def single_top(top):
    """The manifest's single-top arguments: the stream, then what follows it."""
    return [stream, "--deck", ex["deck"], "--pdk", ex["pdk"], "--top", top,
            *(f"--label-layer={r}={l}/{dt}" for r, (l, dt) in ex["label_layers"].items()),
            "--pins", ",".join(ex["tops"][top]["pins"]), "--tie-declared-pins", "--rename-declared-pins"]


def link_options(leg):
    """The manifest's arguments for one multi-top link leg: the stream, then what follows it."""
    s = ex["links"][leg]
    return [stream, "--deck", ex["deck"], "--pdk", ex["pdk"],
            *(f"--label-layer={r}={l}/{dt}" for r, (l, dt) in ex["label_layers"].items()),
            "--pins", ",".join(s["pins"]), "--rename-declared-pins",
            *(a for top in s["tops"] for a in ("--top", top))]


def spec(leg):
    """The leg's committed request, its extraction's tops and pins, and its archived inputs."""
    if leg in ex["links"]:
        s = ex["links"][leg]
        return dict(request=f"request_link_{leg}.json", tops=s["tops"], pins=s["pins"], tie=False,
                    inputs=[f"request_link_{leg}.json", f"tb_link_{leg}.cir", "link.dut.spice"])
    s = ex["tops"][leg]
    return dict(request=f"request_dc_static_{leg}.json", tops=[leg], pins=s["pins"], tie=True,
                inputs=[f"request_dc_static_{leg}.json", f"tb_dc_static_{leg}.cir",
                        f"{leg}.dut.spice"])


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def value(rest, flag):
    return rest[rest.index(flag) + 1]


calls = [json.loads(ln) for ln in open(calls_path) if ln.strip()]
assert len(calls) == len(legs), f"{len(calls)} klt pex calls for {len(legs)} {legset} legs"

for call, leg in zip(calls, legs):
    s = spec(leg)
    tag = leg if mode == "delta" else f"{leg}.named"
    a = call["argv"]
    i = a.index("pex")
    layout, request, rest = a[i + 1], a[i + 2], a[i + 3:]
    assert os.path.realpath(layout).endswith("/layout/aib_io_column.gds"), layout
    # The extraction, from benches/extraction.json: this leg's tops behind this
    # leg's pins, tied only where one --top makes --tie-declared-pins legal.
    assert [rest[k + 1] for k, v in enumerate(rest) if v == "--top"] == s["tops"], rest
    assert rest.count("--pins") == 1 and value(rest, "--pins") == ",".join(s["pins"]), rest
    assert rest.count("--tie-declared-pins") == int(s["tie"]), rest
    assert "--rename-declared-pins" in rest, rest
    assert value(rest, "--deck") == ex["deck"] and value(rest, "--pdk") == ex["pdk"], rest
    assert sorted(v.split("=", 1)[1] for v in rest if v.startswith("--label-layer=")) == sorted(
        f"{r}={l}/{dt}" for r, (l, dt) in ex["label_layers"].items()), rest
    if s["tie"]:
        # A pin leg's extraction is the manifest's single-top arguments, whole and in
        # order (extraction_args.py): the stream, the request, then the rest.
        want = single_top(leg)
        assert os.path.realpath(layout) == stream, layout
        assert rest[:len(want) - 1] == want[1:], rest[:len(want) - 1]
    else:
        # A link leg's is its link arguments, the same way: the stream, the
        # request, then --deck, --pdk, the label layers, --pins,
        # --rename-declared-pins and one --top per drawn cell, in that order.
        want = link_options(leg)
        assert os.path.realpath(layout) == stream, layout
        assert rest[:len(want) - 1] == want[1:], rest[:len(want) - 1]
    # The backend: `delta` on the batch fleet with the mandatory capacity wait, and
    # `--resume` on the pin legs alone (klt refuses it with two or more --top);
    # `probe` local, with no batch flag on the command line.
    # The cap is the fleet rule's for the leg's own request: a pin leg's dc-static request
    # carries 60 s, so 58 (its 45-corner grid in one job a side); a link request packs what LINK_UNITS
    # states (gen_pex_benches.py, `units_per_job`).
    batch = {"--backend": "batch", "--wait-for-capacity": "600",
             "--max-units-per-job": "58" if s["tie"] else str(LINK_UNITS[leg])}
    if mode == "delta":
        for flag, wanted in batch.items():
            assert rest.count(flag) == 1 and value(rest, flag) == wanted, (flag, rest)
        assert rest.count("--resume") == int(s["tie"]), (leg, rest)
    else:
        assert not set(rest) & (set(batch) | {"--resume"}), rest
    committed = f"{BENCHES}/{s['request']}"
    handed = call["request"]
    assert handed, request
    if mode == "delta":
        # In place: the committed file itself, unmodified, so the report names a
        # repo-scoped request the grader can re-hash.
        assert request == committed, request
        assert handed["sha256"] == sha(committed), (handed["sha256"], sha(committed))
    else:
        # Staged: a rewritten copy in the work tree, its bench and DUT beside it
        # (the request's `netlist` and the bench's `.include` are relative paths).
        assert os.path.basename(request) == f"request_{tag}.json", request
        assert os.path.dirname(request) != BENCHES, "a probe ran a committed file in place"
        assert set(s["inputs"][1:]) <= set(handed["beside"]), handed["beside"]
        got, c = handed["content"], json.load(open(committed))
        corners = got["corners"]
        assert [p["name"] for p in corners["process"]] == [
            p["name"] for p in c["corners"]["process"] if p["name"].endswith("tt")], corners
        assert corners["supply_v"] == {k: [1.2] for k in c["corners"]["supply_v"]}, corners
        assert corners["temperature_c"] == [27], corners
        assert got["backend"] == "local", got
        assert "batch" not in got, got
        assert got["options"].get("keep_artifacts") is True, got["options"]
        # ... and nothing else differs from the committed request.
        def fields(d):
            return {k: v for k, v in d.items() if k not in ("corners", "backend", "batch", "options")}
        def options(d):
            return {k: v for k, v in d["options"].items() if k != "keep_artifacts"}
        assert fields(got) == fields(c) and options(got) == options(c), \
            "more than the corner grid and the backend changed"
    # The record pins the bytes `klt pex` read, and archives the committed inputs.
    assert open(f"{rec}/request_{tag}.json.sha256").read().strip() == handed["sha256"], tag
    for f in s["inputs"]:
        assert os.path.isfile(os.path.join(rec, f)), f"not archived with the record: {f}"
        assert open(f"{rec}/{f}", "rb").read() == open(f"{BENCHES}/{f}", "rb").read(), f

r = json.load(open(f"{rec}/record.json"))
tags = [leg if mode == "delta" else f"{leg}.named" for leg in legs]
assert r["mode"] == mode and r["legs"] == legset, r
assert r["reports"] == sorted(f"{t}.pex.report.json" for t in tags), r["reports"]
assert all(os.path.isfile(os.path.join(rec, f)) for f in r["reports"]), r["reports"]
assert ("link_extraction" in r) == any(leg in multi for leg in legs), sorted(r)
assert set(r.get("link_extraction", {})) == {leg for leg in legs if leg in multi}, r.get("link_extraction")
assert set(r["request_modifications"]) == {"_comment", "named"}, r["request_modifications"]
if mode == "delta":
    # The record names the flags the campaign ran with, the pin legs' `--resume` included.
    assert r["request_modifications"]["named"]["flags"] == (
        "--wait-for-capacity 600, --max-units-per-job per leg as "
        "max_units_per_job lists (the fleet rule's cap for the request's "
        "timeout_s), and --resume on the "
        "pin legs alone (klt refuses it with two or more --top)"), r["request_modifications"]
    assert r["request_modifications"]["named"]["max_units_per_job"] == {
        leg: LINK_UNITS.get(leg, 58) for leg in legs}, r["request_modifications"]
# ... and nothing of a leg outside this leg set is in it.
archived = {f for f in os.listdir(rec) if f.startswith("request_") or f.endswith((".cir", ".spice"))}
assert archived == ({f for leg in legs for f in spec(leg)["inputs"]}
                    | {f"request_{t}.json.sha256" for t in tags}), sorted(archived)
PY
}

for legset in pins links column all; do
  ctx="delta ${legset}"
  echo "  ${ctx}"
  run_pex delta "${legset}"
  check "${ctx}: exit code is 0" "${rc}" "0"
  check "${ctx}: exactly one record directory was written" "${#records[@]}" "1"
  if (( ${#records[@]} == 1 )); then
    REC="${records[0]}"
    want "${ctx}: each klt pex call and the record match the in-place contract" \
      leg_contract delta "${legset}"
  fi
done

# --- 5. `probe`: one rewritten, staged request per leg ---------------------
echo "case 5: probe pins, links, column and all"
for legset in pins links column all; do
  ctx="probe ${legset}"
  echo "  ${ctx}"
  run_pex probe "${legset}"
  check "${ctx}: exit code is 0" "${rc}" "0"
  check "${ctx}: exactly one record directory was written" "${#records[@]}" "1"
  if (( ${#records[@]} == 1 )); then
    REC="${records[0]}"
    want "${ctx}: each klt pex call and the record match the staged-request contract" \
      leg_contract probe "${legset}"
  fi
done

# --- 6. `extract`: every call carries the manifest's single-top arguments -----------
echo "case 6: extract's single-top arguments"
rm -rf "${TREE}/layout/pex/records"
rm -f "${TMP}/calls.jsonl"
rc=0
STUB_REPORT='{}' STUB_RC=4 STUB_CALLS="${TMP}/calls.jsonl" \
  "${TREE}/layout/pex/run_pex.sh" extract > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
records=("${TREE}/layout/pex/records"/*/)
check "extract: exit code is 0" "${rc}" "0"
check "extract: exactly one record directory was written" "${#records[@]}" "1"
if (( ${#records[@]} == 1 )); then
  REC="${records[0]}"
  # shellcheck disable=SC2317  # invoked indirectly, through want() below
  extract_contract() { python3 -I - "${TREE}" "${REC}" "${TMP}/calls.jsonl" <<'PY'
import hashlib, json, os, sys
tree, rec, calls_path = sys.argv[1:4]
ex = json.load(open(f"{tree}/layout/pex/benches/extraction.json"))
stream = os.path.realpath(f"{tree}/layout/pex/{ex['layout']}")


def single_top(top):
    """The manifest's single-top arguments: the stream, then what follows it."""
    return [stream, "--deck", ex["deck"], "--pdk", ex["pdk"], "--top", top,
            *(f"--label-layer={r}={l}/{dt}" for r, (l, dt) in ex["label_layers"].items()),
            "--pins", ",".join(ex["tops"][top]["pins"]), "--tie-declared-pins", "--rename-declared-pins"]


calls = [json.loads(ln) for ln in open(calls_path) if ln.strip()]
assert len(calls) == len(ex["tops"]), f"{len(calls)} klt pex calls for {len(ex['tops'])} drawn cells"
for call, top in zip(calls, ex["tops"]):
    # One call per drawn cell, in the manifest's order: the stream, the single-top
    # arguments whole and in order, then the extraction-only tail of run_pex.sh.
    a = call["argv"]
    i = a.index("pex")
    want = single_top(top)
    rest = a[i + 2:]
    assert os.path.realpath(a[i + 1]) == stream, a[i + 1]
    assert rest[:len(want) - 1] == want[1:], rest
    assert rest[len(want) - 1:-1] == ["--extract-only", "--format", "json", "-o"], rest
    assert rest[-1].endswith(f"/out/{top}.extracted.spice"), rest
    assert call["request"] is None, call
r = json.load(open(f"{rec}/record.json"))
assert r["mode"] == "extract", r
assert r["layout_sha256"] == hashlib.sha256(open(stream, "rb").read()).hexdigest(), r
PY
  }
  want "extract: each call carries the manifest's single-top arguments, and the record pins that stream" \
    extract_contract
fi

echo "case 7: single-top argument generation fails"
# A failing helper. It is imported as well as run (the column probe the generator
# imports uses it), so it fails only as a script, the way the real module would.
cat > "${TREE}/layout/pex/extraction_args.py" <<'PY'
import sys
from pathlib import Path

if __name__ == "__main__":
    if sys.argv[1] == "options":
        print("--deck")
        sys.exit(19)
    assert sys.argv[1:] == ["layout"]
    print(Path(__file__).parent.parent / "aib_io_column.gds")
PY
for mode in extract probe delta; do
  run_pex "${mode}"
  check "${mode}: returns the options helper's error" "${rc}" "19"
  want "${mode}: no klt invocation" test ! -e "${TMP}/calls.jsonl"
  check "${mode}: no record directory was written" "${#records[@]}" "0"
done

echo "case 8: link argument generation fails"
# A helper whose `link` verb fails after a partial list, as a producer can; its
# other verbs answer, so the pin legs that come ahead of the link legs in `all`
# run first. It is imported as well as run, so, as in case 7, only the script fails.
cat > "${TREE}/layout/pex/extraction_args.py" <<'PY'
import sys
from pathlib import Path

if __name__ == "__main__":
    assert sys.argv[1] in ("layout", "options", "link"), sys.argv
    if sys.argv[1] == "link":
        print("--deck")
        sys.exit(19)
    if sys.argv[1] == "options":
        print("--top\n" + sys.argv[2])
    else:
        print(Path(__file__).parent.parent / "aib_io_column.gds")
PY
# shellcheck disable=SC2317  # invoked indirectly, through want() below
pin_legs_alone() { python3 -I - "${TMP}/calls.jsonl" "${TREE}" "$1" "$2" <<'PY'
import json, os, sys
calls_path, tree, mode, legset = sys.argv[1:5]
ex = json.load(open(f"{tree}/layout/pex/benches/extraction.json"))
# What reached klt pex: the pin legs of `all` alone, each once, in the runner's order.
want = [t for t, s in ex["tops"].items() if s["rows"]] if legset == "all" else []
calls = [json.loads(ln) for ln in open(calls_path) if ln.strip()] if os.path.isfile(calls_path) else []
got = []
for call in calls:
    a = call["argv"]
    tops = [v for k, v in enumerate(a) if k and a[k - 1] == "--top"]
    if len(tops) != 1:
        sys.exit(f"a link leg reached klt pex: {' '.join(a[a.index('pex') + 1:])}")
    got.append(tops[0])
if got != want:
    sys.exit(f"klt pex ran on {got}, expected {want}")
PY
}
for legset in links column all; do
  for mode in probe delta; do
    ctx="${mode} ${legset}"
    run_pex "${mode}" "${legset}"
    check "${ctx}: returns the link helper's error" "${rc}" "19"
    check "${ctx}: no record directory was written" "${#records[@]}" "0"
    want "${ctx}: klt pex ran for the pin legs alone, none for a link leg" pin_legs_alone "${mode}" "${legset}"
  done
done

# --- 11. a refused delta leg: no record, the tree kept under PEX_WORK, resumed -------------
echo "case 11: a delta leg the fleet refused"
cp "${REPO}/layout/pex/extraction_args.py" "${TREE}/layout/pex/extraction_args.py"
UNFINISHED='{"status":"error","unfinished":[{"testbench":"t","side":"schematic"}],"delta":[{"status":"error"}]}'
KEEP="${TMP}/kept"
SCRATCH="${TMP}/scratch"
mkdir -p "${SCRATCH}"
rm -rf "${TREE}/layout/pex/records" "${KEEP}"
# The pin legs in the manifest's order: the runner's order for `pins`.
mapfile -t PINS < <(python3 -I -c 'import json,sys;d=json.load(open(sys.argv[1]));print("\n".join(t for t,s in d["tops"].items() if s["rows"]))' "${TREE}/layout/pex/benches/extraction.json")
FIRST_PIN="${PINS[0]}"

# run_delta LOST LEGSET ENV...: `delta LEGSET` with the stub answering a lost leg
# (every leg for LOST=all, the named leg alone otherwise) when LOST is non-empty and a
# complete one otherwise, under the ENV assignments given.
run_delta() {
  rm -rf "${TREE}/layout/pex/records"
  rm -f "${TMP}/calls.jsonl"
  rc=0
  env STUB_CALLS="${TMP}/calls.jsonl" STUB_LOST="$1" STUB_REFUSAL="${UNFINISHED}" \
    STUB_REPORT="${PASS_REPORT}" STUB_RC=0 "${@:3}" \
    "${TREE}/layout/pex/run_pex.sh" delta "$2" > "${TMP}/stdout" 2> "${TMP}/stderr" || rc=$?
  records=("${TREE}/layout/pex/records"/*/)
}
# shellcheck disable=SC2317  # invoked indirectly, through check/want below
calls_brief() { python3 -I - "${TMP}/calls.jsonl" <<'PY'
import json, sys
for ln in open(sys.argv[1]):
    if ln.strip():
        c = json.loads(ln)
        print(c["outdir"].rsplit("/", 1)[-1],
              "resume" if "--resume" in c["argv"] else "no-resume",
              "kept-dir" if c["retained"] else "new-dir")
PY
}

# A pin leg, one --top: refused on a kept tree, then resumed by the printed command.
run_delta "${FIRST_PIN}" pins "PEX_WORK=${KEEP}"
check "a kept tree, pin leg: exit code is 7" "${rc}" "7"
check "a kept tree, pin leg: no record directory was written" "${#records[@]}" "0"
want "a kept tree, pin leg: the refusal names the lost leg" grep -q "${FIRST_PIN} lost shards" "${TMP}/stderr"
want "a kept tree, pin leg: the refusal names the resume command" \
  grep -q "resume with: PEX_WORK=${KEEP} layout/pex/run_pex.sh delta pins" "${TMP}/stderr"
want "a kept tree, pin leg: the leg directory is kept" test -f "${KEEP}/out/${FIRST_PIN}/batch-shards.json"
want "a kept tree, pin leg: klt's stderr is passed on" grep -q "stderr names the --resume rerun" "${TMP}/stderr"
check "a kept tree, pin leg: the first leg ran alone, with --resume, into a fresh kept tree" \
  "$(calls_brief)" "${FIRST_PIN} resume new-dir"

# The same command on the kept tree: every pin leg runs, the refused one into the leg
# directory it kept, and the record is written.
run_delta "" pins "PEX_WORK=${KEEP}"
check "resumed: exit code is 0" "${rc}" "0"
check "resumed: exactly one record directory was written" "${#records[@]}" "1"
if (( ${#records[@]} == 1 )); then
  REC="${records[0]}"
  want "resumed: each klt pex call and the record match the in-place contract" \
    leg_contract delta pins
fi
# shellcheck disable=SC2317  # invoked indirectly, through want() below
resumed_into_kept_tree() { python3 -I - "${TMP}/calls.jsonl" "${KEEP}" "${PINS[@]}" <<'PY'
import json, sys
calls = [json.loads(ln) for ln in open(sys.argv[1]) if ln.strip()]
keep, pins = sys.argv[2], sys.argv[3:]
assert [c["outdir"] for c in calls] == [f"{keep}/out/{p}" for p in pins], calls
assert [c["retained"] for c in calls] == [True] + [False] * (len(pins) - 1), calls
assert all(c["argv"].count("--resume") == 1 for c in calls), calls
PY
}
want "resumed: the refused leg resumed in its kept leg directory, the rest ran fresh, all with --resume" \
  resumed_into_kept_tree

# A link leg, four --top: klt refuses --resume there, so the call carries none and the
# refusal says the leg starts over rather than printing a resume command.
run_delta channel_eye links "PEX_WORK=${KEEP}"
check "a kept tree, link leg: exit code is 7" "${rc}" "7"
check "a kept tree, link leg: no record directory was written" "${#records[@]}" "0"
want "a kept tree, link leg: the refusal names the lost leg" grep -q "channel_eye lost shards" "${TMP}/stderr"
want "a kept tree, link leg: the refusal says klt refuses --resume with two or more --top" \
  grep -q "klt refuses --resume with two or more --top" "${TMP}/stderr"
want "a kept tree, link leg: no resume command is printed" \
  test "$(grep -c "resume with:" "${TMP}/stderr")" -eq 0
link_dir="$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["outdir"])' "${TMP}/calls.jsonl")"
want "a kept tree, link leg: the leg directory is kept" test -f "${link_dir}/batch-shards.json"
want "a kept tree, link leg: the refusal names the kept leg directory" grep -Fq "${link_dir}" "${TMP}/stderr"
check "a kept tree, link leg: the first family ran alone, without --resume" \
  "$(calls_brief)" "channel_eye no-resume new-dir"

# Without PEX_WORK the scratch tree goes with the refusal, as before.
run_delta "${FIRST_PIN}" pins "TMPDIR=${SCRATCH}" "PEX_WORK="
check "a scratch tree: exit code is 7" "${rc}" "7"
check "a scratch tree: no record directory was written" "${#records[@]}" "0"
want "a scratch tree: the refusal says to set PEX_WORK" grep -q "set PEX_WORK to keep it" "${TMP}/stderr"
check "a scratch tree: the scratch tree is removed" "$(find "${SCRATCH}" -mindepth 1 -print -quit)" ""

# Reuse the refused links tree for a successful pins campaign. A stable pin
# outdir may also contain simulator logs left over from its previous owner.
mkdir -p "${KEEP}/out/${FIRST_PIN}/schematic"
echo 'old log' > "${KEEP}/out/${FIRST_PIN}/schematic/ngspice.log"
run_delta "" pins "PEX_WORK=${KEEP}"
check "pins after refused links: exit code is 0" "${rc}" "0"
check "pins after refused links: exactly one record" "${#records[@]}" "1"
if (( ${#records[@]} == 1 )); then
  REC="${records[0]}"
  want "pins after refused links: only this run's reports, inputs and request hashes" leg_contract delta pins
  foreign=("${REC}"/*channel_eye* "${REC}"/*.ngspice.log)
  check "pins after refused links: no old stderr, exit or simulator log" "${#foreign[@]}" "0"
fi

# A top-level capacity refusal may leave only generic row errors. A timeout
# may instead appear on just one row after a measured row in the same report.
capacity='{"status":"error","unfinished":[],"backend_failure":{"side":"extracted","code":"batch_no_capacity"},"delta":[{"status":"error"},{"status":"error"}]}'
timeout='{"status":"error","unfinished":[],"backend_failure":null,"delta":[{"status":"pass"},{"status":"error","error":{"side":"schematic","code":"batch_job_timeout"}}]}'
for code in batch_no_capacity batch_job_timeout; do
  report="${capacity}"
  [[ "${code}" != batch_job_timeout ]] || report="${timeout}"
  run_delta channel_eye links "PEX_WORK=${KEEP}" "STUB_REFUSAL=${report}"
  check "${code}: exit code is 7" "${rc}" "7"
  check "${code}: no record" "${#records[@]}" "0"
  check "${code}: stopped at first leg" "$(wc -l < "${TMP}/calls.jsonl")" "1"
  want "${code}: diagnostic names the leg and cause" grep -Fq "channel_eye ${code}" "${TMP}/stderr"
done

# A completed run with an out-of-limit reading or a measurement error still
# belongs in the record with its original grade and klt exit.
measurement_error='{"status":"error","unfinished":[],"backend_failure":null,"delta":[{"status":"error","error":{"side":"extracted","code":"missing_include"}},{"status":"error","error":{"side":"schematic","message":"measurement unavailable"}}]}'
for grade in fail error; do
  report="${LIMIT_FAIL}" result_exit=3
  if [[ "${grade}" == error ]]; then report="${measurement_error}" result_exit=4; fi
  run_delta "" column "STUB_REPORT=${report}" "STUB_RC=${result_exit}"
  check "measured ${grade}: recorded" "${rc} ${#records[@]}" "0 1"
  if (( ${#records[@]} == 1 )); then
    check "measured ${grade}: klt exit preserved" "$(cat "${records[0]}/column_skew.pex.exit")" "${result_exit}"
    check "measured ${grade}: summary grade preserved" \
      "$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["summary"]["column_skew.pex.report.json"]["status"])' "${records[0]}/record.json")" "${grade}"
  fi
done

# Hold one successful links run on clock_path while a second tries to start
# in the same kept tree. Force a common timestamp to exercise publication
# from independent work trees in the second overlap.
cat > "${TMP}/bin/date" <<'DATE'
#!/usr/bin/env bash
echo 20260101T000000Z
DATE
chmod +x "${TMP}/bin/date"
pause_links() {
  rm -rf "${TREE}/layout/pex/records" "${TMP}/pause"
  mkdir "${TMP}/pause"
  STUB_CALLS="${TMP}/first.jsonl" STUB_REPORT="${PASS_REPORT}" STUB_RC=0 \
    STUB_PAUSE="${TMP}/pause" PEX_WORK="${KEEP}" "${TREE}/layout/pex/run_pex.sh" delta links \
    > "${TMP}/first.stdout" 2> "${TMP}/first.stderr" &
  first_pid=$!
  for ((i=0; i<200; i++)); do
    [[ -f "${TMP}/pause/ready" ]] && return
    kill -0 "${first_pid}" 2>/dev/null || break
    sleep 0.05
  done
  fail "timed out waiting for the first run to reach clock_path"
}
finish_links() {
  touch "${TMP}/pause/release"
  first_rc=0
  wait "${first_pid}" || first_rc=$?
}

pause_links
second_rc=0
STUB_LOST=channel_eye STUB_REFUSAL="${UNFINISHED}" STUB_CALLS="${TMP}/second.jsonl" \
  PEX_WORK="${KEEP}" "${TREE}/layout/pex/run_pex.sh" delta links > "${TMP}/second.stdout" 2> "${TMP}/second.stderr" || second_rc=$?
finish_links
check "overlap: second writer refused, first writer completed" "${second_rc} ${first_rc}" "4 0"
want "overlap: second writer never launched klt" test ! -e "${TMP}/second.jsonl"
want "overlap: second writer reported the work directory lock" grep -Fq "lock PEX_WORK" "${TMP}/second.stderr"
REC="${TREE}/layout/pex/records/20260101T000000Z"
for leg in channel_eye clock_path; do
  want "overlap: first run's completed ${leg} report" \
    python3 -I -c 'import json,sys; assert json.load(open(sys.argv[1])) == json.loads(sys.argv[2])' "${REC}/${leg}.pex.report.json" "${PASS_REPORT}"
done

pause_links
second_rc=0
STUB_CALLS="${TMP}/second.jsonl" STUB_REPORT="${LIMIT_FAIL}" STUB_RC=3 \
  PEX_WORK="${TMP}/other" "${TREE}/layout/pex/run_pex.sh" delta column > "${TMP}/second.stdout" 2> "${TMP}/second.stderr" || second_rc=$?
finish_links
check "same timestamp, different trees: first publisher owns record" "${second_rc} ${first_rc}" "0 4"
want "timestamp collision: first publisher's report is intact" \
  python3 -I -c 'import json,sys; assert json.load(open(sys.argv[1])) == json.loads(sys.argv[2])' "${REC}/column_skew.pex.report.json" "${LIMIT_FAIL}"
want "timestamp collision: losing run names the existing record" grep -Fq "already exists" "${TMP}/first.stderr"
foreign=("${REC}"/*/ "${REC}"/*channel_eye* "${REC}"/*clock_path*)
check "timestamp collision: no nested or mixed records" "${#foreign[@]}" "0"
rm "${TMP}/bin/date"

# --- 9. a leg the generator adds joins its leg set and `all` ---------------------------
echo "case 9: a link family added to the generator"
# The committed generator with one more LINKS entry -- the clock-path family under a
# second name -- regenerated in the throwaway tree: the manifest, the request and the
# bench are the generator's own, so the runner's staleness check passes on them as it
# would after a real addition. Nothing in run_pex.sh names the leg.
EXTRA=clock_path_again
cp "${REPO}/layout/pex/extraction_args.py" "${TREE}/layout/pex/extraction_args.py"
mv "${TREE}/layout/pex/gen_pex_benches.py" "${TREE}/layout/pex/gen_pex_benches_committed.py"
cat > "${TREE}/layout/pex/gen_pex_benches.py" <<PY
import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "gen_pex_benches_committed", Path(__file__).with_name("gen_pex_benches_committed.py"))
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
g.LINKS["${EXTRA}"] = g.LINKS["clock_path"]
sys.exit(g.main())
PY
want "the generator writes the added family" python3 -I "${TREE}/layout/pex/gen_pex_benches.py"
# shellcheck disable=SC2317  # invoked indirectly, through want() below
manifest_lists_extra() { python3 -I - "${REPO}/layout/pex/benches/extraction.json" \
    "${TREE}/layout/pex/benches/extraction.json" "${EXTRA}" <<'PY'
import json, sys
committed, regenerated, extra = sys.argv[1:4]
# The expected order is the committed manifest's own, whatever families the generator
# holds by now, with the added one where a new LINKS entry lands: after the others,
# ahead of the column leg. No family is listed here, so adding one needs no edit.
before = list(json.load(open(committed))["links"])
assert extra not in before, before
at = before.index("column_skew")
links = list(json.load(open(regenerated))["links"])
assert links == before[:at] + [extra] + before[at:], (links, before)
PY
}
want "the manifest lists it among the link legs, ahead of the column leg" manifest_lists_extra
for mode in delta probe; do
  for legset in pins links column all; do
    ctx="${mode} ${legset}"
    run_pex "${mode}" "${legset}"
    check "${ctx}: exit code is 0" "${rc}" "0"
    check "${ctx}: exactly one record directory was written" "${#records[@]}" "1"
    (( ${#records[@]} == 1 )) || continue
    REC="${records[0]}"
    # leg_contract takes its legs from the manifest: the added family in manifest order
    # under `links` and `all`, every call and the record as cases 4 and 5 pin them.
    want "${ctx}: each klt pex call and the record match the manifest's legs" \
      leg_contract "${mode}" "${legset}"
    case "${legset}" in
      links|all) want "${ctx}: the added family ran and is archived" \
                   test -f "${REC}/request_link_${EXTRA}.json" ;;
      *)         want "${ctx}: the added family stayed out" \
                   test ! -e "${REC}/request_link_${EXTRA}.json" ;;
    esac
  done
done

# --- 10. a leg list that cannot be taken from the manifest stops the run ---------------
echo "case 10: the manifest's leg lists cannot be read"
# What the runner reads after its staleness check, broken behind a generator that
# calls it fresh and an argument helper that answers without the manifest -- so the
# only thing standing between the manifest and `klt pex` is the runner's own reader.
: > "${TREE}/layout/pex/gen_pex_benches.py"
cat > "${TREE}/layout/pex/extraction_args.py" <<'PY'
import sys
from pathlib import Path

if __name__ == "__main__":
    assert sys.argv[1] in ("layout", "options", "link"), sys.argv
    if sys.argv[1] == "layout":
        print(Path(__file__).parent.parent / "aib_io_column.gds")
    else:
        print("--top\n" + sys.argv[2])
PY
# The committed manifest with the entry at one key path deleted.
manifest_without() { python3 -I - "${REPO}/layout/pex/benches/extraction.json" \
    "${TREE}/layout/pex/benches/extraction.json" "$@" <<'PY'
import json, sys
ex = json.load(open(sys.argv[1]))
node = ex
for key in sys.argv[3:-1]:
    node = node[key]
del node[sys.argv[-1]]
open(sys.argv[2], "w").write(json.dumps(ex, indent=2) + "\n")
PY
}
# No `tops`: the reader fails. Unchecked, it handed back an empty list: `extract`
# left a record of no extraction at all behind, and `probe` and `delta` went on to
# run the legs the runner listed itself.
manifest_without tops
for args in "extract" "probe" "delta" "delta all"; do
  # shellcheck disable=SC2086  # a mode and its leg set, two words
  run_pex ${args}
  check "${args}: returns the manifest reader's error" "${rc}" "1"
  want "${args}: no klt invocation" test ! -e "${TMP}/calls.jsonl"
  check "${args}: no record directory was written" "${#records[@]}" "0"
done
# No column leg, the one leg run_pex.sh still names: refused outright, never run as
# a pin leg under `column` or left out of `all`.
manifest_without links column_skew
for args in "extract" "probe" "delta links" "delta column" "delta all"; do
  # shellcheck disable=SC2086  # a mode and its leg set, two words
  run_pex ${args}
  check "${args}: refused with exit 4" "${rc}" "4"
  want "${args}: the refusal names the missing column leg" grep -q "column_skew" "${TMP}/stderr"
  want "${args}: no klt invocation" test ! -e "${TMP}/calls.jsonl"
  check "${args}: no record directory was written" "${#records[@]}" "0"
done

echo
if [[ "${FAILED}" -eq 0 ]]; then echo "test_run_pex.sh: OK"; else echo "test_run_pex.sh: FAILED" >&2; fi
exit "${FAILED}"
