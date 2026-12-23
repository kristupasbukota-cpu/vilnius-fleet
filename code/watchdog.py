#!/usr/bin/env python3
"""Notice when this box stops working, and say so somewhere it cannot suppress.

The hard part is not the checking. It is that a watchdog living on the box cannot
report the box being dead: on 18 August this machine stopped executing userspace
for 48 minutes and anything running here would have frozen with it.

So this does not send alarms. It sends a heartbeat, every 15 minutes, to a branch
on GitHub. A scheduled job on GitHub's side watches for that heartbeat to stop and
raises the alarm from infrastructure this box has no influence over. Silence is the
signal, which is the one thing a dead machine can still produce reliably.

The heartbeat also carries what the box thinks of itself, so a machine that is
alive but unhappy is just as visible as one that has gone quiet.

That was not enough on its own. The first version reported only the state at the
instant the watcher happened to look, and the watcher looks once an hour. On the
night of 18 August the feed went wrong at 01:04 and was well again by 01:15, so by
the time anything looked, everything was fine and the fault left no trace anywhere.
A single force-updated commit has no history to inspect either. So alongside the
heartbeat this now keeps a short log of every unhappy observation, and the watcher
reports faults that already healed as well as ones still running. An outage nobody
can see afterwards is the same as no monitoring at all.

One thing had to be learned rather than designed. Vilnius stops running buses at
about 03:57 and starts again at about 04:15, and during that window the feed answers
normally with a header and no vehicles. The collector stores one copy and correctly
skips the rest as unchanged, so snapshots stop arriving for eighteen minutes and the
row count is zero. The first version of this called that an alarm and would have done
so every night, which is how a watchdog gets muted and stops being worth having. An
empty feed is now read as what it is, the city saying there is nothing running, and
only becomes an alarm if it lasts longer than any plausible service gap.

Thresholds are measured, not guessed. Across 23,043 snapshots the gap between
consecutive writes is a median of 10 s and a p99 of 30 s, with no quiet period
overnight: the worst gap in any hour between midnight and 05:00 is 42 s. Every gap
over 300 s in the whole archive belongs to a known outage. So 300 s of silence
means something is wrong, and it will not fire at three in the morning because the
city has gone to bed.

    python3 watchdog.py            # check, act, push the heartbeat
    python3 watchdog.py --dry      # check and print, touch nothing
"""
import glob, gzip, json, os, re, subprocess, sys, time
from datetime import datetime, timedelta, timezone
try:
    from zoneinfo import ZoneInfo
    VILNIUS = ZoneInfo("Europe/Vilnius")
except Exception:            # no tz database: fall back to UTC+2, winter time
    VILNIUS = timezone(timedelta(hours=2))

HERE = os.path.dirname(os.path.abspath(__file__))
SNAPS = os.path.join(HERE, "snapshots")
CLOG = os.path.join(HERE, "collector.log")
WLOG = os.path.join(HERE, "watchdog.log")
HB = os.path.join(HERE, "hb")
EVENTS_KEEP = 100       # a fault log the hourly watcher can look back through
PUB = os.path.join(HERE, "pub")
STAMP = os.path.join(HERE, ".wd_last_restart")

# The collector writes roughly six snapshots a minute and one log line a minute.
SNAP_MAX_AGE = 300      # measured: no normal gap in the archive comes close
STATIC_WARN_AGE = 1500   # identical feed data this long outside the quiet window: warn
STATIC_ALARM_AGE = 3600  # ... and this long: alarm
LOG_MAX_AGE = 180       # three missed log lines means the loop itself has stopped
EMPTY_OK_MIN = 45       # the city really does run no buses for a while before dawn
NIGHTLY_MAX_H = 26      # the summariser runs at 00:20 UTC
MEM_MIN_MB = 120        # below this the box is in the state it died in
DISK_MAX_PCT = 80
GTFS_CHECK_MAX_DAYS = 3   # how long without even LOOKING at the timetable is wrong
# Measured on 20 August with the timetables held constant, the resolvable fraction
# ran from 89.4% at 09:00 to 100.0% at 07:00. A threshold set from a single midday
# reading would fire on an ordinary Wednesday morning, so these sit below the
# observed floor with room to spare.
GTFS_MATCH_WARN = 85.0
GTFS_MATCH_ALARM = 70.0
# A match rate is a fraction, and a fraction off twenty vehicles is not evidence of
# anything. Below this many vehicles the reading is reported but not judged.
GTFS_MATCH_MIN_SAMPLE = 150
RESTART_COOLDOWN = 3600  # never restart the collector more than once an hour

