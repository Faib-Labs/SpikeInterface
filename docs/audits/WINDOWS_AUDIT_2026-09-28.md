# Windows audit of Spike 2.0 - 2026-09-28

**Verdict: ready for the lab after one blocker fix (committed).** On this machine, labelling a
unit on 4 Judge failed on every real sort; that is fixed. Every automatic check is now green.
Every hand check in `docs/WINDOWS_TEST.md` passes in Windows Terminal. What remains are layout
nits and a few design calls (below, "What needs Ben").

Branch `Version-2`, audited from `1f72fdb`; fixes are `818b5cf`..`6ba7c66`. Screenshots are
in [`2026-09-28/`](2026-09-28/).

## Resolution (same day, later): every finding fixed

Ben asked for all of it fixed and for the GPU to be real. Three builders worked in
parallel worktrees, a Fable review of the whole diff said **ship** (nine follow-ups, all
folded in `34af50e`), and the result was re-verified on this machine: suite **710 passed**
from Git Bash and from PowerShell, harness **18 PASS / 0 FAIL / 1 MANUAL** on the real
recording, launch check OK, Windows Terminal and the classic console screenshotted again.

| Finding | Fix |
|---|---|
| F1 Judge labelling | `818b5cf` |
| F2 NUL counted as a terminal | `a7e56dc` |
| F3 terminal_screenshots.ps1 | `6ba7c66` |
| F4 sort result card, F12 cancel colour + wrapped %, F5 reproduce table, long paths in dialogs | `bcbd019`, `42c8846` (footer docked, repo-relative paths, the match report rendered from its JSON) |
| F6 80x24, F11 mid-word cuts, F14 probe editor, F16 Explorer, F17 Judge wording | `22d7341`, `bcbd019` (key lines never drop a key; `ui.ellipsize` cuts at words) |
| F7 classic console glyphs | `22d7341`, `34af50e` (detected from the console window class; "Enter", solid divider, block sparkline) |
| F8 flaky splash test | `b607872` |
| F9 suite rewrote the real report | `545560e` (the test builds in a sandbox; real `report.html` mtime unchanged across a full run) |
| F10 GPU sorters on an NVIDIA machine | GPU track `e0dbc99`, `5ee449f`, harness step `256463f`: kilosort4 is offered here; full-recording sort 20 units, noise floor 4.00 µV |
| F13 empty correlograms | `43aba88` (a "too few spikes" note instead) |
| F15 GUI too wide / wrong unit, traces titled "python" | `42e8688` (maximized, opens on the judged unit, titled) |
| F18 "slow" in-app builds | not slow: the dialog's clock kept counting after the command ended; fixed in `42c8846` |
| F19, F20 | informational; F20's cause is in LESSONS S11 |

## Environment

| | |
|---|---|
| OS | Windows 11 Pro 10.0.26200 (build 26200) |
| Terminals | Windows Terminal 1.24.11911 (primary), classic console host (conhost) |
| Code page | 65001 (UTF-8) |
| Python | 3.12.5 (uv-managed venv), spikeinterface 0.104.3, textual 8.2.7 |
| CPU / RAM | AMD Ryzen 7 7800X3D, 31 GB |
| GPU | NVIDIA GeForce RTX 3070 Ti (nvidia-smi present) + AMD Radeon iGPU |
| Docker | CLI installed; Docker Desktop daemon not running |
| Browser | Firefox (default) |

## Checks

