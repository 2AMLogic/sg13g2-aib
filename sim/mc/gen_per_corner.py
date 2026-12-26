#!/usr/bin/env python3
"""Per-corner reading of the graded Monte Carlo records (T-10, T-13, T-14, T-15, T-16).

Stdlib only. `python3 -I sim/mc/gen_per_corner.py [--check]` writes (or checks)
`per_corner.md`: one table per graded STAT row, one row per PVT-FULL corner, read from
the committed `report.json.gz` of the record, and beside each the same reading of the
record's negative control from `report_ctl.json.gz`. `klt yield` pools the 45 corners into one
distribution ("a worst-case envelope rather than a distribution anyone sampled",
sim/mc/README.md), so the pooled record cannot say which corners carry the out-of-limit
draws or miss the mismatch gate. Every per-corner column that the record
does carry (`by_corner` mean and sigma) is cross-checked, and the two it does not
carry (out-of-limit count, margin-ranked worst draw) are derived from the per-draw
entries, the same margin ranking `klt`'s `worst_case` uses.

T-13 and T-14 are the 2026-11-12 pre-layout TX-output records (#136), on the pad cell that
predates the XResd change and DR-0031. Their tables add each corner's sigma-to-spec and its
one-sided 95 % lower bound (DR-0019); the generator fails when the bound DR-0019 cites at the
lowest-scoring corner of T-13, T-14, or of the historical T-15 / T-16 records it also cites,
does not reproduce from the draws.

The nominal tables also grade each corner's sigma window, on the point estimates and at a
one-sided 95 % chi-square upper bound on each corner's sigma, and for T-15 and T-16 the
computed grade is checked against the record metadata, the item 6 manifest and -- where the
request declared `monte_carlo.window_scope: "per_corner"` with `k_sigma` -- the window `klt
sim` graded natively for the same draws (`by_corner[].sigma_window`, `failing_corners`).

The control tables are cross-checked the same way, and against `yield.json`: the control's
empirical yield there must be what the per-draw margins give, and its verdict must be
`detected`. A control that does not detect leaves a yield report that cannot show its bench
is sensitive to the degradation it claims to catch (#493), so it fails this script, and CI,
instead of waiting for a reader.

The MOS-plus-poly-resistor-mismatch campaigns of #524 (`RMM_RECORDS`) are tabled the same way,
without a control table, beside the MOS-only campaign each repeats: that campaign's sigma and
bounded margin are two further columns, and the paragraph above each table states how far the
resistor sections moved the spread.

The generator reads the committed evidence without modifying it.
"""

import gzip
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import gen_common  # noqa: E402  (write_or_check)
import pvt_full  # noqa: E402

# The graded STAT rows (sim/mc/README.md). T-10 passes on the #398 adoption record
# (the supply-referenced cell landed from the #386 study). T-15 / T-16 are the 2026-12-08
# re-run of the DR-0035 campaigns (#518, DR-0037): the same benches, cells and seeds as the
# 2026-12-05 records, at 200 / 1000 draws per corner with the per-corner 7-sigma window
# declared to `klt sim`. They supersede `20261205T103200Z-t15` / `-t16`, which stay
# committed as append-only evidence. T-19 fails and is out of scope; T-13 / T-14 are the
# 2026-11-12 TX-output records (#136), pre-layout and on the pad cell that predates the
# XResd change and DR-0031 (4.5 um dpantenna, 2 um XResd, TX driving PADI).
RECORDS = [
    ("T-10", "receiver threshold", "records/20261123T092848Z-t10"),
    ("T-13", "TX data-to-data skew (unloaded pair, current pad)", "records/20261210T000625Z-t13"),
    ("T-14", "TX data-to-clock skew (unloaded pair, current pad)", "records/20261210T000625Z-t14"),
    ("T-15", "RX data-to-data skew (CH)", "records/20261208T151641Z-t15"),
    ("T-16", "RX data-to-clock skew (CH)", "records/20261208T151641Z-t16"),
]

# The MOS-plus-poly-resistor-mismatch campaigns (#524): each repeats one of the two T-15 /
# T-16 records above at the same bench, seed, draw count and window, with the PDK's
# `res_<x>_mismatch` sections selected beside `mos_<c>_mismatch`. Each is tabled with the
# MOS-only campaign it repeats beside it, and runs no control of its own: the bench's control
# is the one the MOS-only record ran (`report_ctl.json.gz` there).
RMM_RECORDS = [
    ("T-15", "RX data-to-data skew (CH), MOS + poly-resistor mismatch (#524)",
     "records/20261224T014451Z-t15-rmm", "records/20261208T151641Z-t15"),
    ("T-16", "RX data-to-clock skew (CH), MOS + poly-resistor mismatch (#524)",
     "records/20261224T060329Z-t16-rmm", "records/20261208T151641Z-t16"),
]

# DR-0019 cites, per skew row, the 95 % lower bound on sigma-to-spec at the lowest-scoring
# corner of these records (T-15 / T-16: the 2026-11-23 records that DR-0035's current ones
# supersede, so they are checked but not tabled).
DR19_TABLED = ("T-13", "T-14")
DR19_CITED = {"T-13": "records/20261112T080126Z-t13", "T-14": "records/20261112T080126Z-t14",
              "T-15": "records/20261123T093311Z-t15", "T-16": "records/20261123T093311Z-t16"}

