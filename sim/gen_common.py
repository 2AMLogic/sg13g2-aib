#!/usr/bin/env python3
"""The one write-or-check implementation the repo's file generators share.

Stdlib only; imported, never run. Every generator in `sim/` and `layout/` builds a
`path -> text` mapping and then either writes those files or, with `--check`, compares
them to the committed ones and fails if they differ. That loop was copied once per
generator, and the copies had drifted into three report formats, two output streams and
two ways of reading the flag: three of them tested `"--check" in argv`, so any other
argument meant "write" and a mistyped `--check` silently regenerated a stale tree
instead of reporting it (#227). `write_or_check` is that loop, once.

This module sits next to `sim/pvt_full.py`, which is already the repo's one encoding of
the PVT-FULL corner table and is already imported from both trees -- `layout/` reaches
`sim/` by a `sys.path` insert (`layout/pex/gen_pex_benches.py` does it too).

`seed` lives here for the same reason: `sim/mc/gen_mc.py` and `layout/lvs/gen_reference.py`
both derive a negative control by one anchored substitution, and both carried their own
byte-for-byte copy of it. So do `pwl` and `level_pwl`, the PWL stimulus builders the
clock-path, channel-eye and redundancy-mux generators had each copied (#256) -- the ramp
width and the stimulus end time are parameters here because that is all the three copies
differed in.

`cap_ac` is here because a pad capacitance is two things that must agree (#513): the
single-point AC sweep it is taken at and the `2 pi f` its imaginary admittance is divided
by. The DC-static and PDK I/O-cell generators each carried their own 500 MHz sweep and their
own `500e6` in that conversion; editing the sweep alone would have scaled every reported
capacitance, the graded T-24 included, by the ratio of the two frequencies. Both spellings
now come from the one `CAP_AC_MHZ` here.

`sigma_upper_factor` is here because the per-corner grader (`sim/mc/gen_per_corner.py`) and the
T-16 screen summary (`sim/mc/t16-diag/screen_summary.py`) bound a corner's sigma by the same
factor (#696): a change in only one copy would have made the screen and the graded record
disagree.

`balanced_extreme` is here because the largest or smallest of many ngspice measurements is
one expression shape that two generators had copied (#675): the channel-eye generator's T-01
minimum over its 20 phases and the PEX generator's T-15 spread over 20 arrivals paired the
names the same way and differed only in the fixed `min`. Two rules ride on that pairing --
the calls take two arguments because ngspice's `max` and `min` take no more, and the tree is
balanced because a left-nested chain costs 2^depth -- and a change to either needed two edits.

`FLEET_JOB_CEILING_S` and `FLEET_JOB_OVERHEAD_S` are here because the batch fleet's job
budget is one policy that every generator packs its requests against (#615): the channel-eye,
clock-path and channel-model generators each pinned the same 3600 s / 120 s pair, and the PEX
generator took the channel-eye copy as its own to time its link benches. A fleet policy
change was three coordinated edits, and changing one left the other families' caps, or a
timeout derived from them, on the old budget.
"""
import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _display(path: Path) -> str:
    """`path` relative to the repo root when it is under it, so a report reads
    `STALE: sim/mc/request_t15.json` whatever directory the generator was run from."""
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def write_or_check(outputs, argv=None, base=None, description=None) -> int:
    """Write every generated file, or with `--check` report the stale ones.

    outputs:     {path -> text}. A relative path is resolved against `base`; an absolute
                 one is used as it is. Parent directories are created on write.
    argv:        the argument list, defaulting to `sys.argv[1:]`. Parsed with argparse, so
                 an unknown flag exits 2 having written nothing -- a mistyped `--check`
                 can never regenerate.
    base:        the directory relative output paths are resolved against.
    description: the parser's description, for `--help`.

    Returns 0 when the files were written or every one is fresh, and 1 when `--check`
    found a stale file. Each stale file is one `STALE: <path>` line on stderr; success is
    silent. Callers depend on the exit code, not on the report text.
    """
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--check", action="store_true",
                    help="exit 1 if a generated file is stale, writing nothing")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)

    paths = []
    for key, text in outputs.items():
        path = Path(key)
        if not path.is_absolute():
            if base is None:
                raise ValueError(f"relative output {str(key)!r} needs a base directory")
            path = Path(base) / path
        paths.append((path, text))

    stale = []
    for path, text in paths:
        if args.check:
            if not path.exists() or path.read_text() != text:
                stale.append(path)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
    for path in stale:
        print(f"STALE: {_display(path)}", file=sys.stderr)
    return 1 if stale else 0


def pwl(points) -> str:
    """`points` as the body of a ngspice `pwl(...)` card: `(t_ps, level)` pairs, times in
    picoseconds, written in seconds to six significant figures."""
    return " ".join(f"{t * 1e-12:.6g} {v}" for t, v in points)


def level_pwl(edges, tr_ps, end_ps, init=0):
    """`(t_ps, level)` points for a piecewise-constant level sequence with ramped edges.

    edges:   [(start_ps, level)] -- each edge holds the level it was at until `start_ps`,
             then ramps to `level` over `tr_ps`. An empty list is a flat `init`.
    tr_ps:   the ramp width. A parameter, not a constant, because the stimulus that wants
             it is the generator's, not this module's.
    end_ps:  the stimulus end time; the last level is held out to it so the card covers
             the whole transient rather than ending at the final ramp.
    init:    the level at t = 0, before the first edge.
    """
    pts, cur = [(0, init)], init
    for t, v in edges:
        pts += [(t, cur), (t + tr_ps, v)]
        cur = v
    pts.append((end_ps, cur))
    return pts


