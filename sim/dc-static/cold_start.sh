#!/usr/bin/env bash
# cold_start.sh -- item 9 cold start of the dc-static bench (DR-0031, PR #374 review).
#
#   sim/dc-static/cold_start.sh
#
# Replays the 45-corner request.json on the Spot batch fleet (a local 45-corner grid
# is barred on dispatch workers; the cited run used the fleet too), but judges the
# *run*, not the electrical verdict. klt sim exit 3
# means every corner ran and some limit failed: a measured result, owned by item 5,
# so the cold start passes. An aborted analysis (klt exit 4, an errored corner, a
# missing or empty measurement) fails the cold start. The raw klt exit code cannot make
# that distinction, so the report is read by sim/harness/check_report_complete.py.
# Writes nothing under sim/ (scratch directory only).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SIM_DIR="$(cd "${HERE}/.." && pwd)"
REPO="$(cd "${SIM_DIR}/.." && pwd)"
# shellcheck source=/dev/null
source "${SIM_DIR}/harness/env.sh" >/dev/null
[[ -n "${PDK_ROOT:-}" ]] || { echo "cold_start.sh: no PDK install (run fetch-pdk.sh)" >&2; exit 3; }
KLT=(uvx --from "klayout-tools==$(cat "${REPO}/signoff/KLT_VERSION")" klt)

WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT
cd "${HERE}"
rc=0
"${KLT[@]}" sim request.json --backend batch --wait-for-capacity 600 -o "${WORK}/out" \
  --report-out "${WORK}/report.json.gz" --format json > "${WORK}/stdout" 2> "${WORK}/stderr" || rc=$?
if [[ "${rc}" -ne 0 && "${rc}" -ne 3 && "${rc}" -ne 4 ]] || [[ ! -s "${WORK}/report.json.gz" ]]; then
  echo "cold_start.sh: klt sim failed (exit ${rc}):" >&2
  tail -5 "${WORK}/stderr" >&2
  exit 6
fi
python3 -I "${SIM_DIR}/harness/check_report_complete.py" "${WORK}/report.json.gz" \
  --request request.json --corners 45 \
  || { echo "cold_start.sh: analysis incomplete (klt exit ${rc})" >&2; exit 6; }
echo "cold_start.sh: 45 corners ran to completion (klt exit ${rc}; 3 = a measured limit failed, item 5's verdict)"