# The record's own pooled and per-corner figures reproduce bit-for-bit from the
# per-draw entries with statistics.fmean/stdev; the tolerance only leaves float
# slack for a summation-order change, so even a pstdev/n-2 slip (a 4e-6 relative
# error on these records) fails loudly.
REL_TOL = 1e-12

PREAMBLE = """\
# Per-corner Monte Carlo reading: T-10, T-13, T-14, T-15, T-16

Generated by `sim/mc/gen_per_corner.py` from the committed `report.json.gz` and
`report_ctl.json.gz` of each record
(`python3 -I sim/mc/gen_per_corner.py`). CI runs the generator's freshness check.

`klt yield` pools the 45 PVT-FULL corners of each graded STAT row into one distribution
("a worst-case envelope rather than a distribution anyone sampled", `sim/mc/README.md`), so
a pooled record cannot say which corners carry the out-of-limit draws. For every
corner this document tables the draw count, the per-corner mean and sample sigma (n-1, the
convention `klt` reports, pooled and in `by_corner`), the margin-ranked worst draw (the
same definition `klt`'s `worst_case` uses) and the count of draws outside the row's limits.
Every draw is explicitly labelled with its corner in the record (`corner_id` plus the typed
`process` / `supply_v` / `temperature_c` and `monte_carlo.sample_index`), so no corner is
inferred from sample order. The generator cross-checks each table's totals against the
record's own pooled `monte_carlo` block and `failed` count, and every per-corner mean and
sigma against its `by_corner` entry; a mismatch fails the script. The sigma-window
margin is the smaller distance from either end of the corner's mean ± target sigma
window to the corresponding limit. Negative margins miss the gate (DR-0035).

Beside each nominal table stands the record's negative control, read the same way from its
own report and ordered by absolute control mean, smallest first, with the draw that comes closest to its
limit. Its totals are cross-checked against the control report, and its empirical yield and
verdict against `yield.json`; a control that does not read `detected` there fails the
script (#493).

T-10 is the 2026-11-23 record of the #398 receive split (the supply-referenced receiver) and
passes at +-60 mV / 3 sigma with no out-of-limit draw on any corner. T-15 and T-16 are the
2026-12-08 re-run of the DR-0035 campaigns on the DR-0034 pad with the implemented TX on PAD
(#518, DR-0037): the same benches, cells and seeds as the 2026-12-05 records, at 200 (T-15)
and 1000 (T-16) draws per corner, with the 7-sigma window declared to `klt sim` at every
corner. Their corner windows include MOS mismatch only; the poly-resistor mismatch is measured
beside them in the #524 sections below, and diode mismatch remains unquantified (PDK v0.3.0
has no per-instance diode mismatch model). Their controls, an extra 1.5 pF at the degraded
lane's receiver pad node, put every draw at every corner outside the limit. The records they
supersede (2026-12-05 on this pad; the 2026-11 re-runs on the split cells and the antenna-diode
pad, TX behind a second `XResd`) and the failing 2026-11-08 T-10 record stay committed as
append-only evidence. All five tables say where the binding corner sits.

Each #524 section repeats one of the T-15 and T-16 campaigns with the PDK's poly-resistor
mismatch sections selected beside the MOS ones, at the same bench, seed, draw count and
window, so it stands beside the MOS-only campaign it repeats: that campaign's sigma and
bounded margin are two further columns, and the paragraph above each table states how far the
resistor sections moved the spread. None ran a control of its own; the bench's control is the
one the MOS-only record beside it ran.

"""


def supply_mv(draw) -> float:
    """The one supply value a draw's `supply_v` carries, in volts.

    T-10 records a single rail; T-15 / T-16 record the six `vdd_*` rails, which move in
    lockstep on the grid (`sim/mc/README.md`). Rails that do not collapse to one value
    are an error, not something to average: the corner label would be a lie.
    """
    values = sorted(set(draw["supply_v"].values())) if isinstance(draw["supply_v"], dict) else [draw["supply_v"]]
    if len(values) != 1:
        raise SystemExit(f"supply rails do not collapse to one value, cannot label the corner: {draw['supply_v']}")
    return values[0]


def corner_label(draw) -> str:
    """`sf/1.320V/125C`, from the typed fields, not by parsing `corner_id` -- whose supply
    part has two shapes across these records (`1.080V` vs six `vdd_*=<n>V` rails)."""
    return f'{draw["process"]}/{supply_mv(draw):.3f}V/{draw["temperature_c"]}C'


def corner_key(corner_id: str) -> str:
    """The per-corner id a draw's `corner_id` carries: the id minus its `/mc<N>` suffix,
    the same key the record's `by_corner` block is keyed on."""
    return corner_id.rsplit("/mc", 1)[0]


def check_corner_id(draw):
    """The typed fields and the `corner_id` must agree, so the two id shapes cannot drift
    apart from the fields the label is built from."""
    key = corner_key(draw["corner_id"])
    process, temp = key.split("/")[0], key.rsplit("/", 1)[1]
    if process != draw["process"] or temp != f'{draw["temperature_c"]}C':
        raise SystemExit(f'corner_id {draw["corner_id"]!r} disagrees with its typed fields '
                         f'(process {draw["process"]!r}, temperature {draw["temperature_c"]}C)')