def seed(text: str, old: str, new: str, what: str, *, expected: int = 1) -> str:
    """`text` with `old` replaced by `new`, which must match exactly `expected` times (once by
    default, as for a seeded defect); every match is replaced.

    The anchor spans the line it changes (or the part of it the defect is in), so a source
    edit that moves it fails loudly here instead of silently producing a control with no
    defect, the wrong number of defects, or a defect in the wrong place."""
    n = text.count(old)
    if n != expected:
        raise SystemExit(f"{what}: anchor {old!r} matched {n} times in its source, expected {expected}")
    return text.replace(old, new)


CAP_AC_MHZ = 500


def cap_ac(probe: str) -> tuple:
    """`(analysis, expr)` of one pad-capacitance measurement through `probe`.

    `probe` is the zero-volt series source the pad is forced through, used verbatim inside
    `i(...)`. The analysis is the single-point `.ac` at CAP_AC_MHZ and the expression is the
    source's imaginary admittance there divided by 2 pi f -- C = Im(Y) / (2 pi f) -- in
    femtofarads; `vecmax` reduces the one-point vector to the scalar a report stores. The
    step's ac stimulus (`alter` of `<probe>.ac`) and any limit on the measurement stay with
    the caller: the same helper serves the graded T-24 row and the report-only diode and
    PDK-cell capacitances.

    Both spellings of the frequency -- `meg` in the sweep, `e6` in the conversion -- are
    CAP_AC_MHZ, so moving one moves the other (#513).
    """
    return ({"kind": "ac", "args": f"lin 1 {CAP_AC_MHZ}meg {CAP_AC_MHZ}meg"},
            f"vecmax(imag(-i({probe})))/(2*pi*{CAP_AC_MHZ}e6)*1e15")


def balanced_extreme(fn: str, names: list) -> str:
    """`fn` (`max` or `min`) over every name, as one balanced tree of two-argument calls.

    ngspice's `max` and `min` take two arguments and no more -- a twenty-argument call evaluates
    to nothing, as the T-15 column bench's first spread did (layout/pex/README.md). A
    left-nested chain of the two-argument calls costs 2^depth: T-01's 20 phase counts chained
    that way ran past 60 s and then died (`tvprintf failed`), depth 12 took 1 s and this depth-5
    tree 0.01 s (ngspice 47.1). So adjacent names are paired, an unmatched last name is carried
    forward, and the pairing repeats until one expression remains.
    """
    while len(names) > 1:
        names = [f"{fn}({names[k]}, {names[k + 1]})" if k + 1 < len(names) else names[k]
                 for k in range(0, len(names), 2)]
    return names[0]


# The batch fleet refuses a submit whose per-job unit cap exceeds what its whole-job ceiling
# allows (`batch_max_units_per_job_invalid`). The rule is the fleet's own, quoted from that
# refusal: max_units_per_job = floor((max_job_seconds - 120) / options.timeout_s), i.e. a
# 120 s per-job overhead off a 3600 s ceiling. Neither constant is queryable from the client,
# so they are pinned here rather than rediscovered by a rejected submit each time (the
# ceiling is undocumented: 2AMLogic/klayout-tools#4675, still open). The ceiling itself
# assumes the units of a job run serially while the runner runs them concurrently, which is
# why a correct job shape has to be bought with a shorter timeout: #5544, also open.
FLEET_JOB_CEILING_S = 3600
FLEET_JOB_OVERHEAD_S = 120

# Shard jobs a sharded request keeps in flight at once (klt's batch.max_concurrent_jobs).
# Unset, every shard of a split holds a launch reservation against the fleet's shared vCPU
# budget from the start and all of them draw on ONE capacity-wait deadline, so on a
# contended fleet the later shards are lost to batch_no_capacity before any launch is
# admitted (2026-12-24 to 12-27, layout/pex/README.md and sim/mc/README.md). Under a cap
# below the shard count each shard's wait starts with its own launch, so a shard waits out
# the whole capacity wait whatever came before it, and a campaign holds at most this many
# reservations at a time (#680).
FLEET_MAX_CONCURRENT_JOBS = 6


def _chi2_cdf(df, x):
    """Regularised lower incomplete gamma P(df/2, x/2), by its series (no scipy here)."""
    a, x = df / 2, x / 2
    term = total = 1 / a
    for k in range(1, 5000):
        term *= x / (a + k)
        total += term
        if term < 1e-15 * total:
            break
    return total * math.exp(-x + a * math.log(x) - math.lgamma(a))


def sigma_upper_factor(n, confidence=0.95):
    """sqrt((n-1) / chi2_{1-confidence, n-1}): s times this is the one-sided upper
    confidence bound on a normal population's sigma from n draws."""
    df, lo, hi = n - 1, 1e-9, 1e4
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _chi2_cdf(df, mid) < 1 - confidence else (lo, mid)
    return math.sqrt(df / lo)
