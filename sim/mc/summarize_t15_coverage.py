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
        out[name] = {"min_margin_7sigma_rss_ps": round(worst[0], 2),
                     "at": label(worst[1], worst[2])}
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
