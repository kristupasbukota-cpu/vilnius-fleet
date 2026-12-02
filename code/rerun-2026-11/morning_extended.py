#!/usr/bin/env python3
"""Has the autumn morning stayed where it settled? Extends docs/morning-settled-2026-09-30.md
to the whole archive. Same measures as code/morning_settled.py: days are the unit, each
day's mean lost_s per hop in each window, a period is the mean of its days, intervals are
a day-level bootstrap (20,000 resamples). Monday to Thursday unless it says Friday.

    python3 morning_extended.py [TRAV_DIR] [WEATHER_DIR]      # run inside the view

Periods, fixed on 14 November 2026 before the new days were looked at:
  summer   18 to 31 Aug          (published)
  early    2 to 17 Sep           (published)
  late     18 Sep to 1 Oct       (published)
  october  5 to 22 Oct           (new, summer time)
  winter   26 Oct to 12 Nov      (new, after the clock change; 2 to 6 Nov left out)
"""
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

TRAV = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("analysis")
WEATHER = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("weather")
BOOT = 20_000
WET_MORNING_MM = 0.5
rng = np.random.default_rng(20261114)
WINDOWS = {"morning 07-08": [7, 8], "midday 09-15": list(range(9, 16)),
           "evening 16-18": [16, 17, 18], "whole day": None}


def days(a, b, wd=range(4)):
    out, d = [], a
    while d <= b:
        if d.weekday() in wd and (TRAV / f"trav-{d.isoformat()}.csv.gz").exists():
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


P = {"summer": (date(2026, 8, 18), date(2026, 8, 31)), "early": (date(2026, 9, 2), date(2026, 9, 17)),
     "late": (date(2026, 9, 18), date(2026, 10, 1)), "october": (date(2026, 10, 5), date(2026, 10, 22)),
     "winter": (date(2026, 10, 26), date(2026, 11, 12))}
MT = {k: days(*v) for k, v in P.items()}
FR = {k: days(*v, wd=[4]) for k, v in P.items()}
FR["winter"] = days(date(2026, 10, 26), date(2026, 11, 13), wd=[4])

rows = []
for day in sorted({d for v in list(MT.values()) + list(FR.values()) for d in v}):
    f = pd.read_csv(TRAV / f"trav-{day}.csv.gz", usecols=["day", "hour_local", "lost_s"])
    f = f[f["day"] == day].dropna()
    r = {"day": day}
    for w, hrs in WINDOWS.items():
        x = f if hrs is None else f[f["hour_local"].isin(hrs)]
        r[w] = x["lost_s"].mean()
    rows.append(r)
d = pd.DataFrame(rows).set_index("day")
w = pd.concat(pd.read_csv(p) for p in sorted(WEATHER.glob("weather-*.csv")))
start = (pd.to_datetime(w.observationTimeUtc) - pd.Timedelta(hours=1)) \
    .dt.tz_localize("UTC").dt.tz_convert("Europe/Vilnius")
w = pd.DataFrame({"day": start.dt.strftime("%Y-%m-%d"), "hour": start.dt.hour, "rain": w.precipitation.values})
d["rain_0709"] = w[w.hour.isin([7, 8])].groupby("day").rain.sum().reindex(d.index)


def boot_diff(a, b):
    a, b = np.asarray(a), np.asarray(b)
    da = a[rng.integers(0, len(a), (BOOT, len(a)))].mean(1)
    db = b[rng.integers(0, len(b), (BOOT, len(b)))].mean(1)
    return np.percentile(da - db, [2.5, 97.5])


print("1. Monday to Thursday, mean seconds of delay per hop; days: "
      + ", ".join(f"{k} {len(v)}" for k, v in MT.items()))
print(f"{'window':16s} " + " ".join(f"{k:>8s}" for k in MT) + "   october minus late, 95% CI    winter minus late, 95% CI")
for wname in WINDOWS:
    m = {k: d.loc[v, wname] for k, v in MT.items()}
    out = f"{wname:16s} " + " ".join(f"{m[k].mean():+8.2f}" for k in MT)
    for k in ("october", "winter"):
        lo, hi = boot_diff(m[k], m["late"])
        out += f"   {m[k].mean() - m['late'].mean():+.2f} [{lo:+.2f}, {hi:+.2f}]"
    print(out)
