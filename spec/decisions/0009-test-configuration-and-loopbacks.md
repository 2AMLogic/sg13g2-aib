# DR-0009: test configuration and the two loopbacks (open question 2)

**Status**: accepted. **Rows**: T-29 and the scope tag of every row.

## The question

How far does a wire-bond loopback distort results relative to the modeled channel, and
is an on-die loopback a better test of the I/O cell?

## Evidence

- The shuttle die is normally wire-bonded (CLAUDE.md). The PDK has no bond-pad model
  (`sg13g2_bondpad` is an empty placeholder, PDK `v0.3.0`) and the repo has no package
  data, so any wire-bond figure is a declared assumption.
- First-order estimate with the declared inputs in `test-configuration.md` (4 nH loop,
  0.5 pF per pin): resonance near 5 GHz and Q of about 2 against a 40-80 Ω driver, which
  is a second-order overshoot of tens of percent, against a 0.25 × VOS limit (T-09). The
  per-pin load is five times the T-24 target. Both are `ANALYSIS`, labeled
  assumption-driven, and replaced by `SIM` once a package assumption exists.
- The modeled channel (`CH-3MM-RC`) is a 50 Ω-class RC line with 30 ps flight time.

## Answer

A wire-bond loopback is a *different, much worse* channel: higher capacitance at both
pins, a series inductance that rings, and bond-pad ESD that is not the die-to-die
cell's. Its results are labeled TC (L2), are not quoted as channel results, and T-09
is expected to fail there. An on-die loopback with a route emulating the channel's R
and C and the real cells at both ends is the better test of the I/O cell, and is the
configuration the spec relies on for TC claims about the cell (T-13, T-14, T-19,
T-20). It cannot show an analog eye (no pin to probe), so its observable is an error
count against sampling phase, supply and temperature.

## Shuttle bonding geometry

The 48 L2 candidates have 30 × 30 µm openings at alternating 46 and
64 µm center spacings. The minimum opening gap is 16 µm and the cell
abutment pitch is 55 µm. Each 35.2 µm square TopMetal2 plate has a
coincident dfpad marker (41/0). The 48 TopVia2 cuts per pad sit outside
the opening because bonding pressure can damage cuts beneath Passiv.
[SG13G2 layout rules, §6.9](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.doc/doc/SG13G2_os_layout_rules.pdf#page=58)

| SG13G2 rule | Evidence on stream `bcaa6882…` |
|---|---|
| Pad.aR, Pad.a1, Pad.bR | The 30 µm opening meets the 30 µm recommended minimum and 150 µm maximum. The 16 µm gap exceeds the 8.4 µm recommendation. |
| Pas.c, Pad.i, Slt.c.TM2 | TopMetal2 encloses Passiv by 2.60 µm against the 2.10 µm minimum. TopMetal2 covers every dfpad. All 48 unslotted-metal width markers cleared. |
| Pad.gR, Pad.kR | The nearest cut edge is 0.25 µm outside Passiv. Both TopMetal1 and Metal5 enclose every cut by at least 1.45 µm inside dfpad, above the 1.40 µm recommendation. The manual names TopMetal1, and the maximum deck uses Metal5. |
| Pad.jR, Pad.d1R | The openings are free of devices. Activ comes within 3.42 µm of an opening. The recommended clearance is 11.20 µm. The maximum deck reports 336 spacing markers. |
| Pad.eR, Pad.fR | The recommendations are 7 µm each for exit width and length. The modular deck reports zero Pad.fR markers on all seven metals. Neither deck implements Pad.eR. Measuring the connected PAD metal at the dfpad boundary gives 48 M2 exits and 24 TX M3 exits only 0.30 µm wide. |
| Pad.d, Pad.dR | Actual opening-to-EdgeSeal spacing depends on die integration. IHP specifies a 7.50 µm minimum and recommends 25 µm for wedge-wedge bonding. The scratch ring exercises Pas.c only as evidence for seal-dependent enclosure. |

**Pad.d1R is a departure, not a pass (EE-key F4, 2026-12-21).** The sibling
`sg13g2-io-ring` (`spec/io-ring.md` at `adcf82ac`) holds the same PDK
recommendation as row CELL.6, no Activ within 11.2 µm of the opening, and its
SIGN.3 keeps a cell unsigned while such a rule is unchecked. This cell is
checked and does not meet it: the clamp Activ sits 3.42 µm from the opening,
7.78 µm short, at all 336 marked sites. Moving the devices clear would need
about that much more cell height or pitch, which T-22 and T-23 do not have:
both pass at zero margin on the drawn 55 × 100 µm bounding box. Their `pass`
grades that box only and carries this departure in its note. No bonding
damage data supports the 3.42 µm clearance.

The regression checks track the open Pad.d1R and Pad.eR shortfalls. L2 bond
map release requires die-level clearance checks and assembly-provider
confirmation of the opening geometry, bonding process and disposition of
these shortfalls. [L2 assembly follow-up](https://github.com/2AMLogic/sg13g2-aib/issues/611) · [Pad regression and foundry results](../../layout/README.md#foundry-pad-stack-check)

## Decision

Define L1 (on-die) and L2 (wire-bond) as in `test-configuration.md`, with the
coverage matrix there. L1 is the primary silicon test; L2 exists to get the loopback
off the die for bring-up and is reported separately.

## Alternatives rejected

- **Wire-bond loopback as the only test.** It would test the package, not the cell, and
  would force T-09 to be relaxed to pass; barred.
- **An on-die loopback with no emulation of the channel** (a zero-length strap). It
  hides the line's R and C from the driver and receiver.
- **Probing the on-die eye.** No on-die probe cell is in scope; the shmoo gives T-20.

## Limits

L1's route reproduces the model's R and C by extraction check; its inductance is not
reproduced. The L2 numbers are assumptions until package data exists.
