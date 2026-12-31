#!/usr/bin/env python3
"""Recompute the T-14 diagnosis figures from `klt sim` reports (issue #706). Stdlib only.

    python3 -I sim/mc/t14-diag/summarize.py knobs  REPORT[.gz]   # responses and combo search
    python3 -I sim/mc/t14-diag/summarize.py stages REPORT[.gz]   # stage timings, base variant
    python3 -I sim/mc/t14-diag/summarize.py mc     REPORT[.gz]   # attribution and candidate screen
    python3 -I sim/mc/t14-diag/summarize.py t13    REPORT[.gz]   # same report, the T-13 edge pair
    python3 -I sim/mc/t14-diag/summarize.py t16    REPORT[.gz]   # T-16 side-effect screen

A screen, not a signoff: the pooled figures here use a normal-model sigma-to-spec with no
negative control and no `klt yield` confidence interval.
"""
import itertools
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parents[1]
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "harness"))
import check_report_complete  # noqa: E402
import gen_common  # noqa: E402

LIMIT_PS = 20.0


def expected_units(request):
    """Index the requested PVT grid and draws by their klt corner_id."""
    axes = request["corners"]
    supplies = axes["supply_v"]
    # All lane and variant supplies in these three requests sweep in lockstep.
    voltages, = {tuple(sweep) for sweep in supplies.values()}
    processes = [p["name"] for p in axes["process"]]
    mc = request.get("monte_carlo")
    draws = range(mc["n"]) if mc else (None,)
    units = {}
    for proc, volts, temp in itertools.product(processes, voltages, axes["temperature_c"]):
        rails = "_".join(f"{rail}={volts:.3f}" for rail in sorted(supplies))
        corner_id = f"{proc}/{rails}V/{temp}C"
        label = f"{proc}/{volts:.2f}V/{temp}C"
        pvt = (proc, dict.fromkeys(supplies, volts), temp)
        for draw in draws:
            unit_id = corner_id if draw is None else f"{corner_id}/mc{draw}"
            units[unit_id] = (label, pvt, draw)
    return units


def values(report, request):
    """Group one valid reading of each requested measurement per corner and draw."""
    remaining = expected_units(request)
    problems = check_report_complete.check(report, request, len(remaining))
    if problems:
        raise SystemExit(f"incomplete report: {problems[0]}")

    names = check_report_complete.declared_names(request)
    out = {}
    for unit in report["corners"]:
        cid = unit["corner_id"]
        if cid not in remaining:
            raise SystemExit(f"unexpected or duplicate unit: {cid}")
        label, pvt, draw = remaining.pop(cid)
        if (unit.get("process"), unit.get("supply_v"), unit.get("temperature_c")) != pvt:
            raise SystemExit(f"{cid}: inconsistent PVT coordinates")
        if (unit.get("monte_carlo") or {}).get("sample_index") != draw:
            raise SystemExit(f"{cid}: inconsistent Monte Carlo sample index")
        measurements = unit["measurements"]
        readings = {m["name"]: m["value"] for m in measurements}
        if len(readings) != len(measurements):
            raise SystemExit(f"{cid}: duplicate measurement")
        corner = out.setdefault(label, {})
        for name in names:
            corner.setdefault(name, []).append(readings[name])
    return out


def variants(vals):
    first = next(iter(vals.values()))
    return [k.removeprefix("skew_") for k in first if k.startswith("skew_")]


def pooled(per_corner):
    """(mean, sd of corner means, rms within-corner sigma, pooled sigma, sigma-to-spec)."""
    flat = [x for xs in per_corner for x in xs]
    means = [statistics.fmean(xs) for xs in per_corner]
    within = math.sqrt(statistics.fmean([statistics.variance(xs) if len(xs) > 1 else 0.0 for xs in per_corner]))
    mean = statistics.fmean(flat)
    sigma = statistics.stdev(flat)
    return mean, statistics.pstdev(means), within, sigma, (LIMIT_PS - abs(mean)) / sigma