| Check | Result | Evidence |
|---|---|---|
| `uv sync --group dev` | pass | 175 packages resolved, 4 installed |
| Test suite | pass after fix | first run: 675 passed, 1 failed (splash-timer race, F8); after fixes: 678 passed, 7 skipped |
| `check_workbench.py` | pass | 17 PASS, 0 FAIL, 1 MANUAL (gui/traces, done by hand below); noise floor 3.96-4.06 µV across runs |
| Harness from a path with a space | pass | `...\scratchpad\Spike Copy\SpikeInterface`: 17 PASS, 0 FAIL |
| `verify_launch.py` | pass | "launched (splash left on its timer), every stage drew, exited cleanly" |
| `visual_audit.py` | pass | 14 screens x 4 sizes rendered; reviewed every one (findings F6, F10) |
| `terminal_screenshots.ps1` | pass after fix | did not run as written (F3); 12 screens captured in Windows Terminal, all reviewed |
| Launch, splash, wordmark | pass | `wt_splash.png`: solid blocks, no gaps, periwinkle gradient |
| Rail: six chips joined, captions under | pass | `wt_home.png` |
| `1`...`6`, `Esc` returns Home | pass | driven by `terminal_screenshots.ps1`; Esc never quit |
| `,` Settings: band-pass low -> 250, `d` resets | pass | `settings_edited.png` ("250 default 300"); `.si_menu.json` gained then lost `freq_min` |
| `2` Probe, `e` editor on a copy, Esc | pass | `probe_editor.png` (F14) |
| `3` `t` quick sort, Esc partway | pass | `cancel_sort_running.png`, `cancel_after_esc.png`; both `run_sorting.py` processes gone, only the app's python.exe left |
| `t` to completion | pass | noise floor 4.09 µV ✓ (`sort_result_card_clipped.png`, F4) |
| `4` Judge, `g` labels + moves on | **fail -> fixed** | `judge_label_failed.png` -> `judge_label_fixed.png` (F1) |
| `v` on 4 Judge opens units page at the unit | pass | `units_page_browser.png`, opened at u15, the highlighted unit |
| `i` spikeinterface-gui opens, closing returns | pass | `gui_inspector.png`, `gui_closed_back_in_app.png` |
| `1` `t` trace viewer opens, closing returns | pass | `trace_viewer.png`, `traces_closed_back_in_app.png` |
| `6` Report builds, then opens | pass | `share_report_rebuilt.png`; Firefox opened `report.html` |
| `/` `repro` Enter: reproduce | pass | `reproduce_result.png`: VERDICT REGENERATED (F5) |
| Classic console | pass with glyph gaps | `conhost_home.png`, `conhost_judge.png` (F7) |

The units pages are good enough to label a unit by: stored spikes over the template on three
contacts show shape and spread clearly, and the similar-template line names the likely merge
partner. For low-count units the correlograms are near-empty (F13).

## Findings, ranked