def check_close(mine, ref, what):
    if not math.isclose(mine, ref, rel_tol=REL_TOL):
        raise SystemExit(f"{what}: computed {mine!r} but the record carries {ref!r}")


def check_native_window(rel, g, entry, lo, hi, target):
    """The window `klt sim` graded natively for this corner (`by_corner[].sigma_window`,
    present when the request declared `monte_carlo.window_scope: "per_corner"` with
    `k_sigma`; null on records whose request did not) must say what this script computes
    from the same draws, so the two readings cannot drift apart."""
    window = entry.get("sigma_window")
    if window is None:
        return
    what = f'{rel}: {g["label"]} native sigma window'
    if window["k"] != target:
        raise SystemExit(f"{what}: klt graded {window['k']:g} sigma but the row's target is {target:g}")
    check_close(window["low"], g["mean"] - target * g["sigma"], f"{what} lower edge")
    check_close(window["high"], g["mean"] + target * g["sigma"], f"{what} upper edge")
    check_close(window["margin"], min(window["low"] - lo, hi - window["high"]), f"{what} margin")
    if (window["status"] == "fail") != (window["margin"] < 0):
        raise SystemExit(f'{what}: margin {window["margin"]:+.3f} but klt graded it {window["status"]!r}')


def max_reach(groups) -> float:
    """The largest |draw - mean| / sigma over every corner's draws: how far into its own
    tail a record's draws reach, which is all the normality reading can test."""
    return max(abs(v - g["mean"]) / g["sigma"] for g in groups.values() for v in g["vals"])


def limits_text(limits, unit) -> str:
    lo, hi = limits.get("min"), limits.get("max")
    if lo is not None and hi is not None and lo == -hi:
        return f"+-{-lo:g} {unit}"
    if lo is not None and hi is not None:
        return f"[{lo:g}, {hi:g}] {unit}"
    return (f"<= {hi:g} {unit}" if lo is None else f">= {lo:g} {unit}")


def corner_sigma_to_spec(vals, limits):
    """Nearest-limit distance over the corner's own sample sigma (n-1), a point estimate with
    no confidence penalty: the figure the pooled `klt yield` score cannot give, because the
    pooled sigma mixes the corners' mean shifts into the mismatch spread."""
    mean, sigma = statistics.fmean(vals), statistics.stdev(vals)
    dists = [d for d in (limits.get("max") is not None and limits["max"] - mean,
                         limits.get("min") is not None and mean - limits["min"]) if d is not False]
    return min(dists) / sigma if dists else math.inf


def sigma_lower_95(distance: float, n: int) -> float:
    """Invert the one-sided noncentral-t test for an inward distance in sample sigmas.

    With R ~ chi(n-1) and independent Z ~ N(0,1), the lower bound is the 5th
    percentile of distance * R / sqrt(n-1) - Z / sqrt(n). For a two-sided
    limit the percentile increases with distance, so the nearer limit binds.
    """
    if math.isinf(distance):  # No finite limit on the measurement.
        return distance
    df = n - 1
    mode = math.sqrt(df - 1)
    # Integrate the chi density around its mode. Its log curvature is <= -1,
    # so the tails beyond 12 units have negligible mass. Resolve both the
    # density and the conditional normal CDF when the observed distance is large.
    left, right = max(0.0, mode - 12), mode + 12
    slope = distance / math.sqrt(df)
    scale = math.sqrt(n / 2)
    panels = 2 * math.ceil((right - left) * max(8, 4 * abs(slope) * scale))
    step = (right - left) / panels
    log_norm = (1 - df / 2) * math.log(2) - math.lgamma(df / 2)
    # Composite Simpson weights for the integral over R.
    terms = []
    for i in range(panels + 1):
        r = left + i * step
        if r == 0 and df > 1:
            continue
        log_power = (df - 1) * math.log(r) if df > 1 else 0.0
        density = math.exp(log_norm + log_power - r * r / 2)
        weight = 1 if i in (0, panels) else (4 if i % 2 else 2)
        terms.append((slope * r, density * weight * step / 3))

    # Conditional on R, the percentile lies between the two extreme means
    # (on the integration interval) shifted by the standard normal 5th percentile.
    shift = statistics.NormalDist().inv_cdf(0.05) / math.sqrt(n)
    lo, hi = sorted((slope * left + shift, slope * right + shift))
    for _ in range(45):
        mid = (lo + hi) / 2
        cdf = sum(w * math.erfc((mean - mid) * scale) for mean, w in terms) / 2
        if cdf < 0.05:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def lowest_bound(vals_by_corner, limits):
    """(sigma-to-spec, corner label, 95 % lower bound) at the lowest-scoring corner."""
    scores = []
    for label, vals in vals_by_corner.items():
        score = corner_sigma_to_spec(vals, limits)
        scores.append((score, label, sigma_lower_95(score, len(vals))))
    return min(scores)


def cited_bounds() -> dict:
    """DR-0019's comparison table: row -> the lower bound cited in its final column."""
    decision = HERE.parents[1] / "spec/decisions/0019-skew-definition-for-14-sigma-peak-to-peak.md"
    cited = {}
    for line in decision.read_text().splitlines():
        if line.startswith("| T-"):
            cells = line.strip("|").split("|")
            cited[cells[0].strip()] = cells[-1].strip()
    return cited