# Added 18 November 2026, after the evening of 4 November. The city's feed went stale,
# then kept answering with vehicles but most of them without a trip ID (about 30% left),
# then went empty from 22:19 to 22:40 local. Every check above called that healthy:
# snapshots kept arriving, the GTFS match rate only judges vehicles that do carry a
# trip, and 21 empty minutes is within EMPTY_OK_MIN.
#
# 1. The share of vehicles in the newest snapshot that carry a trip ID. A vehicle with
#    no trip cannot be matched to the timetable, so its hops are lost to every analysis.
TRIP_SHARE_WARN = 60.0
TRIP_SHARE_MIN_ROWS = 150   # as for the match rate: a fraction off a few night buses is noise
# Only 05:00 to 21:59 local. From about 23:40 to 03:00 local buses going back to the depot
#    stay in the feed without a trip ID and the share falls below 60% every night
#    (issues #19 to #23); that is normal. The 4 Nov fault began at 21:15 local.
TRIP_SHARE_LOCAL_HOURS = range(5, 22)
# 2. An empty feed is only the city asleep in the small hours. The real gap is about
#    03:57 to 04:15 local; outside 02:00 to 05:59 local, 10 empty minutes is a fault.
EMPTY_OK_DAY_MIN = 10
NIGHT_LOCAL_HOURS = range(2, 6)
# 3. Weather files. The nightly fetch rewrites only yesterday and today (UTC), so a day
#    that came back short is never repaired (weather-2026-11-11.csv had 18 of 24 hours).
#    Days that will not be fetched again must hold 24 hours.
WEATHER_DIR = os.path.join(HERE, "pub", "weather")
WEATHER_DAYS = range(2, 6)  # 2 to 5 days back

DRY = "--dry" in sys.argv
FORCE_DISKLOG = "--disklog-now" in sys.argv   # write today's disk-log line now and exit
NOW = time.time()
checks = []


def add(level, code, detail):
    checks.append({"level": level, "code": code, "detail": detail})


def sh(cmd, timeout=20):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True,
                              timeout=timeout).stdout.strip()
    except Exception:
        return ""


def age_of(path):
    try:
        return NOW - os.stat(path).st_mtime
    except OSError:
        return None


# ---------------------------------------------------------------- the checks

# Count the archive without holding it. Until 4 October 2026 this built a list of
# every snapshot path and stat()ed each one to find the newest: at 420,000 files that
# is about 100 MB and 420,000 stat calls, over this service's 64 MB and, under its
# 10% CPU quota, close to its 240 s timeout. It began timing out that morning. Names
# are UTC timestamps, so the newest is the largest name, and a scandir count costs
# almost no memory.
n_snaps, newest_name = 0, None
try:
    with os.scandir(SNAPS) as it:
        for e in it:
            if e.name.endswith(".csv.gz"):
                n_snaps += 1
                if newest_name is None or e.name > newest_name:
                    newest_name = e.name
except OSError:
    pass
newest = os.path.join(SNAPS, newest_name) if newest_name else None
snaps = range(n_snaps)      # only its length is used below
snap_age = age_of(newest) if newest else None

# The collector keeps logging once a minute even while the feed is refusing it,
# because it backs off rather than exits. That is what separates "the city's feed
# is down", which we must not react to, from "our process has hung", which we can
# actually fix.
clog_age = age_of(CLOG)
tail = []
try:
    with open(CLOG, "rb") as f:
        # enough lines to see an hour and a half of a once-a-minute log, so a long
        # empty stretch can be measured rather than merely noticed.
        f.seek(max(0, os.path.getsize(CLOG) - 24000))
        tail = f.read().decode("utf-8", "replace").splitlines()[-100:]
except OSError:
    pass
recent_fail = sum(1 for l in tail[-6:] if " FAIL " in l)

