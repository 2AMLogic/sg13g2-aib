#!/usr/bin/env bash
# run_pex.sh -- the `klt pex` runs for T1 item 7 (post-layout verification, analog).
#
#   layout/pex/run_pex.sh extract        extraction only, all four drawn cells, local
#                                        (`klt pex --extract-only`: no measurement leg)
#   layout/pex/run_pex.sh probe          the one-corner local runs: the reproduction of the
#                                        two tool defects that blocked the delta legs (pins),
#                                        and the link legs before a submit
#   layout/pex/run_pex.sh delta          the PVT-FULL delta campaign on the batch fleet
#                                        (records/20261210T210852Z is the pin-leg campaign)
#
# `probe` and `delta` name their legs with a second argument:
#   pins    the dc-static pin legs, one extracted --top each (the default)
#   links   the link families (channel-eye, clock-path): every drawn cell in one
#           multi-top run, `--top` being repeatable since klt 0.10.0
#   column  the T-15 column-skew leg (#541): the 24 drawn slots of the I/O column on
#           their composed rails, every drawn cell in one multi-top run, the feed and the
#           switching pattern set by the request's analysis steps
#   all     all three sets, in that order
# Each mode writes ONE append-only record under layout/pex/records/<UTC>/ and refuses
# to overwrite an existing one. `extract` and `probe` are single-unit local runs (one
# extraction each, and for `probe` one corner), which is what the host rules allow to
# stay off the fleet; `delta` is a 45-corner request per leg and is submitted with
# `--backend batch --wait-for-capacity 600`, never a local loop. `delta` hands `klt pex`
# the committed request in place, so a report's inputs are repo-scoped and the grader
# can re-hash them; only `probe`, which rewrites the request, stages a copy.
#
# A `delta` leg the fleet refused -- a shard submitted but never launched
# (`batch_no_capacity`), or lost to a job that failed, timed out or was interrupted --
# is not a reading of the design, so no record is written for it (README: "a record is
# committed only complete"). The run stops at that leg with exit 7, after klt's own
# per-shard capacity wait, and keeps what did run when PEX_WORK names the work tree
# (created if missing, left in place on every exit; unset, a scratch directory removed
# on exit as before). The pin legs, one --top each, run with `--resume`: on a fresh
# directory it is a no-op, and on a kept one it re-attaches to the shards that finished
# and re-dispatches only the lost ones, so a refused campaign resumes with the same
# command instead of restarting. klt refuses `--resume` with two or more --top
# (`pex_multi_top_unsupported`), so the link and column legs run without it and start
# over; a kept tree there holds their shard maps for `klt sim --attach` (#591).
#
# Everything the run needs beyond this file is generated: the benches, DUTs and
# requests by layout/pex/gen_pex_benches.py, and the extraction arguments (layout,
# deck, label layers, per-top pin lists) by the same script into
# benches/extraction.json -- so this script and the committed record cannot disagree
# about what was run. Which pin and link legs there are is read from that manifest
# too, so a leg the generator adds is in its leg set and in `all` with no list to
# edit here. The generator is checked for staleness before anything runs.
# The extraction arguments reach `klt pex` through layout/pex/extraction_args.py, the
# one translation of that manifest -- a single top's and a multi-top link leg's
# alike -- which the two local probes import as well.
#
# Needs PDK_ROOT (see sim/README.md) and uvx. The grader is the pin in
# signoff/KLT_VERSION, never the host klt.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${HERE}/../.." && pwd)"
MODE="${1:?usage: run_pex.sh extract|probe|delta [pins|links|column|all]}"
case "${MODE}" in extract|probe|delta) ;; *) echo "run_pex.sh: unknown mode '${MODE}'" >&2; exit 2 ;; esac
LEGSET="${2:-pins}"
case "${LEGSET}" in pins|links|column|all) ;; *) echo "run_pex.sh: unknown leg set '${LEGSET}' (pins, links, column or all)" >&2; exit 2 ;; esac
if [[ "${MODE}" == "extract" && "$#" -ge 2 ]]; then
  echo "run_pex.sh: extract takes no leg set" >&2; exit 2; fi

