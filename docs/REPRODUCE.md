# Rerunning a finding

Which script rebuilds which document, and what it reads. Run every command from the
repository root after:

```bash
python3 -m pip install -r requirements.txt
python3 code/gtfs_rebuild.py      # once: rebuilds every timetable version into gtfs-full/
```

Most scripts read `gtfs/gtfs-20261001.zip`, which is stored whole. The two that need
other versions (`even_spacing_ends.py`, `terminal_stand.py`) read them from `gtfs-full/`.

| finding | script and command | reads | notes |
|---|---|---|---|
| [Lateness belongs to roads](roads-not-vehicles-2026-10-02.md) | `python3 code/roads_not_vehicles.py` | `analysis/trav-*` | rebuilt 8 Nov 2026; matches except the route row, 2.0 s [1.7, 2.2] on 208 route-directions against the published 2.1 [1.8, 2.3] on 210, and the link x hour x day share, 45% against 44% |
| [The morning has settled](morning-settled-2026-09-30.md), 3 October update | `python3 code/morning_settled.py` | `analysis/trav-*`, `weather/` | rebuilt 8 Nov 2026; matches, intervals within 0.03 s; airport readings come from `weather_audit.py` |
| [The autumn morning runs one way](one-direction-2026-10-02.md) | `python3 code/one_direction.py` | `analysis/trav-*`, `gtfs/` | rebuilt 8 Nov 2026; matches within 0.1 s, intervals within 0.1 s |
| [Route 61's early departures](route-61-early-2026-10-02.md) | `python3 code/route_61_early.py` | `analysis/dep-*` | rebuilt 8 Nov 2026; departure tables match; the section 3 turnaround figures are not rebuilt |
| [Rain and delay](weather-2026-09-30.md) | `python3 code/weather_effect.py` | `analysis/trav-*`, `weather/` | a few minutes, mostly the bootstraps |
| [Weather audit](weather-audit-2026-10-01.md) | `python3 code/weather_audit.py` | `analysis/trav-*`, `weather/` | also downloads Vilnius airport METAR reports from mesonet.agron.iastate.edu |
| [H5, even spacing](even-spacing-2026-10-04.md), sections 1 and 3 | `python3 code/even_spacing_ends.py` | `analysis/dep-*`, `analysis/blocks-*`, `gtfs/` | |
| [H5, even spacing](even-spacing-2026-10-04.md), section 2 | `python3 code/even_spacing_points.py` | `analysis/spacing-*` | |
| [H6, terminal stand](terminal-stand-2026-10-04.md) | `python3 code/terminal_stand.py` | `analysis/dep-*`, `analysis/blocks-*`, `gtfs/` | |
| [Lines 118 and 32](lines-118-32-2026-10-04.md) | `python3 code/lines_118_32.py` | `analysis/trav-*`, `analysis/blocks-*`, `analysis/spacing-*` | |
| [H7, spare time](spare-time-2026-10-06.md) | `python3 code/spare_time.py` | `analysis/trav-*`, `gtfs/gtfs-20261001.zip` | prints every table in the document |
| [H1 and H9, bus lanes](bus-lanes-matched-2026-10-18.md) | `python3 code/bus_lanes_test.py analysis/h1/bus-lanes-2026-10-18.json OUT` then `python3 code/bus_lanes_checks.py OUT/lane-links.csv` | `analysis/trav-*`, `gtfs/gtfs-20261001.zip`, `weather/`, the lane map | `OUT` is any empty folder |
| [H8, school run plan](h8-groundwork-2026-10-18.md) | `python3 code/school_links.py analysis/h8/schools-vilnius-2026-10-18.csv OUT` | `analysis/trav-*`, `gtfs/gtfs-20261001.zip`, the school list | baseline only |
| [H8, school holiday test](h8-school-holiday-2026-11-14.md) | `python3 code/h8_holiday_test.py` | `analysis/trav-*`, `weather/`, `analysis/h8/`, `gtfs/gtfs-20261101.zip` | about 10 s; prints every table in the document |
| [Rerun on three months](rerun-full-archive-2026-11-29.md) | `python3 code/rerun-2026-11/build_view.py . VIEW` then `python3 code/rerun-2026-11/rerun.py . VIEW RESULTS --only morning,h8_placebo,one_direction,bus_count,weather,roads,spare_time,lanes,lanes_checks` | everything the scripts above read | about 35 min, 7.8 GB of memory |
| [Rerun on three months](rerun-full-archive-2026-11-29.md), part 2 | `python3 code/rerun-2026-11/build_view.py . VIEW2 TABLES` then `python3 code/rerun-2026-11/rerun.py . VIEW2 RESULTS2 --only even_spacing_ends,even_spacing_points,terminal_stand,route_61` | as above, plus departure and spacing tables for 38 days built on the server (not on GitHub) | about 20 min |

## Tables built on the server

These scripts run on the server every night against the raw snapshots, which are not in
the repository. Their outputs are what the scripts above read.

| output | script |
|---|---|
| `analysis/trav-*`, `analysis/blocks-*` | `code/export.py`, using `code/blocks.py` and `code/segments.py` |
| `analysis/dep-*` | `code/departure.py` |
| `analysis/spacing-*` | `code/spacing.py` |
| `segments/`, `report/` | `code/nightly_segments.sh`, `code/build_report.py` |
| `summaries/` | `code/summarize.py` |
| `gtfs/` | `code/refresh_gtfs.py`, then `code/gtfs_pub.py` at publish time |
| `weather/` | `code/weather.py` |

Older findings, from before October, were computed with scripts that are not all in
`code/` in the form used at the time. Their documents describe the method in full. The
scripts for four headline findings were lost and rebuilt from those methods on
8 November 2026; the table above says how closely each one matches.
