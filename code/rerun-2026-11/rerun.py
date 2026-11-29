#!/usr/bin/env python3
"""Rerun the published findings on the whole archive.

    python3 rerun.py REPO VIEW RESULTS [--only NAME[,NAME]] [--variants full,new] [--list]

REPO: clone of the public repository (code/gtfs_rebuild.py already run).
VIEW: the folder written by build_view.py.   RESULTS: where the outputs go.

Each published script is copied out of REPO/code unchanged except for the edits listed
in PATCHES below, which only move its dates (and, in two places, replace a day count
that was typed in as a number). Every edit must match the script's text exactly, once,
or the run stops, so a script that has changed on GitHub cannot be patched by accident.
The patched copy is kept beside its output.

Variants
  full   the script's own first day to 13 November 2026
  new    only the days after the script's published window (the out-of-sample check)
  clock  as full, with the hour-of-day pattern allowed to differ after the clock change
         of 25 October (rain tests only; a sensitivity check, not the headline)
  early / late   H3 and H4 only: 2 Sep to 1 Oct, and 5 Oct to 12 Nov. Their published
         window already ran to 29 October, so "new" would be four days.
"""
import os, shutil, subprocess, sys, time, resource

REPO, VIEW, RESULTS = (os.path.abspath(p) for p in sys.argv[1:4])
HERE = os.path.dirname(os.path.abspath(__file__))
ONLY = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
VARS = sys.argv[sys.argv.index("--variants") + 1].split(",") if "--variants" in sys.argv else None
END = "2026-11-13"
EXISTS = ' and (TRAV / f"trav-{d.isoformat()}.csv.gz").exists()'
DEP_DAYS = ('DAYS = sorted(os.path.basename(p)[4:14] for p in glob.glob(os.path.join(REPO, "analysis", '
            '"dep-2026-*.csv*")) if os.path.basename(p)[4:14] %s)\n')
OLD_DAYS = ('DAYS = ["2026-09-21", "2026-09-22", "2026-09-23", "2026-09-24", "2026-09-25",\n'
            '        "2026-09-28", "2026-09-29", "2026-09-30", "2026-10-01", "2026-10-02"]\n')
AUT3 = '.day >= "2026-09-01").astype(int) + (%s.day >= "2026-10-25").astype(int)'

