#!/usr/bin/env bash
# run_channel_eye.sh -- PVT-FULL channel-eye family (T-01 / T-09 / T-15 / T-16 / T-18 / T-26).
#
#   sim/channel-eye/run_channel_eye.sh ch      # CH-3MM-RC, 45 corners (claims about the modeled channel)
#   sim/channel-eye/run_channel_eye.sh ch-spread  # CH-3MM-RC at the declared +-20 % channel R/C
#                                             # spread, 45 corners x 4 (kr, kc) pairs = 180 units (T-12)
#   sim/channel-eye/run_channel_eye.sh tc      # L2 wire-bond loopback, 45 corners (test configuration; never a CH claim)
#   sim/channel-eye/run_channel_eye.sh l1      # L1 on-die loopback, 135 corners (PVT-FULL x three paired R/C settings; TC, never a CH claim)
#
# The submit-and-record procedure is shared with sim/clock-path/run_clock_path.sh and lives in
# sim/harness/batch_record.sh; this script only names what is specific to this family. Every run
# is a `klt sim` request on the batch fleet; there is no local loop and no fallback: a failed
# submit is reported and the script exits non-zero. ch and ch-spread pack CH_UNITS_PER_JOB
# corners per job at CH_TIMEOUT_S; tc packs TC_UNITS_PER_JOB at the same timeout (its former
# 2400 s allowed one unit per job: batch_max_units_per_job_invalid above that), and so does
# l1 (L1_UNITS_PER_JOB). CHANNEL_EYE_MAX_JOBS=N paces one run below the request's own
# batch.max_concurrent_jobs (sim/README.md, "Job count").
# Per-corner ngspice cost was ~1100 s before the Mn1 change and about 22 s after it
# (sim/README.md, channel-eye section, items 3 and the "Measured" paragraph). Writes a new,
# never-overwritten record under sim/channel-eye/records/<UTC>-<kind>/. After a fleet error no
# record is written and the failing run prints the CHANNEL_EYE_WORK=... CHANNEL_EYE_RESUME=1 line
# that retries the same batch jobs. Needs PDK_ROOT (see sim/README.md) and uvx.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
kind="${1:?usage: run_channel_eye.sh ch|ch-spread|tc|l1}"
shift
units=1   # overwritten below: every kind takes the generator's cap for its own timeout_s
packed() { python3 -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import gen_channel_eye as g; print(getattr(g, sys.argv[2]))' "${HERE}" "$1"; }
case "${kind}" in
  # ch and ch-spread share the bench and its packing: both lower timeout_s so units x
  # timeout_s stays under the fleet's per-job ceiling (CH_TIMEOUT_S, gen_channel_eye.py),
  # which keeps the 45-corner nominal grid to 3 jobs and the 180-unit spread to 12.
  ch) req=request_ch_1g.json ; claim="CH (modeled channel CH-3MM-RC)"
    units="$(packed CH_UNITS_PER_JOB)" ;;
  ch-spread) req=request_ch_spread_1g.json
    claim="CH (modeled channel CH-3MM-RC) at the declared +-20 % R/C spread, kr/kc in {0.8, 1.2}"
    units="$(packed CH_UNITS_PER_JOB)" ;;
  # tc shares the ch pair's timeout and packing: its 45-corner grid is 3 jobs, not 45
  # one-unit admissions (TC_UNITS_PER_JOB, gen_channel_eye.py).
  tc) req=request_tc_1g.json ; claim="TC (L2 wire-bond loopback, declared values)"
    units="$(packed TC_UNITS_PER_JOB)" ;;
  l1) req=request_l1_1g.json
    claim="TC (L1 on-die loopback: RC model at three paired R/C settings, without route inductance per DR-0009; T-09 peaks and longest single excursions reported only)"
    # l1 shares the ch pair's timeout and packing too: its 135-corner grid is 9 jobs. The cap
    # is the generator's, derived from that timeout, as for ch-spread (#457).
    units="$(packed L1_UNITS_PER_JOB)" ;;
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
