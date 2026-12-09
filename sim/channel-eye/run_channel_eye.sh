#!/usr/bin/env bash
# run_channel_eye.sh -- PVT-FULL channel-eye family (T-01 / T-09 / T-15 / T-16 / T-18 / T-26).
#
#   sim/channel-eye/run_channel_eye.sh ch      # CH-3MM-RC, 45 corners (claims about the modeled channel)
#   sim/channel-eye/run_channel_eye.sh ch-spread  # CH-3MM-RC at the declared +-20 % channel R/C
#                                             # spread, 45 corners x 4 (kr, kc) pairs = 180 units (T-12)
#   sim/channel-eye/run_channel_eye.sh tc      # L2 wire-bond loopback, 45 corners (test configuration; never a CH claim)
#   sim/channel-eye/run_channel_eye.sh l1      # L1 on-die loopback, 135 corners (PVT-FULL x three paired R/C settings; TC, never a CH claim)
#   sim/channel-eye/run_channel_eye.sh t16-xdp2-base-screen  # DR-0034 T-16 re-check: the #251 screen corners
#                                             # on the cell BEFORE XDp2 changes, both receiver deck modes (8 units)
#   sim/channel-eye/run_channel_eye.sh t16-xdp2-screen      # the same screen on the cell with the new XDp2 (8 units)
#   sim/channel-eye/run_channel_eye.sh t16-xdp2-grid        # the #251 finalist grid with the new XDp2:
#                                             # PVT-FULL x 4 (kr, kc) pairs, physical receiver load (180 units)
#   sim/channel-eye/run_channel_eye.sh t16-landing          # issue #522: that grid's binding corner with the
#                                             # receiver pad landing as its own parameter (3 units)
#
# The submit-and-record procedure is shared with sim/clock-path/run_clock_path.sh and lives in
# sim/harness/batch_record.sh; this script only names what is specific to this family. Every run
# is a `klt sim` request on the batch fleet; there is no local loop and no fallback: a failed
# submit is reported and the script exits non-zero. The 45 corners are split into jobs of 1 unit
# each: with timeout_s 2400 the fleet rejects more per job (batch_max_units_per_job_invalid).
# Per-corner ngspice cost was ~1100 s before the Mn1 change and about 22 s after it
# (sim/README.md, channel-eye section, items 3 and the "Measured" paragraph). Writes a new,
# never-overwritten record under sim/channel-eye/records/<UTC>-<kind>/. After a fleet error no
# record is written and the failing run prints the CHANNEL_EYE_WORK=... CHANNEL_EYE_RESUME=1 line
# that retries the same batch jobs. Needs PDK_ROOT (see sim/README.md) and uvx.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
kind="${1:?usage: run_channel_eye.sh ch|ch-spread|tc|l1|t16-xdp2-base-screen|t16-xdp2-screen|t16-xdp2-grid|t16-landing}"
shift
units=1   # one unit per job: with timeout_s 2400 the fleet rejects more (sim/README.md)
packed() { python3 -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import gen_channel_eye as g; print(getattr(g, sys.argv[2]))' "${HERE}" "$1"; }
case "${kind}" in
  ch) req=request_ch_1g.json ; claim="CH (modeled channel CH-3MM-RC)" ;;
  ch-spread) req=request_ch_spread_1g.json
    claim="CH (modeled channel CH-3MM-RC) at the declared +-20 % R/C spread, kr/kc in {0.8, 1.2}"
    # 4x the units of a nominal run, so they are packed: the spread request lowers timeout_s
    # to keep units x timeout_s under the fleet's per-job ceiling (gen_channel_eye.py).
    units="$(packed SPREAD_UNITS_PER_JOB)" ;;
  tc) req=request_tc_1g.json ; claim="TC (L2 wire-bond loopback, declared values)" ;;
  l1) req=request_l1_1g.json
    claim="TC (L1 on-die loopback: RC model at three paired R/C settings, without route inductance per DR-0009; T-09 peaks and longest single excursions reported only)"
    # l1's request lowers timeout_s to 480 s, so the fleet allows 7 units per job instead of 1:
    # that keeps its 135-corner grid to 20 submits instead of 135 (one submit costs about 45 s).
    # The cap is the generator's, derived from that timeout, as for ch-spread (#457).
    units="$(packed L1_UNITS_PER_JOB)" ;;
  # DR-0034 (issue #196): the T-16 re-check with the conducting secondary clamp XDp2, on the
  # #251 sizing study's corner conventions (gen_channel_eye.py, t16_requests). Three records:
  # the BASELINE screen on the committed cell before XDp2 changes, so the change is measured
  # against its alternative in the same deck; the SCREEN with the new XDp2; the GRID of
  # record with it. The baseline must be run before design/aib_pad_esd.spice changes -- that
  # is the only way its closure pins the old cell -- and is cited nowhere as a row.
  t16-xdp2-base-screen) req=request_t16_xdp2_screen.json
    claim="CH (modeled channel CH-3MM-RC) at the declared +20 % R/C corner kr = kc = 1.2, mos_ss and mos_fs, 1.08 V, -40 and 125 C. DR-0034 T-16 re-check BASELINE: the committed cell as it was before XDp2 changed (design/aib_pad_esd.spice at 06541ba), in both receiver deck modes (ch_device_load 0 = declared 100 fF load, 1 = physical RX and ESD). Supporting evidence for the size of the XDp2 change; cited as no row."
    units="$(packed SPREAD_UNITS_PER_JOB)" ;;
  t16-xdp2-screen) req=request_t16_xdp2_screen.json
    claim="CH (modeled channel CH-3MM-RC) at the declared +20 % R/C corner kr = kc = 1.2, mos_ss and mos_fs, 1.08 V, -40 and 125 C. DR-0034 T-16 re-check SCREEN: the committed cell with the conducting secondary clamp XDp2 (diodevdd_2kv), in both receiver deck modes (ch_device_load 0 = declared 100 fF load, 1 = physical RX and ESD). Sizes the XDp2 change on all eight T-16 edges against the baseline record."
    units="$(packed SPREAD_UNITS_PER_JOB)" ;;
  t16-xdp2-grid) req=request_t16_xdp2_grid.json
    claim="CH (modeled channel CH-3MM-RC) at the declared +-20 % R/C spread, kr/kc in {0.8, 1.2}. DR-0034 T-16 re-check GRID of record: the committed cell with the conducting secondary clamp XDp2 (diodevdd_2kv), physical receiver connection (ch_device_load 1). T-16's single-instance SIM leg over the modeled channel; not the SIM-MC leg."
    units="$(packed SPREAD_UNITS_PER_JOB)" ;;
  # issue #522: T-12's 0.1 pF far-end load against T-24's 100 fF target. The DR-0034 grid's
  # binding unit on the physical receiver connection with the pad landing as its own
  # parameter (tb_ch_landing.cir): 0, the grid's deck and so the control; the landing's bottom
  # plate by area; and the value that brings the T-24 total to the DR's 108.9 fF estimate.
  # One corner at three landings: supporting evidence beside the two fixtures, cited as no row.
  t16-landing) req=request_t16_landing.json
    claim="CH (modeled channel CH-3MM-RC) at the declared +20 % channel C corner kr = 0.8, kc = 1.2, mos_ss, 1.32 V, 27 C: the DR-0034 T-16 grid's binding unit, physical receiver connection (ch_device_load 1), with the receiver pad landing's capacitance as its own parameter at 0 (the grid's deck), 22.3 fF (the landing's bottom plate by area) and 29.946 fF (the T-24 total at 108.9 fF on this corner). T-16's SIM leg at one corner, supporting evidence for the pin-plus-landing estimate; not a grid and cited as no row."
    units="$(packed SPREAD_UNITS_PER_JOB)" ;;
  *) echo "run_channel_eye.sh: unknown kind '${kind}'" >&2; exit 2 ;;
esac

head_fields="$(python3 -I -c 'import json,sys; print(json.dumps({"family": sys.argv[1], "claim_scope": sys.argv[2]}))' \
  "${kind}" "${claim}")"
tail_fields='{"energy_label": "T-26 energy per bit is SIMULATED; no measurement exists"}'

exec "${HERE}/../harness/batch_record.sh" \
  --self run_channel_eye.sh \
  --dir "${HERE}" \
  --record channel-eye \
  --request "${req}" \
  --generator gen_channel_eye.py \
  --post-label "${kind}" \
  --record-suffix "-${kind}" \
  --max-units-per-job "${units}" \
  --env-prefix CHANNEL_EYE \
  --copy tb_body.inc \
  --copy prbs7_stim.inc \
  --fields-head "${head_fields}" \
  --fields-tail "${tail_fields}" \
  "$@"
