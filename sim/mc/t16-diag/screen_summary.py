#!/usr/bin/env python3
"""Recompute the T-16 screen's per-corner, per-variant figures from a `klt sim` report.

Stdlib only. Reads the report of `request_t16_screen.json` (`.json` or `.json.gz`): every
unit is one Monte Carlo draw of the deck with the eight variants side by side (`skew_m0` ..
`skew_m5`, `skew_c1`, `skew_c2`, in ps, the data-to-clock deviation from half a UI at the RX
input). Per PVT corner and variant it reports the valid draw count, mean, sample sigma, the
worst draw, and the two DR-0037 margins against +-30 ps at 7 sigma: the point-estimate
margin `edge - 7 s` and the margin `edge - 7 s * factor`, the sigma at its one-sided 95 %
upper bound for the draw count (`gen_per_corner.sigma_upper_factor`). `edge` is the smaller
distance from the mean to either limit.

Attribution: for each mismatch-off variant m1..m5, `variance_removed` is `s2(m0) - s2(mk)`
at the same corner and the same draws, as a share of `s2(m0)`: the variance the switched-off
group carries, to the resolution of 200 draws. A negative share is sampling noise and is
reported as such. `sigma_ratio` is `s(mk) / s(m0)`.

Candidates: `mean_shift` is `mean(ck) - mean(m0)` and `sigma_ratio` is `s(ck) / s(m0)`, per
corner, plus both margins so the re-centring and the sigma change are read together.

This is a diagnostic screen, not a graded record: 200 draws give a coarse sigma (the bound
factor at n = 200 is about 1.09) and no negative control is carried.

    python3 -I sim/mc/t16-diag/screen_summary.py REPORT.json[.gz] [--json out.json]
"""
import argparse
import gzip
import json
import math
import statistics
import sys
from pathlib import Path

LIMIT_PS = 30.0
SIGMA = 7.0
VARIANTS = ("m0", "m1", "m2", "m3", "m4", "m5", "c1", "c2")
ATTRIBUTION = {"m1": "TX predriver mismatch off", "m2": "TX output pair mismatch off",
               "m3": "receivers' mismatch off", "m4": "ESD cells' mismatch off",
               "m5": "all TX mismatch off"}
