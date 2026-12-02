"""Rerun on the full archive: the windows and exclusions, fixed on 14 November 2026
before any result on the new days was looked at. Imported by build_view.py and rerun.py.
"""
FIRST_DAY = "2026-08-18"          # first day with hop tables
import os
LAST_DAY = os.environ.get("RERUN_TEST_LAST_DAY", "2026-11-13")   # 13 Nov: last complete day on GitHub when
                                  # the plan was fixed. The override is for self_test.sh only.

# Days left out of every "ordinary working day" analysis, whole day.
EXCLUDED_DAYS = {
    "2026-09-01": "ceremonial first school day (left out of every published analysis)",
    "2026-11-02": "public holiday, Sunday timetable",
    "2026-11-03": "pupils' autumn holiday (the H8 test week)",
    "2026-11-04": "pupils' autumn holiday; also the feed fault 21:15 to 22:45 local",
    "2026-11-05": "pupils' autumn holiday",
    "2026-11-06": "pupils' autumn holiday",
}
# Local hours dropped from a day that is otherwise kept: hops with hour_local >= value.
TRIMMED_FROM_HOUR = {
    "2026-10-29": 20,             # server frozen 20:50 to 22:06 local (docs/collection-gap-2026-10-29.md)
}
SUMMER_END = "2026-08-31"         # 18 to 31 August is the summer baseline
CLOCK_CHANGE = "2026-10-25"       # winter time from this day; hour_local already follows it
