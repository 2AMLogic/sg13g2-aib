#!/usr/bin/env bash
# run_esd_transient.sh -- the T-25 SIM leg: one 0.5 A ESD discharge transient (issue #196,
# DR-0031; re-run on the DR-0034 cell, XDp2 = diodevdd_2kv).
#
#   sim/esd-transient/run_esd_transient.sh
#
# One `klt sim` request (request.json, the single nominal corner tt/1.20 V/27 C) on the
# local backend: T-25's grid column is n/a, so this is a single-configuration bench -- one
# unit, no `--backend batch`, no fleet, no capacity wait (CLAUDE.md: klt sim keeps
# single-unit runs local). Writes a new, never-overwritten record under
# sim/esd-transient/records/<UTC>/. Needs PDK_ROOT (see sim/README.md) and uvx; ngspice
# and the OSDI models come from the pinned toolchain the PDK install carries.
#
# The record procedure mirrors sim/harness/batch_record.sh (resolve the PDK, check the
# generated request is fresh, refuse an existing record directory, copy the request and
# bench into the record, post-process the report with the shared channel_eye_post.py,
# write record.json with the shared write_record.py) minus the fleet handling: a failed
# klt sim here is a tool error, so there is nothing to resume and no record is written.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SIM_DIR="$(cd "${HERE}/.." && pwd)"
REPO="$(cd "${SIM_DIR}/.." && pwd)"
# shellcheck source=/dev/null
source "${SIM_DIR}/harness/env.sh" >/dev/null
[[ -n "${PDK_ROOT:-}" ]] || { echo "run_esd_transient.sh: no PDK install (run fetch-pdk.sh)" >&2; exit 3; }
KLT=(uvx --from "klayout-tools==$(cat "${REPO}/signoff/KLT_VERSION")" klt)

python3 -I "${HERE}/gen_esd_transient.py" --check \
  || { echo "run_esd_transient.sh: generated files are stale" >&2; exit 4; }

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
REC="${HERE}/records/${STAMP}"
mkdir -p "$(dirname "${REC}")"
mkdir "${REC}" || { echo "run_esd_transient.sh: ${REC} could not be reserved (records are append-only)" >&2; exit 4; }
cleanup_abort() {
  local rc=$?
  trap - ERR
  if [[ -d "${REC}" ]]; then
    echo "run_esd_transient.sh: aborted (exit ${rc}); no record written" >&2
    rm -rf "${REC}"
  fi
  exit "${rc}"
}
trap cleanup_abort ERR
WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT

cd "${HERE}"
rc=0
"${KLT[@]}" sim request.json --backend local -o "${WORK}/out" \
  --report-out "${REC}/report.json.gz" --format json > "${WORK}/stdout" 2> "${WORK}/stderr" || rc=$?
sed -E 's#s3://[^ /]+#s3://<bucket>#g' "${WORK}/stderr" > "${REC}/klt.stderr" || true
# exit 0 = every limit met, 3 = some limit failed (a result), 4 = unmeasurable corners;
# the completeness check below decides whether 4 is a result. Anything else is a tool
# error: report it, no record.
if [[ "${rc}" -ne 0 && "${rc}" -ne 3 && "${rc}" -ne 4 ]] || [[ ! -s "${REC}/report.json.gz" ]]; then
  echo "run_esd_transient.sh: klt sim failed (exit ${rc}); tool error, no record:" >&2
  tail -5 "${WORK}/stderr" >&2
  rm -rf "${REC}"
  exit 6
fi

# klt exit 4 (and a report of errored corners) means no analysis ran -- an unknown
# subcircuit, a missing include -- which is not a measured failure: refuse it, no record.
# A measured limit violation (exit 3) passes here and stays a failed T-25 row.
if ! python3 -I "${SIM_DIR}/harness/check_report_complete.py" "${REC}/report.json.gz" \
     --request request.json --corners 1 2> "${WORK}/complete"; then
  echo "run_esd_transient.sh: analysis incomplete (klt exit ${rc}); no record:" >&2
  head -8 "${WORK}/complete" >&2
  rm -rf "${REC}"
  exit 6
