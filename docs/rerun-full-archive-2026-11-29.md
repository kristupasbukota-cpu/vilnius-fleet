# Every finding again, on three months of data

29 November 2026. Most of this project's findings were built on two to six weeks of
data. By 13 November the archive held 88 days. This document reruns the findings that
the public tables can test, on every day from 18 August to 13 November 2026, against
pass and fail lines written down on 14 November, before any new result was looked at.

**Result: nine of eleven hold in part 1. H9, lanes in the rain, is not confirmed on the
new days, a near miss. The H8 placebo test fails its line: one ordinary week, the one just
before the holiday, would have read "supported". H1 stays inconclusive, as expected.**

**Part 2, added 2 December: route 61 and H6 hold, H6 only just. H5's gain from even
spacing holds, but its claim that buses leave the terminus evenly misses its line by a
little.** See [part 2](#part-2-even-spacing-terminal-stands-route-61).

## How it was done

- The published scripts were rerun unchanged except for their dates. Every edit is
  listed in `code/rerun-2026-11/rerun.py` and must match the script's text exactly once,
  or the run stops.
- Left out of every run: 1 September (ceremonial first school day, as in every published
  analysis), 2 November (public holiday), 3 to 6 November (pupils' autumn holiday, used
  only by H8), and 29 October from 20:00 local (server frozen). Weekends as published.
- Each finding is judged on **the new days only**, the days after its published window.
  The whole range is shown for context and cannot rescue a finding that fails.
- Before the run, each edited script was run on the old dates and gave back the published
  output. The only differences were the two expected ones: the bus lane script counts 43
  working days where it used to count 44, because 1 September is now removed (it was never
  used in H1 or H9), and one heading in the route 61 script is reworded.
- Tables: repository commit e81f3d3 (28 November). The 11 November weather file now holds
  all 24 hours.

The lines: a finding of an effect **holds** if the new days give the same direction, at
least half the published size, and a 95% range that excludes zero; **holds, weaker** if
under half the size but the range still excludes zero; **not confirmed** if at least half
the size but the range includes zero; **does not hold** otherwise. A finding of no effect
holds if the new number stays under the ceiling fixed for it.

## Results, new days only

| Finding | Published | New days | Line | Verdict |
|---|---|---|---|---|
| [Roads, not vehicles](roads-not-vehicles-2026-10-02.md) | roads 22.4 s, vehicles 1.5 s | roads 22.3 s [21.2, 23.5], vehicles 1.3 s [1.1, 1.4], 20 days | roads at least 5 times vehicles, vehicles under 3 s | Holds |
| [The morning has settled](morning-settled-2026-09-30.md) | 07:00 to 08:59 at +8.8 s against +1.9 s in summer; flat after 14 Sep | +7.34 s above summer [5.96, 8.72]; dry-morning trend 14 Sep to 12 Nov +0.23 s a week [-0.11, +0.52] | at least 3.4 s above summer; trend within 0.5 s a week | Holds |
| Friday mornings are lighter | 4.8 s below Mon to Thu | 4.20 s below [1.19, 7.42], 4 Fridays | at least 2.4 s below | Holds |
| [The morning runs one way](one-direction-2026-10-02.md) | inbound 14.9 s more than outbound; 74% of the rise | +12.73 s [10.80, 14.70]; 70% | at least 7.4 s; at least half | Holds |
| [Rain](weather-2026-09-30.md) | +1.31 s a wet hour [0.26, 2.17] | +1.72 s [0.31, 3.28], 49 wet hours | at least 0.65 s | Holds |
| [H1 bus lanes](bus-lanes-matched-2026-10-18.md) | 7.2 s less [-20.3, +5.2], inconclusive | 6.51 s less [-17.79, +4.58]; without padded links 4.00 s less [-12.46, +7.01]; 15 days | inconclusive unless the range lies below zero | Still inconclusive |
| [H9 lanes in rain](bus-lanes-matched-2026-10-18.md) | 1.13 s less [-1.81, -0.42] | 1.06 s less; range [-1.75, -0.01] in `bus_lanes_test.py`, [-1.83, +0.15] in `bus_lanes_checks.py`; 27 wet hours | at least 0.56 s less, range excluding zero | **Not confirmed, near miss** |
| [H3 Lazdynėliai queuing](bus-count-h3-h4-2026-10-30.md) (refuted) | gap 48.2 s; per bus -0.18 s | halves: gap 53.8 s [44.3, 63.4] and 42.9 s [35.7, 49.9]; per bus -0.43 [-1.71, +1.06] and -0.33 [-1.70, +0.95] | gap at least 24 s, per-bus range including zero | Refutation holds |
| [H4 too many buses](bus-count-h3-h4-2026-10-30.md) (refuted) | per bus -0.18 s | halves: per bus -0.07 and -0.04 s; evening, 20 to 45 buses an hour lose 6 to 14 s against 24 to 37 s with 0 to 8 | per bus at most +0.25 s; busy band no worse than quiet | Refutation holds |
| [H7 spare time](spare-time-2026-10-06.md) | 44.2 vehicle-hours a weekday on 30 lines | 39.7 on 31 lines; early cells 29 vehicle-hours against 210 late (14%) | at least 22 on 15 lines; early under a quarter of late | Holds |
| [H8 school run](h8-school-holiday-2026-11-14.md), placebo | holiday fall 7.75 s | 27 to 30 Oct would read "supported", fall +3.61 s | no placebo week reads "supported", none moves 3.9 s or more | **Fails the placebo line** |

H3 and H4 were published on data to 29 October, so they are read on two halves instead,
2 September to 1 October and 5 October to 12 November.

## H8: what the placebo found

The test treats each ordinary week that has two ordinary weeks before it and one after
as if it were the holiday, and applies the published sums.

| pretend holiday | 07-08 fall | 09-14 fall | near minus far | would read |
|---|---|---|---|---|
| 22 to 25 Sep | +0.41 | +0.50 | +0.73 | refuted |
| 29 Sep to 2 Oct | +0.62 | -0.18 | +1.22 | refuted |
| 6 to 9 Oct | +0.74 | +0.42 | +0.45 | refuted |
| 13 to 16 Oct | -1.60 | -0.36 | -2.07 | refuted |
| 20 to 23 Oct | +0.06 | +0.62 | +0.73 | refuted |
| 27 to 30 Oct | +3.61 | -0.58 | +3.40 | supported |

Five weeks moved 1.6 s or less. The holiday week's fall, 7.75 s, is 2.1 times the largest
placebo move. The week that fails is the one immediately before the holiday: Friday
30 October had the lightest morning of the autumn (+0.58 s) and Thursday 29 October
+4.03 s. Families leaving early for the holiday would explain it, but that is a guess
that has not been tested. By the rule fixed on 14 November the placebo fails, so H8 now
reads **supported, with a failed placebo**: the holiday effect is the largest seen in any
week, but an ordinary week can show a smaller fall of the same shape.

## H9: why it is a near miss

The size on the new days is the same as published, 1.06 s against 1.13 s. But the new days
have only 27 wet hours, and the two scripts that compute this figure use different
bootstrap draws: one range ends at -0.01, the other at +0.15. On the whole range,
18 August to 13 November, it is -1.19 s [-1.70, -0.62], but under the plan that cannot
rescue it. H9 now reads **supported in a modest form on the published days, not confirmed
on the new days**.

## Seen on the way, not tested

- The evening inbound and outbound gap (+6.15 s published, not a headline) is gone on the
  new days: -0.03 s [-1.52, +1.67].
- After the clock change the evening peak is heavier, +3.51 s against late September
  [1.09, 5.72]. The morning did not change.

## Known limits

The new days are a later, darker season with a clock change and several timetable
revisions, including a new version on 1 November. A finding that fails on them may have
changed with the season rather than been wrong in September. Eleven findings were tested
at once, so one borderline miss by chance would not be surprising.

## Part 2: even spacing, terminal stands, route 61

Added 2 December 2026. These three need the departure and spacing tables, which are built
on the server from the raw archive. Tables for the 38 working days not yet on GitHub were
built on the server on the night of 30 November, and the analysis was run on 1 December
with the same kit, the same repository commit and the same lines. The view held 52 days of
departures (14 published, 38 new) and 48 of spacing (10 and 38). Every script exited
without error. Judged on the new days only, 5 October to 13 November, 25 working days.

| Finding | Published | New days | Line | Verdict |
|---|---|---|---|---|
| [H5 even spacing](even-spacing-2026-10-04.md), express | first stop +0.10 min; built up along the route +0.54; mean of five points +0.47 | first stop +0.22 [0.18, 0.27]; built up +0.48 [0.42, 0.54]; mean +0.58 [0.53, 0.62] | first stop under 0.2; build-up at least 0.27, range excluding zero; mean 0.24 to 0.94 | **Size holds; "even at the terminus" misses** |
| [H6 terminal stand](terminal-stand-2026-10-04.md) | 1-min stand +2.7 points [+1.2, +3.7]; early about twice as often after 1 min or less | +1.39 points [+0.57, +2.06]; 3.3% after 1 min or less against 1.30% after 10 min or more (2.5 times) | at least +1.35 points, range excluding zero; at least 1.5 times | Holds, only just |
| [Route 61](route-61-early-2026-10-02.md) | direction 1, 24% early | 22.6% of 888 departures; direction 0 2.3% | at least 12% | Holds |

**H5.** The size of the prize is unchanged: perfect spacing would save an express
passenger about 0.6 minutes, most of it built up along the route, and about twice that
in the morning peak (+0.88 minutes at mid-route, 21%). Trunk lines are also as published:
mean +0.30 minutes against +0.28. What moved is the first stop. Departures from the
terminus were +0.10 minutes uneven on the published days and are +0.22 on the new ones,
just over the 0.2 ceiling; trunk lines went from +0.07 to +0.24. That is about 13 seconds
of waiting, small next to the build-up along the route, but by the rule fixed beforehand
the claim that buses leave the terminus evenly no longer holds as stated. The conclusion
that dispatching at the terminus would not fix the spacing is not affected.

**H6.** The 1-minute stand still adds to the chance of leaving early, by 1.39 points,
half the published 2.7, and just over its line. The published 2-minute effect (+1.6
points) is gone on the new days: -0.16 [-1.12, +0.69]. The first trip out of the depot
still leaves early 6.7% of the time (published 6.3%).

**Route 61.** Direction 1 is still the worst route-direction in the city. Vehicle 7023
ran it on 10 new days and left early twice in 170 departures; 7059 and 7020 left early on
nearly a third of theirs.

## Rerunning it

The kit is in `code/rerun-2026-11/`. From a fresh clone with `code/gtfs_rebuild.py` run:

```
python3 code/rerun-2026-11/self_test.py REPO BASELINE WORK      # optional, needs baseline outputs
python3 code/rerun-2026-11/build_view.py REPO VIEW
python3 code/rerun-2026-11/rerun.py REPO VIEW RESULTS --only morning,h8_placebo,one_direction,bus_count,weather,roads,spare_time,lanes,lanes_checks
```

About 35 minutes and 7.8 GB of memory. Part 2 also needs the 38 days of departure and
spacing tables that are not on GitHub, passed as a third argument to `build_view.py`:

```
python3 code/rerun-2026-11/build_view.py REPO VIEW2 TABLES
python3 code/rerun-2026-11/rerun.py REPO VIEW2 RESULTS2 --only even_spacing_ends,even_spacing_points,terminal_stand,route_61
```

About 20 minutes.
