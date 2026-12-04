"""Experiments that EXECUTE the fixed code (Textual/Rich replaced by stand-ins, see stubs.py)."""
import sys, os, json, types, tempfile, asyncio, inspect, subprocess, importlib, pathlib, ast, io, contextlib, signal, time
from unittest import mock

ROOT = os.environ.get("TUI_ROOT", str(pathlib.Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import stubs
stubs.install()
from stubs import FakeWidget, FakeApp, wire, FakeText

results = []


def test(name):
    def deco(fn):
        try:
            fn()
            results.append((name, True, ""))
        except Exception as e:  # noqa
            results.append((name, False, f"{type(e).__name__}: {e}"))
        return fn
    return deco


def completed(stdout="", stderr="", returncode=0):
    return types.SimpleNamespace(stdout=stdout, stderr=stderr, returncode=returncode)


def event(**kw):
    return types.SimpleNamespace(**kw)


def load_pm():
    from plugins.manager import PluginManager
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        pm = PluginManager(None)
        pm.load_all_plugins()
    return pm, [l for l in buf.getvalue().splitlines() if l.strip()]


# ------------------------------------------------------------------ plugin system
@test("plugins: everything loads, no loader messages, ids unique across tools/system/apps")
def _():
    pm, msgs = load_pm()
    assert not msgs, msgs
    tools = pm.get_all_tools(include_disabled=True)
    syss = pm.get_all_system_commands(include_disabled=True)
    apps = pm.get_all_apps(include_disabled=True)
    assert (len(tools), len(syss), len(apps)) == (39, 24, 8), (len(tools), len(syss), len(apps))
    ids = [p.id for p in list(tools) + list(syss) + list(apps)]
    assert len(ids) == len(set(ids)), "duplicate plugin ids"
    assert pm.get_tool("docker") and pm.get_system_command("docker-info")


@test("plugins: same file name in tools/ and system/ no longer shadows (docker.py)")
def _():
    pm, _ = load_pm()
    assert "tui_plugins_tools_docker" in pm._loaded_modules and "tui_plugins_system_docker" in pm._loaded_modules


@test("plugins: install steps no longer time out after 30 s (default >= 30 min)")
def _():
    pm, _ = load_pm()
    low = [(t.id, s.timeout) for t in pm.get_all_tools(include_disabled=True) for s in t.steps if s.timeout < 1800]
    assert not low, low
    from plugins.base import ToolStep
    assert ToolStep("x").timeout == 1800


@test("tools tab: every tool category has a colour style (was white for Development/Reconnaissance/Reverse Engineering)")
def _():
    from utils.constants import CAT_STYLE
    pm, _ = load_pm()
    missing = sorted({t.metadata.category for t in pm.get_all_tools(include_disabled=True)} - set(CAT_STYLE))
    assert not missing, missing


@test("tools: helm archive folder is linux-arm64 (hyphen)")
def _():
    pm, _ = load_pm()
    assert "linux-arm64/helm" in pm.get_tool("helm").steps[3].command


# ------------------------------------------------------------------ shell snippets
@test("system/thermal: milli-degrees are zero padded (42050 -> 42.050, not 42.50)")
def _():
    pm, _ = load_pm()
    cmd = pm.get_system_command("thermal").command
    with tempfile.TemporaryDirectory() as d:
        for i, (temp, typ) in enumerate([(42050, "cpu"), (40005, "gpu"), (37000, "battery")]):
            z = pathlib.Path(d, f"thermal_zone{i}"); z.mkdir()
            (z / "temp").write_text(f"{temp}\n"); (z / "type").write_text(f"{typ}\n")
        r = subprocess.run(cmd.replace("/sys/class/thermal", d), shell=True, capture_output=True, text=True)
    out = r.stdout
    assert "42.050°C" in out and "40.005°C" in out and "37.000°C" in out, out
    assert "thermal_zone0 (cpu)" in out, out


@test("system/thermal+gpu+kubernetes: degrade to a clear message instead of garbage/empty output")
def _():
    pm, _ = load_pm()
    for sid, needle in (("thermal", "not available"), ("gpu", "not available"), ("kubernetes", "not installed")):
        cmd = pm.get_system_command(sid).command
        if sid == "thermal":
            cmd = cmd.replace("/sys/class/thermal", "/nonexistent")
        if sid == "gpu":
            cmd = cmd.replace("/proc/gpuinfo", "/nonexistent").replace("/sys/class/drm", "/nonexistent").replace("/sys/class/kgsl", "/nonexistent")
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, env={**os.environ, "PATH": "/usr/bin:/bin"})
        assert needle in r.stdout, (sid, r.stdout, r.stderr)


# ------------------------------------------------------------------ netscan
@test("netscan: '192.168.1.1-254' (the placeholder's own example) expands to 254 valid IPs")
def _():
    import ipaddress
    from plugins.apps.netscan import expand_targets
    ips = expand_targets("192.168.1.1-254")
    assert len(ips) == 254 and ips[0] == "192.168.1.1" and ips[-1] == "192.168.1.254", (len(ips), ips[:2])
    for ip in ips:
        ipaddress.ip_address(ip)          # raises for '192.168.1.1.254'-style garbage


@test("netscan: other target forms (full range, CIDR, hostname with '-', reversed, out of range)")
def _():
    from plugins.apps.netscan import expand_targets
    assert expand_targets("192.168.1.10-192.168.1.12") == ["192.168.1.10", "192.168.1.11", "192.168.1.12"]
    assert expand_targets("10.0.0.0/30") == ["10.0.0.1", "10.0.0.2"]
    assert expand_targets("my-router.local") == ["my-router.local"]
    assert expand_targets("192.168.1.5") == ["192.168.1.5"]
    r = expand_targets("192.168.1.20-10")
    assert r[0] == "192.168.1.10" and r[-1] == "192.168.1.20" and len(r) == 11
    try:
        expand_targets("192.168.1.1-300"); raise AssertionError("300 should be rejected")
    except ValueError:
        pass


@test("netscan: port parsing (ranges, dedupe, limits, junk)")
def _():
    from plugins.apps.netscan import parse_ports
    assert parse_ports("22, 80,1000-1002,22") == [22, 80, 1000, 1001, 1002]
    for bad in ("70000", "0", "abc", "", "80-"):
        try:
            parse_ports(bad); raise AssertionError(f"{bad!r} accepted")
        except ValueError:
            pass


@test("netscan: SYN scan merges nmap's two 'Host:' lines per host into ONE row, hostname without stray '('")
def _():
    from plugins.apps import netscan
    s = netscan.NetworkScannerScreen()
    rows = []
    s._results = []
    s.app = FakeApp()
    s._add_result = rows.append
    s._log = lambda m: None
    out = ("# Nmap 7.94\n"
           "Host: 192.168.1.5 (router.lan)\tStatus: Up\n"
           "Host: 192.168.1.5 (router.lan)\tPorts: 22/open/tcp//ssh///, 80/open/tcp//http///\tIgnored State: closed (998)\n")
    with mock.patch.object(subprocess, "run", return_value=completed(out)):
        s._syn_scan(["192.168.1.5"], [22, 80])
    assert len(rows) == 1, rows
    assert rows[0]["hostname"] == "router.lan" and rows[0]["ports"] == "22, 80", rows[0]


# ------------------------------------------------------------------ sysdashboard
@test("sysdashboard: Network + Disks tabs build (list.append() was called with 2 arguments)")
def _():
    from plugins.apps import sysdashboard as sd
    s = sd.SystemDashboardScreen()
    s.app = FakeApp()
    got, errs = {}, []
    s._update_network_log = lambda lines: got.__setitem__("net", lines)
    s._update_disk_log = lambda lines: got.__setitem__("disk", lines)
    s._log_error = errs.append
    with mock.patch.object(subprocess, "run", return_value=completed("x\n")):
        s.load_network(); s.load_disks()
    assert not errs, errs
    assert any("Routing Table" in l for l in got["net"]) and any("Listening Ports" in l for l in got["net"])
    assert any("Mount Points" in l for l in got["disk"])


@test("sysdashboard: Export JSON contains real metrics (was always {}) and reports the full path")
def _():
    from plugins.apps import sysdashboard as sd
    s = sd.SystemDashboardScreen()
    widgets = {}
    wire(s, widgets)
    errs = []
    s._log_error = errs.append
    s._update_cpu(12.34)
    s._update_memory({"used": 1, "total": 2, "percent": 50})
    s._update_uptime("1h")
    with tempfile.TemporaryDirectory() as d:
        cwd = os.getcwd(); os.chdir(d)
        try:
            s.export_json()
            files = list(pathlib.Path(d).glob("system_dashboard_*.json"))
            assert files, "no export file"
            data = json.loads(files[0].read_text())
        finally:
            os.chdir(cwd)
    assert data["metrics"]["cpu_percent"] == 12.3 and data["metrics"]["memory"]["percent"] == 50 and data["metrics"]["uptime"] == "1h", data
    assert any(d in m for m in errs), errs      # message carries the absolute path


@test("sysdashboard: overlapping collectors are skipped, detail loads are serial, commands are bounded")
def _():
    from plugins.apps import sysdashboard as sd
    s = sd.SystemDashboardScreen()
    assert "self._running" not in pathlib.Path("plugins/apps/sysdashboard.py").read_text(encoding="utf-8"), \
        "_running belongs to Textual's message pump; setting it True freezes the screen"
    s.app = FakeApp()
    errors = []
    s._log_error = errors.append
    getters = {
        "_get_cpu_percent": 1.0,
        "_get_memory_info": {"total": 1, "used": 0, "percent": 0},
        "_get_battery_info": {"percentage": 1, "status": "OK", "temperature": 1},
        "_get_temperature": 1.0,
        "_get_storage_info": {"total": "1", "used": "0", "available": "1", "percent": "0"},
        "_get_network_speed": {"rx": 0, "tx": 0},
        "_get_load_avg": (0.0, 0.0, 0.0),
        "_get_uptime": "1m",
    }
    calls = []
    for name, value in getters.items():
        setattr(s, name, lambda name=name, value=value: calls.append(name) or value)
    for name in ("_update_cpu", "_update_memory", "_update_battery", "_update_temperature",
                 "_update_storage", "_update_network", "_update_load", "_update_uptime"):
        setattr(s, name, lambda *args: None)

    s._metrics_lock.acquire()
    try:
        s.update_metrics()
    finally:
        s._metrics_lock.release()
    assert calls == [], "a second metric refresh must not start while one is active"
    s.update_metrics()
    assert calls == list(getters), calls
    assert not errors, errors

    order = []
    for name in ("load_overview", "load_processes", "load_network", "load_disks", "load_logs"):
        setattr(s, name, lambda name=name: order.append(name))
    s.load_details()
    assert order == ["load_overview", "load_processes", "load_network", "load_disks", "load_logs"], order
    s._details_lock.acquire()
    try:
        s.load_details()
    finally:
        s._details_lock.release()
    assert len(order) == 5, "overlapping detail refresh was not skipped"

    with mock.patch.object(subprocess, "run", return_value=completed()) as run:
        s._run_command(["true"])
    kwargs = run.call_args.kwargs
    assert kwargs["timeout"] == 3 and kwargs["stdin"] == subprocess.DEVNULL, kwargs


# ------------------------------------------------------------------ pkgmanager
APT_SEARCH = """Sorting...
Full Text Search...
aapt/stable 13.0.0.6-23 aarch64
  Android Asset Packaging Tool
inetutils/stable,now 2.5 aarch64 [installed]
  Collection of common network programs (TCP/IP utilities)
nmap/stable 7.94 aarch64 [installed,upgradable to: 7.95]
  Network exploration tool and security / port scanner
"""


@test("pkgmanager: 'pkg search' two-line format parses (no bogus rows from descriptions containing '/')")
def _():
    from plugins.apps.pkgmanager import parse_apt_search
    pk = parse_apt_search(APT_SEARCH)
    assert [p["name"] for p in pk] == ["aapt", "inetutils", "nmap"], pk
    assert pk[0]["description"] == "Android Asset Packaging Tool" and not pk[0]["installed"]
    assert pk[1]["installed"] and "TCP/IP" in pk[1]["description"]
    assert pk[2]["installed"] and pk[2]["upgradable"]


@test("pkgmanager: load_packages marks installed packages (the '/stable,now' suffix used to defeat the match) and Upgradable filter works")
def _():
    from plugins.apps import pkgmanager as pm_
    s = pm_.PackageManagerScreen()
    widgets = {"search-input": FakeWidget(value=""), "filter-select": FakeWidget(value="all")}
    wire(s, widgets)
    s._log = lambda m: None
    s._update_table = lambda: None

    def fake_run(cmd, **kw):
        if cmd[:2] == ["pkg", "list-installed"]:
            return completed("Listing...\naapt/stable,now 13.0.0 aarch64 [installed]\n")
        if cmd[:3] == ["apt", "list", "--upgradable"]:
            return completed("Listing...\nnmap/stable 7.95 aarch64 [upgradable from: 7.94]\n")
        if cmd[:2] == ["pkg", "search"]:
            return completed("aapt/stable 13.0.0 aarch64\n  Tool A\nnmap/stable 7.95 aarch64\n  Tool B\nzip/stable 3.0 aarch64\n  Tool C\n")
        return completed("")
    with mock.patch.object(subprocess, "run", side_effect=fake_run):
        s.load_packages()
    by = {p["name"]: p for p in s._packages}
    assert by["aapt"]["installed"] and not by["zip"]["installed"] and by["nmap"]["upgradable"], by
    widgets["filter-select"].value = "upgradable"; s._apply_filters()
    assert [p["name"] for p in s._filtered] == ["nmap"], s._filtered
    widgets["filter-select"].value = "installed"; s._apply_filters()
    assert [p["name"] for p in s._filtered] == ["aapt"]


@test("pkgmanager: Remove needs two presses; a second operation is refused while one runs")
def _():
    from plugins.apps import pkgmanager as pm_
    s = pm_.PackageManagerScreen()
    wire(s, {})
    logs = []
    s._log = logs.append
    assert s._confirm_remove("nmap") is False and "again" in logs[-1]
    assert s._confirm_remove("nmap") is True
    assert s._confirm_remove("nmap") is False          # armed state was consumed
    s._op_lock.acquire()
    assert s._run_pkg_command(["true"], 5, "ok", "fail") is False and "still running" in logs[-1]
    s._op_lock.release()


# ------------------------------------------------------------------ procman
@test("procman: refuses to SIGTERM the dashboard itself; real kill needs two presses (real process)")
def _():
    from plugins.apps import procman
    s = procman.ProcessManagerScreen()
    table = FakeWidget(cursor_row=0)
    logs = []
    wire(s, {"proc-table": table})
    s._log = logs.append
    s.refresh_processes = lambda: None
    s._filtered_processes = [{"pid": os.getpid(), "comm": "python"}]
    with mock.patch.object(os, "kill", side_effect=AssertionError("must not kill itself")):
        s.action_kill_process()
    assert "Refusing" in logs[-1], logs
    victim = subprocess.Popen(["sleep", "60"])
    try:
        s._filtered_processes = [{"pid": victim.pid, "comm": "sleep"}]
        s.action_kill_process()
        assert victim.poll() is None, "first press must only arm"
        s.action_kill_process()
        victim.wait(timeout=5)
        assert victim.returncode == -signal.SIGTERM
    finally:
        if victim.poll() is None:
            victim.kill()


@test("procman: selected row is visible (cursor colour differs from the table background) and ps falls back without --sort")
def _():
    src = pathlib.Path("plugins/apps/procman.py").read_text(encoding="utf-8")
    assert "datatable--cursor {\n        background: $primary 40%" in src
    from plugins.apps import procman
    s = procman.ProcessManagerScreen()
    wire(s, {"proc-table": FakeWidget()})
    s._log = lambda m: None
    s._update_table = lambda: None
    calls = []
    sample = "  PID USER %CPU %MEM COMMAND COMMAND\n 10 u0_a1 1.0 2.0 foo foo --x\n 11 u0_a1 9.5 1.0 bar bar\n"

    def fake_run(cmd, **kw):
        calls.append(cmd)
        return completed("", "unknown option --sort", 1) if "--sort=-pcpu" in cmd else completed(sample)
    with mock.patch.object(subprocess, "run", side_effect=fake_run):
        s.refresh_processes()
    assert len(calls) == 2 and "--sort=-pcpu" not in calls[1]
    assert [p["pid"] for p in s._processes] == [11, 10], s._processes      # sorted by CPU in Python


# ------------------------------------------------------------------ logviewer
@test("logviewer: regex filter '.*error' is a FILTER, not a file path (was: 'File not found')")
def _():
    from plugins.apps import logviewer as lv
    s = lv.LogViewerScreen()
    wire(s, {"filter-input": FakeWidget(), "log-content": FakeWidget(), "log-stats": FakeWidget()})
    s._lines = ["boot ok", "ERROR disk full", "all good"]
    s._filtered_lines = list(s._lines)
    loaded, applied = [], []
    s.load_log_file = lambda *a: loaded.append(a)
    s._apply_filter = lambda: applied.append(s._filter_text)
    s.on_input_submitted(event(input=types.SimpleNamespace(id="filter-input", value="", placeholder=""), value=".*error"))
    assert applied == [".*error"] and not loaded
    s._prompt("path", "Enter full path...")
    ev = event(input=types.SimpleNamespace(id="filter-input", value="", placeholder=""), value="/tmp/x.log")
    s.on_input_submitted(ev)
    assert loaded == [("/tmp/x.log", "x.log")], loaded
    assert s._input_mode == "filter"


@test("logviewer: log lines are written as literal Text (a line like '[/data/x] failed' used to raise MarkupError)")
def _():
    from plugins.apps import logviewer as lv
    t = lv.LogViewerScreen._styled("[/data/data/com.termux] mount failed")
    assert isinstance(t, FakeText) and t.plain == "[/data/data/com.termux] mount failed" and "red" in t.style
    assert lv.LogViewerScreen._styled("[error] x").plain == "[error] x"


# ------------------------------------------------------------------ configeditor
@test("configeditor: unsupported highlight names fall back to plain text; auto-detect keeps working for every file")
def _():
    from plugins.apps import configeditor as ce
    s = ce.ConfigEditorScreen()
    ed = types.SimpleNamespace(language="x", available_languages={"json", "yaml"})
    s._set_editor_language(ed, "sh"); assert ed.language is None          # 'bash' unavailable -> None
    s._set_editor_language(ed, "json"); assert ed.language == "json"
    s._set_editor_language(ed, "ini"); assert ed.language is None
    sel = FakeWidget(value="auto")
    wire(s, {"format-select": sel})
    s._current_file = "/x/init.lua"
    assert s._effective_format() == s._detect_language("/x/init.lua")
    s._current_file = "/x/a.json"
    assert s._effective_format() == "json"                                # not stuck on the first file's format
    sel.value = "yaml"; assert s._effective_format() == "yaml"


@test("configeditor: unsaved edits need a second action to discard; search finds and wraps")
def _():
    from plugins.apps import configeditor as ce
    s = ce.ConfigEditorScreen()
    logs = []
    wire(s, {})
    s._log = logs.append
    assert s._confirm_discard() is True
    s._modified = True
    assert s._confirm_discard() is False and "Unsaved" in logs[-1]
    assert s._confirm_discard() is True
    ed = types.SimpleNamespace(text="alpha\nbeta needle\ngamma\nneedle end", cursor_location=(0, 0), selection=None)
    wire(s, {"config-editor": ed})
    s._search_next("needle"); assert ed.cursor_location == (1, 11), ed.cursor_location
    s._search_next("needle"); assert ed.cursor_location == (3, 6), ed.cursor_location
    s._search_next("needle"); assert ed.cursor_location == (1, 11) and "wrapped" in logs[-1]
    s._search_next("zzz"); assert "Not found" in logs[-1]


# ------------------------------------------------------------------ theme customizer
@test("themecustomizer: colour validation only lets safe '#rrggbb' through")
def _():
    from plugins.apps.themecustomizer import normalize_color
    assert normalize_color("#abc") == "#aabbcc" and normalize_color(" #FF00ff ") == "#ff00ff"
    assert normalize_color("red") == "#ff0000"
    for bad in ("[red]", "[/x]", "$panel", "", None, "#12", "not a colour"):
        assert normalize_color(bad) is None, bad


@test("themecustomizer: presets mirror the REAL themes; preview follows typed colours; programmatic fills are not 'custom'")
def _():
    from plugins.apps import themecustomizer as tc
    from utils.themes import THEMES, THEME_COLOR_KEYS
    assert set(tc.ThemeCustomizerScreen.PRESETS) == {t.name for t in THEMES}
    dark = [t for t in THEMES if t.name == "dark"][0]
    assert tc.ThemeCustomizerScreen.PRESETS["dark"]["colors"]["primary"] == dark.primary
    s = tc.ThemeCustomizerScreen()
    prev = FakeWidget()
    wire(s, {"theme-preview": prev})
    s._current_preset = "dark"
    base = s.PRESETS["dark"]["colors"]["primary"]
    s.on_input_changed(event(input=types.SimpleNamespace(id="color-primary"), value=base))
    assert s._custom_colors == {}
    s.on_input_changed(event(input=types.SimpleNamespace(id="color-primary"), value="#ff00ff"))
    assert s._custom_colors == {"primary": "#ff00ff"}
    assert any("#ff00ff" in str(w) for w in prev.writes), "preview ignored the typed colour"
    s.on_input_changed(event(input=types.SimpleNamespace(id="color-primary"), value="[bad"))
    assert any("not a valid colour" in str(w) for w in prev.writes)


@test("themecustomizer: Save builds+registers a real custom theme, keeps config, never saves invalid colours")
def _():
    from plugins.apps import themecustomizer as tc
    store = {"theme": "nord", "music": 1}
    saved = []
    s = tc.ThemeCustomizerScreen()
    app = FakeApp(); prev = FakeWidget()
    wire(s, {"theme-preview": prev}, app)
    s._current_preset = "nord"
    s._custom_colors = {"primary": "#ff00ff"}
    with mock.patch.object(tc, "load_config", lambda: dict(store)), mock.patch.object(tc, "save_config", lambda c: saved.append(dict(c))):
        s.save_theme()
        assert saved[-1]["theme"] == "custom" and saved[-1]["custom_base"] == "nord" and saved[-1]["music"] == 1
        assert saved[-1]["custom_colors"]["primary"] == "#ff00ff" and "background" in saved[-1]["custom_colors"]
        assert app.registered and app.registered[0].name == "custom" and app.registered[0].primary == "#ff00ff"
        assert ("set_theme", "custom") in app.log
        n = len(saved)
        s._custom_colors = {"primary": "[nope"}
        s.save_theme()
        assert len(saved) == n, "invalid colour must not be saved"


@test("themecustomizer: export/import round trip; read-only directory is reported instead of crashing")
def _():
    from plugins.apps import themecustomizer as tc
    s = tc.ThemeCustomizerScreen(); prev = FakeWidget()
    inputs = {k: FakeWidget() for k in ()}
    wire(s, {"theme-preview": prev})
    s._current_preset = "nord"
    with tempfile.TemporaryDirectory() as d:
        cwd = os.getcwd(); os.chdir(d)
        try:
            s.export_theme()
            f = next(pathlib.Path(d).glob("theme_nord_*.json"))
            data = json.loads(f.read_text())
            assert data["preset"] == "nord" and data["colors"]["primary"].startswith("#")
            s._import_from(str(f))
            assert any("Imported" in str(w) for w in prev.writes), prev.writes
        finally:
            os.chdir(cwd)
    with mock.patch("builtins.open", side_effect=PermissionError("read-only")):
        s.export_theme()
    assert any("Export failed" in str(w) for w in prev.writes)


# ------------------------------------------------------------------ main.py
def make_app(**attrs):
    import main
    app = main.TermuxDashboard.__new__(main.TermuxDashboard)
    app.__dict__.update(dict(_config={}, screen_stack=[], available_themes={}, theme="jarvis", _tick_count=0, _alert_blink=False,
                             _cached_batt="", _cached_mem="", _tick_logs=[]))
    app.__dict__.update(attrs)
    return main, app


@test("main.set_theme: keeps config keys written elsewhere (custom_colors), ignores unknown names")
def _():
    main, app = make_app(_config={"theme": "jarvis"})
    saved = []
    disk = {"theme": "jarvis", "custom_colors": {"primary": "#123456"}, "disabled_plugins": ["nmap"]}
    with mock.patch.object(main, "load_config", lambda: dict(disk)), mock.patch.object(main, "save_config", lambda c: saved.append(dict(c))):
        app.set_theme("nord")
        assert saved[-1]["theme"] == "nord" and saved[-1]["custom_colors"] == {"primary": "#123456"} and saved[-1]["disabled_plugins"] == ["nmap"], saved
        n = len(saved)
        app.set_theme("bogus")
        assert len(saved) == n and app.theme == "nord"
        app.available_themes = {"custom": object()}
        app.set_theme("custom"); assert app.theme == "custom" and saved[-1]["theme"] == "custom"


@test("main: plugin on/off choices persist and are re-applied")
def _():
    main, app = make_app()
    pm, _ = load_pm()
    app._plugin_manager = pm
    saved = []
    with mock.patch.object(main, "load_config", lambda: {}), mock.patch.object(main, "save_config", lambda c: saved.append(dict(c))):
        pm.disable_plugin("nmap"); pm.disable_plugin("cpu")
        app._save_plugin_state()
        assert saved[-1]["disabled_plugins"] == ["cpu", "nmap"], saved
    pm2, _ = load_pm()
    app._plugin_manager = pm2
    app._config = {"disabled_plugins": ["nmap", "does-not-exist"]}
    app._apply_saved_plugin_state()
    assert not pm2.get_plugin("nmap").enabled and pm2.get_plugin("cpu").enabled


@test("main.install_tool: no 30 s timeout, stdin detached, and the install entry points are NOT workers")
def _():
    main, app = make_app()
    logw = FakeWidget()
    app.query_one = lambda sel, kind=None: logw
    app.call_from_thread = lambda fn, *a, **k: fn(*a, **k)
    pm, _ = load_pm()
    tool = pm.get_tool("tldr")
    kw = []

    def fake_run(cmd, **k):
        kw.append(k); return completed("ok")
    with mock.patch.object(main.subprocess, "run", side_effect=fake_run):
        main.TermuxDashboard.install_tool(app, tool)
    assert kw and kw[0].get("timeout", 0) >= 1800, kw[0]            # the install step itself
    assert all(k.get("stdin") == subprocess.DEVNULL for k in kw), kw  # install AND verify detach stdin
    tree = ast.parse(pathlib.Path("main.py").read_text(encoding="utf-8"))
    cls = [c for c in tree.body if isinstance(c, ast.ClassDef) and c.name == "TermuxDashboard"][0]
    for fn in cls.body:
        if isinstance(fn, ast.FunctionDef) and fn.name in ("install_tool_by_id", "run_system_command_by_id"):
            assert not fn.decorator_list, f"{fn.name} must not be a worker (it starts one)"


@test("main.action_refresh_all (Ctrl+R) works: refreshes weather, battery and all tabs")
def _():
    main, app = make_app()
    calls = []
    app.fetch_weather = lambda: calls.append("weather")
    app.tick_sysinfo = lambda: calls.append("sysinfo")

    async def tabs(): calls.append("tabs")
    app.refresh_dynamic_tabs = tabs
    app._log_plugin = lambda m: calls.append("log")
    assert inspect.iscoroutinefunction(main.TermuxDashboard.action_refresh_all)
    asyncio.run(main.TermuxDashboard.action_refresh_all(app))
    assert calls == ["weather", "sysinfo", "tabs", "log"], calls


@test("main: Command Palette and Orion are removed from every active launch path")
def _():
    src = pathlib.Path("main.py").read_text(encoding="utf-8")
    assert '"app-orion"' not in src and "OrionLaunchScreen" not in src
    assert '"ctrl+p"' not in src and "def action_command_palette" not in src
    assert "ENABLE_COMMAND_PALETTE = False" in src
    assert not pathlib.Path("plugins/apps/commandpalette.py").exists()
    pm, _ = load_pm()
    assert pm.get_app("commandpalette") is None


@test("main: recent-command buttons keep the FULL command (label is only shortened)")
def _():
    from utils.helpers import get_recent_programs
    with tempfile.TemporaryDirectory() as d:
        long_cmd = "curl -fsSL https://example.com/very/long/path/install.sh"
        pathlib.Path(d, ".bash_history").write_text(f"{long_cmd}\n")
        with mock.patch.dict(os.environ, {"HOME": d}), mock.patch("os.path.expanduser", lambda p: p.replace("~", d)):
            progs = get_recent_programs()
    assert progs and progs[0] == long_cmd, progs


@test("helpers.plain(): literal text object, never markup")
def _():
    from utils.helpers import plain
    t = plain("song [live].mp3")
    assert isinstance(t, FakeText) and str(t) == "song [live].mp3"


@test("main.tick_sysinfo/fetch_weather address the MAIN screen (App.query_one only sees the active screen)")
def _():
    src = pathlib.Path("main.py").read_text(encoding="utf-8")
    assert 'self.screen_stack[0].query_one("#sys-info"' in src and 'self.screen_stack[0].query_one("#weather"' in src
    assert 'self.screen_stack[0].query_one("#sys-info-box")' in src


# ------------------------------------------------------------------ dialer / file manager / misc
@test("dialer: Termux:API error objects no longer leak into list code; Load More only for full pages")
def _():
    from utils.apps.app_utils import dialer_utils as du
    with mock.patch.object(du, "run_cmd", return_value='{"error": "permission denied"}'):
        assert du.fetch_contacts() == [] and du.fetch_call_log() == []
    with mock.patch.object(du, "run_cmd", return_value='[{"name":"A","number":"1"},"junk"]'):
        assert du.fetch_contacts() == [{"name": "A", "number": "1"}]
    from utils.apps import dialer
    s = dialer.DialerScreen()
    scroll = FakeWidget(); mounted = []
    wire(s, {"logs-scroll": scroll})
    s._log_gen = 0
    scroll.mount = lambda *a, **k: mounted.extend(a)

    class RecBtn:
        def __init__(self, label="", **k): self.label, self.kw = label, k
    with mock.patch.object(dialer, "Button", RecBtn):
        s._render_logs([{"name": "n", "number": "1", "type": "INCOMING", "date": "d", "duration": "0"}] * 3, reset=True)
        assert not any(isinstance(m, RecBtn) and "load-more" in str(m.kw.get("id")) for m in mounted), "Load More after a short page"
        mounted.clear()
        s._render_logs([{"name": "n", "number": "1", "type": "INCOMING", "date": "d", "duration": "0"}] * 20, reset=True)
        assert any(isinstance(m, RecBtn) and "load-more" in str(m.kw.get("id")) for m in mounted)


@test("music: checked media commands report process and soft failures without breaking mp_run")
def _():
    from utils.apps.app_utils import music_player_utils as mu
    with mock.patch.object(mu.subprocess, "run", return_value=completed("", "bad file", 1)):
        ok, output = mu.mp_run_checked("play", "missing.mp3")
        assert not ok and output == "bad file"
    with mock.patch.object(mu.subprocess, "run", return_value=completed("No previous track to resume!\n")):
        ok, output = mu.mp_run_checked("play")
        assert not ok and "No previous track" in output
    with mock.patch.object(mu.subprocess, "run", side_effect=OSError("player unavailable")):
        ok, output = mu.mp_run_checked("play")
        assert not ok and "unavailable" in output
    with mock.patch.object(mu.subprocess, "run", return_value=completed("Status: playing\n")):
        assert mu.mp_run_checked("info") == (True, "Status: playing")
        assert mu.mp_run("info") == "Status: playing"


@test("music: playback uses play-to-resume and never reports failed commands as playing")
def _():
    from utils.apps import music_player as mp
    s = mp.MusicPlayerScreen.__new__(mp.MusicPlayerScreen)
    widgets = {}
    wire(s, widgets)
    s._screen_active = lambda: True
    s._all_songs = ["/music/song.mp3"]
    s._current_idx = 0
    s._pos_sec = 0
    s._dur_sec = 0
    s._is_playing = False
    s._track_loaded = False
    s._poll_counter = 0

    with mock.patch.object(mp, "mp_run_checked", return_value=(False, "bad file")) as run:
        assert s._play_idx(0) is False
    assert run.call_args.args == ("play", "/music/song.mp3")
    assert s._is_playing is False and s._track_loaded is False
    assert widgets["mp-playpause"].label == "▶"
    assert widgets["mp-status"].last == "PLAYBACK FAILED"

    # A loaded track must resume even when paused before the first position poll.
    with mock.patch.object(mp, "mp_run_checked", return_value=(True, "")):
        assert s._play_idx(0) is True
    assert s._is_playing is True and s._track_loaded is True and s._pos_sec == 0
    immediate_button = types.SimpleNamespace(id="mp-playpause", label="| |")
    with mock.patch.object(mp, "mp_run_checked", return_value=(True, "")) as run:
        s.on_button_pressed(event(button=immediate_button))
        s.on_button_pressed(event(button=immediate_button))
    assert [c.args for c in run.call_args_list] == [("pause",), ("play",)]
    assert s._is_playing is True and s._track_loaded is True

    s._pos_sec = 12
    s._track_loaded = True
    s._is_playing = False
    resume_button = types.SimpleNamespace(id="mp-playpause", label="▶")
    with mock.patch.object(mp, "mp_run_checked", return_value=(True, "")) as run:
        s.on_button_pressed(event(button=resume_button))
    assert run.call_args.args == ("play",), "termux-media-player has no resume command"
    assert s._is_playing is True and resume_button.label == "| |"

    s._is_playing = False
    with mock.patch.object(mp, "mp_run_checked", return_value=(False, "No previous track to resume!")):
        s.on_button_pressed(event(button=resume_button))
    assert s._is_playing is False and widgets["mp-status"].last == "RESUME FAILED"

    s._is_playing = True
    with mock.patch.object(mp, "mp_run_checked", return_value=(False, "pause failed")):
        s.on_button_pressed(event(button=resume_button))
    assert s._is_playing is True and widgets["mp-status"].last == "PAUSE FAILED"


@test("music: Escape shares close paths, directory IDs are unique, and workers are lifecycle-bound")
def _():
    from utils.apps import music_player as mp
    assert ("escape", "back", "Back") in mp.MusicPlayerScreen.BINDINGS
    assert ("escape", "back", "Back") in mp.MusicPlayerSettingsScreen.BINDINGS
    player_source = pathlib.Path("utils/apps/music_player.py").read_text(encoding="utf-8")
    assert "self._closing" not in player_source, "_closing belongs to Textual widget teardown"

    s = mp.MusicPlayerScreen.__new__(mp.MusicPlayerScreen)
    s._mp_closing = False
    s._config = {"music_stop_on_close": False}
    s._tick_timer = None
    dismissed = []
    s.dismiss = lambda: dismissed.append(True)
    with mock.patch.object(mp, "save_music_config") as save:
        s.action_back()
    assert dismissed == [True] and save.call_args.args == (s._config,)

    with mock.patch.object(mp, "load_music_config", return_value={}), \
         mock.patch.object(mp, "load_config", return_value={}):
        settings = mp.MusicPlayerSettingsScreen(
            {"music_dirs": ["/music/a", "/music/a"]}, lambda cfg: None
        )
    assert settings._config["music_dirs"] == ["/music/a"]
    settings._make_dir_button("/music/a")
    settings._make_dir_button("/music/b")
    first = settings._dir_button_ids["/music/a"]
    second = settings._dir_button_ids["/music/b"]
    assert first != second
    assert settings._dir_button_paths == {first: "/music/a", second: "/music/b"}

    class RunningWorker:
        is_running = True
        def __init__(self): self.cancelled = False
        def cancel(self): self.cancelled = True
    class Timer:
        def __init__(self): self.stopped = False
        def stop(self): self.stopped = True
    worker = RunningWorker()
    timer = Timer()
    calls = []
    s._tick_worker = worker
    s._scan_worker = None
    s._tick_timer = timer
    s.tick = lambda: calls.append("tick")
    s._mp_closing = False
    s._start_tick()
    assert calls == [], "an in-flight tick must not overlap"
    s.on_unmount()
    assert s._mp_closing and worker.cancelled and timer.stopped
    s._start_tick()
    assert calls == [], "a dismissed screen must not start more ticks"


@test("music, file browser and dialer keep the requested presentation rules")
def _():
    music = pathlib.Path("utils/apps/music_player.py").read_text(encoding="utf-8")
    assert music.count('id="mp-back"') == 1
    file_css = pathlib.Path("utils/apps/app_utils/file_manager_utils.py").read_text(encoding="utf-8")
    assert file_css.count("content-align: left middle;") >= 2
    assert file_css.count("text-align: left;") >= 2
    dial_css = pathlib.Path("utils/apps/app_utils/dialer_utils.py").read_text(encoding="utf-8")
    assert "width: 44;\n\tmax-width: 100%;" in dial_css


@test("ytmp3: _play_from_prefetch starts _play_track from the UI thread, not from the worker thread")
def _():
    from utils.apps import ytmp3
    s = ytmp3.YTmp3Screen.__new__(ytmp3.YTmp3Screen)
    app = FakeApp(); s.app = app
    started = []
    def play_track(track): started.append(track)
    s._play_track = play_track
    ytmp3.YTmp3Screen._play_from_prefetch(s, "/nonexistent/prefetch.mp3", {"title": "t"})
    assert started == [{"title": "t"}]
    assert ("cft", "play_track") in app.log, "must go through call_from_thread"


@test("shortcuts screen no longer documents keys that are not bound anywhere")
def _():
    from plugins.apps.shortcuts import ShortcutsScreen
    src = pathlib.Path("plugins/apps/shortcuts.py").read_text(encoding="utf-8")
    for dead in ("Ctrl+1-9", "Ctrl+Tab", "Ctrl+Shift+Tab", "Go to line (planned)", "Space/Enter", "Backspace/↑"):
        assert dead not in src, dead
    assert "Ctrl+R" in src and "Ctrl+T" in src


@test("whole project: no emoji from U+1F300-1FAFF left outside the GitHub finder's country flags")
def _():
    import re
    bad = []
    for p in pathlib.Path(".").rglob("*.py"):
        if ".git" in p.parts or p.name.startswith(("create_", "fix_")) or "github_repo" in p.name: continue
        for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if re.search("[\U0001F300-\U0001FAFF]", l): bad.append(f"{p}:{i}")
    assert not bad, bad


# ------------------------------------------------------------------ report
width = max(len(n) for n, _, _ in results)
passed = sum(1 for _, ok, _ in results if ok)
for name, ok, err in results:
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"\n        -> {err}"))
print(f"\n{passed}/{len(results)} experiments passed")
sys.exit(0 if passed == len(results) else 1)
