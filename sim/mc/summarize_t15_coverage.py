#!/usr/bin/env python3
"""Recompute the T-15 item 6 coverage figures (#520) from the recorded `klt sim` reports.

Stdlib only. `python3 -I sim/mc/summarize_t15_coverage.py [PROC_REPORT ARR_REPORT]` reads the
process-Monte-Carlo and four-lane reports (`.json` or `.json.gz`; default: the two records
named in `RECORDS`) and prints the numbers `sim/mc/README.md` and the two `record.json` files
quote, so a reader can recompute them instead of trusting the prose.

Per measurement and per PVT point (one `by_corner[]` row) the 7-sigma margin is
`60 - |mean| - 7 * stddev` in ps, the T-15 gate (limits +-60 ps, `target_sigma` 7). The
`stddev` is the within-corner sample standard deviation reported by `klt sim`;
`min_margin_7sigma_ub95_ps` repeats the minimum with each point's sigma at its one-sided 95 %
upper bound for the draw count (20 per mismatch point is a coarse sigma estimate).

`combined` adds the process-MC sigma of the matching supply/temperature point to the mismatch
sigma of each of the 45 mismatch corners in quadrature. It is an estimate, not a simulation:
it assumes global process and per-instance mismatch are independent (the PDK draws them
from separate parameters) and applies the typical-mean process sigma at every process corner.
The committed process report measures fall-minus-rise skew. Its sample standard deviation
is used as an opposite-edge proxy for rise/rise and fall/fall margins and ratio denominators.

`break_even_*` states what that estimate tolerates: the process sigma a mismatch corner would
need before its 7-sigma margin is consumed, `sqrt(((60 - |mean|) / 7)^2 - mismatch_sd^2)`, in ps
and as a multiple of the typical-mean process sigma at the same supply/temperature point. The
absolute threshold uses only the mismatch report and the 7-sigma gate. The
PDK has no statistical section off typical mean (DR-0038), so this is a tolerance, not a sigma.
`min_break_even_ub95_*` repeat it with each point's mismatch sigma at its one-sided 95 % upper
bound for the draw count (the estimate the margin gate already uses), and
`ss_over_tt_mismatch_sigma_ratio` is the range of the mismatch sigma at ss over tt at matched
supply and temperature, the one same-model proxy for how a sigma moves between process corners.

A point whose mean alone uses the whole 60 ps budget (either sign) has break-even 0.0. A ratio
whose denominator is zero (a process or mismatch sigma of 0) is unavailable at that point and
is skipped; when no point has one the field is `null` (as is `ss_over_tt_mismatch_sigma_ratio`
with no ss/tt pair). The margins and absolute ps figures never depend on a ratio.
"""
import gzip
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORDS = ("records/20261208T144647Z-t15-proc/report.json.gz",
           "records/20261208T144647Z-t15-arr/report.json.gz")
# chi-square 0.05 quantile at n-1 degrees of freedom (tabulated; stdlib has no ppf): the
# one-sided 95 % upper bound on a point's sigma is sd * sqrt((n - 1) / CHI2_05[n]).
CHI2_05 = {20: 10.1170, 100: 77.0463}
LIMIT_PS = 60.0
SIGMA = 7.0


def load(path) -> dict:
    p = Path(path)
    opener = gzip.open if p.suffix == ".gz" else open
    with opener(p, "rt") as f:
        return json.load(f)


def by_corner(report: dict) -> dict:
    """{measurement name: {(process, supply/temperature id): (n, mean, stddev)}} in ps, for
    the top-level `t15_*` measurements of one report."""
    out = {}
    for m in report["measurements"]:
        if not m["name"].startswith("t15_"):
            continue
        rows = {}
        for b in m["monte_carlo"]["by_corner"]:
            proc, *pvt = b["corner_id"].split("/")
            rows[(proc, "/".join(pvt))] = (b["n"], b["mean"], b["stddev"])
        out[m["name"]] = rows
    return out


def label(proc: str, pvt: str) -> str:
    """`ss 1.080V 125C` from a process name and the `vdd_*=1.080_.../125C` remainder."""
    volts, temp = pvt.split("/")
    return f"{proc} {volts.split('=')[1].split('_')[0]}V {temp}"


def margin_ub95(n: int, mean: float, sd: float) -> float:
    """The margin with `sd` replaced by its one-sided 95 % upper bound at `n` draws."""
    return margin(mean, sd * math.sqrt((n - 1) / CHI2_05[n]))


def margin(mean: float, sd: float) -> float:
    return LIMIT_PS - abs(mean) - SIGMA * sd


def break_even(mean: float, sd: float) -> float:
    """The process sigma at which `margin(mean, hypot(sd, s))` is zero; 0.0 where the
    mismatch sigma alone already misses the gate (no process sigma saves the point), and
    likewise where the mean alone has used the whole budget (either sign): squaring the
    remaining budget would otherwise lose its sign and report a positive tolerance."""
    if abs(mean) >= LIMIT_PS:
        return 0.0
    return math.sqrt(max(((LIMIT_PS - abs(mean)) / SIGMA) ** 2 - sd * sd, 0.0))


