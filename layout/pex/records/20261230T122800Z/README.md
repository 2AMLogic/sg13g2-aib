# DR-0043 data RX pin load with all nearby VDDIO metal

The complete 500 MHz pin reaches **109.092 fF**, exceeding the 100 fF T-24 limit by **9.092 fF** at FF, 1.08 V, 125 °C and PAD at VDDIO. **61 of 135** readings exceed the limit: all 45 at full-supply PAD bias and 16 at half supply. This record supersedes the pin numbers of the [TopMetal1-only record](../20261230T075017Z/README.md), which stays unchanged as evidence of that model.

## Evidence status: derived and local, supplementary only

The table below is **derived**, not a new 45-corner simulation. It adds 3.661 fF to each reading in the archived [pin report](../20261230T075017Z/pin-report.json.gz). That report ran locally. In the [pin bench](pin.cir) VDDIO and vsubs are AC grounds, so capacitance moved onto PAD adds linearly. Two single-corner probes with the corrected netlist match the derived values to the printed precision: [SS / 1.32 V / -40 °C](probe-ss-report.json.gz) and [FF / 1.08 V / 125 °C](probe-ff-report.json.gz). A fleet replay is still outstanding ([2AMLogic/klayout-tools#12243](https://github.com/2AMLogic/klayout-tools/issues/12243)); no submission was made for this correction.

| PAD bias | Min over PVT (fF) | TT, 1.20 V, 27 °C (fF) | Max over PVT (fF) | Within 100 fF |
| --- | ---: | ---: | ---: | ---: |
| 0 | 94.182 | 95.565 | 97.022 | 45/45 |
| VDDIO/2 | 97.868 | 99.318 | 101.090 | 29/45 |
| VDDIO | 102.745 | 105.290 | 109.092 | 0/45 |

[Derived values](pin-shift.json)

## Field model

The VDDIO electrode now holds every Metal1 to TopMetal1 rectangle of the labelled VDDIO net in the unit GDS, including the west Metal5 pickup. The filled runs also fill adjacent-level VDDIO overlaps as a via bound. Other settings follow the earlier record. [Field geometry and results](field.json)

| Surface mesh | PAD to substrate (fF) | PAD to VDDIO (fF) | Total (fF) |
| ---: | ---: | ---: | ---: |
| 2 µm | 12.337 | 17.688 | 30.025 |
| 1 µm | 12.304 | 17.079 | 29.383 |
| 0.65 µm | 12.300 | 16.711 | 29.011 |

The total is still falling with refinement, by 0.372 fF on the last step. The deficit is far larger than that step.

- **Landing partition.** The deck deducts crossover area only between distinct nets, so PAD wiring over or under the landing no longer removes landing area. The term removed from the raw 52.090137 fF shunt is 37.460 fF.
- **Crossover counted once.** The landing overlaps VDDIO Metal4. The 0.041 fF deck crossover already sits in the extracted PAD-VDDIO capacitor, so it is subtracted from the field's mutual term.
- **VSS bound.** Also holding all VSS Metal1 to TopMetal1 at AC ground raises the 2 µm total by 0.322 fF. This is not included above and would increase the deficit.
- **Not modelled.** Other non-supply conductors are absent from the field solve, so their shielding is not credited.

## Scope of the other electrical results

The pulse, column-feed, rail-edges, DC-static and channel reports in the [earlier record](../20261230T075017Z/README.md) used the **TopMetal1-only** field model (25.103 fF). They have not been re-run with this model. The corrected netlists for that replay are [rx.spice](rx.spice), [rx_pulse.spice](rx_pulse.spice) and [rail-edges/rx_pulse.spice](rail-edges/rx_pulse.spice).

## Replay

From the repository root. The field solve takes about ten minutes.

```bash
set -e
source sim/harness/env.sh
export OPENBLAS_NUM_THREADS=2
old=layout/pex/records/20261230T023046Z
prev=layout/pex/records/20261230T075017Z
r=layout/pex/records/20261230T122800Z
t=layout/pex/t24
work=$(mktemp -d)
sha256sum -c "$r/SHA256SUMS"
uv run --no-project --python 3.12 --with ngsolve==6.2.2608 --with klayout==0.30.14 \
    python -I "$t/rx_landing.py" "$old/rx.gds" > "$work/field.json"
python3 -I "$t/compose_rx.py" "$old" "$old/access.json" --field "$work/field.json" \
    --check "$r/rx.spice" > "$work/rx.spice"
python3 -I "$t/shift_pin.py" "$prev/pin-report.json.gz" "$prev/rx.spice" "$r/rx.spice"
for tag in ss ff; do
    rc=0
    uv run --no-project --with klayout-tools==0.10.0 --with klayout==0.30.14 klt sim "$r/probe-$tag.json" \
        --backend local -o "$work/$tag" --portable-paths --report-out "$work/$tag.json.gz" \
        --format json > "$work/stdout.json" || rc=$?
    test "$rc" -eq 3  # one unit; the pin limit is exceeded
done
```
