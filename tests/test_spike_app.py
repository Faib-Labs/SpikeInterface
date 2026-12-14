# Copyright (c) 2026 Benjamin Faibussowitsch. Author: Benjamin Faibussowitsch. See LICENSE and AUTHORS.md.
"""Pilot tests for Spike 2.0 (scripts/spike_app.py): the rail, Home's next step,
the six stage panes, Settings, the palette, Runs and reproduce - over the
FakeController (tests/conftest.py), which mirrors MenuController's v2 contract.
The modal screens v2 reuses are tested in test_menu_app.py.
"""
from __future__ import annotations

import sys

import journey
import menu_app
import spike_app
import ui
from textual.widgets import OptionList, Static


AMBER_ROLE = spike_app.AMBER


def _plain(app, sel) -> str:
    return app.query_one(sel, Static).render().plain


def _ids(ol) -> list:
    return [ol.get_option_at_index(i).id for i in range(ol.option_count)]


async def _wait(pilot, cond, budget=5.0):
    from time import monotonic

    end = monotonic() + budget
    while monotonic() < end:
        await pilot.pause(0.05)
        if cond():
            return True
    return False


# --- the rail, the keys, Home ------------------------------------------------ #
async def test_boots_on_home_with_the_rail_and_one_next_step(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.pause()
        rail = _plain(app, "#rail")
        for n, name in enumerate(spike_app.STAGE_NAMES, 1):
            assert f"{n} {name}" in rail
        card = app.query_one("#home #card", Static).render().plain
        assert app.c.steps[0]["title"] in card and app.c.steps[0]["label"] in card
        keys = _plain(app, "#keys")
        assert app.c.steps[0]["label"] in keys and "1-6" in keys and "/" in keys


async def test_number_keys_switch_stages_and_escape_returns_home_never_quits(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        for n in range(1, 7):
            await pilot.press(str(n))
            await pilot.pause()
            assert app._stage == n
            assert app.query_one("#panes").current == spike_app.SpikeApp.PANE_IDS[n]
        await pilot.press("escape")
        await pilot.pause()
        assert app._stage == 0
        await pilot.press("escape")          # on Home: a no-op, never an exit
        await pilot.pause()
        assert app.is_running and app._stage == 0


async def test_enter_on_home_does_the_next_step_and_s_offers_the_next_one(make_app):
    app = make_app(present=True)            # steps: judge the units, build the report
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.pause()
        first, second = app.c.steps[0], app.c.steps[1]
        await pilot.press("s")
        await pilot.pause()
        assert second["title"] in app.query_one("#home #card", Static).render().plain
        await pilot.press("s")               # wraps back round
        await pilot.press("enter")
        await pilot.pause()
        assert first["action"] == "stage:4" and app._stage == 4


async def test_without_data_the_next_step_is_the_recording_and_data_actions_guide(make_app):
    app = make_app(present=False)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.pause()
        assert "Add the recording" in app.query_one("#home #card", Static).render().plain
        assert "! 1 Data" in _plain(app, "#rail") or "!1" in _plain(app, "#rail")
        app.do("sort")                        # needs the recording
        await pilot.pause()
        assert app._stage == 1
        assert "needs the recording" in _plain(app, "#status")
        assert not isinstance(app.screen, menu_app.SortProgressScreen)


async def test_home_probe_map_shows_units_at_their_contacts(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.pause()
        pmap = app.query_one("#home #pmap", Static).render().plain
        assert "UNITS ON THE PROBE" in pmap
        assert "·0" in pmap and "not judged" in pmap  # unit 0 sits on contact 1, unjudged


# --- 1 Data ----------------------------------------------------------------- #
async def test_data_pane_lists_the_files_and_f_changes_the_folder(make_app):
    from textual.widgets import Input

    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("1")
        await pilot.pause()
        head = app.query_one("#data #head", Static).render().plain
        assert "PFCM7_d0ephys_Block2.ns5" in head and "/data/recordings" in head
        await pilot.press("f")
        await pilot.pause()
        assert isinstance(app.screen, spike_app.InputModal)
        app.screen.query_one(Input).value = "/elsewhere"
        await pilot.press("enter")
        await pilot.pause()
        assert app.c.cfg["data_dir"] == "/elsewhere"
        await pilot.press("o")
        await pilot.pause()
        assert "/data/recordings" in app.c.opened


# --- 2 Probe ---------------------------------------------------------------- #
async def test_probe_pane_shows_every_value_and_enter_activates(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("2")
        await pilot.pause()
        vals = app.query_one("#probe #pvals", Static).render().plain
        for word in ("ACTIVE PROBE", "editable", "pitch (µm)", "derived", "contacts",
                     "closest pitch", "this recording", "saved in"):
            assert word in vals, word
        ol = app.query_one("#plib", OptionList)
        ol.highlighted = _ids(ol).index("linear-16-50um")
        await pilot.pause()
        assert "SELECTED PROBE (not active)" in app.query_one("#probe #pvals", Static).render().plain
        await pilot.press("enter")
        await pilot.pause()
        assert app.c.active_probe == "linear-16-50um"


async def test_editing_a_builtin_probe_edits_a_copy(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("2")
        await pilot.pause()
        await pilot.press("e")
        await pilot.pause()
        assert isinstance(app.screen, menu_app.ProbeEditorScreen)
        assert app.screen._profile["name"] == "nnx-a1x16-3mm-100-copy"
        assert app.screen._profile["builtin"] is False


async def test_imported_probe_edit_refused_names_next_step(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("2")
        await pilot.pause()
        ol = app.query_one("#plib", OptionList)
        ol.highlighted = _ids(ol).index("lab-imported-16")
        await pilot.press("e")
        await pilot.pause()
        assert not isinstance(app.screen, menu_app.ProbeEditorScreen)
        assert "import the file" in _plain(app, "#status")


async def test_probe_import_and_delete(make_app):
    from textual.widgets import Input

    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("2")
        await pilot.pause()
        await pilot.press("i")
        await pilot.pause()
        app.screen.query_one(Input).value = "not-a-probe.txt"
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, spike_app.InputModal)       # refused in place
        assert "couldn't import" in app.screen.query_one("#ierror", Static).render().plain
        app.screen.query_one(Input).value = "lab.json"
        await pilot.press("enter")
        await pilot.pause()
        assert any(p["name"] == "imported-x" for p in app.c.probe_catalog())
        ol = app.query_one("#plib", OptionList)
        ol.highlighted = _ids(ol).index("imported-x")
        await pilot.press("x")
        await pilot.pause()
        assert isinstance(app.screen, spike_app.ConfirmModal)
        await pilot.press("y")
        await pilot.pause()
        assert not any(p["name"] == "imported-x" for p in app.c.probe_catalog())


# --- 3 Sort ----------------------------------------------------------------- #
async def test_sort_pane_states_what_the_next_sort_uses_and_starts_it(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("3")
        await pilot.pause()
        nxt = app.query_one("#sort #snext", Static).render().plain
        assert "THE NEXT SORT WILL USE" in nxt and "300-6000 Hz" in nxt
        assert "nothing is overwritten" in nxt
        await pilot.press("t")
        await pilot.pause()
        assert isinstance(app.screen, menu_app.SortProgressScreen)
        assert app.c.sort_span == "quick"


async def test_sort_pane_enter_activates_another_sorter(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("3")
        await pilot.pause()
        ol = app.query_one("#sorters", OptionList)
        ol.highlighted = _ids(ol).index("spykingcircus2")
        await pilot.press("enter")
        await pilot.pause()
        assert app.c.active_sorter == "spykingcircus2"


async def test_sort_blocked_when_the_active_sorter_needs_docker_thats_down(make_app):
    app = make_app(present=True)
    app.c.active_blocked_on_docker = lambda: True
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("3", "f")
        await pilot.pause()
        assert not isinstance(app.screen, menu_app.SortProgressScreen)
        assert "Docker" in _plain(app, "#status")


# --- 4 Judge ---------------------------------------------------------------- #
async def test_judge_queue_puts_flagged_units_first_and_shows_evidence(make_app):
    app = make_app(present=True)
    app.c.split_candidates = 2
    app.c.reload()
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("4")
        pane = app.query_one("#judge")
        assert await _wait(pilot, lambda: bool(pane._ev))
        ol = app.query_one("#queue", OptionList)
        ids = _ids(ol)
        assert ids[0] is None and ids[1] in ("1", "2")     # "flagged" heading, then a flagged unit
        # F17: "flagged first" is true on screen - the flagged rows carry the mark.
        assert "flagged first" in _plain(app, "#qhead")
        assert str(ol.get_option_at_index(1).prompt).rstrip().endswith("!")
        card = app.query_one("#judge #card", Static).render().plain
        assert "UNIT" in card and "SHAPE ON CONTACTS" in card
        assert "refractory window" in card and "spikes inside it" in card
        assert "likely two cells" in card or "Phy" in card


async def test_judging_labels_the_record_and_moves_to_the_next_unjudged_unit(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("4")
        await pilot.pause()
        pane = app.query_one("#judge")
        first = pane._unit_id()
        await pilot.press("g")
        await pilot.pause()
        assert ("tridesclous2", first, "good") in app.c.labelled
        assert pane._unit_id() != first
        assert "1/12" in _plain(app, "#rail")


async def test_judge_refusal_writes_nothing(make_app):
    app = make_app(present=True)
    app.c.triage_blocked = "the record was written for a different sort"
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("4")
        await pilot.pause()
        await pilot.press("n")
        await pilot.pause()
        assert app.c.labelled == []
        assert "different sort" in _plain(app, "#status")


# --- 5 Apply / 6 Share -------------------------------------------------------- #
async def test_apply_pane_shows_the_decisions_and_enter_applies_in_app(make_app):
    app = make_app(present=True)
    app.c.labels["tridesclous2"] = {0: "good", 3: "noise"}
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("5")
        await pilot.pause()
        body = app.query_one("#apply #apply", Static).render().plain
        assert "APPLY 2 DECISIONS" in body and "1 good" in body and "1 noise" in body
        await pilot.press("enter")
        await pilot.pause()
        assert ("apply", None) in app.c.commands
        assert isinstance(app.screen, spike_app.CommandScreen)
        assert await _wait(pilot, lambda: app.screen._done is not None)
        await pilot.press("enter")
        await pilot.pause()
        assert ("apply", True) in app.c.finished


async def test_share_rows_open_build_and_export(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("6")
        await pilot.pause()
        ol = app.query_one("#outs", OptionList)
        assert _ids(ol)[:2] == ["report", "phy"]
        await pilot.press("enter")                       # report not built yet: build it
        await pilot.pause()
        assert isinstance(app.screen, menu_app.BuildProgressScreen)
        await pilot.press("escape")
        await pilot.pause()
        await pilot.press("x")
        await pilot.pause()
        assert app.c.recipes == [None]


# --- Settings ------------------------------------------------------------------ #
async def test_settings_lists_every_setting_with_value_and_help(make_app):
    import settings as S

    app = make_app(present=True)
    async with app.run_test(size=(110, 44)) as pilot:
        await pilot.press("comma")
        await pilot.pause()
        assert isinstance(app.screen, spike_app.SettingsScreen)
        ids = _ids(app.screen.query_one("#slist", OptionList))
        assert [s["key"] for s in S.SCHEMA] == [i for i in ids if i is not None]
        assert ".si_menu.json" in app.screen.query_one("#sintro", Static).render().plain
        assert "run_info.json" in app.screen.query_one("#sintro", Static).render().plain


async def test_settings_edit_validates_in_place_then_saves_and_resets(make_app):
    from textual.widgets import Input

    app = make_app(present=True)
    async with app.run_test(size=(110, 44)) as pilot:
        await pilot.press("comma")
        await pilot.pause()
        scr = app.screen
        ol = scr.query_one("#slist", OptionList)
        ol.highlighted = _ids(ol).index("freq_min")
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, spike_app.InputModal)
        app.screen.query_one(Input).value = "9000"          # above the high edge
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, spike_app.InputModal)
        assert "between" in app.screen.query_one("#ierror", Static).render().plain
        app.screen.query_one(Input).value = "250"
        await pilot.press("enter")
        await pilot.pause()
        assert app.c.cfg["sort_settings"]["freq_min"] == 250.0
        row = ol.get_option_at_index(ol.highlighted).prompt.plain
        assert "250" in row and "default 300" in row
        await pilot.press("d")
        await pilot.pause()
        assert "freq_min" not in app.c.cfg["sort_settings"]


async def test_settings_toggle_choice_and_link_rows(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 44)) as pilot:
        await pilot.press("comma")
        await pilot.pause()
        ol = app.screen.query_one("#slist", OptionList)
        ol.highlighted = _ids(ol).index("keep_analog")
        await pilot.press("enter")
        await pilot.pause()
        assert app.c.cfg["sort_settings"]["keep_analog"] is True
        ol.highlighted = _ids(ol).index("bad_channel_method")
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, menu_app.ChoiceModal)
        await pilot.press("escape")
        await pilot.pause()
        ol.highlighted = _ids(ol).index("active_probe")
        await pilot.press("enter")
        await pilot.pause()
        assert app._stage == 2 and not isinstance(app.screen, spike_app.SettingsScreen)


# --- palette, runs, reproduce, help -------------------------------------------- #
async def test_palette_filters_and_runs(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("slash")
        await pilot.pause()
        assert isinstance(app.screen, spike_app.PaletteScreen)
        await pilot.press("p", "h", "y")
        await pilot.pause()
        ids = _ids(app.screen.query_one("#plist", OptionList))
        assert ids[0] == "phy" and "import_phy" in ids
        await pilot.press("escape")
        await pilot.press("slash")
        await pilot.pause()
        for ch in "settings":
            await pilot.press(ch)
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, spike_app.SettingsScreen)


async def test_every_palette_action_is_wired(make_app):
    app = make_app(present=True)
    skip = {"quit", "traces", "gui"}      # quit exits; the Qt windows suspend the app
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.pause()
        for key, *_rest in journey.ACTIONS:
            if key in skip:
                continue
            app.do(key)
            await pilot.pause()
            assert "nothing is wired" not in _plain(app, "#status"), key
            while app.screen is not app.screen_stack[0]:
                app.pop_screen()
                await pilot.pause()


async def test_runs_screen_reproduces_and_shows_the_match_report(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        app.do("runs")
        await pilot.pause()
        assert isinstance(app.screen, spike_app.RunsScreen)
        detail = app.screen.query_one("#rdetailbody", Static).render().plain
        assert "RECIPE" in detail and "REPRODUCE CHECKS" in detail
        await pilot.press("c")
        await pilot.pause()
        assert app.c.made_current == ["20260819-035117-c7184d"]
        await pilot.press("enter")                        # reproduce the highlighted run
        await pilot.pause()
        assert isinstance(app.screen, spike_app.CommandScreen)
        assert await _wait(pilot, lambda: app.screen._done is not None)
        await pilot.pause(0.3)
        # F5: the finished dialog shows the match report from its JSON, as a
        # table - not the tail of the log.
        body = app.screen.query_one("#cbody", Static).render().plain
        for word in ("criterion", "recorded", "regenerated", "tolerance", "verdict",
                     "noise floor", "WITHIN TOLERANCE", "VERDICT  REGENERATED"):
            assert word in body, word
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, spike_app.RunsScreen)   # no second copy of the table
        status = app.screen_stack[0].query_one("#status", Static).render().plain
        assert "REGENERATED" in status


def test_help_names_every_global_key_and_every_pane_key():
    lines = dict((k, b) for k, _t, b in ui.HELP_TOPICS)["keys"]
    text = "\n".join(lines)
    for key in ("1-6", "esc", "/", ",", "?", "q", "Ctrl-C"):
        assert key in text, key
    panes = {spike_app.DataPane: "1 Data", spike_app.ProbePane: "2 Probe",
             spike_app.SortPane: "3 Sort", spike_app.JudgePane: "4 Judge",
             spike_app.ApplyPane: "5 Apply", spike_app.SharePane: "6 Share"}
    for cls, label in panes.items():
        start = next(i for i, ln in enumerate(lines) if ln.startswith(label))
        block = lines[start]
        for ln in lines[start + 1:]:
            if not ln.startswith(" "):
                break
            block += "\n" + ln
        keys = {b.key for b in cls.BINDINGS} | {r[0] for r in getattr(cls, "ROWS", ())}
        for k in keys - {"enter"}:
            assert f"{k} " in block, (label, k)


async def test_every_pane_draws_at_small_and_wide_sizes(make_app):
    for size in ((80, 24), (64, 20), (150, 50)):
        app = make_app(present=True)
        async with app.run_test(size=size) as pilot:
            for n in range(0, 7):
                app.go(n)
                await pilot.pause()
                assert "couldn't draw" not in _plain(app, "#status"), (size, n)
                keys = _plain(app, "#keys")
                assert all(len(ln) <= size[0] - 2 for ln in keys.split("\n"))


async def test_key_lines_never_drop_a_key_at_80x24_or_64_columns(make_app):
    """GOAL_V2: every key a pane accepts is printed on its key line. At 80x24 the
    audit (F6) found Probe losing x/esc, Sort m/r and Judge i/a; the line now wraps
    (or goes compact) instead of dropping them."""
    app_wide = [("/", "find"), (",", "settings"), ("?", "help"), ("q", "quit")]
    for size in ((80, 24), (64, 20)):
        app = make_app(present=True)
        async with app.run_test(size=size) as pilot:
            for n in range(0, 7):
                app.go(n)
                await pilot.pause()
                keys = _plain(app, "#keys")
                assert all(len(ln) <= size[0] - 2 for ln in keys.split("\n")), (size, n)
                pane = app.pane()
                for k, label in [*pane.keys(), *app_wide, ("esc" if n else "1-6",
                                                           "home" if n else "stages")]:
                    assert f"{k} " in keys and label in keys, (size, n, k, label)
                if n:
                    printed = {k for k, _l in pane.keys()}
                    for b in type(pane).BINDINGS:
                        assert b.key in printed or b.key == "enter" and "↵" in printed, (n, b.key)


async def test_splash_shows_the_checklist_and_any_key_skips_it():
    from conftest import FakeController

    app = spike_app.SpikeApp(FakeController(), splash=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.pause()
        assert isinstance(app.screen, spike_app.SplashScreen)
        body = app.screen.query_one("#splash", Static).render().plain
        assert "recording" in body and "probe" in body
        await pilot.press("space")
        await pilot.pause()
        assert not isinstance(app.screen, spike_app.SplashScreen)


# --- pure painters --------------------------------------------------------------- #
def test_key_line_wraps_whole_items_and_never_drops_a_key():
    items = [("f", "folder"), ("o", "open"), ("e", "explore"), ("t", "traces")]
    assert "\n" not in spike_app.key_line(items, 80).plain      # one line when it fits
    for width in (10, 20, 30, 80):
        t = spike_app.key_line(items, width)
        lines = t.plain.split("\n")
        assert all(len(ln) <= width for ln in lines), width
        for k, label in items:
            assert any(f"{k} " in ln and label in ln for ln in lines), (width, label)


def test_rail_fits_every_width_and_marks_the_current_stage():
    stages = [{"n": i + 1, "label": n, "mark": "done", "caption": "x" * 20}
              for i, n in enumerate(spike_app.STAGE_NAMES)]
    for width in (40, 60, 78, 98, 140):
        top, cap = spike_app.rail_lines(stages, 3, "#9b8cff", width)
        assert len(top) <= width and len(cap) <= width
    top, _ = spike_app.rail_lines(stages, 3, "#9b8cff", 98)
    assert "3 Sort" in top.plain and "✓" in top.plain


def test_fuzzy_prefers_contiguous_and_early_matches():
    assert spike_app._fuzzy("phy", "Export to Phy")[0] < spike_app._fuzzy("phy", "p h y")[0]
    assert spike_app._fuzzy("zzz", "Export to Phy") is None
    assert spike_app._fuzzy("", "anything") == (0, [])


def test_plots_are_the_size_asked_for():
    rows = spike_app.line_plot([0, -5, -60, 10, 3, 0], 20, 5, "#fff")
    assert len(rows) == 5 and all(len(r) == 20 for r in rows)
    bars = spike_app.bar_rows([0, 3, 9, 1], 4, "#fff", hot=1)
    assert len(bars) == 4 and all(len(r) == 4 for r in bars)
    assert len(spike_app.wordmark("#9b8cff")) == 6


def test_no_member_shadows_a_textual_internal():
    """LESSONS S10: `_render`, `_name` and `run_action` each silently broke v2 by
    overriding a Textual internal. Any private member (or run_action) our classes
    define must not already exist on the Textual base they extend."""
    import inspect

    from textual.app import App
    from textual.widget import Widget

    for _n, cls in inspect.getmembers(spike_app, inspect.isclass):
        if cls.__module__ != "spike_app" or not issubclass(cls, (Widget, App)):
            continue
        base = App if issubclass(cls, App) else Widget
        base_names = set(dir(base))
        generated = set(vars(type("_Blank", (base,), {})))   # what Textual adds to any subclass
        for name in set(vars(cls)) - generated:
            private = name.startswith("_") and not name.startswith("__")
            if (private or name == "run_action") and name in base_names:
                raise AssertionError(f"{cls.__name__}.{name} shadows Textual's {base.__name__}.{name}")


# --- review follow-ups: the paths the old picker/journey tests used to pin -------- #
async def test_choosing_an_undownloaded_docker_sorter_downloads_or_asks_for_docker(make_app):
    import threading

    app = make_app(present=True, use_docker=True)
    app.c.dl_gate = threading.Event()
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("3")
        await pilot.pause()
        app.select_sorter("mountainsort5")           # image not downloaded, daemon up
        await pilot.pause()
        assert isinstance(app.screen, menu_app.DownloadProgressScreen)
        assert "mountainsort5" in app.c.downloaded
        app.c.dl_gate.set()
        await pilot.press("escape")
    app = make_app(present=True, use_docker=True)
    app.c.docker_state = "installed_not_running"
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.pause()
        app.select_sorter("mountainsort5")           # daemon down: get Docker going first
        await pilot.pause()
        assert isinstance(app.screen, menu_app.DockerConfirmScreen)
        app.screen.action_start_docker()
        await pilot.pause()
        assert app.c.started_docker is True


async def test_cancelling_a_sort_mid_run_returns_home_with_nothing_recorded(make_app):
    app = make_app(present=True)
    app.c.sort_command = lambda span: [sys.executable, "-c", "import time; time.sleep(30)"]
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("3", "f")
        await pilot.pause()
        assert isinstance(app.screen, menu_app.SortProgressScreen)
        await pilot.press("q")                        # q never quits from under a run
        await pilot.pause()
        assert app.is_running and isinstance(app.screen, menu_app.SortProgressScreen)
        await pilot.press("escape")
        await _wait(pilot, lambda: not isinstance(app.screen, menu_app.SortProgressScreen))
        assert app._stage == 0 and app.c.last_result is None
        assert "cancel" in _plain(app, "#status").lower()
        # F12: a cancel you asked for is not a failure - amber, never failure red.
        assert app._msg.style == AMBER_ROLE != menu_app._result_style(False, "✗ sort failed")


async def test_judge_never_draws_the_previous_runs_evidence_after_a_new_sort(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("4")
        pane = app.query_one("#judge")
        assert await _wait(pilot, lambda: bool(pane._ev))
        app.c.journey["run"] = dict(app.c.journey["run"], id="20260927-000000-bbbbbb")
        pane.paint()
        assert pane._ev == {} or pane._ev_run == "20260927-000000-bbbbbb"
        assert await _wait(pilot, lambda: bool(pane._ev))
        assert pane._ev_run == "20260927-000000-bbbbbb"


async def test_reproduce_with_no_saved_run_says_so(make_app):
    app = make_app(present=True)

    def refuse(key, run_id=None):
        raise LookupError("no saved tridesclous2 run to reproduce - sort one on 3 Sort")

    app.c.command = refuse
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.pause()
        app.do("reproduce")
        await pilot.pause()
        assert not isinstance(app.screen, spike_app.CommandScreen)
        assert "no saved" in _plain(app, "#status")


async def test_help_lists_the_live_data_files(make_app):
    app = make_app(present=False)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("question_mark")
        await pilot.pause()
        body = app.screen.query_one("#helpbody", Static).render().plain
        assert "DATA FILES" in body and "✗ missing" in body and "/data/recordings" in body


async def test_splash_leaves_on_its_own_timer(monkeypatch):
    # A real launch hit ScreenError when the timer fired (the key path had been
    # the only one tested): the splash must dismiss itself cleanly, then a late
    # key must not dismiss twice.
    from conftest import FakeController

    # 1.0 s, not shorter: on a loaded machine a 0.1 s timer fired before the first
    # assert and failed it (Windows audit 2026-09-28); _wait's 5 s budget covers it.
    monkeypatch.setattr(spike_app.SplashScreen, "SECONDS", 1.0)
    app = spike_app.SpikeApp(FakeController(), splash=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.pause()
        assert isinstance(app.screen, spike_app.SplashScreen)
        assert await _wait(pilot, lambda: not isinstance(app.screen, spike_app.SplashScreen))
        await pilot.press("space")
        await pilot.pause()
        assert app.is_running and app._stage == 0


async def test_v_on_judge_opens_the_units_real_plots_building_them_first(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("4")
        await pilot.pause()
        unit = app.query_one("#judge")._unit_id()
        await pilot.press("v")                        # not built yet: draw them first
        await pilot.pause()
        assert ("units", None) in app.c.commands
        assert isinstance(app.screen, spike_app.CommandScreen)
        assert await _wait(pilot, lambda: app.screen._done is not None)
        await pilot.press("enter")
        await pilot.pause()
        assert ("units", unit) in app.c.opened         # opened at the highlighted unit
        app.c.opened.clear()
        await pilot.press("down", "v")                # built now: straight to the page
        await pilot.pause()
        assert app.c.opened and app.c.opened[0][0] == "units"
        assert not isinstance(app.screen, spike_app.CommandScreen)
        card = app.query_one("#judge #card", Static).render().plain
        assert "AT A GLANCE" in card and "full plots" in card


async def test_i_on_judge_opens_the_gui_on_the_highlighted_unit(make_app):
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("4")
        await pilot.pause()
        unit = app.query_one("#judge")._unit_id()
        await pilot.press("i")
        await pilot.pause()
        assert app.c.ran[-1] == ("gui", None) and app.c.ran_unit == unit
        app.do("gui")                                  # the palette's GUI: no unit
        await pilot.pause()
        assert app.c.ran_unit is None


async def test_command_clock_stops_when_the_command_ends(make_app, monkeypatch):
    """F18 was the dialog, not the build: the done clock kept counting until the
    dialog closed, so a 6 s build read 1:03."""
    app = make_app(present=True)
    async with app.run_test(size=(110, 40)) as pilot:
        app.do("explore")
        await pilot.pause()
        screen = app.screen
        assert isinstance(screen, spike_app.CommandScreen)
        assert await _wait(pilot, lambda: screen._done is not None)
        await pilot.pause(0.3)
        first = screen.query_one("#cbody", Static).render().plain.split("\n")[0]
        real = spike_app.monotonic
        monkeypatch.setattr(spike_app, "monotonic", lambda: real() + 125)
        screen._repaint()
        assert screen.query_one("#cbody", Static).render().plain.split("\n")[0] == first
        assert "done · 0:0" in first


# --- the Windows audit (docs/audits/WINDOWS_AUDIT_2026-09-28.md) ---------------- #
def test_ellipsize_cuts_at_a_word_with_an_ellipsis():
    """F6/F11: one way to cut text, at a word boundary, never mid-word."""
    assert ui.ellipsize("30 s test only", 11) == "30 s test…"
    assert ui.ellipsize("Independent channels (placeholder)", 24) == "Independent channels…"
    assert ui.ellipsize("auto-sizes to the recording", 18) == "auto-sizes to the…"
    assert ui.ellipsize("fits", 10) == "fits"
    assert ui.ellipsize("abcdefghijklmnop", 8) == "abcdefg…"      # one long token: hard cut
    # a boundary too early says less than a cut in the long word (review S3)
    assert ui.ellipsize("a verylongtokenwithoutanyspaces", 20) == "a verylongtokenwith…"
    # a path with a space in a folder name wraps at separators only (review N7)
    lines = ui.wrap(r"C:\Users\Ben\Temp\Spike Copy\SpikeInterface\outputs\logs\units.log", 30)
    assert all(len(ln) <= 30 for ln in lines) and any("Spike Copy" in ln for ln in lines)
    for text in ("waveforms + correlograms windows", "every unit's metrics, plus spikes"):
        for w in range(6, len(text)):
            out = ui.ellipsize(text, w)
            assert len(out) <= w and out.endswith("…")


def test_paths_read_relative_to_the_project_and_wrap_at_separators():
    inside = ui.REPO_ROOT / "outputs" / "tridesclous2" / "runs" / "20260928-004226-03f42a"
    assert ui.display_path(inside) == "outputs/tridesclous2/runs/20260928-004226-03f42a"
    assert ui.display_path("outputs/report.html") == "outputs/report.html"
    far = str(ui.REPO_ROOT.anchor) + "elsewhere/very/deep/folder/tree/run-folder-name"
    short = ui.display_path(far, 30)
    assert len(short) <= 30 and short.endswith("run-folder-name") and "…" in short
    lines = ui.wrap(r"C:\Users\Ben\AppData\Local\Temp\claude\outputs\tridesclous2\runs\x", 24)
    assert all(len(ln) <= 24 for ln in lines)
    assert all(ln.endswith("\\") for ln in lines[:-1])           # broken after a separator


def test_classic_console_detection(monkeypatch):
    monkeypatch.setattr(ui.sys, "platform", "win32")
    monkeypatch.delenv("ConEmuANSI", raising=False)
    # The console window's class decides, whatever the environment says: a classic
    # console opened from a Windows Terminal shell inherits WT_SESSION (review S2).
    monkeypatch.setenv("WT_SESSION", "inherited")
    monkeypatch.setattr(ui, "_console_host", lambda: "conhost")
    assert ui.legacy_console()
    monkeypatch.setattr(ui, "_console_host", lambda: "pseudo")
    assert not ui.legacy_console()
    monkeypatch.setenv("ConEmuANSI", "ON")                       # ConEmu over a conhost
    monkeypatch.setattr(ui, "_console_host", lambda: "conhost")
    assert not ui.legacy_console()
    monkeypatch.delenv("ConEmuANSI")
    # Unknown host: the environment.
    monkeypatch.setattr(ui, "_console_host", lambda: None)
    monkeypatch.delenv("WT_SESSION", raising=False)
    for var in ("TERM_PROGRAM", "ALACRITTY_LOG", "SSH_CONNECTION"):
        monkeypatch.delenv(var, raising=False)
    assert ui.legacy_console()
    monkeypatch.setenv("WT_SESSION", "x")                         # Windows Terminal
    assert not ui.legacy_console()
    monkeypatch.delenv("WT_SESSION")
    monkeypatch.setattr(ui.sys, "platform", "darwin")
    assert not ui.legacy_console()


async def test_classic_console_glyph_fallback(make_app):
    """F7: conhost's default font has no ↵, no one-eighth-block divider and no small
    eighth blocks; there the app draws Enter, a box-drawing divider and half/full
    blocks only."""
    ui.set_legacy_glyphs(True)
    try:
        app = make_app(present=True)
        async with app.run_test(size=(110, 40)) as pilot:
            await pilot.pause()
            keys = _plain(app, "#keys")
            assert "Enter" in keys and "↵" not in keys
            assert "↵" not in _plain(app, "#home #card")
            assert app.query_one("#pmap").styles.border_left[0] == "solid"
            await pilot.press("4")
            pane = app.query_one("#judge")
            assert await _wait(pilot, lambda: bool(pane._ev))
            assert app.query_one("#jcard").styles.border_left[0] == "solid"
            card = app.query_one("#judge #card", Static).render().plain
            assert not set("▁▂▃▅▆▇") & set(card)
            assert set(spike_app.spark([1, 5, 9, 3])) <= set("▄█")
    finally:
        ui.set_legacy_glyphs(False)
    assert ui.glyph("enter") == "↵" and ui.glyph("divider") == "vkey"


def test_judge_card_says_the_rule_passed_but_too_few_spikes():
    """F17: "passes the rule · too few spikes to judge" read as a contradiction."""
    thin = {"verdict": True, "strong": False, "n_spikes": 14,
            "verdict_word": "passes the rule · too few spikes to judge"}
    words = spike_app._rule_words(thin)
    assert words.startswith("passed, but 14 spikes are too few") and "isolation" in words
    assert spike_app._rule_words({"verdict": True, "strong": True,
                                  "verdict_word": "strong"}) == "strong"
    assert spike_app._rule_words({"verdict": False, "strong": False,
                                  "verdict_word": "sub-threshold"}) == "sub-threshold"


async def test_judge_queue_header_says_the_real_order(make_app):
    app = make_app(present=True)                  # nothing flagged
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("4")
        await pilot.pause()
        assert "strongest first" in _plain(app, "#qhead")
        assert "flagged" not in _plain(app, "#qhead")


async def test_sort_pane_at_80x24_keeps_values_in_their_column(make_app):
    """F6: at 80x24 the right column wrapped values back to column 0 and the sorter
    list cut its status words mid-word; F10: the GPU line comes from the controller."""
    app = make_app(present=True)
    app.c.probe_info = dict(app.c.probe_info,
                            label="NeuroNexus A1x16-3mm-100-703 · 16 ch @ 100 µm")
    async with app.run_test(size=(80, 24)) as pilot:
        await pilot.press("3")
        await pilot.pause()
        nxt = app.query_one("#sort #snext", Static).render().plain
        for ln in nxt.split("\n")[1:]:
            if ln.strip() and not ln.startswith(("HOW MUCH", "A sort", "THE NEXT")):
                assert ln.startswith("  "), ln               # never back at column 0
        ol = app.query_one("#sorters", OptionList)
        for i in range(ol.option_count):
            row = str(ol.get_option_at_index(i).prompt)
            assert "recommen" not in row or "recommended" in row
            assert "get imag" not in row or "get image" in row
        assert _plain(app, "#snote") == app.c.gpu_note()


async def test_sort_pane_gpu_note_wraps_whole_words_and_is_not_a_failure(make_app):
    """The longest sorters.gpu_note() variant carries an install command."""
    app = make_app(present=True)
    note = "This computer has an NVIDIA GPU. To add Kilosort4, run: uv sync --group dev --group gpu"
    app.c.gpu_note = lambda: note
    async with app.run_test(size=(80, 24)) as pilot:
        await pilot.press("3")
        await pilot.pause()
        w = app.query_one("#snote", Static)
        rendered = [ln.text.rstrip() for ln in w.render_lines(w.region.reset_offset)]
        assert len([ln for ln in rendered if ln.strip()]) > 1          # it did wrap
        assert " ".join(ln.strip() for ln in rendered if ln.strip()) == note   # at spaces
        style = str(app.query_one("#snote", Static).render().spans[0].style
                    if app.query_one("#snote", Static).render().spans else
                    app.query_one("#snote", Static).render().style)
        assert spike_app.RED not in style and spike_app.MUTED in style


async def test_sort_pane_without_a_gpu_note_says_nothing(make_app):
    app = make_app(present=True)
    app.c.gpu_note = None                         # a controller without the method
    async with app.run_test(size=(110, 40)) as pilot:
        await pilot.press("3")
        await pilot.pause()
        assert _plain(app, "#snote") == ""
        assert "couldn't draw" not in _plain(app, "#status")


def test_data_pane_names_this_computers_file_manager():
    hint = next(h for k, _a, _t, h, _n in spike_app.DataPane.ROWS if k == "o")
    assert hint == f"in {ui.file_manager()}" and "Finder / Explorer" not in hint
    assert ui.file_manager_for("win32") == "Explorer"
    assert ui.file_manager_for("darwin") == "Finder"
    assert ui.file_manager_for("linux") == "the file manager"


def test_reproduce_table_puts_the_canary_first_with_every_column():
    data = {"report": {
        "verdict": "REGENERATED", "recorded_run": "a", "regenerated_run": "b", "failed": [],
        "determinism": {"class": "measured-stochastic",
                        "note": "14, 16 and 18 units across three identical full-pipeline runs"},
        "criteria": [
            {"name": "SNR median", "recorded": "5.14", "regenerated": "5.30",
             "tolerance": "±25% relative", "verdict": "WITHIN TOLERANCE", "note": "Δ 3.1%"},
            {"name": "noise floor (µV)", "recorded": "4.086", "regenerated": "4.071",
             "tolerance": "±0.3 µV absolute", "verdict": "WITHIN TOLERANCE",
             "note": "Δ 0.015 µV"},
            {"name": "recording", "recorded": "PFCM7_d0ephys_Block2 @ 30000 Hz",
             "regenerated": "PFCM7_d0ephys_Block2 @ 30000 Hz", "tolerance": "exact",
             "verdict": "MATCH", "note": ""}]}}
    for width in (60, 84, 120):
        t = spike_app.reproduce_table(data, width).plain
        lines = t.split("\n")
        assert all(len(ln.rstrip()) <= width for ln in lines), width
        head = next(i for i, ln in enumerate(lines) if ln.startswith("criterion"))
        for col in ("recorded", "regenerated", "tolerance", "verdict"):
            assert col in lines[head]
        assert lines[head + 1].startswith("noise")                # the canary row first
        assert "VERDICT  REGENERATED" in t
        assert "full-pipeline runs" in " ".join(ln.strip() for ln in lines)
        words = set(" ".join(lines).split())
        assert "ru" not in words                                    # nothing cut mid-word


async def test_sort_result_card_keeps_its_keys_on_screen_with_a_long_path(make_app):
    """F4: at 110x36 a long absolute save path wrapped mid-word over five lines and
    pushed the close / report / GUI line out of view."""
    class _NoRun(menu_app.SortProgressScreen):
        async def _run(self):
            pass

    long_out = ui.REPO_ROOT / "outputs" / "tridesclous2" / "runs" / "20260928-004226-03f42a"
    app = make_app(present=True)
    async with app.run_test(size=(110, 36)) as pilot:
        screen = _NoRun(["python", "x", "--sorter", "tridesclous2", "--duration", "30"],
                        app._accent)
        await app.push_screen(screen)
        await pilot.pause()
        for ev in [{"t": "plan", "n": 5, "phases": [{"i": i, "title": f"Phase {i}"}
                                                    for i in range(1, 6)]},
                   {"t": "summary", "card": [f"metric {i}: {i}.0" for i in range(6)],
                    "summary": {"n_units": 14}},
                   {"t": "result", "units": 14, "good": 5, "noise_floor_uV": 4.09,
                    "rule": "SNR ≥ 4 · ISI ratio ≤ 0.5 · amp cutoff ≤ 0.1 · presence ≥ 0.9",
                    "out": str(long_out), "effective_seconds": 30.0,
                    "total_seconds": 132.0, "elapsed": 43.0},
                   {"t": "done", "ok": True, "units": 14, "out": str(long_out)}]:
            screen.handle_event(ev)
        await pilot.pause()
        body = screen.query_one("#sortbody", Static).render().plain
        assert "saved → outputs/tridesclous2/runs/20260928-004226-03f42a" in body
        assert str(ui.REPO_ROOT) not in body
        foot = screen.query_one("#sortfoot", Static)
        assert "r build the report" in foot.render().plain
        dialog = screen.query_one("#sortdialog")
        assert foot.region.height > 0
        assert foot.region.y + foot.region.height <= dialog.region.y + dialog.region.height
        assert dialog.region.y + dialog.region.height <= 36
        assert "0:43" in screen.query_one("#sorttitle", Static).render().plain


async def test_long_sub_phase_label_never_pushes_the_percentage_onto_its_own_line(make_app):
    """F12: the progress bar's percentage wrapped when the sub-phase text was long."""
    class _NoRun(menu_app.SortProgressScreen):
        async def _run(self):
            pass

    app = make_app(present=True)
    async with app.run_test(size=(110, 36)) as pilot:
        screen = _NoRun(["python", "x", "--sorter", "tridesclous2"], app._accent)
        await app.push_screen(screen)
        await pilot.pause()
        screen.handle_event({"t": "phase", "i": 3, "n": 5, "title": "Sort"})
        screen.handle_event({"t": "bar", "desc": "split_clusters with local_feature_clustering "
                             "and a very long tail of words", "frac": 0.12, "n": 3,
                             "total": 25})
        await pilot.pause()
        body = screen.query_one("#sortbody", Static).render().plain
        bar_line = next(ln for ln in body.split("\n") if "░" in ln)
        assert bar_line.rstrip().endswith("12%") and "…" in bar_line
        assert len(bar_line) <= screen._body_width()


async def test_probe_editor_prints_its_keys_and_readable_labels(make_app):
    """F14: the editor printed no key line (save / cancel) and raw field names."""
    from textual.widgets import Label

    app = make_app(present=True)
    async with app.run_test(size=(100, 34)) as pilot:
        seed = {"name": "my-linear", "label": "My linear probe", "kind": "linear",
                "params": {}, "builtin": False, "note": ""}
        await app.push_screen(menu_app.ProbeEditorScreen(seed, app._accent))
        await pilot.pause()
        foot = app.screen.query_one("#pefoot", Static)
        assert "save" in foot.render().plain and "cancel" in foot.render().plain
        assert foot.region.height > 0
        labels = [str(w.render()) for w in app.screen.query(Label)]
        assert "pitch (µm)" in labels and "contacts" in labels
        assert not any("_um" in x or x == "n" for x in labels)


def test_command_result_ignores_json_that_is_not_an_object(tmp_path):
    # Review N3: a report file holding a JSON list must not reach the table renderer.
    p = tmp_path / "report.json"
    p.write_text("[1, 2]", encoding="utf-8")
    scr = spike_app.CommandScreen.__new__(spike_app.CommandScreen)
    scr._report = p
    assert scr.result() is None
    p.write_text('{"verdict": "REGENERATED"}', encoding="utf-8")
    assert scr.result() == {"verdict": "REGENERATED"}
