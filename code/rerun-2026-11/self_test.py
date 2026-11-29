#!/usr/bin/env python3
"""Check the rerun kit without looking at any new result.

    python3 self_test.py REPO BASELINE_DIR WORK_DIR

Test A, same numbers on the old dates. For each script a view is built that stops at the
last day of the script's published window, and the patched "full" variant is run on it.
Its output must be the same as BASELINE_DIR/<name>.txt, the output of the unpatched
script run on the repository itself.

BASELINE_DIR is made first by running each original script from the repository root, as
REPRODUCE.md says, and saving what it prints as roads.txt, one_direction.txt, weather.txt,
spare_time.txt, bus_count.txt, lanes.txt, lanes_checks.txt, ends.txt, points.txt, stand.txt
and r61.txt.
"""
import difflib, glob, os, re, subprocess, sys
REPO, BASE, WORK = (os.path.abspath(p) for p in sys.argv[1:4])
HERE = os.path.dirname(os.path.abspath(__file__))
CAPS = {"roads": ("2026-10-01", "roads"), "one_direction": ("2026-10-01", "one_direction"),
        "weather": ("2026-09-29", "weather"), "spare_time": ("2026-10-05", "spare_time"),
        "bus_count": ("2026-10-29", "bus_count"), "lanes": ("2026-10-16", "lanes"),
        "lanes_checks": ("2026-10-16", "lanes_checks"), "even_spacing_ends": ("2026-10-02", "ends"),
        "even_spacing_points": ("2026-10-02", "points"), "terminal_stand": ("2026-10-02", "stand"),
        "route_61": ("2026-10-02", "r61")}
ONLY = sys.argv[4].split(",") if len(sys.argv) > 4 else list(CAPS)
big = os.path.join(WORK, "view_cap")
if not os.path.isdir(big):
    subprocess.check_call([sys.executable, os.path.join(HERE, "build_view.py"), REPO, big],
                          env=dict(os.environ, RERUN_TEST_LAST_DAY="2026-10-29"))
bad = 0
for name in ONLY:
    cap, base = CAPS[name]
    v = os.path.join(WORK, "view_" + cap)
    if not os.path.isdir(v):
        os.makedirs(os.path.join(v, "analysis")); os.makedirs(os.path.join(v, "analysis_new"))
        for d in ("gtfs", "gtfs-full", "weather"):
            os.symlink(os.path.join(REPO, d), os.path.join(v, d))
        for p in glob.glob(os.path.join(big, "analysis", "*")):
            m = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(p))
            if m is None or m.group(1) <= cap:
                os.symlink(os.path.realpath(p) if m is None else p, os.path.join(v, "analysis", os.path.basename(p)))
    res = os.path.join(WORK, "test_results", cap)
    subprocess.check_call([sys.executable, os.path.join(HERE, "rerun.py"), REPO, v, res,
                           "--only", name, "--variants", "full"])
    norm = lambda t: [re.sub(r"\S*/(lanes-files|out/lanes)", "OUT", x.rstrip()) for x in t.splitlines()]
    a = norm(open(os.path.join(BASE, base + ".txt")).read())
    b = norm(open(os.path.join(res, "full", name + ".txt")).read())
    diff = [x for x in difflib.unified_diff(a, b, "published", "patched", lineterm="", n=0)
            if x[:1] in "+-" and x[:3] not in ("+++", "---")]
    print(f"TEST A {name}: {'identical' if not diff else str(len(diff)) + ' differing lines'}")
    for x in diff[:12]:
        print("   ", x[:200])
    bad += bool(diff)
print("TEST A", "passed" if not bad else f"failed for {bad} script(s)")