ok_lines = [l for l in tail if " ok kept=" in l]
rows_last = kept_last = dupes_last = None
if ok_lines:
    m = re.search(r"rows~(\d+)", ok_lines[-1])
    rows_last = int(m.group(1)) if m else None
    m = re.search(r"kept=(\d+)", ok_lines[-1])
    kept_last = int(m.group(1)) if m else None
    m = re.search(r"skipped_dupes=(\d+)", ok_lines[-1])
    dupes_last = int(m.group(1)) if m else None

# How many consecutive recent minutes reported no vehicles at all. This is the
# difference between "the city is asleep" and "the feed is broken".
empty_min = 0
for l in reversed(ok_lines):
    if re.search(r"rows~0\b", l):
        empty_min += 1
    else:
        break

# The collector fetching happily and storing nothing because nothing changed. Not
# staleness: the pipeline is working and the world is standing still.
static = kept_last == 0 and (dupes_last or 0) > 0

collector = sh("systemctl is-active vilnius-collector") or "unknown"
stuck = False

if snap_age is None:
    add("alarm", "no_snapshots", "the snapshot directory is empty")
elif snap_age > SNAP_MAX_AGE:
    if clog_age is not None and clog_age > LOG_MAX_AGE:
        stuck = True
        add("alarm", "collector_hung",
            f"no snapshot for {snap_age:.0f}s and no log line for {clog_age:.0f}s")
    elif recent_fail:
        add("warn", "feed_down",
            f"no snapshot for {snap_age:.0f}s, but the collector is still logging "
            f"and reporting {recent_fail} recent failures, so this is the feed")
    elif static:
        # Changed 22 December 2026: a frozen feed (identical data, vehicles still listed)
        # ran 21 h on 17-18 Dec and was logged ok throughout. Only the empty overnight
        # feed may stay quiet (feed_empty judges that case); anything else static for
        # 25 min is a warning and for 60 min an alarm.
        _night = datetime.now(VILNIUS).hour in NIGHT_LOCAL_HOURS and rows_last == 0
        if not _night and snap_age > STATIC_ALARM_AGE:
            add("alarm", "feed_frozen",
                f"the feed has returned identical data for {snap_age/60:.0f} min "
                f"(newest snapshot {snap_age:.0f}s old, {rows_last} rows)")
        elif not _night and snap_age > STATIC_WARN_AGE:
            add("warn", "feed_frozen",
                f"the feed has returned identical data for {snap_age/60:.0f} min "
                f"(newest snapshot {snap_age:.0f}s old, {rows_last} rows)")
        else:
            add("ok", "feed_static",
                f"nothing stored for {snap_age:.0f}s because the feed has not changed; "
                f"the collector is fetching and discarding duplicates as designed")
    else:
        add("warn", "snapshots_stale",
            f"no snapshot for {snap_age:.0f}s with no failures logged")
else:
    add("ok", "feed", f"newest snapshot {snap_age:.0f}s old")

if collector != "active":
    add("alarm", "collector_down", f"systemd reports the collector {collector}")

local_hour = datetime.now(VILNIUS).hour
empty_limit = EMPTY_OK_MIN if local_hour in NIGHT_LOCAL_HOURS else EMPTY_OK_DAY_MIN
if rows_last == 0:
    if empty_min > empty_limit:
        add("alarm", "feed_empty",
            f"the feed has carried no vehicles for {empty_min} minutes, far longer "
            f"than the {empty_limit} allowed at {local_hour:02d}h local, so this is not "
            f"the city being quiet")
    else:
        add("ok", "service_stopped",
            f"no vehicles in the feed for {empty_min} minute(s); before dawn this is "
            f"the city having stopped rather than anything being wrong")

# Trip IDs in the newest snapshot. Read by column name, so a renamed column reads as
# "unknown" rather than as an alarm.
trip_share = None
trip_rows = 0
if newest and rows_last:
    try:
        with gzip.open(newest, "rt", encoding="utf-8-sig", errors="replace") as f:
            head = f.readline().strip().split(",")
            names = [h.strip().lower() for h in head]
            col = next((names.index(n) for n in ("reisoidgtfs", "reisoid", "trip_id")
                        if n in names), None)
            if col is not None:
                have = 0
                for l in f:
                    v = l.rstrip("\n").split(",")
                    if len(v) <= col:
                        continue
                    trip_rows += 1
                    if v[col].strip() not in ("", "0", "-"):
                        have += 1
                if trip_rows:
                    trip_share = round(100 * have / trip_rows, 1)
    except Exception:
        pass