def check_cited(row, cited) -> None:
    """DR-0019's cited bound for `row` must reproduce from the committed draws."""
    rel = DR19_CITED[row]
    with gzip.open(HERE / rel / "report.json.gz", "rt") as f:
        report = json.load(f)
    graded = [m for m in report["measurements"] if m["limits"] is not None]
    if len(graded) != 1:
        raise SystemExit(f"{rel}: expected one graded measurement for {row}, found {len(graded)}")
    name = graded[0]["name"]
    groups = {}
    for draw in report["corners"]:
        found = [m for m in draw["measurements"] if m["name"] == name]
        if len(found) != 1 or found[0].get("value") is None:
            raise SystemExit(f'{rel}: draw {draw["corner_id"]!r} carries no numeric {name!r}')
        groups.setdefault(corner_key(draw["corner_id"]), []).append(found[0]["value"])
    _, label, bound = lowest_bound(groups, graded[0]["limits"])
    if f"{bound:.2f}" != cited[row]:
        raise SystemExit(f"{row}: DR-0019 cites {cited[row]} at the lowest-scoring corner, "
                         f"but the draws of {rel} at {label} give {bound:.2f}")


def graded_section(row, title, rel, manifest) -> str:
    """The markdown section for one record: one table per graded measurement."""
    path = HERE / rel / "report.json.gz"
    with gzip.open(path, "rt") as f:
        report = json.load(f)
    graded = [m for m in report["measurements"] if m["limits"] is not None]
    if not graded:
        raise SystemExit(f"{rel}: no graded measurement to table")
    parts = []
    for meas in graded:
        parts.append(measure_section(row, title, rel, report, meas, manifest))
        parts.append(control_section(rel, meas["name"], meas["unit"]))
    return "".join(parts)


def control_section(rel, name, unit) -> str:
    """The negative control of one graded measurement: per corner, smallest absolute control mean first.

    Reads `report_ctl.json.gz` beside the nominal report and cross-checks it the way the
    nominal table is (per-corner and pooled figures against the control report's own
    blocks), then `yield.json`: the control's empirical yield must be what the per-draw
    margins give, and its verdict must be `detected` -- a control that does not detect is
    the defect #493 filed, and it fails here rather than in a reader's hands.
    """
    with gzip.open(HERE / rel / "report_ctl.json.gz", "rt") as f:
        control = json.load(f)
    found = [m for m in control["measurements"] if m["name"] == name]
    if len(found) != 1:
        raise SystemExit(f"{rel}: the control report carries {len(found)} rollups of {name!r}, expected 1")
    cmc = found[0]["monte_carlo"]
    groups = {}
    for draw in control["corners"]:
        check_corner_id(draw)
        key = corner_key(draw["corner_id"])
        group = groups.setdefault(key, {"label": corner_label(draw), "vals": [], "outs": 0, "margin": None})
        found = [m for m in draw["measurements"] if m["name"] == name]
        if len(found) != 1 or found[0].get("value") is None or found[0].get("margin") is None:
            raise SystemExit(f'{rel}: control draw {draw["corner_id"]!r} carries no numeric {name!r} '
                             f"with a margin; the control table would be silent about it")
        group["vals"].append(found[0]["value"])
        group["outs"] += found[0]["margin"] < 0
        margin = found[0]["margin"]
        if group["margin"] is None or margin > group["margin"][1]:
            group["margin"] = (found[0]["value"], margin)
    by_corner = {b["corner_id"]: b for b in cmc["by_corner"]}
    if set(groups) != set(by_corner):
        raise SystemExit(f"{rel}: control per-draw corner keys and by_corner keys differ")
    for key, g in groups.items():
        b = by_corner[key]
        if len(g["vals"]) != b["n"]:
            raise SystemExit(f'{rel} control {g["label"]}: {len(g["vals"])} draws but by_corner carries n={b["n"]}')
        check_close(statistics.fmean(g["vals"]), b["mean"], f'{rel} control {g["label"]} mean vs by_corner')
        check_close(statistics.stdev(g["vals"]), b["stddev"], f'{rel} control {g["label"]} sigma vs by_corner')
    all_vals = [v for g in groups.values() for v in g["vals"]]
    n, outs = len(all_vals), sum(g["outs"] for g in groups.values())
    check_close(statistics.fmean(all_vals), cmc["mean"], f"{name} control pooled mean")
    check_close(statistics.stdev(all_vals), cmc["stddev"], f"{name} control pooled sigma")
    if n != cmc["n"] or outs != control["failed"]:
        raise SystemExit(f"{name} control: {n} draws / {outs} outside limits but the control report "
                         f'carries n={cmc["n"]} / failed={control["failed"]}')
    graded = [m for m in json.loads((HERE / rel / "yield.json").read_text())["measurements"] if m["name"] == name]
    if len(graded) != 1:
        raise SystemExit(f"{rel}: yield.json carries {len(graded)} rollups of {name!r}, expected 1")
    nc = graded[0]["negative_control"]
    if nc["n"] != n or nc["errored"] != cmc["errored"]:
        raise SystemExit(f"{name} control: {n} draws / {cmc['errored']} errored but yield.json carries "
                         f'n={nc["n"]} / errored={nc["errored"]}')
    if not math.isclose(nc["yield"]["empirical"]["estimate"], (n - outs) / n, abs_tol=1e-9):
        raise SystemExit(f"{name} control: {outs} of {n} draws outside the limits but yield.json reads "
                         f"an empirical control yield of {nc['yield']['empirical']['estimate']}")
    if nc["verdict"] != "detected":
        raise SystemExit(f"{rel}: the negative control of {name} reads {nc['verdict']!r} in yield.json; "
                         "a yield report whose control does not detect cannot show its bench is "
                         "sensitive to the degradation it claims to catch (#493)")

    rows = sorted(groups.values(), key=lambda g: abs(statistics.fmean(g["vals"])))
    per_corner = {len(g["vals"]) for g in groups.values()}
    corners = len(groups)
    shape = (f"{corners} corners x {per_corner.pop()} draws" if len(per_corner) == 1
             else f"{n} draws, non-uniform per corner")
    return "\n".join([
        f"**Negative control** (`report_ctl.json.gz`): {nc['description']}.",
        "",
        f"Record `{rel}/`: {shape}, {outs} outside the limits ({100 * outs / n:.1f} %), "
        f"pooled mean {cmc['mean']:.3f} {unit}, pooled sigma (n-1) {cmc['stddev']:.3f} {unit}. "
        f"`klt yield` reads `{nc['verdict']}` (control yield "
        f"{nc['yield']['empirical']['estimate']:.4f} of {n} against nominal "
        f"{nc['nominal_empirical_estimate']}). The corner with the smallest absolute control mean is `{rows[0]['label']}` "
        f"(mean {statistics.fmean(rows[0]['vals']):.3f} {unit}).",
        "",
        f"| Corner | Draws | Outside limits | Mean ({unit}) | Sigma ({unit}, n-1) | "
        f"Largest margin ({unit}) |",
        "|---|---:|---:|---:|---:|---:|",
    ] + [f"| {g['label']} | {len(g['vals'])} | {g['outs']} | "
         f"{statistics.fmean(g['vals']):.3f} | {statistics.stdev(g['vals']):.3f} | {g['margin'][1]:.3f} |"
         for g in rows]) + "\n\n"


