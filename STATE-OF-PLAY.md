# How late is Vilnius?

An independent measurement of Vilnius public transport punctuality, built entirely
from the city's own live GPS feed. No survey, no press release, no operator
dashboard. Every number here comes from the same file the JUDU journey planner
reads, polled every 10 seconds since 15 August 2026 and kept.

*Current as of 10 December 2026 (status table refreshed 10 December; H8 result added 14 November, three-month rerun 29 November and 2 December, published scripts rechecked from a fresh clone on 10 December). The long account of how the instrument was built
and why is `docs/state-of-play-2026-08-18.md`; every finding, dated, is listed in
`docs/README.md`.*

---

## Where it stands

| | |
|---|---|
| snapshots | 989,603 on 10 December; about 8,500 a day, 98.6% of the 8,640 a 10-second poll allows. Every day since 5 November is complete |
| span | 15 August to 10 December 2026, 118 days |
| raw archive | on the box, which is 46% full (83 GB disk) |
| complete days exported | 76, 18 August to 1 November; one hole, 76 minutes on the evening of 29 October ([collection gap](docs/collection-gap-2026-10-29.md)) |
| uptime | restarted twice: a forced reboot after the 29 October freeze, and a planned one on 1 November after security updates (kernel live-patched with Ksplice, glibc and OpenSSL upgraded); the planned one lost no data |
| timetable versions held | 98, matched to 98.8% of live vehicles (last night) |
| warnings | a 9-minute gap in the city's feed on 26 October at 02:06 UTC (the collector kept running), and the 29 October freeze |
| clock change | 25 and 26 October, the first winter-time days, came through cleanly. See `docs/winter-time-check-2026-10-27.md` |
| reproducibility | on 10 December every script in `docs/REPRODUCE.md` was rerun from a fresh clone of main; the 13 with saved outputs from 14 November gave identical results, apart from a pandas warning. Four older findings were rebuilt from write-ups and match closely rather than exactly, as `REPRODUCE.md` says. |
| nightly chain | failed 24 to 26 September, fixed and caught up on 26 September. See `docs/nightly-outage-2026-09-26.md` |
| timetable refresher | killed at its timeout every night 27 September to 3 October after installing each new timetable, so no version was lost; fixed 4 October. See `docs/timetable-refresher-2026-10-04.md` |

```
Oracle Cloud, Milan            github.com/                anywhere
VM.Standard.E2.1.Micro    →    kristupasbukota-cpu/  →    rebuilds the
1/8 OCPU, 1 GB, 83 GB disk     vilnius-fleet              visualization
always free

collect.py under systemd, restarts on crash and on reboot
summarize.py, nightly_segments.sh, export.py, publish.sh on a nightly timer
watchdog.py every 15 minutes, heartbeat to an orphan `status` branch
```

The push uses an SSH deploy key generated on the box itself, so no token was ever
typed anywhere.

---

## What is established

**The evening collapse is a property of roads, not vehicles.** Lateness does not
accumulate through a shift. Within one bus's own day, holding road, hour, route
and direction fixed, a crossing late in the shift gains **0.63 s less** than one
early in the shift, 95% CI [-0.84, -0.42], with a placebo returning +0.004.
Recovery time mid-shift would fix a problem this network does not have. Nor does
lateness belong to vehicles in any lasting way: the persistent difference between
one link at a given hour and another is **22.4 s per hop**, between vehicles on the
same link **1.5 s**, between routes **2.1 s** ([roads, not vehicles](docs/roads-not-vehicles-2026-10-02.md)).

**Since September the morning is the worse peak.** The city added about 17% more
service on 1 September. Delay per hop in the 07-08 window went from +1.65 s to
**+8.99 s**, difference [+5.02, +9.67]. The evening is unchanged at -0.52
[-3.55, +2.50], and the whole day did not move measurably. **91% of the extra
delay the autumn network creates falls in two morning hours**, across every
distance band, not one corridor. It was a step, not a slope, and it has since eased: on dry
Monday-to-Thursday mornings delay fell from about +11 to about +8 s per hop between
the second and third week of term and has held there with no trend through
1 October, still about five times the dry
summer morning ([morning](docs/morning-settled-2026-09-30.md), [weather](docs/weather-2026-09-30.md)).

**The autumn morning runs one way.** Between 07:00 and 09:00 a hop towards the
centre costs **+17.0 s**, a hop away from it **+2.1 s**. 74% of the extra morning
delay is on inbound hops, in every distance band and on 93 of 101 routes. The
evening has no matching outward rush; it is slow on the last 2 km into the core in
both directions ([one direction](docs/one-direction-2026-10-02.md)).

