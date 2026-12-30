# DR-0043 supply-coupled data RX

**Superseded for pin load.** This record models only the TopMetal1 VDDIO return. The [all-VDDIO-metal correction](../20261230T122800Z/README.md) gives 109.092 fF worst case. The numbers and replay below describe commit `0b33b9b95bbe9278be5962c61ab6fdb5267ebf93`; run the replay and its `sha256sum -c` there.

The complete 500 MHz pin reaches **105.43100 fF**, exceeding the 100 fF T-24 limit by **5.43100 fF** at FF, 1.08 V, 125 °C and PAD at VDDIO. Thirty of 135 readings exceed the limit, all at full-supply PAD bias. The [isolated-landing campaign](../20261230T023046Z/README.md) and its [channel retry](../20261230T042035Z/README.md) record the earlier model. The [DR-0043 disposition](../../../../spec/decisions/0043-data-rx-pin-load.md) keeps T-24 open.

## Evidence status: local runs, supplementary only

Every electrical report in this directory ran on the `local-parallel` backend of a shared dispatch host. They are supplementary evidence. They are **not** the record of a PVT claim, and T-24 and the channel rows await a fleet replay.

A fleet submission of these six requests on 2026-12-30 (klt 0.10.0, `--backend batch --wait-for-capacity 600`, started 08:33 UTC) returned no results. The pin, DC-static, pulse and rail-edges submits failed with `batch backend failed: batch-fleet-provision.sh launch timed out after 900.0s`. The column-feed submit reported that all 6 units never ran. The channel submit still showed 0 of 11 shards launched when its client was stopped. `klt sim --cancel` did not return within 60 s for any job, so cancellation is unconfirmed. Tool gap: [2AMLogic/klayout-tools#12243](https://github.com/2AMLogic/klayout-tools/issues/12243).

| Request | Job ids (`klt-sim-` prefix) |
| --- | --- |
| Pin | `f23ed6affb22` |
| DC-static | `6c5f94bead17` |
| Pulse | `64b85f1c8a5f` |
| Rail edges | `8b20b0074a82` |
| Column feed | `d0871903a20f`, `ef73b5530318` |
| Channel | `05256d7c02bf`, `1251395d535e`, `597be7ee118d`, `61f1e92e19b8`, `62e70e75eb64`, `79ba152e774f`, `7a1911c7f732`, `7a81cfd0b7c9`, `afaf35dfc87c`, `d3568a5aa11d`, `d993fed4e4a4` |

## Landing and capacitance partition

The field model follows the connected TopMetal1 VDDIO from its GDS label to the M3 supply through the drawn vias. The electrode includes the south strap, west return and north connection to the primary diode. The pad is an independent electrode. The refined solution uses a 160 µm domain half-width, a 0.65 µm surface mesh, filled landing via gaps and a grounded substrate. Driving PAD at 1 V with VDDIO grounded gives the total PAD capacitance. A second excitation drives VDDIO at 1 V. The negative cross term of the two potentials' electrostatic energy gives the mutual capacitance. The total minus the mutual gives the PAD-to-substrate term. The model treats that TopMetal1 return as equipotential at the local VDDIO node. Other conductors and access resistances enter through the existing extraction and circuit models. [Field geometry and solver results](field.json) · [Unit GDS](../20261230T023046Z/rx.gds)

| Surface mesh | Via gaps | PAD to substrate (fF) | PAD to VDDIO (fF) | Total (fF) |
| ---: | --- | ---: | ---: | ---: |
| 2 µm | Filled | 14.659 | 10.858 | 25.517 |
| 1 µm | Open | 14.495 | 10.283 | 24.778 |
| 1 µm | Filled | 14.567 | 10.681 | 25.247 |
| 0.65 µm | Filled | 14.540 | 10.563 | 25.103 |

The 25.103 fF result is 6.567 fF above the isolated landing's 18.536 fF. The pinned deck has adjacent-layer overlap coefficients and an empty sidewall table. The composer removes the same 37.254984 fF landing partition from the raw 52.090137 fF substrate shunt, then adds 14.539926 fF to that shunt and 10.563128 fF on a separate PAD–VDDIO capacitor. The field script checks that the modelled return has zero projected overlap with the PAD net on the adjacent Metal5 and TopMetal2 layers. The existing 3.153720 fF PAD–VDDIO crossover term from other metal stays in the circuit. [Raw extraction](../20261230T023046Z/raw.spice) · [Composed RX](rx.spice)

## Complete pin and DC-static

| PAD bias | Min over PVT (fF) | TT, 1.20 V, 27 °C (fF) | Max over PVT (fF) | Within 100 fF |
| --- | ---: | ---: | ---: | ---: |
| 0 | 90.52095 | 91.90358 | 93.36041 | 45/45 |
| VDDIO/2 | 94.20650 | 95.65669 | 97.42917 | 45/45 |
| VDDIO | 99.08386 | 101.62860 | 105.43100 | 15/45 |

The 45 PVT points use the original complete nonlinear pin bench and the 500 MHz AC measurement at each of its three DC biases. The DC-static bench reproduces all 135 pin readings and passes its leakage and hysteresis limits. Peak absolute leakage is 0.159766 µA and peak hysteresis is 0.00216 mV. [Pin request](pin.json) · [Pin report](pin-report.json.gz) · [DC-static request](dc/dc.json) · [DC-static report](dc/dc-report.json.gz)

## Protection

The powered and unpowered 0.5 A pulses use the original geometry-derived access networks. At the local M3 supply ports, all 16 bounds pass. The binding negative PAD crest is 2.982360 V powered and 2.982310 V unpowered. Peak protected-node magnitude is 2.920230 V against 3.5 V. The lumped feed passes with 35 mΩ per rail and fails at 40 mΩ. Both remote feed cases exceed 3 V on negative PAD.
[Local M3 report](pulse-report.json.gz) · [Lumped column feed report](column-feed/pulse-report.json.gz)

| Feed through the drawn rail faces | Powered +PAD | Powered negative PAD magnitude | Unpowered negative PAD magnitude | Bounds missed |
| --- | ---: | ---: | ---: | --- |
| Stiff at both faces | 6.829601 V | 2.893903 V | 2.893858 V | None |
| Both bank ends, D10 | 6.960244 V | 3.019725 V | 3.019691 V | Negative PAD, both supply states |
| One bank end, D19 | 7.309508 V | 3.359229 V | 3.359263 V | Powered positive PAD and both negative PAD bounds |

The rail-face bench uses the original quiet-slot model, ideal clock straps and zero package impedance. Protected-node voltage and current and pulse relief pass in all three cases. [Distributed rail-face report](rail-edges/pulse-report.json.gz)

## Channel

The selected replay uses the same 127-bit, 1 Gb/s CH-3MM-RC bench and 98 measurements. Both data lanes directly drive the corrected receiver with `cfar=0`. Clock lanes use the 100 fF fixture. The request selects 11 of the 225 original combinations, including all five R/C settings at SS / 1.08 V / 125 °C, the SS / 1.08 V / 27 °C upper timing corner, and the FF / 1.08 V / 125 °C pin corner at nominal and high R/C. The TT, SF and FS points use nominal R/C. [Selected request](link.json) · [Native channel report](link-report.json.gz)

Three cases returned all 98 measurements and passed every graded limit. They cover TT and SF at 1.20 V / 27 °C with nominal R/C, and SS at 1.08 V / 27 °C with R×1.2 and C×1.2. The other eight cases reached the 1,080 s per-corner timeout and remain ungraded. Across the three measured points, T-16 spans **489.602–508.997 ps** against 470–530 ps. Both extrema and the minimum 0.40 UI eye of **±536.787 mV** (446.787 mV above the ±90 mV bound) occur at the measured SS point. The narrowest certified eye at ±90 mV is 0.90 UI at SF. The hot SS and FF cases still need channel measurements.

## Replay

Start from the repository root with the pinned IHP-Open-PDK v0.3.0, compiled OSDI modules and ngspice 47. The [original physical replay](../20261230T023046Z/README.md#replay) regenerates the unit, verifies the foundry LVS and reproduces the raw extraction and access networks used here. This replay recomputes the supply-coupled field and compares the resulting netlists. The 0.05 fF tolerance applies to each of the two field-adjusted capacitors. Every other line must match.

```bash
set -e
source sim/harness/env.sh
export OPENBLAS_NUM_THREADS=1
old=layout/pex/records/20261230T023046Z
r=layout/pex/records/20261230T075017Z
study=layout/pex/t24
work=$(mktemp -d)
K=(uv run --no-project --with klayout-tools==0.10.0 --with klayout==0.30.14 klt)
sha256sum -c "$r/SHA256SUMS"

uv run --no-project --python 3.12 --with ngsolve==6.2.2608 --with klayout==0.30.14 \
    python -I "$study/rx_landing.py" "$old/rx.gds" > "$work/field.json"
python3 -I "$study/compose_rx.py" "$old" "$old/access.json" --field "$work/field.json" \
    --check "$r/rx.spice" > "$work/rx.spice"
python3 -I "$study/compose_rx.py" "$old" "$old/access.json" --field "$work/field.json" --pulse \
    --check "$r/rx_pulse.spice" > "$work/rx_pulse.spice"
python3 -I "$study/compose_rx.py" "$old" "$old/rail-edges/access.json" --field "$work/field.json" --pulse \
    --check "$r/rail-edges/rx_pulse.spice" > "$work/edge-pulse.spice"

for spec in pin:45:45 dc/dc:45:45 pulse:1:1 column-feed/pulse:6:3 rail-edges/pulse:3:3; do
    IFS=: read -r name count units <<< "$spec"
    out="$work/${name//\//-}-report.json.gz"
    rc=0
    "${K[@]}" sim "$r/$name.json" --backend batch --wait-for-capacity 600 \
        --max-units-per-job "$units" -o "$work/${name//\//-}" \
        --portable-paths --report-out "$out" --format json > "$work/stdout.json" || rc=$?
    test "$rc" -eq 0 || test "$rc" -eq 3
    python3 -I sim/harness/check_report_complete.py "$out" --request "$r/$name.json" --corners "$count"
done
```

Run the channel subset with one unit per job. `--timeout-s 2400` overrides the
1,080 s budget in the archived request, which was too short, and stays under the
fleet's 3,600 s job cap. The completeness check must pass before claiming results
across all 11 selected cases.

```bash
rc=0
"${K[@]}" sim "$r/link.json" --backend batch --wait-for-capacity 600 \
    --max-units-per-job 1 --timeout-s 2400 -o "$work/link" \
    --portable-paths --report-out "$work/link-report.json.gz" --format json > "$work/stdout.json" || rc=$?
test "$rc" -eq 0 || test "$rc" -eq 3
python3 -I sim/harness/check_report_complete.py "$work/link-report.json.gz" --request "$r/link.json" --corners 11
```