# shellcheck source=/dev/null
source "${ROOT}/sim/harness/env.sh"
[[ -n "${PDK_ROOT:-}" ]] || { echo "run_pex.sh: no PDK_ROOT" >&2; exit 2; }

KLT_VERSION="$(cat "${ROOT}/signoff/KLT_VERSION")"
K=(uvx --from "klayout-tools==${KLT_VERSION}" klt)
EX="${HERE}/benches/extraction.json"

python3 -I "${HERE}/gen_pex_benches.py" --check >/dev/null || {
  echo "run_pex.sh: generated benches are stale; run gen_pex_benches.py first" >&2; exit 4; }

jqf() { python3 -I -c "import json,sys;print(${2})" <<<"$(cat "${1}")"; }
json() { python3 -I -c 'import json,sys;d=json.load(sys.stdin);exec(sys.argv[1])' "${1}" <"${EX}"; }

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="${HERE}/records/${STAMP}"
[[ -e "${DEST}" ]] && { echo "run_pex.sh: record ${DEST} already exists" >&2; exit 4; }

# Each run has fresh reports, requests and logs. Only the pin legs' klt outdirs
# are reused for --resume. Hold the directory lock until record publication.
if [[ -n "${PEX_WORK:-}" ]]; then
  mkdir -p "${PEX_WORK}"
  exec 9<"${PEX_WORK}"
  flock -n 9 || { echo "run_pex.sh: cannot lock PEX_WORK=${PEX_WORK} for this run" >&2; exit 4; }
  WORK="$(mktemp -d "${PEX_WORK}/run.XXXXXXXX")"
  echo "run_pex.sh: keeping this run in ${WORK}"
else
  WORK="$(mktemp -d)"
fi
STAGE=
cleanup() {
  if [[ -n "${STAGE}" ]]; then rm -rf -- "${STAGE}"; fi
  if [[ -z "${PEX_WORK:-}" ]]; then rm -rf -- "${WORK}"; fi
}
trap cleanup EXIT

LAYOUT="$(python3 -I "${HERE}/extraction_args.py" layout)"
# manifest_names ARRAY EXPR: the names EXPR -- Python, over the manifest `d` -- yields,
# in its order, into ARRAY. A standalone command lets errexit catch a failed reader
# before mapfile reads any partial output: nothing is launched on a list that was not
# read whole.
manifest_names() {
  json "for name in ${2}: print(name)" > "${WORK}/names"
  mapfile -t "$1" < "${WORK}/names"
}
manifest_names TOPS 'd["tops"]'

echo "run_pex.sh: mode=${MODE} klt=${KLT_VERSION} record=${DEST#"${ROOT}/"}"
mkdir -p "${WORK}/out"

# --- extraction arguments shared by every mode -------------------------------
# From extraction_args.py, one argument per line after the stream:
#   options <top>   --deck, --pdk, --top, one --label-layer per role, --pins in
#                   the manifest's order, --tie-declared-pins, --rename-declared-pins
#   link <leg>      --deck, --pdk, one --label-layer per role, the leg's one --pins
#                   set, --rename-declared-pins, then one --top per drawn cell
# A link leg extracts every drawn cell in one run behind the one --pins set
# gen_pex_benches.py orders for all of them. --tie-declared-pins is single-top by
# construction and refused with two or more --top; it tied nothing on the pin legs
# (no report there carries `pin_ties`) and the two unit cells' extractions are
# byte-identical without it, which test_pex_benches.py checks against the pin-leg
# record.
# A standalone command lets errexit catch a failure before mapfile reads any partial output.
load_args() {
  python3 -I "${HERE}/extraction_args.py" "$1" "$2" > "${WORK}/options"
  mapfile -t args < "${WORK}/options"
}

