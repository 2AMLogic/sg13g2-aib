# dc-static record 20261228T013832Z (T-06 / T-07 / T-08 / T-11 / T-24 / T-28): the DR-0042 re-run

**Simulated, pre-layout, PVT-FULL.** The re-run that the DR-0042 receiver adoption implied
(#591, PR #646): `design/aib_rx_data.spice` is `b73d51e4…`, the #398 supply-referenced
stage with the balanced PMOS pair from VDDIO (`XMpp`, `XMpn`, 0.75 um / 0.25 um, drains on
`d1` and `d2`) that DR-0042 adopted for the extracted T-01 failure at `mos_ss/1.080V/-40C`.
The pad is the DR-0034 cell (`design/aib_pad_esd.spice` at `415582ef`, conducting
`diodevdd_2kv` at `XDp2`). Every other netlist in `environment.netlist_closure` is unchanged
from the superseded record.

- **Request**: `request.json` (the committed one, copied verbatim), 45 corners = 5 MOS
  bundles x VDDIO 1.08/1.20/1.32 V x -40/27/125 C, 18 graded measurements over 5 steps.
- **Fleet**: `sim/dc-static/run_dc_static.sh nominal` (the shared harness,
  `--backend batch --wait-for-capacity 600 --max-units-per-job 45`), one unsharded job,
  `klt-sim-07f1727f0a9a` on an m6i.4xlarge (20 s), client and runner klt 0.10.0
  (`runner_compatibility: match`), ngspice 47, PDK v0.3.0, `klt` exit 0.
- **Superseded**: `records/20261205T073331Z/` (`aib_rx_data.spice` at `7863828c`), which
  stays committed as append-only evidence.
- **Reproduce**: `sim/dc-static/run_dc_static.sh nominal`.

## Result: all six rows pass at 45/45 corners, 810/810 measurements

| Row | Worst reading (binding corner) | Against | `20261205T073331Z` |
|---|---|---|---|
| T-06 | `drv_ld.t06_voh_droop_v` 0.0751 V, `t06_vol_v` 0.0727 V (ss/1.08 V/125 C) | `max` 0.1 V | bit-identical |
| T-07 | TX `lk_0.t07_t28_ipin_a` 0.842 uA (ff/1.32 V/125 C); RX `lk_10.t07_rx_ipin_a` 0.172 uA | `max` 1 uA | TX bit-identical; RX 0.171 -> 0.172 uA |
| T-08 | `t08_rout_up_ohm` 42.86, `t08_rout_dn_ohm` 44.38 ohm (ff/1.32 V/-40 C), per-corner 42.86-75.10 / 44.38-72.75 ohm | 40-80 ohm | bit-identical |
| T-11 | `t11_hyst_mv` 0.0033 mV (ff/1.32 V/-40 C) | `max` 60 mV | 0.0017 -> 0.0033 mV |
| T-24 | `cap_10.t24_cpin_ff` **87.54 fF** (ff/1.08 V/125 C); 64.57 / 72.60 / 87.54 fF at pad 0 / VDDIO/2 / VDDIO | `max` 100 fF | 62.23 / 69.95 / 86.57 fF |
| T-28 | `t28_rpu_ohm` 11.68, `t28_rpd_ohm` 11.57 kohm (ff/1.32 V/-40 C), per-corner 11.68-15.30 / 11.57-14.93 kohm | 10-20 kohm | bit-identical |

What moved is the receiver: the pair's two devices at `d1` / `d2` add 2.34 / 2.65 / 0.97 fF
to the data RX pad capacitance at the three biases (T-24 margin 13.43 -> 12.46 fF at full
bias) and move `t11_hyst_mv` by 1.6 uV. T-06, T-08 and T-28 are the TX legs and do not
contain `aib_rx_data`; they are bit-identical. T-24 remains the schematic estimate: the pad
landing, routing and package are not in it, and the extracted pin capacitance is open on
#551 (`layout/pex/README.md`, "Substrate reference of the T-24 benches").

## Fleet note

The first submit (01:25Z) was refused for fleet capacity (`batch_no_capacity`: the 600 s
wait expired behind a queue of 20 to 37 waiting launches against the fleet's 640 vCPU
budget) and wrote no record; the harness printed its `DC_STATIC_WORK=… DC_STATIC_RESUME=1`
line and the resumed submit at 01:38Z is this record. Nothing ran locally. The request
states `batch.capacity_wait_s: 600`; the pacing field `max_concurrent_jobs` is not set
here because a single unsharded job has nothing to pace.