def knobs(vals):
    corners = sorted(vals)
    col = {v: [vals[c][f"skew_{v}"][0] for c in corners] for v in variants(vals)}
    base = col["v0"]
    print(f"nominal, {len(corners)} corners. Response = skew(variant) - skew(v0), ps\n")
    print("| variant | mean skew | sd over corners | min | max | mean response | sd of response |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for v, xs in col.items():
        d = [a - b for a, b in zip(xs, base)]
        print(f"| `{v}` | {statistics.fmean(xs):+.2f} | {statistics.pstdev(xs):.2f} | {min(xs):+.2f} | "
              f"{max(xs):+.2f} | {statistics.fmean(d):+.2f} | {statistics.pstdev(d):.2f} |")
    # Additive model in ln(width scale): each group's response is a quadratic through 0.67, 1, 1.5.
    groups = sorted({v.rstrip("0123456789") for v in col if v != "v0"})
    grid = (0.67, 0.8, 1.0, 1.25, 1.5)

    def response(g, s):
        a, b, x = math.log(0.67), math.log(1.5), math.log(s)
        lo = [p - q for p, q in zip(col[f"{g}67"], base)]
        hi = [p - q for p, q in zip(col[f"{g}150"], base)]
        wl = x * (x - b) / (a * (a - b))
        wh = x * (x - a) / (b * (b - a))
        return [wl * p + wh * q for p, q in zip(lo, hi)]

    table = {g: {s: response(g, s) for s in grid} for g in groups}
    found = []
    for combo in itertools.product(grid, repeat=len(groups)):
        xs = list(base)
        for g, s in zip(groups, combo):
            if s != 1.0:
                xs = [a + b for a, b in zip(xs, table[g][s])]
        sd, mean = statistics.pstdev(xs), statistics.fmean(xs)
        changed = {g: s for g, s in zip(groups, combo) if s != 1.0}
        found.append((math.hypot(sd, 0.0), abs(mean), len(changed), changed, mean))
    print("\nadditive-model search, smallest sd over corners with |mean| < 1.5 ps, by number of groups changed:")
    for n in range(1, len(groups) + 1):
        best = sorted((f for f in found if f[2] == n and f[1] < 1.5), key=lambda f: f[0])[:3]
        for sd, _, _, changed, mean in best:
            print(f"  {n}: sd {sd:.2f} mean {mean:+.2f} {changed}")


def stages(vals):
    show = [f"{p}/1.08V/-40C" for p in ("tt", "sf", "fs")] + ["tt/1.20V/27C", "sf/1.08V/27C", "fs/1.08V/27C"]
    start = {"d": 2.05e-9, "c": 2.55e-9, "cb": 2.55e-9}   # stimulus midpoints
    print("half-rail crossing after the lane's stimulus midpoint, ps (base variant, nominal devices)\n")
    print("| corner | lane | GP | GN | output PMOS drain | output NMOS drain | pad |")
    print("|---|---|---:|---:|---:|---:|---:|")
    for c in show:
        for lane, name in (("d", "data, rising pad"), ("c", "clk, rising pad"), ("cb", "clkb, falling pad")):
            t = [(vals[c][f"edge.t_{n}_{lane}"][0] - start[lane]) * 1e12 for n in ("gp", "gn", "dp", "dn", "pad")]
            print(f"| `{c}` | {name} | " + " | ".join(f"{x:.2f}" for x in t) + " |")
    print("\nPad timing differences in ps\n")
    print("| corner | measured T-14 skew | (clkb fall − clk rise)/2 | clk rise − data rise − 500 ps |")
    print("|---|---:|---:|---:|")
    for c in show:
        v = {k: xs[0] for k, xs in vals[c].items()}
        r_d, r_c, f_c = (v["edge.t_pad_d"] - 2.05e-9, v["edge.t_pad_c"] - 2.55e-9, v["edge.t_pad_cb"] - 2.55e-9)
        print(f"| `{c}` | {v['skew_v0']:+.2f} | {(f_c - r_c) * 5e11:+.2f} | {(r_c - r_d) * 1e12:+.2f} |")


def mc(vals):
    corners = sorted(vals)
    names = variants(vals)
    print("pooled over the grid (normal model, screen only)\n")
    print("| variant | n | mean | sd of corner means | rms within-corner sigma | pooled sigma | sigma-to-spec | worst draw |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for v in names:
        pc = [vals[c][f"skew_{v}"] for c in corners]
        mean, sdm, within, sigma, s2s = pooled(pc)
        flat = [x for xs in pc for x in xs]
        print(f"| `{v}` | {len(flat)} | {mean:+.2f} | {sdm:.2f} | {within:.2f} | {sigma:.2f} | {s2s:.2f} | "
              f"{max(flat, key=abs):+.2f} |")
    print("\n| corner | " + " | ".join(f"`{v}` mean / sigma" for v in names) + " |")
    print("|---|" + "---:|" * len(names))
    for c in [f"{p}/1.08V/-40C" for p in ("tt", "sf", "fs")]:
        print(f"| `{c}` | " + " | ".join(
            f"{statistics.fmean(vals[c][f'skew_{v}']):+.2f} / {statistics.stdev(vals[c][f'skew_{v}']):.2f}"
            for v in names) + " |")


def t13(vals):
    """T-13 (+-40 ps) read off the clock cells of the T-14 mismatch screen."""
    corners = sorted(vals)
    print("| variant | mean | sd of corner means | rms within-corner sigma | pooled sigma | sigma-to-spec | worst draw |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for v in variants(vals):
        pc = [[x * 1e12 for x in vals[c][f"edge.t13_{v}"]] for c in corners]
        mean, sdm, within, sigma, _ = pooled(pc)
        worst = max((x for xs in pc for x in xs), key=abs)
        print(f"| `{v}` | {mean:+.2f} | {sdm:.2f} | {within:.2f} | {sigma:.2f} | {(40 - abs(mean)) / sigma:.2f} | {worst:+.2f} |")


def t16(vals):
    """T-16 (+-30 ps) per-corner 7-sigma windows of the side-effect screen."""
    sigma_upper_factor = gen_common.sigma_upper_factor
    corners = sorted(vals)
    names = variants(vals)
    print("| corner | " + " | ".join(f"`{v}` mean / sigma / bound margin" for v in names) + " |")
    print("|---|" + "---:|" * len(names))
    worst = {v: (math.inf, None) for v in names}
    miss = {v: 0 for v in names}
    for c in corners:
        cells = []
        for v in names:
            xs = vals[c][f"skew_{v}"]
            mean, s = statistics.fmean(xs), statistics.stdev(xs)
            margin = 30.0 - abs(mean) - 7 * s * sigma_upper_factor(len(xs))
            worst[v] = min(worst[v], (margin, c))
            miss[v] += margin < 0
            cells.append(f"{mean:+.2f} / {s:.2f} / {margin:+.2f}")
        print(f"| `{c}` | " + " | ".join(cells) + " |")
    print()
    for v in names:
        print(f"- `{v}`: {miss[v]} of {len(corners)} corners miss; smallest margin {worst[v][0]:+.2f} ps at `{worst[v][1]}`")


if __name__ == "__main__":
    modes = {"knobs": ("knobs", knobs), "stages": ("knobs", stages),
             "mc": ("mc", mc), "t13": ("mc", t13), "t16": ("t16screen", t16)}
    if len(sys.argv) != 3 or sys.argv[1] not in modes:
        raise SystemExit(__doc__)
    screen, summarize = modes[sys.argv[1]]
    request = check_report_complete.load(str(HERE / f"request_t14_{screen}.json"))
    report = check_report_complete.load(sys.argv[2])
    summarize(values(report, request))