def rmm_section(row, title, rel, base_rel, manifest) -> str:
    """One MOS-plus-poly-resistor-mismatch record (#524): its nominal table with the MOS-only
    campaign it repeats beside each corner (`measure_section(compare=...)`). No control
    table: the record ran none (RMM_RECORDS)."""
    with gzip.open(HERE / rel / "report.json.gz", "rt") as f:
        report = json.load(f)
    with gzip.open(HERE / base_rel / "report.json.gz", "rt") as f:
        base = json.load(f)
    graded = [m for m in report["measurements"] if m["limits"] is not None]
    if len(graded) != 1:
        raise SystemExit(f"{rel}: expected one graded measurement, found {len(graded)}")
    name = graded[0]["name"]
    base_graded = [m for m in base["measurements"] if m["name"] == name and m["limits"] is not None]
    if len(base_graded) != 1 or base_graded[0]["limits"] != graded[0]["limits"]:
        raise SystemExit(f"{rel}: {base_rel} does not grade {name} against the same limits")
    return measure_section(row, title, rel, report, graded[0], manifest,
                           compare=(base_rel, campaign_groups(base_rel, base, name)))


COVERAGE_GAP_PREFIX = "Item 6 statistical coverage open"


def check_grade_block(rel, what, margins, grade):
    """One grade block of `record.json` (`per_corner`, the point estimates, or
    `per_corner_bound`, the one-sided bound) must name the binding corner, the corners
    below target and the minimum margin this script computes from the draws."""
    binding = min(margins, key=margins.get)
    failures = sorted(corner for corner, margin in margins.items() if margin < 0)
    if grade["binding_corner"] != binding or grade["corners_below_target"] != failures:
        raise SystemExit(f"{rel}: record.json must name {binding} and corners below target "
                         f"{failures} in {what}")
    check_close(margins[binding], grade["min_margin_ps"], f"{rel}: minimum {what} margin")


def check_skew_grade(row, rel, sigma_margins, bound_margins, factors, manifest):
    """Require the nominal record and item 6 to reflect the per-corner grade."""
    expected = {f"{process}/{supply:.3f}V/{temp}C"
                for process in pvt_full.PROCESS for supply in pvt_full.SUPPLY_V
                for temp in pvt_full.TEMPERATURE_C}
    if set(sigma_margins) != expected:
        raise SystemExit(f"{rel}: nominal draws do not cover PVT-FULL")

    result = json.loads((HERE / rel / "record.json").read_text())["result"]
    bound = result.get("per_corner_bound")
    if bound is not None:
        if len(set(factors.values())) != 1:
            raise SystemExit(f"{rel}: corners carry different draw counts, so no one sigma bound factor applies")
        if not math.isclose(bound["sigma_upper_factor"], next(iter(factors.values())), rel_tol=1e-9):
            raise SystemExit(f"{rel}: record.json states sigma bound factor {bound['sigma_upper_factor']!r} "
                             f"but {next(iter(factors.values()))!r} follows from the draw count")
        check_grade_block(rel, "bounded sigma-window", bound_margins, bound)
    # DR-0037 decision 3: a record that carries the one-sided bound is graded on it, and the
    # point-estimate margin is a diagnostic; an older record with no bound grades on the points.
    graded = bound_margins if bound is not None else sigma_margins
    failures = [corner for corner, margin in graded.items() if margin < 0]
    status = "fail" if failures else "pass"
    if result["status"] != status:
        raise SystemExit(f"{rel}: record.json must grade the per-corner sigma window as {status}")
    check_grade_block(rel, "sigma-window", sigma_margins, result["per_corner"])

    declared = next(entry for entry in manifest["spec_rows"]["6.analog"] if entry["id"] == row)
    citations = [entry["file"] for entry in manifest["evidence"]["6.analog"] if row in entry["rows"]]
    gap = declared.get("gap") or ""
    # A grader refuses a row that both cites evidence and declares a gap, so a row with
    # a gap cites nothing in 6.analog; its record stays cited from row-evidence.json.
    expected_citations = [] if gap else [f"sim/mc/{rel}/yield.json"]
    # A passing row may still carry a gap, but only one that declares open statistical
    # coverage (DR-0035: the pair bench does not cover the array, and no process MC ran).
    gap_ok = bool(gap) if failures else (not gap or gap.startswith(COVERAGE_GAP_PREFIX))
    if not gap_ok or citations != expected_citations:
        raise SystemExit(f"{row}: item 6 analog must reflect the per-corner sigma-window grade")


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