if (trip_share is not None and local_hour in TRIP_SHARE_LOCAL_HOURS
        and trip_rows >= TRIP_SHARE_MIN_ROWS and trip_share < TRIP_SHARE_WARN):
    add("warn", "trip_ids_missing",
        f"only {trip_share}% of {trip_rows} vehicles in the feed carry a trip ID; "
        f"the rest cannot be matched to the timetable")

# Weather days that will not be fetched again and are short.
weather_short = []
if os.path.isdir(WEATHER_DIR):
    today = datetime.now(timezone.utc).date()
    for k in WEATHER_DAYS:
        d = (today - timedelta(days=k)).isoformat()
        path = os.path.join(WEATHER_DIR, f"weather-{d}.csv")
        try:
            n = sum(1 for _ in open(path, encoding="utf-8")) - 1
        except OSError:
            n = 0
        if n < 24:
            weather_short.append(f"{d}:{n}")
if weather_short:
    add("warn", "weather_short",
        "weather files short of 24 hours: " + ", ".join(weather_short) +
        "; refetch with weather.py --from DAY --to DAY")

arc_age = age_of(os.path.join(HERE, "arc.json"))
if arc_age is None:
    add("warn", "no_summary", "arc.json has never been written")
elif arc_age > NIGHTLY_MAX_H * 3600:
    add("alarm", "nightly_missed",
        f"the summariser last produced output {arc_age/3600:.1f}h ago")

# Unpushed work. ls-remote is one round trip and needs no fetch.
# A difference alone is not a fault: when someone merges on GitHub, GitHub is ahead
# until the next publish adopts it (since 29 October 2026 that is only noted, not
# warned about). Only commits here that GitHub lacks are unpushed work.
unpushed = False
github_ahead = False
if os.path.isdir(os.path.join(PUB, ".git")):
    local = sh(f"git -C {PUB} rev-parse HEAD")
    remote = sh(f"git -C {PUB} ls-remote origin main").split()
    if local and remote and local != remote[0]:
        r = remote[0]
        known = subprocess.run(["git", "-C", PUB, "cat-file", "-e", r + "^{commit}"],
                               capture_output=True).returncode == 0
        if not known:
            # GitHub has a commit this box has never fetched: someone edited there.
            # Any commits of ours GitHub lacks show up here as "unpushed" once the
            # next publish has fetched.
            github_ahead = True
            add("ok", "github_ahead", "GitHub has commits the next publish will adopt")
        else:
            ahead = sh(f"git -C {PUB} rev-list --count {r}..HEAD")
            if ahead.isdigit() and int(ahead) > 0:
                unpushed = True
                add("warn", "unpushed",
                    f"the publish repository has {ahead} commit(s) GitHub lacks")
            else:
                github_ahead = True
                add("ok", "github_ahead", "GitHub has commits the next publish will adopt")

# The whole chain, not only its first step. arc.json is written by summarize.py,
# the first of four steps, so it stays fresh while every later step fails.
pub_age = None
if os.path.isdir(os.path.join(PUB, ".git")):
    t = sh(f"git -C {PUB} log -1 --format=%ct")
    if t.isdigit():
        pub_age = time.time() - int(t)
if pub_age is not None and pub_age > NIGHTLY_MAX_H * 3600:
    add("alarm", "publish_missed",
        f"the last publish commit is {pub_age/3600:.1f}h old; the nightly chain is not completing")
if sh("systemctl is-failed vilnius-summarize.service") == "failed":
    add("alarm", "nightly_failed",
        "vilnius-summarize.service is in the failed state; see journalctl -u vilnius-summarize")

mem_avail = 0
try:
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable:"):
            mem_avail = int(l.split()[1]) // 1024
except OSError:
    pass
if mem_avail and mem_avail < MEM_MIN_MB:
    add("alarm", "memory", f"only {mem_avail} MB available")

st = os.statvfs(HERE)
disk_pct = round(100 * (1 - st.f_bavail / st.f_blocks))
if disk_pct > DISK_MAX_PCT:
    add("warn", "disk", f"the filesystem is {disk_pct}% full")

