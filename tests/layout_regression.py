"""Real-Textual layout regressions; run with ``python3 tests/layout_regression.py``.

Screens are mounted without their background on_mount hooks. No contacts,
logs, configuration files, credentials, network scans, package operations, or
system metric collectors are read or started.
"""
from __future__ import annotations

import asyncio
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from textual.app import App
from textual.containers import HorizontalScroll
from textual.widgets import Button
from utils.constants import CSS_MAIN
from utils.themes import THEMES

SCREENS = {
    "dialer": ("utils.apps.dialer", "DialerScreen"),
    "music": ("utils.apps.music_player", "MusicPlayerScreen"),
    "files": ("utils.apps.file_manager", "FileBrowserScreen"),
    "dashboard": ("plugins.apps.sysdashboard", "SystemDashboardScreen"),
    "browser": ("utils.apps.browser", "BrowserScreen"),
    "ytmp3": ("utils.apps.ytmp3", "YTmp3Screen"),
    "config": ("plugins.apps.configeditor", "ConfigEditorScreen"),
    "log": ("plugins.apps.logviewer", "LogViewerScreen"),
    "packages": ("plugins.apps.pkgmanager", "PackageManagerScreen"),
    "processes": ("plugins.apps.procman", "ProcessManagerScreen"),
    "network": ("plugins.apps.netscan", "NetworkScannerScreen"),
    "shortcuts": ("plugins.apps.shortcuts", "ShortcutsScreen"),
    "theme": ("plugins.apps.themecustomizer", "ThemeCustomizerScreen"),
}


class Harness(App):
    CSS = CSS_MAIN

    def __init__(self, screen):
        super().__init__()
        self._test_screen = screen
        for theme in THEMES:
            self.register_theme(theme)
        self.theme = "jarvis"

    def on_mount(self):
        self.push_screen(self._test_screen)

    def set_theme(self, key):
        if key in self.available_themes:
            self.theme = key


def assert_inside(parent, children, label):
    bounds = parent.content_region
    for child in children:
        region = child.region
        assert region.x >= bounds.x and region.right <= bounds.right, (
            f"{label}: {child.id} horizontal overflow {region} outside {bounds}"
        )
        assert region.y >= bounds.y and region.bottom <= bounds.bottom, (
            f"{label}: {child.id} vertical overflow {region} outside {bounds}"
        )


def check_screen(name, screen, width, height):
    q = screen.query_one
    if name == "dialer":
        strip = q("#dial-tabs")
        assert strip.content_region.height >= 3
        assert_inside(strip, list(screen.query(".dial-tab")), "dialer tabs")
        keys = list(screen.query(".dial-key"))
        assert len(keys) == 12
        for key in keys:
            assert key.region.width > 0 and key.region.height > 0
            assert key.content_region.height >= 1, (width, height, key.id, key.content_region)
            assert key.region.right <= width and key.region.bottom <= height
        assert q("#dial-call").region.height == q("#dial-del").region.height
        if width > 44:
            pad = q("#dial-pad").region
            grid = q("#dial-grid").region
            assert abs((grid.x + grid.right) - (pad.x + pad.right)) <= 1, (width, pad, grid)
    elif name == "music":
        assert len(screen.query("#mp-back")) == 1
        assert q("#mp-back").parent == q("#mp-header")
        menu = q("#mp-settings-btn")
        assert menu.region.width == menu.region.height == 5, menu.region
        assert_inside(q("#mp-header"), [menu], "music header")
    elif name == "files":
        entries = list(screen.query(".file-dir-btn"))
        assert entries and all(button.styles.content_align_horizontal == "left" for button in entries)
        assert all(button.styles.text_align == "left" for button in entries)
    elif name == "dashboard":
        assert len(screen.query(".metric-card")) == 8
        assert q("#metrics-grid").region.width > 0
    elif name == "browser":
        strip = q("#br-tab-strip")
        assert isinstance(strip, HorizontalScroll)
        assert strip.content_region.height >= 3
        tabs = list(screen.query(".br-tab"))
        assert len(tabs) == 5 and all(tab.region.height == 3 for tab in tabs)
        if width > 50:
            assert_inside(strip, tabs, "browser tabs")
        else:
            assert all(tab.region.width >= 8 for tab in tabs)
            assert strip.virtual_size.width >= max(tab.region.right for tab in tabs) - strip.region.x
        assert q("#br-back").region.bottom <= height
    elif name == "ytmp3":
        header = q("#yt-header")
        assert q("#yt-header-title").region.width >= 10
        assert_inside(header, [q("#yt-back"), q("#yt-pl-btn"), q("#yt-settings-btn")], "YTmp3 header")
        controls = q("#yt-controls")
        assert_inside(controls, [q("#yt-prev"), q("#yt-playpause"), q("#yt-next"), q("#yt-dl-current")], "YTmp3 controls")
        assert_inside(q("#yt-searchbar"), [q("#yt-search"), q("#yt-search-btn")], "YTmp3 search")
    elif name == "config":
        assert q("#config-tree").region.width <= 22
        assert q("#editor-pane").region.width >= 20
        toolbar = q("#editor-toolbar-actions")
        assert_inside(toolbar, list(screen.query(".toolbar-btn")), "config actions")
        assert_inside(toolbar, [q("#format-select")], "config format")
        assert q("#format-select").region.width >= 20
    elif name == "log":
        assert q("#log-tree").region.width <= 22
        actions = q("#logview-action-row")
        assert_inside(actions, [q("#refresh-btn"), q("#open-btn"), q("#save-btn")], "log actions")
        filters = q("#filter-row")
        assert_inside(filters, [q("#filter-input"), q("#filter-preset")], "log filters")
    elif name == "packages":
        actions = q(".pkg-actions")
        assert_inside(actions, list(actions.query(Button)), "package actions")
        assert actions.styles.grid_size_columns in (3, 5)
        assert q("#pkg-table").content_region.height > 0
        filters = actions.parent.query(".pkg-toolbar-row").last()
        assert_inside(filters, [q("#search-input"), q("#filter-select")], "package filters")
    elif name == "processes":
        actions = q("#action-row")
        assert_inside(actions, [q("#refresh-btn"), q("#kill-btn"), q("#details-btn"), q("#search-input")], "process actions")
        if width <= 50:
            assert q("#search-input").region.width >= 15
            assert actions.styles.grid_size_columns == 2
        assert q("#proc-table").content_region.height > 0
    elif name == "network":
        config = q("#scan-config")
        assert_inside(config, [q("#target-input"), q("#ports-input"), q("#mode-select")], "network form")
        assert_inside(q("#action-row"), [q("#scan-btn"), q("#stop-btn"), q("#export-btn")], "network actions")
        assert q("#results-table").content_region.height > 0
    elif name == "shortcuts":
        strip = q("#category-filter")
        assert strip.content_region.height >= 4
        buttons = list(screen.query(".filter-btn"))
        assert buttons and all(button.content_region.height >= 1 for button in buttons)
        assert_inside(strip, buttons[:3], "shortcut filters")
    elif name == "theme":
        toolbar = q("#theme-toolbar")
        assert_inside(toolbar, list(toolbar.query(Button)), "theme actions")
        presets = list(screen.query(".preset-btn"))
        widths = [button.region.width for button in presets]
        assert widths and max(widths) - min(widths) <= 1
        if width <= 50:
            assert q("#preset-grid").styles.grid_size_columns == 2


