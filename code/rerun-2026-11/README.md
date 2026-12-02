# Rerun of the published findings on 18 August to 13 November 2026

Fixed on 14 November 2026, run on 28 to 29 November. Results: `docs/rerun-full-archive-2026-11-29.md`.

| file | what it does |
|---|---|
| `windows.py` | The window and the excluded days and hours. |
| `build_view.py` | Makes a filtered copy of the repository's tables (excluded days gone, 29 Oct trimmed from 20:00). `--scramble` swaps every delay for noise, for testing only. |
| `rerun.py` | Copies each published script, moves its dates by the exact edits listed inside, runs it on the view. Variants `full`, `new`, `clock`, and `early`/`late` for H3 and H4. |
| `morning_extended.py` | The settled-morning and Friday checks over the whole autumn. |
| `h8_placebo.py` | Treats six ordinary weeks as if each were the holiday week. |
| `self_test.py` | Checks the patched scripts give back the published output on the old dates. |

Part 2 (H5, H6, route 61) needs departure and spacing tables for 38 more working days,
built on the server and passed to `build_view.py` as a third argument (a folder of
`dep-*.csv.xz` and `spacing-*.csv.xz`), then
`rerun.py ... --only even_spacing_ends,even_spacing_points,terminal_stand,route_61`.
Run on 1 December 2026; results in the same document.