# --- the legs -----------------------------------------------------------------
# Membership and order are the manifest's (gen_pex_benches.py writes one `tops` row
# per drawn cell and one `links` row per multi-top leg):
#   a pin leg     every drawn cell with spec rows. aib_io_rx_clk has none: it is
#                 extracted by `extract` and inside the multi-top legs, never alone
#   a link leg    every `links` entry, extracted in one multi-top run: the families
#                 and the column leg alike
# Only the column leg is named here, because it keeps a leg set of its own; the
# families are every other link leg.
manifest_names PIN_LEGS '(top for top, spec in d["tops"].items() if spec["rows"])'
manifest_names LINK_LEGS 'd["links"]'
COLUMN_LEG=column_skew
is_link() { local leg; for leg in "${LINK_LEGS[@]}"; do [[ "${leg}" == "$1" ]] && return 0; done; return 1; }
# A column leg the manifest does not list was renamed or dropped by the generator:
# under its new name it would run as a family, and `column` would run a pin leg
# that does not exist.
is_link "${COLUMN_LEG}" || {
  echo "run_pex.sh: benches/extraction.json lists no '${COLUMN_LEG}' link leg" >&2; exit 4; }
FAMILY_LEGS=()
for leg in "${LINK_LEGS[@]}"; do [[ "${leg}" == "${COLUMN_LEG}" ]] || FAMILY_LEGS+=("${leg}"); done
LEGS=()
case "${LEGSET}" in
  pins)   LEGS=("${PIN_LEGS[@]}") ;;
  links)  LEGS=("${FAMILY_LEGS[@]}") ;;
  column) LEGS=("${COLUMN_LEG}") ;;
  all)    LEGS=("${PIN_LEGS[@]}" "${FAMILY_LEGS[@]}" "${COLUMN_LEG}") ;;
esac
leg_request() { if is_link "$1"; then echo "${HERE}/benches/request_link_$1.json"; else echo "${HERE}/benches/request_dc_static_$1.json"; fi; }
leg_bench() { if is_link "$1"; then echo "tb_link_$1.cir link.dut.spice"; else echo "tb_dc_static_$1.cir $1.dut.spice"; fi; }
leg_stage() { local f; for f in $(leg_bench "$1"); do echo "${HERE}/benches/${f}"; done; }
leg_variants() { if [[ "${MODE}" == "probe" ]] && ! is_link "$1"; then echo "named envbackend"; else echo "named"; fi; }
leg_tag() { local tag="$1"; [[ "${MODE}" == "probe" ]] && tag="$1.$2"; echo "${tag}"; }

# Print the reason a delta leg could not run. klt can report it on the
# extracted backend or on an individual row even when its shard map is empty.
fleet_refusal() {
  python3 -I - "$1" <<'PYTHON'
import json, sys

def diagnostics(report):
    yield report.get("backend_failure")
    for row in report["delta"]:
        yield row.get("error")

with open(sys.argv[1]) as f:
    report = json.load(f)
if report.get("unfinished"):
    print("lost shards")
else:
    for diagnostic in diagnostics(report):
        code = (diagnostic or {}).get("code") or ""
        if code.startswith("batch_") or code in {"lost_shard", "orphaned"}:
            print(code)
            break
PYTHON
}

status=0
case "${MODE}" in
extract)
  # One extraction per drawn cell, no measurement leg: `--extract-only` reports
  # extraction/body_bias/provenance and nothing else, and exits 4 (`not_checked`)
  # by contract because it graded nothing. That is a result, not a failure.
  for top in "${TOPS[@]}"; do
    echo "  extract-only ${top}"
    load_args options "${top}"
    "${K[@]}" pex "${LAYOUT}" "${args[@]}" --extract-only --format json \
      -o "${WORK}/out/${top}.extracted.spice" \
      > "${WORK}/out/${top}.extract.report.json" 2> "${WORK}/out/${top}.extract.stderr" || status=$?
    # Only klt's own result exits (0, 3, 4) are recordable here too; anything
    # else -- a tool or usage error, e.g. argparse's 2 for a rejected flag --
    # stops the run before any record is written.
    [[ ${status} -eq 0 || ${status} -eq 3 || ${status} -eq 4 ]] || { echo "run_pex.sh: ${top} extraction failed (exit ${status})" >&2
                               cat "${WORK}/out/${top}.extract.stderr" >&2; exit 6; }
    status=0
  done
  ;;