# Added 19 December 2026. Once a day, the first run after 06:00 UTC appends one line to
# disk-log.csv, so growth can be seen without anyone running du. It never lists or
# sizes the snapshots folder (about a million files; that has caused out-of-memory
# kills before): its size is the df delta minus the other columns, worked out by whoever
# reads the log. Every du runs niced, with a timeout, and a failed measure is logged as -1.
# A growth alarm reads the same file on every run and needs at least 3 lines to fire.
DISK_LOG = os.path.join(HERE, "disk-log.csv")
DISK_LOG_COLS = ("date,utc,fs_used_bytes,fs_free_bytes,weatherbot_db_bytes,"
                 "weatherbot_wal_bytes,weatherbot_archive_bytes,var_log_bytes,"
                 "vilnius_no_snapshots_bytes")
WB_DATA = "/home/opc/polymarket-weather-bot/data"
DISK_LOG_AFTER_UTC_HOUR = 6
DISK_FLOOR_BYTES = 15 * 10**9    # the weatherbot stops storing books below 15 GB free
DISK_FALL_WARN_PER_DAY = 1.5e9   # average fall in free space per day over the last 3 days
DISK_DAYS_WARN = 45              # projected days left until the floor
WAL_WARN_BYTES = 2 * 10**9       # the weatherbot WAL normally stays well under this


def _fsize(path):
    try:
        return os.stat(path).st_size
    except OSError:
        return -1


def _du(path):
    out = sh(f"nice -n 19 ionice -c3 du -sxb '{path}' 2>/dev/null | cut -f1", timeout=40)
    return int(out) if out.isdigit() else -1


def disk_log_line():
    u = datetime.now(timezone.utc)
    s = os.statvfs("/")
    used = (s.f_blocks - s.f_bfree) * s.f_frsize
    free = s.f_bavail * s.f_frsize
    archive = 0
    try:
        with os.scandir(os.path.join(WB_DATA, "archive")) as it:
            for e in it:
                if e.is_file(follow_symlinks=False):
                    archive += e.stat(follow_symlinks=False).st_size
    except OSError:
        archive = -1
    # ~/vilnius without snapshots: files directly in it, plus a niced du of every
    # other folder. snapshots is skipped by name and never opened.
    here = 0
    try:
        with os.scandir(HERE) as it:
            for e in it:
                if e.name == "snapshots":
                    continue
                if e.is_dir(follow_symlinks=False):
                    here += max(_du(e.path), 0)
                elif e.is_file(follow_symlinks=False):
                    here += e.stat(follow_symlinks=False).st_size
    except OSError:
        here = -1
    return u, ",".join(str(x) for x in (
        u.date().isoformat(), u.isoformat(timespec="seconds"), used, free,
        _fsize(os.path.join(WB_DATA, "weatherbot.sqlite")),
        _fsize(os.path.join(WB_DATA, "weatherbot.sqlite-wal")),
        archive, _du("/var/log"), here))


def disk_log_rows(path=DISK_LOG):
    rows = []
    try:
        for l in open(path).read().splitlines()[1:]:
            p = l.split(",")
            try:
                rows.append((datetime.fromisoformat(p[0]).date(), int(p[3])))
            except Exception:
                pass
    except OSError:
        pass
    return rows


def disk_growth_check(path=DISK_LOG):
    rows = disk_log_rows(path)[-4:]
    if len(rows) < 3:
        return
    (d0, f0), (d1, f1) = rows[0], rows[-1]
    days = (d1 - d0).days
    if days <= 0:
        return
    fall = (f0 - f1) / days
    if fall > DISK_FALL_WARN_PER_DAY:
        add("warn", "disk_growth",
            f"free space on / fell {fall/1e9:.2f} GB a day over the last {days} days "
            f"({f0/1e9:.1f} to {f1/1e9:.1f} GB free); the limit is "
            f"{DISK_FALL_WARN_PER_DAY/1e9:.1f} GB a day")
    elif fall > 0 and (f1 - DISK_FLOOR_BYTES) / fall < DISK_DAYS_WARN:
        add("warn", "disk_growth",
            f"free space on / is {f1/1e9:.1f} GB and falling {fall/1e9:.2f} GB a day: "
            f"about {max(f1 - DISK_FLOOR_BYTES, 0)/fall:.0f} days to the "
            f"{DISK_FLOOR_BYTES/1e9:.0f} GB floor, under {DISK_DAYS_WARN}")