CANDIDATES = {"c1": "TX NAND pull-up 4u/2 -> 6u/3", "c2": "TX NAND pull-up 4u/2 -> 8u/4"}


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
    confidence bound on a normal population's sigma from n draws (gen_per_corner's)."""
    df, lo, hi = n - 1, 1e-9, 1e4
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _chi2_cdf(df, mid) < 1 - confidence else (lo, mid)
    return math.sqrt(df / lo)


def load(path):
    p = Path(path)
    opener = gzip.open if p.suffix == ".gz" else open
    with opener(p, "rt") as f:
        return json.load(f)


def corner_label(unit):
    """`ss/1.08V/125C` from a unit's corner_id: the `/mcN` draw suffix is dropped, the
    process name is kept, the supply block ends in `V`, then the temperature."""
    cid = unit["corner_id"].rsplit("/mc", 1)[0]
    proc, *rest = cid.split("/")
    volts, temp = "/".join(rest).split("V/")
    return f"{proc}/{volts.split('=')[-1]}V/{temp}"


def draws(report):
    """`{corner label: {variant: [values in ps]}}` of every valid `skew_*` reading, plus the
    count of units per corner and `{(corner, variant): count}` of units without one."""
    vals, units, missing = {}, {}, {}
    for u in report["corners"]:
        c = corner_label(u)
        units[c] = units.get(c, 0) + 1
        vals.setdefault(c, {v: [] for v in VARIANTS})
        found = {m["name"]: m for m in u.get("measurements", [])}
        for v in VARIANTS:
            m = found.get(f"skew_{v}")
            if m is not None and m.get("status") in ("pass", "fail") and m.get("value") is not None:
                vals[c][v].append(float(m["value"]))
            else:
                missing[(c, v)] = missing.get((c, v), 0) + 1
    return vals, units, missing


def stats(xs):
    n = len(xs)
    if n < 2:
        return {"n": n, "mean": None, "sigma": None, "min": min(xs) if xs else None,
                "max": max(xs) if xs else None, "point_margin": None, "bound_margin": None,
                "bound_factor": None, "edge": None, "outside_limit": sum(abs(x) > LIMIT_PS for x in xs)}
    mean, s = statistics.fmean(xs), statistics.stdev(xs)
    edge = min(mean - (-LIMIT_PS), LIMIT_PS - mean)
    f = sigma_upper_factor(n)
    return {"n": n, "mean": mean, "sigma": s, "min": min(xs), "max": max(xs), "edge": edge,
            "bound_factor": f, "point_margin": edge - SIGMA * s,
            "bound_margin": edge - SIGMA * s * f,
            "outside_limit": sum(abs(x) > LIMIT_PS for x in xs)}


def summarize(report):
    vals, units, missing = draws(report)
    env = report.get("environment", {})
    remote = env.get("remote") or {}
    out = {"status": report.get("status"), "corner_count": report.get("corner_count"),
           "passed": report.get("passed"), "failed": report.get("failed"),
           "errored": report.get("errored"),
           "klt_version": (report.get("provenance") or {}).get("klt_version"),
           "job_ids": remote.get("job_ids"), "netlist_sha256": env.get("netlist_sha256"),
           "units_per_corner": units,
           "missing_per_variant": {v: sum(k for (c, vv), k in missing.items() if vv == v) for v in VARIANTS},
           "corners_with_missing": sorted({c for (c, _) in missing}),
           "corners": {}}
    for c in sorted(vals):
        row = {v: stats(vals[c][v]) for v in VARIANTS}
        base = row["m0"]
        for v in ATTRIBUTION:
            k = row[v]
            if base["sigma"] and k["sigma"] is not None:
                k["variance_removed_ps2"] = base["sigma"] ** 2 - k["sigma"] ** 2
                k["variance_share"] = k["variance_removed_ps2"] / base["sigma"] ** 2
                k["sigma_ratio"] = k["sigma"] / base["sigma"]
        for v in CANDIDATES:
            k = row[v]
            if base["mean"] is not None and k["mean"] is not None:
                k["mean_shift"] = k["mean"] - base["mean"]
            if base["sigma"] and k["sigma"] is not None:
                k["sigma_ratio"] = k["sigma"] / base["sigma"]
        out["corners"][c] = row
    return out


def f(x, fmt="{:+.2f}"):
    return fmt.format(x) if x is not None else "n/a"


def table(res):
    lines = ["| Corner | Variant | n | mean | sigma | min | max | point margin | bound margin | outside +-30 |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for c, row in res["corners"].items():
        for v in VARIANTS:
            k = row[v]
            lines.append(f"| `{c}` | `{v}` | {k['n']} | {f(k['mean'])} | {f(k['sigma'], '{:.2f}')} | "
                         f"{f(k['min'])} | {f(k['max'])} | {f(k['point_margin'])} | {f(k['bound_margin'])} | "
                         f"{k['outside_limit']} |")
    return "\n".join(lines)


def attribution(res):
    lines = ["| Corner | Group off | sigma | sigma / m0 | variance removed (ps^2) | share of s2(m0) |",
             "|---|---|---:|---:|---:|---:|"]
    for c, row in res["corners"].items():
        for v, what in ATTRIBUTION.items():
            k = row[v]
            lines.append(f"| `{c}` | `{v}` {what} | {f(k.get('sigma'), '{:.2f}')} | "
                         f"{f(k.get('sigma_ratio'), '{:.3f}')} | {f(k.get('variance_removed_ps2'), '{:+.3f}')} | "
                         f"{f(k.get('variance_share'), '{:+.0%}')} |")
    return "\n".join(lines)


def candidates(res):
    lines = ["| Corner | Candidate | mean | mean shift vs m0 | sigma | sigma / m0 | point margin | bound margin | m0 bound margin |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for c, row in res["corners"].items():
        for v in CANDIDATES:
            k = row[v]
            lines.append(f"| `{c}` | `{v}` {CANDIDATES[v]} | {f(k['mean'])} | {f(k.get('mean_shift'))} | "
                         f"{f(k['sigma'], '{:.2f}')} | {f(k.get('sigma_ratio'), '{:.3f}')} | "
                         f"{f(k['point_margin'])} | {f(k['bound_margin'])} | {f(row['m0']['bound_margin'])} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("report", type=Path)
    ap.add_argument("--json", type=Path, help="also write the full summary here")
    a = ap.parse_args()
    res = summarize(load(a.report))
    if not any(k["n"] for row in res["corners"].values() for k in row.values()):
        raise SystemExit(f"{a.report}: no `skew_*` reading in any unit; this is not a report of "
                         "request_t16_screen.json")
    if a.json:
        a.json.write_text(json.dumps(res, indent=1) + "\n")
    print(f"status {res['status']}; {res['corner_count']} units, {res['passed']} passed, "
          f"{res['failed']} failed, {res['errored']} errored; client klt {res['klt_version']}; "
          f"jobs {res['job_ids']}")
    print(f"units per corner: {res['units_per_corner']}")
    if res["corners_with_missing"]:
        print(f"units without a reading, by variant: {res['missing_per_variant']} "
              f"in corners {res['corners_with_missing']}")
    print("\n## Per corner and variant (ps)\n")
    print(table(res))
    print("\n## Mismatch attribution vs m0\n")
    print(attribution(res))
    print("\n## Candidates vs m0\n")
    print(candidates(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