probe|delta)
  # The delta legs. `probe` narrows the committed request to one corner and keeps
  # it local, staging the rewritten copy; `delta` runs the committed request in
  # place, its 45-corner grid on the batch fleet.
  # `probe` runs each leg twice, which is what makes the record a reproduction of
  # both defects rather than just a failed run:
  #   named       the request as committed, with its `backend` field kept (narrowed
  #               to `local` for one corner). Gets a correct deck, so the schematic
  #               leg produces real values and the run reaches -- and reproduces --
  #               defect 2, the one that actually blocks this item.
  #   envbackend  the same request with the `backend` field deleted, so the backend
  #               is resolved from $KLT_SIM_BACKEND instead. Reproduces defect 1:
  #               `options.osdi_preload` is dropped from the decks even though the
  #               run still executes on the local ngspice, and both legs die with
  #               "Unknown model type psp103va".
  # `delta` only ever runs `named`: every committed request states its backend, so
  # defect 1 does not bite the campaign and there is no workaround to carry.
  for leg in "${LEGS[@]}"; do
    # A link leg has no `envbackend` variant: that one exists to reproduce
    # defect 1, and its reproduction is the pin legs' committed record.
    for variant in $(leg_variants "${leg}"); do
      tag="$(leg_tag "${leg}" "${variant}")"
      req="$(leg_request "${leg}")"
      if [[ "${MODE}" == "delta" ]]; then
        # The committed request in place, unmodified, for every leg: `delta` changes
        # no request field. The report then names repo-scoped inputs -- the request,
        # and the bench and DUT beside it in benches/ -- that the grader can re-hash;
        # a staged copy under a temporary directory it can only call unverifiable
        # (signoff/README.md, item 7).
        run_req="${req}"
        sha256sum "${req}" | cut -d' ' -f1 > "${WORK}/request_${tag}.json.sha256"
      else
        # `probe` rewrites the request, so it stages that copy with the bench and
        # DUT beside it: the request's `netlist` and the bench's `.include` are
        # relative paths.
        run_req="${WORK}/request_${tag}.json"
        python3 -I - "${req}" "${run_req}" "${variant}" <<'PY'
import hashlib, json, sys
src, dst, variant = sys.argv[1:4]
r = json.loads(open(src).read())
# The reproduction is one corner, local: both defects are failures to load a
# netlist, so they are corner-independent -- 45 of them would say exactly
# what one says, at 45 times the cost and on fleet capacity other sweeps need.
# The typical corner is `tt` for the dc-static requests and `mos_tt` for the
# link families', every supply at its nominal 1.200 V.
r["corners"]["process"] = [c for c in r["corners"]["process"] if c["name"].endswith("tt")]
r["corners"]["supply_v"] = {k: [1.2] for k in r["corners"]["supply_v"]}
r["corners"]["temperature_c"] = [27]
r["backend"] = "local"
r.pop("batch", None)
r["options"]["keep_artifacts"] = True   # the ngspice log is the evidence
if variant == "envbackend":
    r.pop("backend", None)
    r.pop("batch", None)