def bound_sigma_margins(groups, lo, hi, target, confidence=0.95):
    """The sigma-window margin of every corner with its sigma at the one-sided upper
    confidence bound (`sigma_upper_factor`): DR-0035 section 4's bound, shown beside the
    point estimates and the gate DR-0037 proposes to bind. Returns the margins by corner
    label and, by the same labels, the factor each corner's draw count gives."""
    margins, factors = {}, {}
    for g in groups.values():
        factors[g["label"]] = sigma_upper_factor(len(g["vals"]), confidence)
        edge = min(g["mean"] - lo, hi - g["mean"])
        margins[g["label"]] = edge - target * g["sigma"] * factors[g["label"]]
    return margins, factors


# D'Agostino & Stephens (1986) table 4.7, case 3 (mean and sigma both estimated):
# reject normality at 5 % when A*^2 = A^2 (1 + 0.75/n + 2.25/n^2) exceeds 0.752.
AD_CRIT_5PCT = 0.752


def anderson_darling(vals):
    """Modified Anderson-Darling statistic A*^2 of one corner's draws against a normal
    with the sample mean and sigma. DR-0035 section 4: the 7-sigma window assumes per-corner
    Gaussian tails, so the normality reading stands beside it."""
    n, mean, sigma = len(vals), statistics.fmean(vals), statistics.stdev(vals)
    dist = statistics.NormalDist(mean, sigma)
    eps = 1e-300
    cdf = [min(max(dist.cdf(v), eps), 1 - eps) for v in sorted(vals)]
    a2 = -n - sum((2 * i + 1) * (math.log(cdf[i]) + math.log(1 - cdf[n - 1 - i]))
                  for i in range(n)) / n
    return a2 * (1 + 0.75 / n + 2.25 / n ** 2)


def campaign_groups(rel, report, name):
    """`{corner key: group}` of one report's per-draw values of `name`: each group carries its
    corner label, its draws, its out-of-limit count and its margin-ranked worst draw."""
    groups = {}
    for draw in report["corners"]:
        check_corner_id(draw)
        key = corner_key(draw["corner_id"])
        group = groups.setdefault(key, {"label": corner_label(draw), "vals": [], "outs": 0,
                                        "worst": None})
        found = [m for m in draw["measurements"] if m["name"] == name]
        if len(found) != 1 or found[0].get("value") is None or found[0].get("margin") is None:
            raise SystemExit(f'{rel}: draw {draw["corner_id"]!r} carries no numeric {name!r} '
                             f"with a margin; per-corner reading would be silent about it")
        value, margin = found[0]["value"], found[0]["margin"]
        group["vals"].append(value)
        if margin < 0:
            group["outs"] += 1
        if group["worst"] is None or margin < group["worst"][1]:
            group["worst"] = (value, margin)
    return groups