new = pd.concat([d.loc[MT["october"], "morning 07-08"], d.loc[MT["winter"], "morning 07-08"]])
lo, hi = boot_diff(new, d.loc[MT["late"], "morning 07-08"])
print(f"morning, all new days minus late: {new.mean() - d.loc[MT['late'], 'morning 07-08'].mean():+.2f} [{lo:+.2f}, {hi:+.2f}]")
lo, hi = boot_diff(new, d.loc[MT["summer"], "morning 07-08"])
print(f"morning, all new days minus summer: {new.mean() - d.loc[MT['summer'], 'morning 07-08'].mean():+.2f} [{lo:+.2f}, {hi:+.2f}]")

print("\n2. Friday mornings against Monday to Thursday, same period")
for k in ("early", "late", "october", "winter"):
    a, b = d.loc[FR[k], "morning 07-08"], d.loc[MT[k], "morning 07-08"]
    lo, hi = boot_diff(a, b)
    print(f"  {k:8s} Fridays {a.mean():+6.2f} (n={len(a)})  Mon-Thu {b.mean():+6.2f}  difference {a.mean() - b.mean():+.2f} [{lo:+.2f}, {hi:+.2f}]")
a = d.loc[FR["october"] + FR["winter"], "morning 07-08"]; b = d.loc[MT["october"] + MT["winter"], "morning 07-08"]
lo, hi = boot_diff(a, b)
print(f"  all new  Fridays {a.mean():+6.2f} (n={len(a)})  Mon-Thu {b.mean():+6.2f}  difference {a.mean() - b.mean():+.2f} [{lo:+.2f}, {hi:+.2f}]")

aut = d.loc[MT["early"] + MT["late"] + MT["october"] + MT["winter"]].copy()
aut["dry"] = aut["rain_0709"] < WET_MORNING_MM
aut["wd"] = [date.fromisoformat(x).weekday() for x in aut.index]
aut["t"] = [(date.fromisoformat(x) - date(2026, 9, 2)).days / 7 for x in aut.index]


def slope(df):
    X = np.column_stack([df["t"]] + [(df["wd"] == k).astype(float) for k in range(4)])
    y = df["morning 07-08"].to_numpy()
    b = np.linalg.lstsq(X, y, rcond=None)[0][0]
    bb = []
    for _ in range(BOOT):
        i = rng.integers(0, len(df), len(df))
        bb.append(np.linalg.lstsq(X[i], y[i], rcond=None)[0][0])
    return b, *np.percentile(bb, [2.5, 97.5])


dry = aut[aut["dry"]]
print("\n3. Dry Monday-to-Thursday mornings, slope in seconds per hop per week (level per weekday)")
for lab, q in (("14 Sep to 1 Oct (published window)", (dry.index >= "2026-09-14") & (dry.index <= "2026-10-01")),
               ("14 Sep to 12 Nov", dry.index >= "2026-09-14"),
               ("5 Oct to 12 Nov (new days only)", dry.index >= "2026-10-05")):
    s = dry[q]
    print("  %-36s n=%2d: mean %+.2f, slope %+.2f [%+.2f, %+.2f]" % (lab, len(s), s["morning 07-08"].mean(), *slope(s)))
wk = dry.groupby([date.fromisoformat(x).isocalendar()[1] for x in dry.index])["morning 07-08"].mean()
print("  weekly means of dry mornings, calendar weeks " + ", ".join(f"{k}: {v:+.1f}" for k, v in wk.items()))

print("\n4. Mornings 07-08 by day, new days")
for day in sorted(MT["october"] + MT["winter"] + FR["october"] + FR["winter"]):
    print(f"  {day} {date.fromisoformat(day).strftime('%a')} {d.loc[day, 'morning 07-08']:+6.2f}  rain {d.loc[day, 'rain_0709']:.1f} mm")
