# DR-0041: T-01 post-layout failure at mos_ss/1.080V/-40C and the receiver mirror load

**Status**: proposed, for ratification by the merge of the pull request that carries it
(DR-0001; the disposition of issue #577). The builder does not ratify it. It is a **historical
diagnosis, answered by [DR-0042](0042-t01-receiver-change.md)**: DR-0042 was adopted first, and
the failure recorded here does not carry to the redrawn stream ("Outcome" below).
**Numbering**: DR-0041. DR-0040 and DR-0042 are merged; DR-0042 cites this record by number.
**Rows**: T-01 (`SIM`, item 5; its post-layout leg under item 7). **Amends**: nothing. No Target,
Fallback or Stretch cell moves, no limit is relaxed and no recorded result changes: the 32 bit
errors in `layout/pex/records/20261213T064802Z/` stand as the result for that stream.
**Relates to**: DR-0031 (the diagnosed campaign predates its redraw), DR-0033 (T-01's grade),
DR-0042 (the receiver change), #398 (the supply-referenced receiver), #577 (the failure), #591.

## Outcome

- DR-0042 adds a balanced PMOS pair to `aib_rx_data`, qualified with a lumped fixture at
  or slightly above the capacitances diagnosed here (item 3).
- The `delta links` record on the redrawn stream `f9d84ab6…`,
  `layout/pex/records/20261227T232055Z/`, reads `t01_bit_errors` = 0 at all 45 PVT-FULL corners
  with both ends extracted, `mos_ss/1.080V/-40C` included. `7.analog` cites that campaign.
- T-10 passes on the DR-0042 receiver.
- T-14's pooled gate under `SIM-MC` still fails (`signoff/README.md`, item 6). The extracted
  bit-error failure is closed; this record does not claim the T-14 evidence named in item 3.

The context, diagnosis and decision below are as of 2026-12-14, before DR-0042.

## Context

The link-leg campaign extracted every drawn cell in one run and graded T-01 at 45 corners
(`layout/pex/README.md`, "The link legs"). One row fails: at `mos_ss/1.080V/-40C` no sampling
phase of the twenty reads all 127 period bits of both lanes. The best phase misreads 32, where
the schematic side has 6 phases open, and the DOUT edge count falls from 57 to 31. Every other
corner passes, and the pre-layout row passes at all 45. The record did not say which cell or
which parasitics do it.

`layout/pex/t01_localization_probe.py` reads the link request, bench, schematic DUT and tool
versions from the campaign archive. It reads the pre-DR-0040 GDS from the campaign's Git
revision and checks it against the campaign's `layout_sha256`
(`d44ff0ab…`) and all four decks in `layout/pex/replay/20261213T064802Z/` against the
netlist hashes in `record.json` before simulating the failing corner in local ngspice.
The `--reextract` option repeats the single-top extractions and applies the same checks.
The campaign supplies the 45-corner signoff grade.

## Diagnosis

`t01_bit_errors` / `t01_open_phases` / DOUT edges (lanes A and B) at `mos_ss/1.080V/-40C`, the
committed request's own measurements. Every case below ran on 2026-12-14 on that stream.

| Case | Bit errors | Open phases | DOUT edges |
|---|---:|---:|---|
| **Swaps** — the link bench with these drawn cells extracted | | | |
| none (the schematic side) | 0 | 6 | 57 / 57 |
| all four (the record's configuration) | **32** | **0** | 31 / 31 |
| `aib_io_rx` | **32** | **0** | 31 / 31 |
| `aib_io_tx` | 0 | 6 | 57 / 57 |
| `aib_io_rx_clk` | 0 | 6 | 57 / 57 |
| `aib_io_tx_clk` | 0 | 6 | 57 / 57 |
| **Receiver** — `aib_io_rx` extracted alone, with one class of its parasitic cards removed | | | |
| as extracted | **32** | **0** | 31 / 31 |
| every capacitor | 0 | 5 | 57 / 57 |
| every star resistor (set to 1 mΩ) | **32** | **0** | 31 / 31 |
| `C_7` only | **32** | **0** | 31 / 31 |
| `C_8` only | 0 | 4 | 57 / 57 |
| `C_7` and `C_8` together | 0 | 4 | 57 / 57 |
| `CPAD` only | **32** | **0** | 31 / 31 |
| `C_4` (PADI) only | **40** | **0** | 31 / 31 |
| `C_6` (`vrn`) only | **32** | **0** | 31 / 31 |
| `CDOUT` only | **32** | **0** | 31 / 31 |
| `CVDDIO` and `CVSS` | **32** | **0** | 31 / 31 |
| antenna diodes replaced by the DR-0031 `diodevdd_2kv` | **32** | **0** | 31 / 31 |
| **Schematic** — the schematic receiver with what the extraction adds | | | |
| `C_7` and `C_8` as lumped capacitors to ground | 0 | 1 | 57 / 57 |
| PMOS mirror load widened 2x | 0 | 1 | 57 / 57 |
| both | **64** | **0** | 31 / 31 |

1. **Receiver localization.** Extracting just `aib_io_rx` reproduces the failed grade, zero
   open phases and 31 edges per lane. Its best phase is 10, one step earlier than phase 11
   in the all-extracted campaign. The TX-only window moves to phases 04–09 from 03–08
   in the schematic. Either forwarded-clock cell on its own retains phases 03–08.
2. **Mirror-node loading.** `C_7` adds 2.288725 fF at `d2`, the mirror's diode-connected node.
   `C_8` adds 2.706568 fF at `d1`, the differential pair output that drives the DOUT inverter.
   Removing `C_8` alone reopens phases 05–08. Each of those phases read all 127 UIs correctly
   on both lanes. Removing the pair reopens the same four phases. Removing only
   `C_7` leaves the 32-error minimum and zero open phases. Removing `C_4` at PADI
   raises the best-phase error count from 32 to 40, with zero open phases and 31 edges per
   lane in both cases. The pad, supply, output, `vrn`, star-resistance and diode controls
   also leave the eye closed when tested as shown.
   [Measured counts for all 20 phases](../../layout/pex/README.md#the-t-01-failure-which-cells-parasitics-close-the-eye)
3. **Schematic margin.** Adding those capacitances to ground in the schematic reduces the
   error-free window from six sampled phases to one (0.30 to 0.05 UI on this grid). The
   mirror charges `d1`, so a current-limited pull-up there could slow a falling DOUT edge.
   Testing that mechanism would require node-voltage, current and rise/fall measurements.
4. **Residual difference.** Removing every explicit capacitor from the extracted receiver
   restores five phases, one short of the schematic's six. This run retains the star
   resistances and extracted device models, including layout-derived junction areas. Their
   individual effects on that last phase are unresolved.

## Decision

1. **Keep T-01 open** on the diagnosed stream. The receiver extraction reproduces the failure, and its mirror-node
   capacitances contribute under the recorded substrate model. At the time, `7.analog` held the
   `unmet` / `check_failed` grade on that link campaign.
2. **Track the receiver change in #591.**
   - The archived GDS predates the DR-0031 redraw (`model_mismatch` on every report).
     The closure campaign needs a redrawn GDS that includes the receiver change.
   - Doubling the mirror width in the schematic leaves one open phase without the extra
     capacitors and closes the eye with them. The receiver change needs its own tests.
   - A design change brings the item 5 re-runs and a new link campaign; both belong with the
     redraw's own re-run, once.
3. **Close the extracted bit-error failure.** First show that the revised receiver holds
   `t01_bit_errors = 0` at all 45 PVT-FULL corners with two added capacitors in the
   pre-layout receiver for #591. The **adopted fixture** is DR-0042's: **2.76 fF from `d1` to
   SPICE ground (`0`)** and **2.35 fF from `d2` to the same ground**, measured at 0 bit errors
   at 45 of 45 corners in
   [the candidate record](../../sim/channel-eye/records/20261224T054744Z-t01-rx-candidate/README.md)
   (`fixture/`). It replaces the fixture this record **first proposed**, 2.76 fF on `d1` and
   2.34 fF on `d2`: the extracted pair (2.706568 and 2.288725 fF, respectively; 4.995 fF
   together) scaled by 1.021 and rounded to 0.01 fF. The proposed pair has no 45-corner result,
   and the adopted pair's result is not claimed to bound it.
   The extracted-link run uses the deck's own capacitor values and substrate return.
   Then repeat `layout/pex/run_pex.sh delta links`
   on the redrawn GDS with both ends extracted. #591 requires zero bit errors at all 45 corners,
   a committed record cited in `signoff/block-manifest.json` and a re-grade with the pinned grader.
   This test chooses the best of 20 absolute sampling phases. Data can still have an error-free
   phase when its skew relative to the forwarded clock exceeds the limit. Full T-01 closure
   also requires evidence for the revised design against T-14's TX data-to-forwarded-clock skew
   limit of 0.02 UI (20 ps at 1 Gb/s), under its PVT-FULL `SIM-MC` and `PEX` criteria in
   [the target specification](../target-spec.md).
4. **Retain the zero-error bound for the 1 Gb/s per-wire target.** The 32 errors at the failing corner
   are the minimum count over the 20 phases of the simulated pattern. Qualifying the 500 Mb/s fallback
   would need a separate measurement at that rate (DR-0002).

## Alternatives considered

- **Accept the failing corner.** The measured 32 errors exceed the bound of zero.
- **Widen the mirror load now.** Doubling its width in the schematic leaves one phase open
  unloaded and none with the two added capacitors.
- **Discount the failure as an extraction artifact.** Removing the two extracted capacitors
  together reopens the eye. Their values also narrow the schematic window when added to
  ground. The cause of the remaining one-phase difference after removing every capacitor
  from the extraction is open.
- **Tie the substrate in the bench.** The extracted capacitors return to `vsubs`, which
  has a 1 TΩ DC tie to ground in the receiver. Their currents depend on the rate of change of
  each node's voltage relative to that reference. The attempted hard tie failed to converge
  (`timestep too small` at the transient operating point). Its effect on T-01 remains unmeasured. The lumped
  schematic control uses ground as its return.

## Evidence

`layout/pex/t01_localization_probe.py` and its table in `layout/pex/README.md` ("The T-01
failure: which cell's parasitics close the eye"); the link record
`layout/pex/records/20261213T064802Z/`; the item 5 CH record
`sim/channel-eye/records/20261212T210051Z-ch/`.