def measure_section(row, title, rel, report, meas, manifest, compare=None) -> str:
    """The nominal table of one graded measurement. `compare` (the record directory and the
    `campaign_groups` of a campaign this one repeats) adds that campaign's sigma and bounded
    margin at every corner in two further columns and a paragraph beside the table."""
    name, unit, mc = meas["name"], meas["unit"], meas["monte_carlo"]
    by_corner = {b["corner_id"]: b for b in mc["by_corner"]}
    groups = campaign_groups(rel, report, name)

    if len(groups) != len(by_corner):
        raise SystemExit(f"{rel}: {len(groups)} distinct corners but the record's by_corner "
                         f"block carries {len(by_corner)}")
    labels = {g["label"] for g in groups.values()}
    if len(labels) != len(groups):
        raise SystemExit(f"{rel}: {len(groups)} corners but {len(labels)} distinct labels; "
                         "the typed fields do not separate the corners")
    if set(groups) != set(by_corner):
        raise SystemExit(f"{rel}: per-draw corner keys and by_corner keys differ")

    rows = sorted(groups.values(), key=lambda g: (-g["outs"], g["worst"][1], g["label"]))
    lo, hi, target = (meas["limits"][key] for key in ("min", "max", "target_sigma"))
    sigma_margins = {}
    for key, g in groups.items():
        b = by_corner[key]
        if len(g["vals"]) != b["n"]:
            raise SystemExit(f'{g["label"]}: {len(g["vals"])} draws but by_corner carries n={b["n"]}')
        g["mean"], g["sigma"] = statistics.fmean(g["vals"]), statistics.stdev(g["vals"])
        check_close(g["mean"], b["mean"], f'{g["label"]} mean vs by_corner')
        check_close(g["sigma"], b["stddev"], f'{g["label"]} sigma vs by_corner')
        g["key"] = key
        sigma_margins[g["label"]] = min(g["mean"] - lo, hi - g["mean"]) - target * g["sigma"]
        check_native_window(rel, g, b, lo, hi, target)
    if "failing_corners" in mc:
        native = sorted(corner_key(c) for c in mc["failing_corners"])
        computed = sorted(g["key"] for g in groups.values() if sigma_margins[g["label"]] < 0)
        if native != computed:
            raise SystemExit(f"{rel}: klt's failing_corners {native} is not the set of corners whose "
                             f"computed sigma-window margin is negative {computed}")

    bound_margins, factors = bound_sigma_margins(groups, lo, hi, target)
    if row in {"T-15", "T-16"}:
        check_skew_grade(row, rel, sigma_margins, bound_margins, factors, manifest)
    beside = None
    if compare is not None:
        base_rel, base = compare
        if set(base) != set(groups):
            raise SystemExit(f"{rel}: {base_rel} does not cover the same corners")
        beside = {}
        for key, g in groups.items():
            vals = base[key]["vals"]
            base_sigma, base_mean = statistics.stdev(vals), statistics.fmean(vals)
            beside[g["label"]] = (base_sigma, min(base_mean - lo, hi - base_mean)
                                  - target * base_sigma * sigma_upper_factor(len(vals)))

    all_vals = [v for g in groups.values() for v in g["vals"]]
    n, outs = len(all_vals), sum(g["outs"] for g in groups.values())
    mean, sigma = statistics.fmean(all_vals), statistics.stdev(all_vals)
    check_close(mean, mc["mean"], f"{name} pooled mean")
    check_close(sigma, mc["stddev"], f"{name} pooled sigma")
    if n != mc["n"] or outs != report["failed"]:
        raise SystemExit(f"{name}: {n} draws / {outs} outside limits but the record carries "
                         f'n={mc["n"]} / failed={report["failed"]}')
    binding = min(groups.values(), key=lambda g: g["worst"][1])
    wc = meas["worst_case"]
    if corner_key(wc["corner_id"]) not in groups or \
            groups[corner_key(wc["corner_id"])] is not binding:
        raise SystemExit(f"{name}: margin-ranked worst draw sits at {binding['label']} but the "
                         f'record\'s worst_case names {wc["corner_id"]!r}')
    check_close(binding["worst"][0], wc["value"], f"{name} worst draw")

    per_corner = {len(g["vals"]) for g in groups.values()}
    shape = (f"{len(groups)} corners x {per_corner.pop()} draws" if len(per_corner) == 1
             else f"{n} draws, non-uniform per corner")
    holding = sum(1 for g in groups.values() if g["outs"])
    head = (f"Record `{rel}/`: {shape}, {outs} outside the limits ({100 * outs / n:.1f} %), "
            f"pooled mean {mean:.3f} {unit}, pooled sigma (n-1) {sigma:.3f} {unit}.\n"
            f"**{holding} of {len(groups)} corners hold out-of-limit draws; the binding corner "
            f"is `{binding['label']}`** (holder of the margin-ranked worst draw).")
    for g in groups.values():
        g["ad"] = anderson_darling(g["vals"])
    ad_rejects = sum(g["ad"] > AD_CRIT_5PCT for g in groups.values())
    sigma_binding = min(sigma_margins, key=sigma_margins.get)
    below_target = sum(margin < 0 for margin in sigma_margins.values())
    bound_binding = min(bound_margins, key=bound_margins.get)
    bound_below = sum(margin < 0 for margin in bound_margins.values())
    dr19 = row in DR19_TABLED
    per_corner_n = {len(g["vals"]) for g in groups.values()}
    factor_text = (f"(sigma x {next(iter(factors.values())):.4f} at n = {next(iter(per_corner_n))})"
                   if len(per_corner_n) == 1 else "")
    bound_ref = "DR-0035 section 4; the gate DR-0037 proposes to bind" if row in {"T-15", "T-16"} \
        else "DR-0035 section 4"
    lines = [
        f"## {row} {title} -- `{name}` ({unit}), limits {limits_text(meas['limits'], unit)}",
        "",
        head,
        "",
        f"**{below_target} of {len(groups)} corners miss the {target:g}-sigma window**. "
        f"The smallest sigma-window margin is {sigma_margins[sigma_binding]:+.3f} {unit} "
        f"at `{sigma_binding}`.",
        "",
        f"The windows above are point estimates. At a one-sided 95 % chi-square upper bound on "
        f"each corner's sigma {factor_text}, **{bound_below} of {len(groups)} corners miss**; the smallest "
        f"margin is {bound_margins[bound_binding]:+.3f} {unit} at `{bound_binding}` "
        f"({bound_ref}).",
        "",
        f"Both windows assume a Gaussian tail at {target:g} sigma from the corner's own draws, "
        f"which at this draw count reach at most +-{max_reach(groups):.1f} sigma. Per-corner Anderson-Darling A*^2 (mean and sigma estimated; "
        f"5 % critical value {AD_CRIT_5PCT}) rejects normality at **{ad_rejects} of {len(groups)} "
        f"corners**. It cannot test the tail beyond the draws, so the window is an extrapolation, "
        f"not a measured {target:g}-sigma tail (DR-0035 section 4).",
        "",
    ]
    if beside is not None:
        ratios = [g["sigma"] / beside[g["label"]][0] for g in groups.values()]
        moves = [bound_margins[g["label"]] - beside[g["label"]][1] for g in groups.values()]
        base_binding = min(beside, key=lambda label: beside[label][1])
        base_sigmas = [entry[0] for entry in beside.values()]
        base_vals = [v for group in base.values() for v in group["vals"]]
        # The poly-resistor term this campaign adds, in quadrature: per corner the difference
        # of the two sample variances, whose variance is 2 (s1^4 + s2^4) / (n - 1) for
        # independent draws; averaged over the corners and taken to its one-sided 95 % upper
        # point, the largest mean addition the draws do not exclude.
        diffs, variances = [], []
        for key, g in groups.items():
            vals = base[key]["vals"]
            base_sigma = statistics.stdev(vals)
            diffs.append(g["sigma"] ** 2 - base_sigma ** 2)
            variances.append(2 * (g["sigma"] ** 4 + base_sigma ** 4) / (len(vals) - 1))
        mean_diff = statistics.fmean(diffs)
        excluded = math.sqrt(max(0.0, mean_diff + 1.6448536269514722 * math.sqrt(sum(variances)) / len(variances)))
        lines += [
            f"Beside the MOS-only campaign `{base_rel}/` (the same bench, seed, draws per corner "
            f"and window): its pooled sigma (n-1) is {statistics.stdev(base_vals):.3f} {unit} "
            f"against {sigma:.3f} {unit} here, and its corner sigmas span {min(base_sigmas):.3f} to "
            f"{max(base_sigmas):.3f} {unit}. The per-corner sigma ratio (this campaign over MOS only) "
            f"spans {min(ratios):.3f} to {max(ratios):.3f}. The bounded {target:g}-sigma margin moves by "
            f"{min(moves):+.3f} to {max(moves):+.3f} {unit} over the corners; its minimum is "
            f"{bound_margins[bound_binding]:+.3f} {unit} here at `{bound_binding}`, against "
            f"{beside[base_binding][1]:+.3f} {unit} there at `{base_binding}`. Averaged over the "
            f"corners, the difference of sample variances (this campaign minus MOS only) is "
            f"{mean_diff:+.3f} {unit}^2 (standard error {math.sqrt(sum(variances)) / len(variances):.3f} {unit}^2), "
            f"which excludes at one-sided 95 % a mean added quadrature sigma above {excluded:.3f} {unit}.",
            "",
        ]
    lines += [
        f"| Corner | Draws | Outside limits | Mean ({unit}) | Sigma ({unit}, n-1) | "
        f"Worst draw ({unit}) | {target:g}-sigma window margin ({unit}) | A*^2 |"
        + (" Sigma-to-spec | 95% lower bound |" if dr19 else "")
        + (f" Sigma, MOS only ({unit}) | Bounded margin, MOS only ({unit}) |" if beside is not None else ""),
        "|---|---:|---:|---:|---:|---:|---:|---:|" + ("---:|---:|" if dr19 else "")
        + ("---:|---:|" if beside is not None else ""),
    ]
    for g in rows:
        lines.append(f"| {g['label']} | {len(g['vals'])} | {g['outs']} | "
                     f"{g['mean']:.3f} | {g['sigma']:.3f} | {g['worst'][0]:.3f} | "
                     f"{sigma_margins[g['label']]:+.3f} | {g['ad']:.3f} |"
                     + (f" {corner_sigma_to_spec(g['vals'], meas['limits']):.2f} | "
                        f"{sigma_lower_95(corner_sigma_to_spec(g['vals'], meas['limits']), len(g['vals'])):.2f} |"
                        if dr19 else "")
                     + (f" {beside[g['label']][0]:.3f} | {beside[g['label']][1]:+.3f} |"
                        if beside is not None else ""))
    if dr19:
        score, label, bound = lowest_bound({g["label"]: g["vals"] for g in groups.values()}, meas["limits"])
        lines += ["",
                  f"Pooled sigma-to-spec (point estimate) {corner_sigma_to_spec(all_vals, meas['limits']):.2f}; "
                  f"lowest per-corner sigma-to-spec {score:.2f} at `{label}` "
                  f"(normal-model 95% lower bound {bound:.2f}; DR-0019)."]
    return "\n".join(lines) + "\n\n"


def outputs() -> dict:
    """path -> text for every file this script writes."""
    manifest = json.loads((HERE.parents[1] / "signoff/block-manifest.json").read_text())
    cited = cited_bounds()
    for row in DR19_CITED:
        check_cited(row, cited)
    body = (PREAMBLE + "".join(graded_section(*record, manifest) for record in RECORDS)
            + "".join(rmm_section(*record, manifest) for record in RMM_RECORDS))
    return {HERE / "per_corner.md": body}


def main() -> int:
    return gen_common.write_or_check(outputs(), description=__doc__.splitlines()[0])


if __name__ == "__main__":
    sys.exit(main())