def ratio(num: float, den: float):
    """`num / den`, or None where `den` is zero: the ratio is unavailable at that point, which
    must not discard the margins and absolute ps figures that do not need it."""
    return num / den if den > 0 else None


def least(points, key):
    """The point with the smallest non-None `key`, or None if no point has one."""
    scored = [(key(p), p) for p in points]
    scored = [(k, p) for k, p in scored if k is not None]
    return min(scored, key=lambda kp: kp[0])[1] if scored else None


def sd_ub95(n: int, sd: float) -> float:
    return sd * math.sqrt((n - 1) / CHI2_05[n])


def summarize(report: dict) -> dict:
    res = {}
    for name, rows in by_corner(report).items():
        worst = min(rows, key=lambda k: margin(*rows[k][1:]))
        ms = sum(sd * sd for _, _, sd in rows.values()) / len(rows)
        res[name] = {
            "points": len(rows), "n_per_point": sorted({n for n, _, _ in rows.values()}),
            "samples": sum(n for n, _, _ in rows.values()),
            "within_point_sigma_rms_ps": round(math.sqrt(ms), 2),
            "sigma_range_ps": [round(min(sd for _, _, sd in rows.values()), 2),
                               round(max(sd for _, _, sd in rows.values()), 2)],
            "max_abs_mean_ps": round(max(abs(mu) for _, mu, _ in rows.values()), 2),
            "min_margin_7sigma_ps": round(margin(*rows[worst][1:]), 2),
            "min_margin_7sigma_ub95_ps": round(min(margin_ub95(*v) for v in rows.values()), 2),
            "min_margin_at": label(*worst)}
    return res


def combined(proc: dict, arr: dict) -> dict:
    """Mismatch corner x pair margin with the process sigma of the matching PVT point added."""
    psd = {pvt: sd for rows in by_corner(proc).values() for (_, pvt), (_, _, sd) in rows.items()}
    out = {}
    for name, rows in by_corner(arr).items():
        worst = None
        for (corner, pvt), (_, mu, sd) in rows.items():
            m = margin(mu, math.hypot(sd, psd[pvt]))
            if worst is None or m < worst[0]:
                worst = (m, corner, pvt)
        points = [((corner, pvt), mu, sd, psd[pvt]) for (corner, pvt), (_, mu, sd) in rows.items()]
        least_sd = min(points, key=lambda p: break_even(p[1], p[2]))
        least_ratio = least(points, lambda p: ratio(break_even(p[1], p[2]), p[3]))
        ub = [((c, p), break_even(mu, sd_ub95(n, sd)), sd_ub95(n, sd), psd[p])
              for (c, p), (n, mu, sd) in rows.items()]
        ub_sd = min(ub, key=lambda u: u[1])
        ub_ratio = least(ub, lambda u: ratio(u[1], u[3]))
        ss_tt = [r for (c, p), (_, _, sd) in rows.items()
                 if c == "ss" and ("tt", p) in rows
                 and (r := ratio(sd, rows[("tt", p)][2])) is not None]
        out[name] = {"min_margin_7sigma_rss_ps": round(worst[0], 2),
                     "at": label(worst[1], worst[2]),
                     "min_break_even_process_sigma_ps":
                         round(break_even(least_sd[1], least_sd[2]), 2),
                     "min_break_even_process_sigma_at": label(*least_sd[0]),
                     "min_break_even_ratio": None, "min_break_even_ratio_at": None,
                     "min_break_even_ub95_process_sigma_ps": round(ub_sd[1], 2),
                     "min_break_even_ub95_process_sigma_at": label(*ub_sd[0]),
                     "min_break_even_ub95_ratio": None, "min_break_even_ub95_ratio_at": None,
                     "ss_over_tt_mismatch_sigma_ratio":
                         [round(min(ss_tt), 2), round(max(ss_tt), 2)] if ss_tt else None}
        if least_ratio:
            out[name]["min_break_even_ratio"] = round(
                ratio(break_even(least_ratio[1], least_ratio[2]), least_ratio[3]), 2)
            out[name]["min_break_even_ratio_at"] = label(*least_ratio[0])
        if ub_ratio:
            out[name]["min_break_even_ub95_ratio"] = round(ratio(ub_ratio[1], ub_ratio[3]), 2)
            out[name]["min_break_even_ub95_ratio_at"] = label(*ub_ratio[0])
    return out


def main(argv) -> int:
    paths = argv or [HERE / r for r in RECORDS]
    if len(paths) != 2:
        print("usage: summarize_t15_coverage.py [PROC_REPORT ARR_REPORT]", file=sys.stderr)
        return 2
    proc, arr = load(paths[0]), load(paths[1])
    print(json.dumps({"process_mc": summarize(proc), "four_lane": summarize(arr),
                      "combined_rss": combined(proc, arr)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