**Rain slows the network by about a third.** Within the same day, a wet hour adds
**+1.31 s per hop**, 95% CI [+0.26, +2.17], roughly 25 to 35% of the delay in every
window, and the road stays slow for the hour after. A placebo with each day given
another day's weather returns -0.03. Weather does not explain the autumn jump, which
is +6.8 s per hop with rain held fixed. Hourly LHMT observations are now part of the
record, nightly, back to 14 August. Checked on 1 October against Vilnius airport's own
weather reports: the timing is right and the hour-level result holds, +1.39 s with the
airport deciding which hours were wet ([audit](docs/weather-audit-2026-10-01.md)).

**Buses arrive early far more often than they leave early.** 10 to 13% of trips
end more than a minute ahead, 18.5% on the last run of a shift. But only
**1.85%** leave more than a minute early, once measured at the scheduled
departure rather than at the first sighting of a trip id, and at both bays of a
terminal loop rather than only the first one GTFS lists. The widely repeated
13.5% was reading the previous trip's arrival. The one route that stood out,
61 direction 1 at 19%, is two vehicles: on the same scheduled trips, 7020 and 7003
left early 29 times in 72 and 7017 never, from a terminus the timetable gives a
one-minute turnaround ([route 61](docs/route-61-early-2026-10-02.md)). On the autumn
network it persists at 24%, now with no scheduled stand at all; 7020 is still the worst
but other vehicles do it on some days and not others, which points at who is driving
rather than which bus. The pattern is network-wide: after a scheduled stand of a
minute or less, a bus that arrives early leaves early 13 to 17% of the time, against
1.6% with ten minutes or more ([terminal stand](docs/terminal-stand-2026-10-04.md)).

**The city's published promises hold.** Express routes deliver a median gap of
7.9 minutes against a promised 5 to 10. Of the 25 busiest main routes, none is
slower than the promised 10 to 25 and eleven are faster. The archive also
reproduced the city's own "633 vehicles, 18% more" claim from the outside, at
+17.0%, with no prior knowledge. Of the five districts promised more frequent
routes, four got a larger rise in service than the rest of the city; Baltupiai did
not. In Lazdynėliai the extra buses now lose about half a minute more per hop
leaving the district each morning ([districts](docs/districts-2026-10-02.md)).

**What the averages hide, and what it costs.** Buses leave the terminus evenly
spaced, then drift together along the route. At mid-route on the trunk lines about one
gap in thirteen is under half the usual gap and one in sixteen more than double. A
passenger arriving at random waits about **0.5 minutes (8%)** longer than the
timetable implies on the express routes and **0.3 minutes (3%)** on the trunk routes,
about twice that in the morning peak, and up to a minute on bus 3G. Perfect spacing
would be worth about as much as 8% more express buses ([even spacing](docs/even-spacing-2026-10-04.md)).
These replace larger figures published on 18 September and 2 October, which timed each
trip from the moment its id first appeared in the feed rather than from its departure.

**The bus lanes are aimed at volume, not at the worst places.** Roads with a lane
carry 18% of hops on 5% of the length, but 15 of the 20 links that lose the most time
have no lane alongside, including the worst in the evening, Čiurlionio st. to
Tumo-Vaižganto st. ([bus lanes](docs/bus-lanes-2026-10-02.md)).

**Lanes probably help, and clearly help in the rain.** Compared with roads at the same
hour, the same distance from the centre and the same number of buses, inbound morning
hops on a link with a lane lose **7.2 s less**, but with only 59 such links the 95% range
runs from 20 s better to 5 s worse, so it is not settled (H1, inconclusive). In a wet hour
lane links lose **+1.3 s** per hop against **+2.4 s** on comparable links without a lane,
a difference of −1.1 s [−1.8, −0.4] (H9, supported in a modest form)
([bus lanes, matched](docs/bus-lanes-matched-2026-10-18.md)). On the days after 16 October
the lane advantage in rain is the same size, but its range touches zero: not confirmed, a near miss.

**The timetables are short, not padded.** Daytime trips need about **209 vehicle-hours
a weekday** more than the timetable gives them; trips that run consistently early add up
to about 10. There is no reserve hidden at quiet times of day. What there is, is time in
the wrong places: on 30 lines about 44 vehicle-hours a weekday sit on links that do not
need them while the neighbouring links run short, which could be moved with no extra
buses (H7) ([spare time](docs/spare-time-2026-10-06.md)).

**More buses do not make a road slower.** On the Oslo st. exits from Lazdynėliai, 06:00
and 18:00 carry as many buses as the morning peak and lose nothing, while 07:00 to 08:59
loses **48 s per hop** more. In the evening core, links with more buses an hour are not
slower, and within one link one more bus an hour changes nothing (−0.18 s). Kalvarijų
turgus to Žaliasis tiltas carries 50 buses at 06:00 and loses nothing, 47 at 17:00 and
loses two minutes. The delay belongs to the road at that hour (H3 and H4, both
refuted) ([too many buses?](docs/bus-count-h3-h4-2026-10-30.md)).

