#!/usr/bin/env python3
"""Build the filtered copy of the repository's tables that every rerun reads.

    python3 build_view.py REPO VIEW [EXTRA_DIR]

REPO is a clone of kristupasbukota-cpu/vilnius-fleet with code/gtfs_rebuild.py already run
(gtfs-full/ present). VIEW is a new folder. EXTRA_DIR, optional, holds extra dep-*.csv.*
and spacing-*.csv.* tables built on the server for days that are not on GitHub.

The view holds one gzip file per kept day, so the published scripts read it unchanged:
- excluded days (windows.EXCLUDED_DAYS) are not copied at all;
- on trimmed days (windows.TRIMMED_FROM_HOUR) the late hours are removed from the hop,
  departure and spacing tables;
- gtfs/, gtfs-full/ and weather/ are linked as they are.
It prints only counts of rows and days. It computes no delay figure.

--scramble replaces every lost_s with random noise (mean 0, sd 30 s). A scrambled view is
for testing that the scripts run on the whole date range, and how long they take, without
showing any real result.
"""
import glob, gzip, lzma, os, re, sys
import pandas as pd
import numpy as np
import windows as W

SCRAMBLE = "--scramble" in sys.argv
if SCRAMBLE:
    sys.argv.remove("--scramble")
rng = np.random.default_rng(0)

REPO, VIEW = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
EXTRA = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else None
A = os.path.join(VIEW, "analysis"); AN = os.path.join(VIEW, "analysis_new")
os.makedirs(A); os.makedirs(AN)
for d in ("gtfs", "gtfs-full", "weather"):
    os.symlink(os.path.join(REPO, d), os.path.join(VIEW, d))
for d in ("h1", "h8"):
    os.symlink(os.path.join(REPO, "analysis", d), os.path.join(A, d))


def day_of(path):
    return re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(path)).group(1)


def keep(day):
    return W.FIRST_DAY <= day <= W.LAST_DAY and day not in W.EXCLUDED_DAYS


def opener(p):
    return lzma.open if p.endswith(".xz") else gzip.open


n = {"trav": 0, "blocks": 0, "dep": 0, "spacing": 0}
rows = 0
for p in sorted(glob.glob(os.path.join(REPO, "analysis", "trav-*.csv.*"))):
    day = day_of(p)
    if not keep(day):
        continue
    df = pd.read_csv(p, dtype=str)
    df = df[df.day == day]
    if day in W.TRIMMED_FROM_HOUR:
        df = df[df.hour_local.astype(int) < W.TRIMMED_FROM_HOUR[day]]
    if SCRAMBLE:
        df["lost_s"] = rng.normal(0, 30, len(df)).round(0).astype(int).astype(str)
    df.to_csv(os.path.join(A, f"trav-{day}.csv.gz"), index=False,
              compression={"method": "gzip", "compresslevel": 1})
    n["trav"] += 1; rows += len(df)
for p in sorted(glob.glob(os.path.join(REPO, "analysis", "blocks-2026-*.json.*"))):
    day = day_of(p)
    if not keep(day):
        continue
    with opener(p)(p, "rb") as f, gzip.open(os.path.join(A, f"blocks-{day}.json.gz"), "wb", 1) as g:
        g.write(f.read())
    n["blocks"] += 1
# Departure and spacing tables: GitHub's, then the extra ones (which never replace GitHub's).
for kind, col in (("dep", "sched_dep_s"), ("spacing", "sched_5")):
    seen = set()
    src = sorted(glob.glob(os.path.join(REPO, "analysis", f"{kind}-2026-*.csv.*")))
    if EXTRA:
        src += sorted(glob.glob(os.path.join(EXTRA, f"{kind}-2026-*.csv*")))
    for p in src:
        day = day_of(p)
        if not keep(day) or day in seen:
            continue
        seen.add(day)
        df = pd.read_csv(p, dtype=str)
        if day in W.TRIMMED_FROM_HOUR:
            df = df[df[col].astype(float) < W.TRIMMED_FROM_HOUR[day] * 3600]
        df.to_csv(os.path.join(A, f"{kind}-{day}.csv.gz"), index=False,
                  compression={"method": "gzip", "compresslevel": 1})
        n[kind] += 1
# analysis_new/: the spacing and block tables of the days after 2 October only, for the
# "new days" run of even_spacing_points.py, which takes a folder and not a list of days.
for p in sorted(glob.glob(os.path.join(A, "spacing-*.csv.gz")) + glob.glob(os.path.join(A, "blocks-*.json.gz"))):
    if day_of(p) > "2026-10-02":
        os.symlink(p, os.path.join(AN, os.path.basename(p)))
print(("SCRAMBLED TEST VIEW, not real results. " if SCRAMBLE else "") + f"view: {n['trav']} days of hops ({rows:,} rows), {n['blocks']} of blocks, "
      f"{n['dep']} of departures, {n['spacing']} of spacing")