# name: (script, args, {variant: [(old, new), ...]}, common edits applied to every variant)
PATCHES = {
    "roads": ("roads_not_vehicles.py", ["analysis"], {
        "full": [("START, END = date(2026, 9, 2), date(2026, 10, 1)", "START, END = date(2026, 9, 2), date(2026, 11, 13)")],
        "new": [("START, END = date(2026, 9, 2), date(2026, 10, 1)", "START, END = date(2026, 10, 5), date(2026, 11, 13)")],
    }, [("    if d.weekday() <= 3:          # Monday to Thursday",
         "    if d.weekday() <= 3" + EXISTS + ":")]),
    "one_direction": ("one_direction.py", ["analysis", "gtfs"], {
        "full": [("AUTUMN = weekdays(date(2026, 9, 2), date(2026, 10, 1))", "AUTUMN = weekdays(date(2026, 9, 2), date(2026, 11, 13))")],
        "new": [("AUTUMN = weekdays(date(2026, 9, 2), date(2026, 10, 1))", "AUTUMN = weekdays(date(2026, 10, 5), date(2026, 11, 13))")],
    }, [("        if d.weekday() <= 3 and d != date(2026, 9, 1):",
         "        if d.weekday() <= 3 and d != date(2026, 9, 1)" + EXISTS + ":")]),
    "weather": ("weather_effect.py", [], {
        "full": [('FIRST, LAST = "2026-08-18", "2026-09-29"', 'FIRST, LAST = "2026-08-18", "%s"' % END)],
        "new": [('FIRST, LAST = "2026-08-18", "2026-09-29"', 'FIRST, LAST = "2026-09-30", "%s"' % END)],
        "clock": [('FIRST, LAST = "2026-08-18", "2026-09-29"', 'FIRST, LAST = "2026-08-18", "%s"' % END),
                  ('x["aut"] = (x.day >= "2026-09-01").astype(int)', 'x["aut"] = (x' + AUT3 % "x")],
    }, []),
    "spare_time": ("spare_time.py", ["."], {
        "full": [('if not ("2026-09-02"<=day<="2026-10-05"): continue', 'if not ("2026-09-02"<=day<="%s"): continue' % END)],
        "new": [('if not ("2026-09-02"<=day<="2026-10-05"): continue', 'if not ("2026-10-06"<=day<="%s"): continue' % END)],
    }, [(".drop_duplicates().shape[0]/24)", ".drop_duplicates().shape[0]/T.day.nunique())"),
        ('K["vh"]=K.tot/24/3600', 'K["vh"]=K.tot/T.day.nunique()/3600')]),
    "bus_count": ("bus_count_tests.py", [], {
        "full": [("d <= '2026-10-29' and dt.weekday() <= 3", "d <= '%s' and dt.weekday() <= 3" % END)],
        "early": [("d <= '2026-10-29' and dt.weekday() <= 3", "d <= '2026-10-01' and dt.weekday() <= 3")],
        "late": [("d <= '2026-10-29' and dt.weekday() <= 3", "d > '2026-10-01' and d <= '%s' and dt.weekday() <= 3" % END)],
    }, []),
    "lanes": ("bus_lanes_test.py", ["analysis/h1/bus-lanes-2026-10-18.json", "@OUT"], {
        "full": [('if not ("2026-08-18" <= day <= "2026-10-16") or', 'if not ("2026-08-18" <= day <= "%s") or' % END)],
        "new": [('if not ("2026-08-18" <= day <= "2026-10-16") or', 'if not ("2026-10-19" <= day <= "%s") or' % END)],
        "clock": [('if not ("2026-08-18" <= day <= "2026-10-16") or', 'if not ("2026-08-18" <= day <= "%s") or' % END),
                  ('G["aut"] = (G.day >= "2026-09-01").astype(int)', 'G["aut"] = (G' + AUT3 % "G"),
                  ('G2["aut"] = (G2.day >= "2026-09-01").astype(int)', 'G2["aut"] = (G2' + AUT3 % "G2")],
    }, []),
    "lanes_checks": ("bus_lanes_checks.py", ["@OUT/lane-links.csv"], {
        "full": [('if not ("2026-08-18" <= day <= "2026-10-16") or', 'if not ("2026-08-18" <= day <= "%s") or' % END)],
        "new": [('if not ("2026-08-18" <= day <= "2026-10-16") or', 'if not ("2026-10-19" <= day <= "%s") or' % END)],
    }, []),
    "even_spacing_ends": ("even_spacing_ends.py", [".", "@OUT"], {
        "full": [(OLD_DAYS, DEP_DAYS % '>= "2026-09-02"')],
        "new": [(OLD_DAYS, DEP_DAYS % '> "2026-10-02"')],
    }, []),
    "even_spacing_points": ("even_spacing_points.py", ["@SRC", "@OUT"], {"full": [], "new": []}, []),
    "terminal_stand": ("terminal_stand.py", ["."], {
        "full": [(OLD_DAYS, DEP_DAYS % '>= "2026-09-02"')],
        "new": [(OLD_DAYS, DEP_DAYS % '> "2026-10-02"')],
    }, []),
    "route_61": ("route_61_early.py", ["analysis"], {
        "full": [('aut = pd.concat([aut, load("dep-2026-10-0*.csv.*")])\nsummary(aut, "Autumn: 21 September to 2 October")',
                  'aut = pd.concat([aut, load("dep-2026-1*.csv.*")])\nsummary(aut, "Autumn: every working day with a departure table")')],
        "new": [('aut = load("dep-2026-09-*.csv.*")\naut = pd.concat([aut, load("dep-2026-10-0*.csv.*")])\nsummary(aut, "Autumn: 21 September to 2 October")',
                 'aut = load("dep-2026-1*.csv.*")\naut = aut[aut.day > "2026-10-02"]\nsummary(aut, "Autumn: days after 2 October")')],
    }, []),
    # written for this rerun, no patches
    "morning": ("@KIT/morning_extended.py", ["analysis", "weather"], {"full": []}, []),
    "h8_placebo": ("@KIT/h8_placebo.py", [], {"full": []}, []),
}
ORDER = ["morning", "h8_placebo", "one_direction", "bus_count", "weather", "roads", "spare_time",
         "lanes", "lanes_checks", "even_spacing_ends", "even_spacing_points", "terminal_stand", "route_61"]
NEEDS_SERVER = {"even_spacing_ends", "even_spacing_points", "terminal_stand", "route_61"}

if "--list" in sys.argv:
    for n in ORDER:
        print(n, sorted(PATCHES[n][2]), "(needs server tables)" if n in NEEDS_SERVER else "")
    sys.exit(0)

for name in ORDER:
    if ONLY and name not in ONLY:
        continue
    script, args, variants, common = PATCHES[name]
    for var, edits in variants.items():
        if VARS and var not in VARS:
            continue
        out = os.path.join(RESULTS, var); os.makedirs(os.path.join(out, name + "-files"), exist_ok=True)
        src = script.replace("@KIT", HERE) if script.startswith("@KIT") else os.path.join(REPO, "code", script)
        text = open(src, encoding="utf-8").read()
        for old, new in common + edits:
            if text.count(old) != 1:
                sys.exit(f"{name}/{var}: expected exactly one match for {old!r}, found {text.count(old)}")
            text = text.replace(old, new)
        copy = os.path.join(out, name + ".py")
        open(copy, "w", encoding="utf-8").write(text)
        outdir = os.path.join(out, name + "-files") if name != "lanes_checks" else os.path.join(out, "lanes-files")
        a = [x.replace("@OUT", outdir).replace("@SRC", "analysis_new" if var == "new" else "analysis") for x in args]
        t = time.time()
        with open(os.path.join(out, name + ".txt"), "w") as o, open(os.path.join(out, name + ".err"), "w") as e:
            rc = subprocess.call([sys.executable, copy] + a, cwd=VIEW, stdout=o, stderr=e)
        gb = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1e6
        print(f"{name:20s} {var:6s} exit {rc}  {time.time() - t:5.0f} s  peak so far {gb:.1f} GB", flush=True)
