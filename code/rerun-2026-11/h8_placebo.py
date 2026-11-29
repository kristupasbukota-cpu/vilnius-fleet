#!/usr/bin/env python3
"""H8 placebo: does an ordinary week ever show the fall the holiday week showed?

The published test (code/h8_holiday_test.py) compared Tue to Fri of the holiday week,
3 to 6 November, with the two ordinary weeks before it and the one after. This script
applies exactly the same sums to every ordinary autumn week that has two ordinary weeks
before it and one after, pretending that week was the holiday. The holiday week itself is
never the "holiday" here and is skipped as a neighbour. Flat rain adjustment (+1.31 s off
a wet hour), as in the published verdict.

    python3 h8_placebo.py          # run inside the view

Weeks and rule fixed on 14 November 2026, before this was run.
"""
import pandas as pd, numpy as np
from datetime import date, timedelta
from pathlib import Path

WINDOWS = {"07-08": [7, 8], "09-14": list(range(9, 15)), "15-18": [15, 16, 17, 18]}
WET_MM, FLAT = 0.1, 1.31
HOLIDAY_FALL = 7.75             # published 14 Nov: the 07-08 fall, flat rain adjustment


def week(tue):
    return [(tue + timedelta(days=i)).isoformat() for i in range(4)]


first = date(2026, 9, 8)                 # first Tuesday whose week has no 1 September in it
ALL = [week(first + timedelta(weeks=i)) for i in range(10)]          # 8 Sep ... 10 Nov
ORD = [w for w in ALL if all(Path(f"analysis/trav-{d}.csv.gz").exists() for d in w)]   # drops 3-6 Nov
TESTS = [(ORD[i], [ORD[i - 2], ORD[i - 1], ORD[i + 1]]) for i in range(2, len(ORD) - 1)]

links = pd.read_csv("analysis/h8/school-links.csv", dtype={"stop_from_id": str, "stop_to_id": str})
frames = []
for d in sorted({d for w in ORD for d in w}):
    f = pd.read_csv(f"analysis/trav-{d}.csv.gz", usecols=["day", "stop_from_id", "stop_to_id", "hour_local", "lost_s"],
                    dtype={"stop_from_id": str, "stop_to_id": str})
    frames.append(f[(f.day == d) & f.hour_local.between(7, 18)])
h = pd.concat(frames, ignore_index=True).dropna(subset=["lost_s"])
h = h.merge(links[["stop_from_id", "stop_to_id", "near"]], on=["stop_from_id", "stop_to_id"], how="left")
w = pd.concat(pd.read_csv(p) for p in sorted(Path("weather").glob("weather-*.csv")))
start = (pd.to_datetime(w.observationTimeUtc) - pd.Timedelta(hours=1)).dt.tz_localize("UTC").dt.tz_convert("Europe/Vilnius")
rain = pd.DataFrame({"day": start.dt.strftime("%Y-%m-%d"), "hour": start.dt.hour,
                     "rain": w.precipitation.values}).groupby(["day", "hour"]).rain.sum()


def day_means(sub):
    g = sub.groupby(["day", "hour_local"]).lost_s.agg(["sum", "size"]).reset_index()
    wet = np.array([rain.get((d, hr), np.nan) >= WET_MM for d, hr in zip(g.day, g.hour_local)], float)
    g["sum"] -= FLAT * wet * g["size"]
    out = {}
    for name, hrs in WINDOWS.items():
        x = g[g.hour_local.isin(hrs)].groupby("day")[["sum", "size"]].sum()
        out[name] = x["sum"] / x["size"]
    return pd.DataFrame(out)


dm, near, far = day_means(h), day_means(h[h.near == "near"]), day_means(h[h.near == "far"])
print(f"{len(ORD)} ordinary Tue-Fri weeks, {len(TESTS)} placebo tests; published holiday fall {HOLIDAY_FALL:+.2f} s")
print("pretend-holiday week   07-08 fall   09-14 fall   07-08 minus 09-14   near minus far   would have read")
falls = []
for hol, comp in TESTS:
    c = [d for x in comp for d in x]
    f = lambda t, col: t.loc[c, col].mean() - t.loc[hol, col].mean()
    f1, f2 = f(dm, "07-08"), f(dm, "07-08") - f(dm, "09-14")
    nf = f(near, "07-08") - f(far, "07-08")
    v = "SUPPORTED" if (f1 >= 3.5 and f2 >= 2 and nf > 0) else ("refuted" if f1 < 1.5 else "inconclusive")
    falls.append(f1)
    print(f"  {hol[0]} to {hol[-1][5:]}   {f1:+7.2f}      {f(dm, '09-14'):+7.2f}      {f2:+7.2f}            {nf:+7.2f}        {v}")
falls = np.array(falls)
print(f"largest placebo fall {falls.max():+.2f} s, largest rise {falls.min():+.2f} s, spread (sd) {falls.std(ddof=1):.2f} s")
print(f"holiday fall as a multiple of the largest placebo move: {HOLIDAY_FALL / np.abs(falls).max():.1f}")