text = json.dumps(r, indent=2) + "\n"
open(dst, "w").write(text)
open(dst + ".sha256", "w").write(hashlib.sha256(text.encode()).hexdigest() + "\n")
PY
        # shellcheck disable=SC2046
        cp $(leg_stage "${leg}") "${WORK}/"
      fi
      echo "  delta ${tag} (${MODE})"
      if is_link "${leg}"; then load_args link "${leg}"; else load_args options "${leg}"; fi
      backend=()
      # `--resume` re-attaches to the shards a kept leg directory records and
      # re-dispatches only the lost ones. klt refuses it with two or more --top
      # (`pex_multi_top_unsupported`: a sharded leg's resume fingerprint hashes the
      # testbench body, not the extracted netlist, so it cannot tell one --top list's
      # shards from another's), so the link and column legs run without it; on a
      # fresh pin-leg directory it is a no-op.
      [[ "${MODE}" == "delta" ]] && backend=(--backend batch --wait-for-capacity 600 --max-units-per-job 3)
      outdir="${WORK}/out/${tag}"
      if [[ "${MODE}" == "delta" ]] && ! is_link "${leg}"; then
        backend+=(--resume)
        outdir="${PEX_WORK:-${WORK}}/out/${tag}"
        mkdir -p "${outdir}"
      fi
      "${K[@]}" pex "${LAYOUT}" "${run_req}" "${args[@]}" "${backend[@]}" \
        --format json --outdir "${outdir}" -o "${outdir}/extracted.spice" \
        > "${WORK}/out/${tag}.pex.report.json" 2> "${WORK}/out/${tag}.pex.stderr" || status=$?
      # klt pex's result exits cover both measured failures and backend errors.
      [[ ${status} -eq 0 || ${status} -eq 3 || ${status} -eq 4 ]] || { echo "run_pex.sh: ${tag} pex failed (exit ${status})" >&2
                                 cat "${WORK}/out/${tag}.pex.stderr" >&2; exit 6; }
      echo "${status}" > "${WORK}/out/${tag}.pex.exit"
      status=0
      if [[ "${MODE}" == "delta" ]]; then
        refusal="$(fleet_refusal "${WORK}/out/${tag}.pex.report.json")" || {
          echo "run_pex.sh: unreadable ${tag} delta report; no record written" >&2; exit 6; }
        if [[ -n "${refusal}" ]]; then
          echo "run_pex.sh: ${tag} ${refusal} (fleet refusal): no record written" >&2
          if [[ -z "${PEX_WORK:-}" ]]; then
            echo "  the scratch work tree is removed; set PEX_WORK to keep it" >&2
          elif is_link "${leg}"; then
            echo "  leg directory kept at ${outdir}; klt refuses --resume with two or more --top, so this leg starts over" >&2
          else
            printf '  resume with: PEX_WORK=%q %q %q %q\n' "${PEX_WORK}" "${0#"${ROOT}/"}" "${MODE}" "${LEGSET}" >&2
          fi
          cat "${WORK}/out/${tag}.pex.stderr" >&2
          exit 7
        fi
      fi
    done
  done
  ;;
esac

# --- write the record --------------------------------------------------------
# Assemble only the expected artifacts in a private directory on the record
# filesystem. A failed or concurrent run never cleans up another run's record.
mkdir -p "${HERE}/records"
STAGE="$(mktemp -d "${HERE}/records/.pex.XXXXXXXX")"
REC="${STAGE}/record"
mkdir "${REC}"
collect_report() {
  local prefix="${WORK}/out/$1"
  [[ -s "${prefix}.report.json" ]] || { echo "run_pex.sh: empty report $1.report.json; no record written" >&2; exit 6; }
  cp "${prefix}.report.json" "${REC}/"
  if [[ -s "${prefix}.stderr" ]]; then cp "${prefix}.stderr" "${REC}/"; fi
}

cp "${EX}" "${REC}/extraction.json"
if [[ "${MODE}" == "extract" ]]; then
  for top in "${TOPS[@]}"; do collect_report "${top}.extract"; done
