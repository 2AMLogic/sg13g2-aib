#!/usr/bin/env bash
# run_esd_transient.sh -- the T-25 SIM leg: one 0.5 A ESD discharge transient (issue #196,
# DR-0031; re-run on the DR-0034 cell, XDp2 = diodevdd_2kv).
#
#   sim/esd-transient/run_esd_transient.sh [--dry-run]
#
# One `klt sim` request (request.json, the single nominal corner tt/1.20 V/27 C) on the
# local backend through the shared procedure in sim/harness/batch_record.sh (--backend
# local): T-25's grid column is n/a, so this is a single-configuration bench -- one unit,
# no batch fleet, no capacity wait (CLAUDE.md: klt sim keeps single-unit runs local).
# Writes a new, never-overwritten record under sim/esd-transient/records/<UTC>/. Needs
# PDK_ROOT (see sim/README.md) and uvx; ngspice and the OSDI models come from the pinned
# toolchain the PDK install carries.
set -euo pipefail

for arg in "$@"; do
  case "${arg}" in
    --dry-run) ;;
    -h|--help) echo "Usage: ${0##*/} [--dry-run]"; exit 0 ;;
    *) echo "${0##*/}: unknown argument '${arg}' (expected only --dry-run)" >&2; exit 2 ;;
  esac
done

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

head_fields="$(python3 -I -c 'import json; print(json.dumps({
  "claim_scope": "T-25 SIM leg of the aib_io_rx data receiver (ESD and RX), at the single nominal corner (grid is n/a for this row). Simulated; no MEAS exists and no CDM level is claimed from a transient. DR-0031 bench, re-run for DR-0034 on the cell with the conducting secondary clamp XDp2 (diodevdd_2kv)",
  "pulse": "0.5 A triangular current pulse into PAD, 200 ps rise, 400 ps fall, 1 ps plateau, 301 ps FWHM, both polarities, VDDIO powered (1.20 V) and unpowered (0 V), fixed by DR-0031 before the run",
  "bounds": "DR-0031 s5, restated unchanged by DR-0034 s3, stated before the run and not edited after: peak |V(PAD)| <= 7.0 V positive / <= 3.0 V negative, peak |V(PADI)| <= 3.5 V either polarity, protected branch <= 0.05 A either polarity, recovery ratio (|V(PAD)| 1 ns after its crest over its own peak) <= 0.40 either polarity",
  "credited_models": "diodevdd_2kv forward conduction at PAD (XDp1) and at PADI (XDp2, DR-0034), and the XMn1/XMclamp PSP103 drain-body junctions; the gate-grounded snapback path is neither credited nor verified (DR-0031 s3)"}))')"
tail_fields="$(python3 -I -c 'import json; print(json.dumps({
  "row_source": "the graded measurements are step-level, so T-25 attaches by the --row-map leaf-prefix fallback of the runner (the mechanism dc-static uses); the derived recovery ratios carry the spec_row tag and need no map",
  "mc_note": "the mc_dio_fwd / mc_dio_fwd_novdd / mc_xmn1_neg steps are the model check: the first sweep voltage at which each credited path carries 0.5 A, same PDK cards, sizes as committed; XDp1 and XDp2 are the same card at the same size since DR-0034, so the two diode sweeps cover both; report-only, graded by no spec row",
  "xdp2_note": "the xdp2_pos_crest_a / xdp2_neg_crest_a samples are the current in the secondary clamp XDp2 on the stressed RX copy at each pulse crest (positive into PADI). DR-0034 changes XDp2 so that it conducts: this is the current in it, report-only. The xresd_* extrema on the stressed copy rise with it and are report-only too; the graded protected-branch bound is read on the separate copy that holds PADI at 0 V",
  "t25_note": "T-25 SIM leg only. Not shown: no MEAS, no CDM level, no LAYOUT current-path check, no ESD rules in the DRC deck (2AMLogic/klayout-tools#3854), ideal stiff rails, single nominal corner (DR-0031, What is not shown)"}))')"

# T-25 rows: the graded measurements are step-level (the report names them
# `<step>.t25_*`), so the row attaches by the --row-map leaf-prefix fallback, the same
# mechanism dc-static uses; the derived recovery ratios carry the spec_row tag and need
# no map.
exec "${HERE}/../harness/batch_record.sh" \
  --self run_esd_transient.sh \
  --dir "${HERE}" \
  --record esd-transient \
  --request request.json \
  --generator gen_esd_transient.py \
  --post-label esd-transient \
  --backend local \
  --copy pad_sensed.inc \
  --row-map '{"t25_": "T-25"}' \
  --fields-head "${head_fields}" \
  --fields-tail "${tail_fields}" \
  --plain-report \
  "$@"