async def run_case(name, width, height):
    module_name, class_name = SCREENS[name]
    module = importlib.import_module(module_name)
    cls = getattr(module, class_name)
    cls.on_mount = lambda self: None
    screen = cls()
    app = Harness(screen)
    async with app.run_test(size=(width, height)) as pilot:
        await pilot.pause()
        if name == "files":
            await screen.query_one("#file-scroll").mount(Button("folder", classes="file-dir-btn"))
            await pilot.pause()
        check_screen(name, screen, width, height)


async def check_launcher(width, height):
    from main import TermuxDashboard
    from textual.widgets import TabbedContent

    TermuxDashboard.on_mount = lambda self: None
    app = TermuxDashboard()
    async with app.run_test(size=(width, height)) as pilot:
        app.screen.query_one(TabbedContent).active = "tab-apps"
        await app.populate_apps_tab()
        await pilot.pause()
        grid = app.screen.query_one("#apps-grid")
        assert grid.styles.grid_size_columns == 2
        buttons = list(grid.query(Button))
        ids = {button.id for button in buttons}
        assert "app-orion" not in ids and "plugin-app-commandpalette" not in ids
        assert len(buttons) >= 7
        assert all(button.region.width > 0 for button in buttons)
        assert_inside(grid, buttons[:3], "launcher apps")


async def main():
    sizes = ((40, 24), (60, 30), (80, 40))
    passed = 0
    failures = []
    for name in SCREENS:
        for width, height in sizes:
            label = f"{name}@{width}x{height}"
            try:
                await run_case(name, width, height)
            except Exception as exc:
                failures.append((label, f"{type(exc).__name__}: {exc}"))
                print(f"FAIL {label}: {type(exc).__name__}: {exc}")
            else:
                passed += 1
                print(f"PASS {label}")
    for width, height in sizes:
        label = f"launcher@{width}x{height}"
        try:
            await check_launcher(width, height)
        except Exception as exc:
            failures.append((label, f"{type(exc).__name__}: {exc}"))
            print(f"FAIL {label}: {type(exc).__name__}: {exc}")
        else:
            passed += 1
            print(f"PASS {label}")
    total = len(SCREENS) * len(sizes) + len(sizes)
    print(f"\n{passed}/{total} real-Textual layout checks passed")
    if failures:
        print("\nFailures:")
        for label, error in failures:
            print(f"- {label}: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