try:
    _now = datetime.now(timezone.utc)
    _have = disk_log_rows()
    _due = FORCE_DISKLOG or (_now.hour >= DISK_LOG_AFTER_UTC_HOUR and
                             (not _have or _have[-1][0] != _now.date()))
    if _due:
        _u, _line = disk_log_line()
        if DRY:
            print("disk-log (dry, not written): " + _line)
        else:
            _new = not os.path.exists(DISK_LOG)
            with open(DISK_LOG, "a") as f:
                if _new:
                    f.write(DISK_LOG_COLS + "\n")
                f.write(_line + "\n")
            if FORCE_DISKLOG:
                print(_line)
    disk_growth_check()
    _wal = _fsize(os.path.join(WB_DATA, "weatherbot.sqlite-wal"))
    if _wal > WAL_WARN_BYTES:
        add("warn", "wal_large",
            f"the weatherbot WAL file is {_wal/1e9:.2f} GB, over {WAL_WARN_BYTES/1e9:.0f} GB; "
            f"it is not being checkpointed down")
except Exception as e:      # a broken log must never stop the heartbeat
    add("warn", "disk_log_error", f"the daily disk log failed: {e!r}")
if FORCE_DISKLOG:
    sys.exit(0)

# The timetable. Its age is the wrong thing to watch: the refresher only stores a
# copy when the content actually changes, so a city that publishes nothing for three
# weeks would look like a fault. What matters is that we are still looking, and that
# the vehicles actually running still resolve to trips we know about.
gtfs = {}
try:
    gtfs = json.load(open(os.path.join(HERE, "gtfs_state.json")))
except Exception:
    pass
check_days = match_pct = None
if gtfs.get("last_check"):
    try:
        t = datetime.fromisoformat(gtfs["last_check"]).timestamp()
        check_days = round((NOW - t) / 86400, 1)
        if check_days > GTFS_CHECK_MAX_DAYS:
            # A refresher killed by systemd cannot record its own error, so ask
            # systemd. From 27 September to 3 October 2026 this said only "no error
            # recorded" while every run was being killed at its timeout.
            unit = sh("systemctl show vilnius-gtfs.service -p Result -p ExecMainStatus --value")
            add("warn", "gtfs_unchecked",
                f"the timetable has not been checked for {check_days} days; "
                f"{gtfs.get('last_error', 'no error recorded')}; "
                f"last refresher run: {' '.join(unit.split()) or 'unknown'}")
    except Exception:
        pass
elif os.path.exists(os.path.join(HERE, "refresh_gtfs.py")):
    add("warn", "gtfs_unchecked", "the timetable has never been checked")

m = gtfs.get("match")
if m and m.get("rate") is not None:
    match_pct = m["rate"]
    sample = m.get("vehicles_with_trip", 0)
    if sample < GTFS_MATCH_MIN_SAMPLE:
        # Measured in the small hours off a handful of night buses. Keep the number
        # in the heartbeat so the history stays continuous, but do not raise anything
        # on it: at this sample size a single vehicle swings it by whole points.
        pass
    elif match_pct < GTFS_MATCH_ALARM:
        add("alarm", "gtfs_match",
            f"only {match_pct}% of running vehicles resolve to a known trip "
            f"({m['matched']}/{sample}); the timetable join is failing")
    elif match_pct < GTFS_MATCH_WARN:
        add("warn", "gtfs_match",
            f"{match_pct}% of {sample} running vehicles resolve to a known trip, "
            f"below the 89% floor seen across a normal day; "
            f"the timetable may be drifting")

# ---------------------------------------------------------------- the one action