| # | Severity | Confidence | Finding | Repro | Screenshot | Fixed |
|---|---|---|---|---|---|---|
| F1 | blocker | high | Labelling on 4 Judge (`g`/`m`/`n`/`u`) failed for every unit of a real sort: "labelling unit 11 failed: unit '11' is not in this sort ([0, 1, ...])". The OptionList sends string ids; the record holds ints. Not Windows-specific; the Pilot tests use a fake controller and the harness labelled with ints. | real sort, `4`, `g` | `judge_label_failed.png` | yes, `818b5cf` (+ test; harness now labels with str ids) |
| F2 | should-fix | high | On Windows, `sys.stdin.isatty()` is True for NUL, so children started with `stdin=DEVNULL` treat themselves as interactive: explore/compare/report children open browser tabs on their own (on top of the app's own open), the harness left tabs pointing into its deleted sandbox, the suite's `make_report` test opened one, and a `< NUL` launch would not take the non-TTY report path. | run `check_workbench.py`; count Firefox tabs | - | yes, `a7e56dc` (`ui.stdin_is_terminal()` + test) |
| F3 | should-fix | high | `terminal_screenshots.ps1` never ran: Windows Terminal 1.24 rejects `--size` after tab options ("The following argument was not expected: --size", modal error dialog). It also located its window via `Get-Process` MainWindowHandle and sent keys without checking focus, so run from inside Windows Terminal it could type into another window. | run the script | - | yes, `6ba7c66` |
| F4 | should-fix | high | Sort result card at 110x36: the long absolute save path wraps mid-word over five lines and the card's action line (`↵ close · r build the report · i inspect in GUI`) is not visible. Enter still closes it. | `3` `t`, let it finish | `sort_result_card_clipped.png` | no (layout call) |
| F5 | should-fix | medium | Reproduce result in-app is the tail of the log: no column headers (recorded / regenerated / tolerance / verdict), the noise-floor criterion is not visible, and lines are cut at the right edge ("full-pipeline ru"). GOAL_V2 asks for the match report criterion by criterion. | `/` `repro` Enter | `reproduce_result.png` | no |
| F6 | should-fix | high | At 80x24: rail caption cut ("30 s test o"); on 3 Sort the right column wraps values back to column 0 ("A1×16-3mm-100-7…", "(mad)", "setting") and the status column truncates ("recommen", "get imag"); key lines drop keys (Probe: `x`, `esc`; Sort: `m`, `r`; Judge: `i`, `a`), against "every key a pane accepts is printed". | render at 80x24 | `render_80x24_sort.png`, `render_80x24_home.png` | no |
| F7 | should-fix | high | Classic console (conhost, default font): `↵`, the vertical pane divider and the sparkline's small blocks draw as boxes. Colours, the rail and the waveform blocks are fine. `WINDOWS_TEST.md` already warns about the old console. | launch via `conhost.exe` | `conhost_home.png`, `conhost_judge.png` | no (glyph choice) |
| F8 | should-fix | high | `test_splash_leaves_on_its_own_timer` raced its 0.1 s timer and failed once in the full suite; 3/3 alone. | full suite under load | - | yes, `b607872` |
| F9 | should-fix | high | Running the test suite rebuilds the real `outputs/report.html` (`test_bare_make_report_invocation`, documented as deliberate). The app then shows 6 Share as "! check report" and the report as "built outside Spike" on the user's own workbench. It also makes the harness's isolation line FAIL if the two run at once. | run pytest, open the app | `wt_share_built_outside.png` | no (design call) |
| F10 | should-fix | high | 3 Sort says "Kilosort4 and other GPU sorters appear on a computer with an NVIDIA GPU", but this machine has an RTX 3070 Ti and none appear (WINDOWS_TEST says they are not offered yet). | `3` | `wt_sort.png` | no (wording) |
| F11 | nit | high | Mid-word truncation at 100x34 and 110 cols: probe library ("placehol", "recordin"), Share descriptions ("win", "plus s", "anywhe"), Settings "↵ opens its sc", palette descriptions ("split the", "back fro"), the units-page path in the build dialog. | render at 100x34 | `render_100x34_probe.png`, `render_100x34_share.png` | no |
| F12 | nit | high | A cancel you asked for shows as "Sort cancelled" in red (the failure colour); the sort progress "12%" wraps onto its own line when the sub-phase name is long. | `3` `t` Esc | `cancel_sort_running.png`, `cancel_after_esc.png` | no |
| F13 | nit | medium | Units page: for a unit with ~20 spikes the autocorrelogram is an empty plot with a -1..1 y axis; a "too few spikes" note would read better. | `v` on a low-count unit | `units_page_browser.png` | no |
| F14 | nit | high | Probe editor prints no key line (save / cancel); field names are raw (`pitch_um`), and the Probe pane says "pitch um" where everything else says µm. | `2` `e` | `probe_editor.png` | no |
| F15 | nit | medium | Desktop windows: spikeinterface-gui opens wider than the screen (close button off-screen) and on unit 0 rather than the highlighted unit; the trace viewer window is titled "python". | `4` `i`; `1` `t` | `gui_inspector.png`, `trace_viewer.png` | no |
| F16 | nit | high | 1 Data says "in Finder / Explorer" on Windows. | `1` | - | no |
| F17 | nit | medium | Judge card: "passes the rule · too few spikes to judge" reads as contradictory; the queue header says "flagged first" with no visible flag on the first rows. | `4` | `wt_judge.png` | no |
| F18 | nit | low | In-app builds were much slower than the harness's same steps: unit pages 1:03 vs 5.8 s, explore 0:43 vs 2.0 s. Not investigated; may be first-run import cost. | `4` `v`; `6` overview | - | no |
| F19 | info | high | tridesclous2 is non-deterministic run to run (14/15/16 units); one of three harness reproduce checks said NOT REGENERATED (spike containment, informational) while the noise floor stayed within tolerance. The app says this itself. | harness x3 | `reproduce_result.png` | n/a |
| F20 | info | high | With `NO_COLOR` set in the environment the app draws in grayscale (correct: it honours the standard). Claude Code sets `NO_COLOR=1` in its own shell, so screenshot tooling launched from it must clear it; the first terminal capture was grayscale for this reason. | launch with `NO_COLOR=1` | - | n/a |

## What I fixed

- `818b5cf` fix(judge): labelling a unit on 4 Judge failed on every real sort (F1)
- `a7e56dc` fix(windows): stdin=NUL counted as a terminal, so children opened browsers (F2)
- `b607872` test: the splash-timer test raced a 0.1 s timer on a loaded machine (F8)
- `6ba7c66` fix(audit): terminal_screenshots.ps1 never ran on Windows Terminal 1.24 (F3)

Each has a test where the repo keeps one (F1, F2, F8); after them the full suite is 678 passed,
the harness 17 PASS / 0 FAIL, the launch check OK.

## What needs Ben

1. **Layout at 80x24 and long paths (F4, F5, F6, F11):** the result and reproduce dialogs
   and several panes clip or wrap at common sizes. These are design changes, not bug fixes.
2. **Test suite vs your workbench (F9):** decide whether `test_bare_make_report_invocation`
   should keep rebuilding the real report. It currently flips 6 Share to "needs attention".
3. **GPU sorter wording (F10):** this lab box has an NVIDIA GPU, so the "appear on a computer
   with an NVIDIA GPU" line is wrong here until the GPU track lands.
4. **Classic console glyphs (F7):** accept the documented limitation, or swap `↵`, the
   divider and sparkline glyphs for ones the default console font has.
5. Unpushed commits on `Version-2` (the four above plus this report), for you to push.
