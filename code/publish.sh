#!/bin/bash
# Push the summaries to GitHub so they can be read without anyone's laptop being on.
#
# Only the summaries go, not the raw snapshots. 300 MB a day of small binary files
# would make the repository unusable within weeks, and the summaries are enough to
# rebuild every chart except the map replay. The raw archive stays here and on the
# Mac, which is already two copies.
set -u
cd "$(dirname "$0")" || exit 1
SRC="$PWD"
PUB="$SRC/pub"
REMOTE="git@github.com:kristupasbukota-cpu/vilnius-fleet.git"

renice -n 19 -p $$ >/dev/null 2>&1
ionice -c 3 -p $$ >/dev/null 2>&1

mkdir -p "$PUB/summaries" "$PUB/code" "$PUB/gtfs"

cd "$PUB" || exit 1
if [ ! -d .git ]; then
  git init -q -b main
  git remote add origin "$REMOTE"
fi
printf '%s\n' 'snapshots/' 'state.json.gz' '*.part' > .gitignore

git config gc.auto 0
git config gc.autoDetach false
git config maintenance.auto false
git config pack.threads 1
git config pack.windowMemory 16m
git config pack.deltaCacheSize 16m
git config core.compression 1
git config core.bigFileThreshold 512k

# If somebody has edited the repository on GitHub, adopt their version before
# overwriting it. Generated files stay ours. README.md, STATE-OF-PLAY.md, and any file
# under docs/ or code/ that was changed on GitHub since our last push are theirs: the
# GitHub version is written back into $SRC, so it is not undone by the copies below or
# on the next night. The $SRC version it replaces is kept in $SRC/adopted/<time>/.
# A file deleted on GitHub is moved there too, not deleted.
# This runs before anything is generated, so the reset below cannot throw away
# tonight's files (until 22 October 2026 it ran after, and the reset undid them).
git fetch -q origin main 2>/dev/null
if [ -n "$(git log --oneline HEAD..origin/main 2>/dev/null)" ]; then
  echo "remote has moved, adopting its prose and its edits to docs/ and code/"
  KEEP="$SRC/adopted/$(date -u +%Y%m%d-%H%M%S)"
  BASE=$(git merge-base HEAD origin/main 2>/dev/null || echo "")
  if [ -n "$BASE" ]; then
    CHANGED=$(git diff --name-only "$BASE" origin/main -- README.md STATE-OF-PLAY.md docs code)
  else
    CHANGED="README.md STATE-OF-PLAY.md"
  fi
  for p in $CHANGED; do
    case "$p" in
      README.md|STATE-OF-PLAY.md) dst="$SRC/$p" ;;
      docs/*.md) dst="$SRC/$p" ;;
      code/publish.sh) continue ;;                 # the server's own copy always wins
      code/*) dst="$SRC/${p#code/}"; [ -f "$dst" ] || continue ;;   # only scripts we keep
      *) continue ;;
    esac
    if git cat-file -e "origin/main:$p" 2>/dev/null; then
      tmp="$dst.from-github"
      git show "origin/main:$p" > "$tmp" || { rm -f "$tmp"; continue; }
      if [ -f "$dst" ] && ! cmp -s "$tmp" "$dst"; then
        mkdir -p "$KEEP/$(dirname "$p")" && cp -p "$dst" "$KEEP/$p"
      fi
      [ -f "$dst" ] && chmod --reference="$dst" "$tmp" 2>/dev/null
      mv -f "$tmp" "$dst"
      echo "adopted from GitHub: $p"
    elif [ -f "$dst" ]; then
      mkdir -p "$KEEP/$(dirname "$p")" && mv -f "$dst" "$KEEP/$p"
      echo "deleted on GitHub, moved aside: $p"
    fi
  done
  # 7 December 2026: the reset also threw away files already written into pub/ since
  # the last push. weather.py writes yesterday's weather straight into pub/weather
  # before this script runs, so after an edit on GitHub that day stayed at one hour
  # (2 December). Set those files aside and put them back. README.md,
  # STATE-OF-PLAY.md, docs/ and code/ are left out: they are handled above.
  OURS=(. ':!README.md' ':!STATE-OF-PLAY.md' ':!docs' ':!code')
  LIST=$(mktemp "$SRC/.pub-list.XXXXXX") && SAVE=$(mktemp "$SRC/.pub-keep.XXXXXX") &&
    git diff -z --name-only --diff-filter=d "${BASE:-HEAD}" -- "${OURS[@]}" > "$LIST" &&
    git ls-files -z --others --exclude-standard -- "${OURS[@]}" >> "$LIST" &&
    tar -cf "$SAVE" --null -T "$LIST" ||
    { echo "could not set new files aside, not publishing" >&2; exit 1; }
  git reset -q --hard origin/main
  tar -xf "$SAVE" || { echo "PUT BACK FAILED, new files are in $SAVE" >&2; exit 1; }
  rm -f "$LIST" "$SAVE"
fi
cd "$SRC" || exit 1

# A health file, so the state of the collector is visible without an SSH session.
python3 - "$SRC" > "$PUB/status.json" <<'PY'
import json, os, subprocess, sys, glob, datetime
src = sys.argv[1]
snaps = sorted(os.path.basename(p) for p in glob.glob(os.path.join(src, "snapshots", "*.csv.gz")))
def sh(c):
    try: return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception: return ""
log = []
try:
    log = open(os.path.join(src, "collector.log")).read().splitlines()[-3:]
except Exception:
    pass
fails = sum(1 for l in open(os.path.join(src, "collector.log")) if "FAIL" in l) if os.path.exists(os.path.join(src,"collector.log")) else 0
json.dump({
    "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    "uptime": sh("uptime -p"),
    "collector": sh("systemctl is-active vilnius-collector"),
    "timer": sh("systemctl is-active vilnius-summarize.timer"),
    "snapshots": len(snaps),
    "first": snaps[0] if snaps else None,
    "newest": snaps[-1] if snaps else None,
    "disk": sh("df -h %s | tail -1" % src),
    "memory_mb": sh("awk '/MemTotal/{t=$2}/MemAvailable/{a=$2}END{printf \"%d total, %d available\", t/1024, a/1024}' /proc/meminfo"),
    "collector_failures": fails,
    "log_tail": log,
}, sys.stdout, indent=1)
PY

for f in arc.json baseline.json delaygrid.json framelist.txt; do
  [ -f "$SRC/$f" ] && cp -f "$SRC/$f" "$PUB/summaries/$f"
done
# Every script this project publishes. Each one is kept in $SRC; pub/code/ is only the
# copy that goes to GitHub. Analysis scripts added 21 October 2026.
CODE_FILES="collect.py summarize.py blocks.py build_map.py build_network.py template.html \
  cloud_setup.sh status.sh segments.py validate_seg.py runseg.sh watchdog.py gapstat.py \
  dedupe2.py cmpjson.py wire_watchdog.sh publish.sh harden.sh dedupe.py refresh_gtfs.py \
  export.py build_report.py report_template.html nightly_segments.sh wire_gtfs.sh \
  wire_report.sh wire_export.sh departure.py weather.py weather_effect.py weather_audit.py \
  gtfs_patch.py gtfs_pub.py gtfs_rebuild.py \
  spare_time.py bus_lanes_test.py bus_lanes_checks.py terminal_stand.py even_spacing_ends.py \
  even_spacing_points.py lines_118_32.py spacing.py basemap.py school_links.py vmap.js"
for f in $CODE_FILES; do
  [ -f "$SRC/$f" ] && cp -f "$SRC/$f" "$PUB/code/$f"
done
[ -f "$SRC/README.md" ] && cp -f "$SRC/README.md" "$PUB/README.md"
[ -f "$SRC/STATE-OF-PLAY.md" ] && cp -f "$SRC/STATE-OF-PLAY.md" "$PUB/STATE-OF-PLAY.md"

# The findings themselves. Until 20 September these existed only in a conversation,
# which is one copy of the one thing in this project that cannot be regenerated.
mkdir -p "$PUB/docs"
if [ -d "$SRC/docs" ]; then
  cp -f "$SRC"/docs/*.md "$PUB/docs/" 2>/dev/null
fi
# Every timetable version we have ever held. The city publishes only the present,
# so once a version is gone it cannot be obtained again, and every retrospective
# claim about a past month depends on that month's schedule. The box keeps each one
# whole. The repository, from 3 October 2026, gets the first version of each month
# whole and the rest as verified patches against the version before, about 30 KB
# instead of 3.5 MB: the city republishes almost daily, which a "handful a year"
# did not foresee. code/gtfs_rebuild.py turns gtfs/ back into one zip per version.
python3 "$SRC/gtfs_pub.py" "$PUB/gtfs" || echo "gtfs_pub FAILED, timetables not published this run" >&2
[ -f "$SRC/gtfs_state.json" ] && cp -f "$SRC/gtfs_state.json" "$PUB/gtfs/versions.json"

# The per-day segment files, gzipped. Uncompressed they are about 3.5 MB a night,
# which git would carry forever; compressed they are 800 KB and still readable with
# one command.
# The report and the data behind it. Gzipped because git keeps every version of
# every blob forever and the uncompressed pair is about 280 KB a night.
mkdir -p "$PUB/report"
[ -f "$SRC/segments-report.html" ] && cp -f "$SRC/segments-report.html" "$PUB/report/segments-report.html"
[ -f "$SRC/segdata.json" ] && gzip -9 -c "$SRC/segdata.json" > "$PUB/report/segdata.json.gz"

mkdir -p "$PUB/segments"
for f in "$SRC"/segments-*.json; do
  [ -f "$f" ] && gzip -9 -c "$f" > "$PUB/segments/$(basename "$f").gz"
done

cd "$PUB" || exit 1
git add -A
if git diff --cached --quiet; then
  echo "nothing changed, not pushing"
  exit 0
fi
N=$(python3 -c "import json;print(json.load(open('status.json'))['snapshots'])" 2>/dev/null || echo "?")
git commit -q -m "summaries $(date -u +%Y-%m-%d\ %H:%M) UTC, $N snapshots collected"
if git push -q origin main 2>&1 | tail -3; then
  echo "pushed: $(git rev-parse --short HEAD)  $(git log -1 --format=%s)"
else
  echo "PUSH FAILED, commit $(git rev-parse --short HEAD) is local only" >&2
  exit 1
fi