fi

cp request.json tb_esd_transient.cir pad_sensed.inc "${REC}/"
# T-25 rows: the graded measurements are step-level (the report names them
# `<step>.t25_*`), so the row attaches by the --row-map leaf-prefix fallback, the same
# mechanism dc-static uses; the derived recovery ratios carry the spec_row tag and need
# no map.
python3 -I "${SIM_DIR}/channel-eye/channel_eye_post.py" "${REC}/report.json.gz" \
  --request request.json --label esd-transient \
  --row-map '{"t25_": "T-25"}' > "${REC}/rows.json"

PDKTAG="$(grep -o '"release_tag": *"[^"]*"' "${SIM_DIR}/pdk.json" | head -1 | cut -d'"' -f4)"
head_fields="$(python3 -I -c 'import json,sys; print(json.dumps({
  "claim_scope": "T-25 SIM leg of the aib_io_rx data receiver (ESD and RX), at the single nominal corner (grid is n/a for this row). Simulated; no MEAS exists and no CDM level is claimed from a transient. DR-0031 bench, re-run for DR-0034 on the cell with the conducting secondary clamp XDp2 (diodevdd_2kv)",
  "pulse": "0.5 A triangular current pulse into PAD, 200 ps rise, 400 ps fall, 1 ps plateau, 301 ps FWHM, both polarities, VDDIO powered (1.20 V) and unpowered (0 V), fixed by DR-0031 before the run",
  "bounds": "DR-0031 s5, restated unchanged by DR-0034 s3, stated before the run and not edited after: peak |V(PAD)| <= 7.0 V positive / <= 3.0 V negative, peak |V(PADI)| <= 3.5 V either polarity, protected branch <= 0.05 A either polarity, recovery ratio (|V(PAD)| 1 ns after its crest over its own peak) <= 0.40 either polarity",
  "credited_models": "diodevdd_2kv forward conduction at PAD (XDp1) and at PADI (XDp2, DR-0034), and the XMn1/XMclamp PSP103 drain-body junctions; the gate-grounded snapback path is neither credited nor verified (DR-0031 s3)"}))')"
tail_fields="$(python3 -I -c 'import json,sys; print(json.dumps({
  "row_source": "the graded measurements are step-level, so T-25 attaches by the --row-map leaf-prefix fallback of the runner (the mechanism dc-static uses); the derived recovery ratios carry the spec_row tag and need no map",
  "mc_note": "the mc_dio_fwd / mc_dio_fwd_novdd / mc_xmn1_neg steps are the model check: the first sweep voltage at which each credited path carries 0.5 A, same PDK cards, sizes as committed; XDp1 and XDp2 are the same card at the same size since DR-0034, so the two diode sweeps cover both; report-only, graded by no spec row",
  "xdp2_note": "the xdp2_pos_crest_a / xdp2_neg_crest_a samples are the current in the secondary clamp XDp2 on the stressed RX copy at each pulse crest (positive into PADI). DR-0034 changes XDp2 so that it conducts: this is the current in it, report-only. The xresd_* extrema on the stressed copy rise with it and are report-only too; the graded protected-branch bound is read on the separate copy that holds PADI at 0 V",
  "t25_note": "T-25 SIM leg only. Not shown: no MEAS, no CDM level, no LAYOUT current-path check, no ESD rules in the DRC deck (2AMLogic/klayout-tools#3854), ideal stiff rails, single nominal corner (DR-0031, What is not shown)"}))')"

python3 -I "${SIM_DIR}/harness/write_record.py" "${REC}" \
  --record esd-transient --stamp "${STAMP}" \
  --pdk-tag "${PDKTAG}" --klt-exit-code "${rc}" \
  --fields-head "${head_fields}" --fields-tail "${tail_fields}"
# The manifest cites the plain copy of the report scrubbed by write_record.py.
gzip -dc "${REC}/report.json.gz" > "${REC}/report.json"
echo "run_esd_transient.sh: record ${REC} (klt exit ${rc})"