---

**Most of it survives three months.** On 29 November every finding the public tables can
test was rerun on 18 August to 13 November, judged on the days after each published window
against lines fixed beforehand. Roads not vehicles, the settled morning, lighter Fridays, the
one-way morning, rain and H7 hold; H3 and H4 stay refuted; H1 stays inconclusive. H9 is a near
miss, and the H8 placebo test fails: the week just before the holiday would also have read
"supported", with a fall half the holiday's size. Part 2 (2 December): route 61 and H6 hold,
H6 only just; H5's gain from even spacing holds, but buses leave the terminus a little less
evenly than published ([rerun](docs/rerun-full-archive-2026-11-29.md)).

---

## What is open

- Whether first trips out of the depot really leave early (6.3% read as early), or only join their route mid-way: needs vehicle positions
- Ten hypotheses for improving the network, written before testing ([hypotheses](docs/hypotheses-2026-10-04.md)). Eight tested: H6 supported but only just on three months of data, H8 supported on the holiday test but its placebo week also reads supported, so it is not settled; H9 supported in a modest form, H5 partly, H1 inconclusive, H7 refuted as stated but supported in a narrower form, H3 and H4 refuted ([too many buses?](docs/bus-count-h3-h4-2026-10-30.md)). H2 needs raw positions; H10 needs data that is not collected
- Whether network-wide link rankings include neighbouring links whose timetable errors offset each other, as on bus 32 between Buivydiškės and Sodų st. ([lines 118 and 32](docs/lines-118-32-2026-10-04.md))
- H8: the morning step is most likely the school run. In the pupils' autumn holiday, 3 to 6 November, the 07:00 to 08:59 delay fell by 7.7 s per hop (95% interval 5.9 to 9.6) to below the summer level, midday did not move, and the fall was larger near schools and on inbound hops. The evening fell too, so this is the holiday week as a whole, parents' trips included ([school holiday](docs/h8-school-holiday-2026-11-14.md)). But the placebo test of 29 November fails: the ordinary week before the holiday shows a 3.6 s fall of the same shape. The pupils' winter holiday is now the test that would settle it, ideally compared with the spread of ordinary weeks rather than with three weeks, and with Christmas traffic in mind. The pre-registered test used the days 3 to 6 November (the hypothesis text said 2 to 8 November; 2 November is a public holiday) and was run on 14 November
- Bus 63 runs 2 to 5 minutes over its timetable at every hour. Almost all of it sits in two hops at the Pilaitė end, every day since 18 August, and outbound buses are almost never recorded after Papiškės: most likely an unlisted turn-round or stand rather than a diversion. Settling it needs vehicle positions ([bus 63](docs/bus-63-2026-10-30.md))
- Repository growth: option B in place from 3 October. Measured on 27 October: 451.6 MiB, growing about 2.5 MiB a day, so 1 GB around mid-June 2027, as predicted. The history rewrite (C) is not chosen ([plan](docs/repo-growth-plan-2026-10-02.md))

---

## What is in this repository

| | |
|---|---|
| `docs/` | every finding, dated. Start with `docs/README.md`. |
| `analysis/` | per-day derived tables: traversals, blocks, departures; `.gz` to 2 October, `.xz` after |
| `segments/` | per-day stop-to-stop segment files |
| `summaries/` | the rolling summaries the visualization is built from |
| `gtfs/` | every timetable version the city has published since 14 August; from 3 October most as patches, rebuilt with `code/gtfs_rebuild.py` |
| `code/` | everything that runs on the box, and the script behind each recent finding ([which is which](docs/REPRODUCE.md)) |
| `weather/` | hourly LHMT observations, CC BY-SA 4.0 |
| `report/` | the generated segment report and its data |
| `status.json` | collector health, rewritten every night |

The raw snapshot archive is **not** here. It was 11 GB on 29 October and grows by
roughly 4 GB a month, which git would not survive. The derived tables are the
scientific product and they are what is kept.

The raw archive is protected instead by a weekly boot volume backup on Oracle,
policy `vilnius-weekly`: incremental, Sundays 10:00 UTC, kept 20 days, set on
24 September 2026. Always Free allows five volume backups in total, so the
retention keeps at most three from the policy plus the manual one from
29 August, leaving one slot free. The first ran on 27 September and was checked
on 29 September: available, 7 GB incremental, expiring 17 October, 2 of 5 slots
in use. Checked again on 21 October: four copies, the manual one from 29 August and
the weekly copies of 4, 11 and 18 October, so the rotation is running. Whether every
new copy carries the 20-day expiry is still being confirmed.

## How findings get here

Every finding is written to `docs/` on the box and pushed. A result that exists
only in a conversation is a result with one copy. See `docs/PUBLISHING.md`.