restarted = None
if stuck and not DRY:
    last = 0.0
    try:
        last = float(open(STAMP).read().strip())
    except Exception:
        pass
    if NOW - last > RESTART_COOLDOWN:
        out = sh("sudo systemctl restart vilnius-collector", timeout=45)
        open(STAMP, "w").write(str(NOW))
        restarted = "restarted the collector"
        add("warn", "restarted", f"collector restarted by the watchdog {out}".strip())
    else:
        restarted = "restart suppressed"
        add("alarm", "restart_suppressed",
            f"collector still hung, but it was already restarted "
            f"{(NOW-last)/60:.0f} minutes ago; not looping on it")

state = "alarm" if any(c["level"] == "alarm" for c in checks) else \
        "warn" if any(c["level"] == "warn" for c in checks) else "ok"

hb = {
    "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "state": state,
    "checks": [c for c in checks if c["level"] != "ok"] or [{"level": "ok",
               "code": "all_clear", "detail": "every check passed"}],
    "snapshots": len(snaps),
    "newest": os.path.basename(newest) if newest else None,
    "newest_age_s": round(snap_age) if snap_age is not None else None,
    "rows_last": rows_last,
    "empty_minutes": empty_min,
    "feed_static": static,
    "trip_share_pct": trip_share,
    "weather_short": weather_short or None,
    "collector": collector,
    "mem_available_mb": mem_avail,
    "disk_used_pct": disk_pct,
    "summary_age_h": round(arc_age / 3600, 1) if arc_age else None,
    "gtfs_checked_days_ago": check_days,
    "gtfs_match_pct": match_pct,
    # every timetable on disk, not just the ones this refresher installed
    "gtfs_versions": len(glob.glob(os.path.join(HERE, "gtfs*.zip"))) or None,
    "unpushed": unpushed,
    "github_ahead": github_ahead,
    "uptime": sh("uptime -p"),
    "action": restarted,
}


line = (f"{hb['utc']} {state} snaps={len(snaps)} age={hb['newest_age_s']}s "
        f"rows={rows_last}{'/empty' + str(empty_min) if empty_min else ''} "
        f"mem={mem_avail}MB disk={disk_pct}% "
        + " ".join(f"[{c['code']}]" for c in checks if c["level"] != "ok"))

if DRY:
    print(json.dumps(hb, indent=1))
    print("\n" + line)
    sys.exit(0)

with open(WLOG, "a") as f:
    f.write(line + "\n")

# ---------------------------------------------------------------- the heartbeat

os.makedirs(HB, exist_ok=True)
with open(os.path.join(HB, "heartbeat.json"), "w") as f:
    json.dump(hb, f, indent=1)

# The fault log. Only unhappy observations go in, so a healthy month costs nothing,
# and a fault that fixes itself between two hourly checks is still on the record.
evpath = os.path.join(HB, "events.json")
events = []
try:
    events = json.load(open(evpath))
except Exception:
    pass
if state != "ok":
    events.append({
        "utc": hb["utc"], "state": state,
        "codes": [c["code"] for c in checks if c["level"] != "ok"],
        "detail": next((c["detail"] for c in checks if c["level"] == "alarm"),
                       next((c["detail"] for c in checks if c["level"] == "warn"), "")),
        "action": restarted,
    })
    events = events[-EVENTS_KEEP:]
with open(evpath, "w") as f:
    json.dump(events, f, indent=1)

if os.path.isdir(os.path.join(HB, ".git")):
    sh(f"git -C {HB} add -A")
    # One commit, amended forever, so a heartbeat every 15 minutes does not turn
    # into 35,000 commits a year in a repository meant to hold summaries.
    has_head = sh(f"git -C {HB} rev-parse --verify HEAD 2>/dev/null")
    msg = f"heartbeat {hb['utc']} {state}"
    if has_head:
        sh(f'git -C {HB} commit -q --amend -m "{msg}"')
    else:
        sh(f'git -C {HB} commit -q -m "{msg}"')
    push = sh(f"git -C {HB} push -qf origin status 2>&1", timeout=60)
    if push:
        with open(WLOG, "a") as f:
            f.write(f"{hb['utc']} push output: {push[:200]}\n")
    # Amending forever leaves the old objects behind. Once a day is plenty.
    if datetime.now(timezone.utc).hour == 4 and datetime.now(timezone.utc).minute < 15:
        sh(f"git -C {HB} reflog expire --expire=now --all", timeout=60)
        sh(f"nice -n 19 git -C {HB} gc --prune=now -q", timeout=120)

print(line)
