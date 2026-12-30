# DR-0043 channel retry

This retry uses the isolated landing. See the [supply-coupled channel replay](../20261230T075017Z/README.md#channel) for results with the corrected receiver model.

The five FS / 1.20 V / 125 °C cases completed on retry. Across both records **208/208 fully measured cases pass every graded limit**. The other 17 cases remain ungraded. T-16 spans 490.087–509.738 ps against 470–530 ps. The worst 0.40 UI eye is ±535.431 mV and the minimum width at ±90 mV is 0.85 UI.

The retry crosses nominal resistance and capacitance with the four independent 0.8×/1.2× settings. Every case has the same corner identifier as a timeout in the original report. Both reports record the same circuit include hashes. The retry changes the worker count to five and permits 2,400 wall seconds per corner. Each measurement expression and electrical limit is identical to the original request.

[Request](link.json) · [Native simulator report](link-report.json.gz) · [Binding margins and the 17 remaining corner IDs](coverage.json) · [Original campaign](../20261230T023046Z/README.md#1-gbs-ch-3mm-rc)

Replay from the repository root with the simulator environment in the original record.

```bash
source sim/harness/env.sh
r=layout/pex/records/20261230T042035Z
work=$(mktemp -d)
rc=0
uv run --no-project --with klayout-tools==0.10.0 --with klayout==0.30.14 klt sim "$r/link.json" \
    --backend batch --wait-for-capacity 600 --max-units-per-job 1 --timeout-s 2400 \
    -o "$work/retry" --portable-paths --report-out "$work/retry.json.gz" --format json > "$work/stdout.json" || rc=$?
test "$rc" -eq 0 || test "$rc" -eq 3
python3 -I sim/harness/check_report_complete.py "$work/retry.json.gz" --request "$r/link.json" --corners 5
```

The archived report ran locally with five workers. Its provenance is unchanged.
