#!/usr/bin/env bash
# run_clock_path.sh -- PVT-FULL clock-path family (T-17 / T-04 / T-02 SIM half).
#
#   sim/clock-path/run_clock_path.sh          # CH-3MM-RC, nominal, 45 corners (default)
#   sim/clock-path/run_clock_path.sh ch       # same as no-arg default
#   sim/clock-path/run_clock_path.sh l1       # TC L1 on-die RC loopback, 225 corners (PVT-FULL x 5 R/C points)
#   sim/clock-path/run_clock_path.sh l2       # TC L2 wire-bond loopback, 45 corners (declared package assumptions)
#
# The submit-and-record procedure is shared with sim/channel-eye/run_channel_eye.sh and lives in
# sim/harness/batch_record.sh; this script only names what is specific to this family. One
# `klt sim` request over the corner grid on the batch fleet; there is no local loop and no
# fallback: a failed submit is reported and the script exits non-zero. `--wait-for-capacity 600`
# is mandatory on this fleet (it is vCPU-budgeted): without it a burst is refused for capacity and
# the jobs are left `pending`, which is what stalled the 2026-10-27 run of this request. Writes a
# new, never-overwritten record under sim/clock-path/records/<UTC>[-l1|-l2]/. After a fleet error
# no record is written and the failing run prints the CLOCK_PATH_WORK=... CLOCK_PATH_RESUME=1 line
# that retries the same batch jobs. Needs PDK_ROOT (see sim/README.md) and uvx.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

kind="ch"
if [[ $# -gt 0 && "${1}" != -* ]]; then
  kind="${1}"
  shift
fi

packed() { python3 -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import gen_clock_path as g; print(getattr(g, sys.argv[2]))' "${HERE}" "$1"; }

t04_bound="none: spec/target-spec.md T-04 states no numeric crossing bound; crossing level and latency are reported"
t02_bound="none: SIM half reports data-to-clock edge times; the capture aperture (T-19) and margin (T-20) are not graded here"

extra_args=()
case "${kind}" in
  ch)
    req="request.json"
    post_label="clock-path"
    units=3
    head_fields='{"claim_scope": "CH (modeled channel CH-3MM-RC, nominal); stimulus is an ideal 50 % complementary 500 MHz clock"}'
    tail_fields="$(python3 -I -c 'import json,sys; print(json.dumps({"t04_bound": sys.argv[1], "t02_bound": sys.argv[2]}))' \
      "${t04_bound}" "${t02_bound}")"
    ;;
  l1)
    req="request_l1.json"
    post_label="clock-path-l1"
    extra_args+=(--record-suffix "-l1")
    units="$(packed TC_UNITS_PER_JOB)"
    claim="TC (L1 on-die RC loopback model: chan_rlc len_mm=3, l_mm=0 per DR-0009, cfar=0 with physical RX/ESD load, nominal and independent +-20 % kr_l1/kc_l1; never a CH claim); stimulus is an ideal 50 % complementary 500 MHz clock"
    load_assumptions="Declared L1 on-die RC model (spec/test-configuration.md, DR-0009): 3 mm CH-3MM-RC ladder with route inductance removed (l_mm=0), cfar=0 so the physical aib_pad_esd and aib_rx_clk cells load each far end, swept at nominal (1.0, 1.0) and all four independent +-20 % (kr_l1, kc_l1) box corners. The physical TopMetal2 route is not yet drawn or extracted (#182); on silicon T-17 in L1 is observed indirectly through shmoo asymmetry rather than directly probed at the TX pad."
    head_fields="$(python3 -I -c 'import json,sys; print(json.dumps({"family": sys.argv[1], "claim_scope": sys.argv[2]}))' \
      "${kind}" "${claim}")"
    tail_fields="$(python3 -I -c 'import json,sys; print(json.dumps({"load_assumptions": sys.argv[1], "t04_bound": sys.argv[2], "t02_bound": sys.argv[3]}))' \
      "${load_assumptions}" "${t04_bound}" "${t02_bound}")"
    ;;
  l2)
    req="request_l2.json"
    post_label="clock-path-l2"
    extra_args+=(--record-suffix "-l2")
    units="$(packed TC_UNITS_PER_JOB)"
    claim="TC (L2 wire-bond loopback, declared package assumptions: two 2 nH bond wires per loop and 0.5 pF per pin; never a CH claim); stimulus is an ideal 50 % complementary 500 MHz clock"
    load_assumptions="Declared L2 wire-bond package assumptions (spec/test-configuration.md, DR-0009, placeholders until shuttle packaging is known): 0.5 pF pad + package + board stub per pin at TX and RX ends and two 2 nH bond wires in series (4 nH loop) on both clock legs and the data lane; sg13g2_bondpad carries no electrical content in PDK v0.3.0. Reported separately from CH and L1 per spec/test-configuration.md."
    head_fields="$(python3 -I -c 'import json,sys; print(json.dumps({"family": sys.argv[1], "claim_scope": sys.argv[2]}))' \
      "${kind}" "${claim}")"
    tail_fields="$(python3 -I -c 'import json,sys; print(json.dumps({"load_assumptions": sys.argv[1], "t04_bound": sys.argv[2], "t02_bound": sys.argv[3]}))' \
      "${load_assumptions}" "${t04_bound}" "${t02_bound}")"
    ;;
  *)
    echo "run_clock_path.sh: unknown kind '${kind}' (expected ch, l1, or l2)" >&2
    exit 2
    ;;
esac

exec "${HERE}/../harness/batch_record.sh" \
  --self run_clock_path.sh \
  --dir "${HERE}" \
  --record clock-path \
  --request "${req}" \
  --generator gen_clock_path.py \
  --post-label "${post_label}" \
  --max-units-per-job "${units}" \
  --env-prefix CLOCK_PATH \
  --copy clock_stim.inc \
  --fields-head "${head_fields}" \
  --fields-tail "${tail_fields}" \
  --report-only-ranges \
  ${extra_args[@]+"${extra_args[@]}"} \
  "$@"