else
  for leg in "${LEGS[@]}"; do
    # shellcheck disable=SC2046
    cp $(leg_stage "${leg}") "$(leg_request "${leg}")" "${REC}/"
    for variant in $(leg_variants "${leg}"); do
      tag="$(leg_tag "${leg}" "${variant}")"
      collect_report "${tag}.pex"
      cp "${WORK}/out/${tag}.pex.exit" "${WORK}/request_${tag}.json.sha256" "${REC}/"
      # The single-corner probe requests keep ngspice logs. A resumed fleet
      # outdir can contain older logs, so it is never a source of record files.
      if [[ "${MODE}" == "probe" ]]; then
        for side in schematic extracted; do
          log="$(find "${WORK}/out/${tag}" -path "*/${side}/*" -name ngspice.log -print -quit 2>/dev/null || true)"
          [[ -n "${log}" ]] && cp "${log}" "${REC}/${tag}.${side}.ngspice.log"
        done
      fi
    done
  done
fi

# host paths out of every JSON report before the record is committed (#437)
python3 -I "${ROOT}/sim/harness/write_record.py" "${REC}" --scrub-only

# The multi-top legs among those that ran, for the record's link_extraction block.
RAN_LINKS=()
for leg in "${LEGS[@]}"; do is_link "${leg}" && RAN_LINKS+=("${leg}"); done
python3 -I - "${REC}" "${MODE}" "${KLT_VERSION}" "${LAYOUT}" "${LEGSET}" "${EX}" "$(IFS=,; echo "${RAN_LINKS[*]-}")" <<'PY'
import hashlib, json, os, sys
rec, mode, klt_version, layout, legset, extraction_json, link_legs = sys.argv[1:8]
link = json.load(open(extraction_json))["links"]
record = {
    "record": "pex",
    "mode": mode,
    "item": "7.analog",
    "klt_version": klt_version,
    "layout_sha256": hashlib.sha256(open(layout, "rb").read()).hexdigest(),
    "generated_by": "layout/pex/run_pex.sh",
    "reports": sorted(f for f in os.listdir(rec) if f.endswith(".report.json")),
    "legs": legset,
}
if mode != "extract":
    record["request_modifications"] = {
        "_comment": "What run_pex.sh changed in the committed benches/request_*.json "
                    "before each run. Each request as it ran is pinned by "
                    "request_<tag>.json.sha256: a delta request runs in place for "
                    "every leg, and its pin is the committed file's own sha256; only "
                    "a probe request is staged, rewritten.",
        **({"named": {"corners": "narrowed to the single typical corner, every "
                                 "supply 1.200 V, 27 C",
                      "backend": "local",
                      "options.keep_artifacts": True},
            "envbackend": {"corners": "narrowed to the single typical corner, every "
                                      "supply 1.200 V, 27 C",
                           "backend": "field deleted, so it resolves from "
                                      "$KLT_SIM_BACKEND (defect 1 reproduction)",
                           "options.keep_artifacts": True}}
           if mode == "probe" else
           {"named": {"backend": "batch, as committed",
                      "flags": "--wait-for-capacity 600 --max-units-per-job 3, and --resume on the "
                               "pin legs alone (klt refuses it with two or more --top)"}}),
    }
    ran_links = [name for name in link_legs.split(",") if name]
    if ran_links:
        # What the multi-top legs' extraction took on the command line, from the
        # generated benches/extraction.json: one --top per drawn cell, one --pins
        # set for all of them, and no --tie-declared-pins (single-top by
        # construction; see extraction_args.py, link_options).
        record["link_extraction"] = {
            name: {"tops": link[name]["tops"], "pins": link[name]["pins"],
                   "rows": link[name]["rows"],
                   "flags": " ".join(f"--top {t}" for t in link[name]["tops"])
                            + " --pins " + ",".join(link[name]["pins"])
                            + " --rename-declared-pins"}
            for name in ran_links}
for name in record["reports"]:
    r = json.load(open(os.path.join(rec, name)))
    e = r.get("extraction") or {}
    delta = r.get("delta") or []
    summary = {
        "status": r.get("status"),
        "device_count": e.get("device_count"),
        "net_count": e.get("net_count"),
        "body_bias": (r.get("body_bias") or {}).get("status"),
        "input_content_hash": (r.get("provenance", {}).get("input") or {}).get("content_hash"),
        "delta_rows": len(delta),
        "delta_errors": sum(1 for row in delta if row.get("status") == "error"),
    }
    # A multi-top run reports each cell's own extraction under `tops`; the
    # combined counts above are their sum.
    if r.get("tops"):
        summary["tops"] = {t["top"]: {k: (t.get("extraction") or {}).get(k)
                                      for k in ("device_count", "net_count", "netlist_sha256")}
                           for t in r["tops"]}
    errs = {(row["error"]["side"], row["error"]["code"]) for row in delta
            if (row.get("error") or {}).get("code")}
    if errs:
        summary["delta_error_sides"] = sorted(f"{s}:{c}" for s, c in errs)
    record.setdefault("summary", {})[name] = summary
open(os.path.join(rec, "record.json"), "w").write(json.dumps(record, indent=2) + "\n")
print(json.dumps(record["summary"], indent=2))
PY

# Both paths are on the same filesystem. -T prevents nesting in an existing
# record and -n leaves the staged directory in place on a timestamp collision.
if ! mv -nT -- "${REC}" "${DEST}" || [[ -d "${REC}" ]]; then
  [[ -e "${DEST}" ]] || { echo "run_pex.sh: could not publish ${DEST}" >&2; exit 6; }
  echo "run_pex.sh: record ${DEST} already exists" >&2
  exit 4
fi
echo "run_pex.sh: wrote ${DEST#"${ROOT}/"}"
