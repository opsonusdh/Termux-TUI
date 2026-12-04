"""
Package Manager UI App for Termux-TUI.
Visual package manager with search, install, update, remove.
"""

from textual.app import ComposeResult
from utils.responsive import ResponsiveScreen
from textual.widgets import (
    Header, Footer, Button, Static, RichLog, DataTable, Input, Select, Tree
)
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual import work
import contextlib
import re
import subprocess
import json
import threading
import time
from rich.text import Text
from plugins.base import DEFAULT_STEP_TIMEOUT


_ARCHES = {"aarch64", "arm", "i686", "x86_64", "all"}
_APT_HEADER = re.compile(r"^([A-Za-z0-9][A-Za-z0-9+.\-]*)/(\S+)\s+(\S+)(.*)$")


def parse_apt_search(text: str) -> list:
    """Parse `pkg search` (= apt search) output into package dicts.

    The real format is TWO lines per package:
        aapt/stable 13.0.0.6-23 aarch64 [installed]
          Android Asset Packaging Tool
    The old parser assumed one line ("name/suite version description"): the Description
    column showed the architecture, and every description line that contained a "/"
    (e.g. "TCP/IP") became a bogus package row.
    """
    packages = []
    last = None
    for raw in text.splitlines():
        if not raw.strip():
            continue
        if raw[0] in " \t":                      # indented = description of the previous package
            if last is not None:
                last["description"] = f"{last['description']} {raw.strip()}".strip()
            continue
        m = _APT_HEADER.match(raw)
        if not m:
            continue                              # "Sorting...", "Full Text Search..." ...
        name, _suite, version, rest = m.groups()
        rest = rest.strip()
        tokens = rest.split(None, 1)
        arch = ""
        if tokens and tokens[0] in _ARCHES:
            arch, rest = tokens[0], (tokens[1] if len(tokens) > 1 else "")
        flags = rest if rest.startswith("[") else ""
        description = "" if (arch or flags) else rest   # one-line style: text after the version
        last = {
            "name": name, "version": version, "description": description, "size": "",
            "installed": "[installed" in flags, "upgradable": "upgradable" in flags,
        }
        packages.append(last)
    return packages


class PackageManagerScreen(ResponsiveScreen):
    """Package manager UI screen."""
    
    CSS = """
    PackageManagerScreen {
        background: $background;
    }
    
    #pkg-toolbar {
        height: auto;
        padding: 1;
        background: $panel;
        border-bottom: tall $primary-darken-3;
    }
    
    .pkg-toolbar-row {
        height: 3;
    }
    
    #pkg-table {
        height: 1fr;
        border: double $primary-darken-3;
        background: $panel;
    }
    
    #pkg-log {
        height: 10;
        border: double $primary-darken-3;
        background: $panel;
        color: #00ff41;
    }
    
    .toolbar-btn {
        min-width: 0;
        
    }

    .pkg-actions {
        layout: grid;
        grid-size: 5 1;
        grid-columns: 1fr 1fr 1fr 1fr 1fr;
    }

    .pkg-actions .toolbar-btn {
        width: 100%;
        height: 3;
        margin: 0;
    }
    
    #search-input {
        margin: 0 1 0 0;
        width: 1fr;
        min-width: 8;
    }

    #filter-select {
        width: 18;
    }

    PackageManagerScreen.layout-medium .pkg-actions {
        grid-size: 3 2;
        grid-columns: 1fr 1fr 1fr;
        grid-rows: 3 3;
        height: 6;
    }

    PackageManagerScreen.layout-short #pkg-log {
        height: 5;
    }
    """
    
    BINDINGS = [
        ("i", "install", "Install"),
        ("r", "remove", "Remove"),
        ("u", "update", "Update"),
        ("s", "search", "Search"),
        ("escape", "close", "Close"),
    ]
    
    def __init__(self):
        super().__init__()
        self._packages = []
        self._filtered = []
        self._installed = set()
        self._upgradable = set()
        self._loading = False
        self._op_lock = threading.Lock()      # one pkg/dpkg operation at a time (dpkg holds a lock)
        self._pending_remove = None            # (package, time) of the first Remove press
    
    def compose(self) -> ComposeResult:
        with Horizontal(classes="app-topbar"):
            yield Button("← Back", id="pkg-back-btn", classes="app-back-btn")
            yield Static("◈ PACKAGE MANAGER ◈", classes="app-topbar-title")
        with Vertical():
            with Vertical(id="pkg-toolbar"):
                with Horizontal(classes="pkg-toolbar-row pkg-actions"):
                    yield Button("\uf021 Update", id="update-lists-btn", classes="toolbar-btn", variant="primary")
                    yield Button("⬆ Upgrade", id="upgrade-btn", classes="toolbar-btn", variant="success")
                    yield Button("\uf1b2 Install", id="install-btn", classes="toolbar-btn", disabled=True)
                    yield Button("\uf1f8 Remove", id="remove-btn", classes="toolbar-btn", variant="error", disabled=True)
                    yield Button("ℹ Info", id="info-btn", classes="toolbar-btn", disabled=True)
                with Horizontal(classes="pkg-toolbar-row"):
                    yield Input(placeholder="Search packages...", id="search-input")
                    yield Select([
                        ("All", "all"),
                        ("Installed", "installed"),
                        ("Not Installed", "not_installed"),
                        ("Upgradable", "upgradable"),
                    ], id="filter-select", value="all")
            
            yield DataTable(id="pkg-table", cursor_type="row")
            yield RichLog(id="pkg-log", markup=True)
    
    def on_mount(self) -> None:
        table = self.query_one("#pkg-table", DataTable)
        table.add_columns("Package", "Version", "Status", "Description", "Size")
        table.zebra_stripes = True
        
        self._log("Loading package lists...")
        self.load_packages()
    
    def _log(self, message: str) -> None:
        log = self.query_one("#pkg-log", RichLog)
        log.write(Text(str(message)))      # apt output often contains [..]; markup would eat or reject it
    
    @work(thread=True)
    def load_packages(self) -> None:
        """Load package lists."""
        self._loading = True
        try:
            installed = set()
            r = subprocess.run(['pkg', 'list-installed'], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
            for line in r.stdout.splitlines():
                if line.strip() and not line.startswith('Listing'):
                    # "name/stable,now 1.0 aarch64 [installed]" -> "name". The "/stable,now" suffix
                    # used to stay in the set, so no package ever matched and everything
                    # was shown as "Available".
                    installed.add(line.split()[0].split('/')[0])

            upgradable = set()
            try:
                r = subprocess.run(['apt', 'list', '--upgradable'], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
                for line in r.stdout.splitlines():
                    if '/' in line and not line.startswith('Listing'):
                        upgradable.add(line.split('/')[0].strip())
            except Exception:
                pass    # the Upgradable filter simply stays empty

            r = subprocess.run(['pkg', 'search', '.'], capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL)
            packages = parse_apt_search(r.stdout)
            for p in packages:
                p["installed"] = p["installed"] or p["name"] in installed
                p["upgradable"] = p["upgradable"] or p["name"] in upgradable

            self._installed = installed
            self._upgradable = upgradable
            self._packages = packages
            self._load_package_sizes()

            self.app.call_from_thread(self._apply_filters)
            self.app.call_from_thread(self._update_table)
            self.app.call_from_thread(self._log, f"✓ Loaded {len(self._packages)} packages ({len(self._installed)} installed, {len(self._upgradable)} upgradable)")

        except Exception as e:
            self.app.call_from_thread(self._log, f"✗ Error loading packages: {e}")
        finally:
            self._loading = False

    def _load_package_sizes(self) -> None:
        """Load package sizes (dpkg reports KiB)."""
        try:
            r = subprocess.run(['dpkg-query', '-W', '-f=${Package}\\t${Installed-Size}\\n'],
                               capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
            by_name = {p['name']: p for p in self._packages}
            for line in r.stdout.split('\n'):
                pkg, _, size = line.partition('\t')
                if pkg in by_name and size.strip().isdigit():
                    kb = int(size)
                    by_name[pkg]['size'] = f"{kb} KB" if kb < 1024 else f"{kb / 1024:.1f} MB"
        except Exception:
            pass

    def _apply_filters(self) -> None:
        """Apply search and filter."""
        search = self.query_one("#search-input", Input).value.lower().strip()
        filter_val = self.query_one("#filter-select", Select).value

        self._filtered = []
        for pkg in self._packages:
            # Search filter
            if search and search not in pkg['name'].lower() and search not in pkg['description'].lower():
                continue

            # Status filter
            if filter_val == "installed" and not pkg['installed']:
                continue
            elif filter_val == "not_installed" and pkg['installed']:
                continue
            elif filter_val == "upgradable" and not pkg['upgradable']:
                continue   # this branch used to `continue` for EVERY package -> always empty

            self._filtered.append(pkg)

    def _update_table(self) -> None:
        table = self.query_one("#pkg-table", DataTable)
        table.clear()

        for pkg in self._filtered[:500]:  # Limit display
            if pkg['upgradable']:
                status = Text("⬆ Upgradable", style="yellow")
            elif pkg['installed']:
                status = Text("✓ Installed", style="green")
            else:
                status = Text("○ Available", style="dim")
            # Text cells: descriptions/names must not be parsed as markup
            table.add_row(
                Text(pkg['name']),
                Text(pkg['version']),
                status,
                Text(pkg['description'][:60]),
                Text(pkg['size']),
            )

        self._update_button_states()

    def _refresh_view(self) -> None:
        self._apply_filters()
        self._update_table()

    def _set_action_buttons(self, disabled: bool) -> None:
        for bid in ("#install-btn", "#remove-btn", "#info-btn"):
            self.query_one(bid, Button).disabled = disabled

    def _update_button_states(self) -> None:
        table = self.query_one("#pkg-table", DataTable)
        has_selection = table.cursor_row >= 0 and table.cursor_row < len(self._filtered)
        
        self.query_one("#install-btn", Button).disabled = not has_selection
        self.query_one("#remove-btn", Button).disabled = not has_selection
        self.query_one("#info-btn", Button).disabled = not has_selection
    
    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        self._update_button_states()
    
    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search-input":
            self._apply_filters()
            self._update_table()
    
    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "filter-select":
            self._apply_filters()
            self._update_table()
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        
        if bid == "pkg-back-btn":
            self.action_close()
            return
        if bid == "update-lists-btn":
            self.update_package_lists()
            return
        if bid == "upgrade-btn":
            self.upgrade_all()
            return
        
        table = self.query_one("#pkg-table", DataTable)
        if table.cursor_row < 0 or table.cursor_row >= len(self._filtered):
            return
        
        pkg = self._filtered[table.cursor_row]
        pkg_name = pkg['name']
        
        if bid == "install-btn":
            self.install_package(pkg_name)
        elif bid == "remove-btn":
            if self._confirm_remove(pkg_name):
                self.remove_package(pkg_name)
        elif bid == "info-btn":
            self.show_package_info(pkg_name)
    
    def _run_pkg_command(self, args, timeout, ok_msg, fail_msg, on_success=None) -> bool:
        """Run `args` in THIS worker thread, stream the output into the log, report the result.

        Only one operation runs at a time (two parallel `pkg` calls fight over dpkg's lock).
        """
        if not self._op_lock.acquire(blocking=False):
            self.app.call_from_thread(self._log, "⚠ Another package operation is still running")
            return False
        try:
            r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
            for line in r.stdout.split('\n'):
                if line.strip():
                    self.app.call_from_thread(self._log, line)
            if r.returncode == 0:
                self.app.call_from_thread(self._log, ok_msg)
                if on_success:
                    on_success()
                return True
            self.app.call_from_thread(self._log, f"{fail_msg}: {r.stderr.strip()}")
        except Exception as e:
            self.app.call_from_thread(self._log, f"✗ Error: {e}")
        finally:
            self._op_lock.release()
        return False

    # NOTE: the first _log() / button change of these workers used to run directly in the worker
    # thread and load_packages() (another worker) was started from inside a worker thread; both
    # must go through call_from_thread.
    @work(thread=True)
    def update_package_lists(self) -> None:
        """Update package lists."""
        self.app.call_from_thread(self._log, "Updating package lists...")
        self._run_pkg_command(
            ['pkg', 'update', '-y'], 900, "✓ Package lists updated", "✗ Update failed",
            on_success=lambda: self.app.call_from_thread(self.load_packages),
        )

    @work(thread=True)
    def upgrade_all(self) -> None:
        """Upgrade all packages."""
        self.app.call_from_thread(self._log, "Upgrading all packages...")
        self._run_pkg_command(
            ['pkg', 'upgrade', '-y'], DEFAULT_STEP_TIMEOUT, "✓ Upgrade complete", "✗ Upgrade failed",
            on_success=lambda: self.app.call_from_thread(self.load_packages),
        )

    @work(thread=True)
    def install_package(self, pkg_name: str) -> None:
        """Install a package."""
        self.app.call_from_thread(self._log, f"Installing {pkg_name}...")
        self.app.call_from_thread(self._set_action_buttons, True)

        def done():
            self._installed.add(pkg_name)
            for p in self._packages:        # the table status is read from these dicts
                if p['name'] == pkg_name:
                    p['installed'], p['upgradable'] = True, False
            self.app.call_from_thread(self._refresh_view)

        try:
            self._run_pkg_command(['pkg', 'install', pkg_name, '-y'], DEFAULT_STEP_TIMEOUT,
                                  f"✓ {pkg_name} installed", "✗ Install failed", on_success=done)
        finally:
            self.app.call_from_thread(self._update_button_states)

    @work(thread=True)
    def remove_package(self, pkg_name: str) -> None:
        """Remove a package."""
        self.app.call_from_thread(self._log, f"Removing {pkg_name}...")
        self.app.call_from_thread(self._set_action_buttons, True)

        def done():
            self._installed.discard(pkg_name)
            for p in self._packages:
                if p['name'] == pkg_name:
                    p['installed'], p['upgradable'] = False, False
            self.app.call_from_thread(self._refresh_view)

        try:
            self._run_pkg_command(['pkg', 'uninstall', pkg_name, '-y'], 900,
                                  f"✓ {pkg_name} removed", "✗ Remove failed", on_success=done)
        finally:
            self.app.call_from_thread(self._update_button_states)

    @work(thread=True)
    def show_package_info(self, pkg_name: str) -> None:
        """Show package information."""
        self.app.call_from_thread(self._log, f"Fetching info for {pkg_name}...")
        try:
            r = subprocess.run(['pkg', 'show', pkg_name], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
            if r.returncode == 0:
                for line in r.stdout.split('\n'):
                    if line.strip():
                        self.app.call_from_thread(self._log, f"  {line}")
            else:
                self.app.call_from_thread(self._log, f"✗ {r.stderr}")
        except Exception as e:
            self.app.call_from_thread(self._log, f"✗ Error: {e}")

    def _confirm_remove(self, pkg_name: str) -> bool:
        """Uninstalling needs two presses within 5 s. The `r` key (and a stray click, with the
        first row selected by default) used to remove the highlighted package immediately."""
        now = time.monotonic()
        pending = self._pending_remove
        if pending and pending[0] == pkg_name and now - pending[1] <= 5:
            self._pending_remove = None
            return True
        self._pending_remove = (pkg_name, now)
        self._log(f"⚠ Press Remove again within 5 s to uninstall {pkg_name}")
        return False

    def action_install(self) -> None:
        table = self.query_one("#pkg-table", DataTable)
        if table.cursor_row >= 0 and table.cursor_row < len(self._filtered):
            self.install_package(self._filtered[table.cursor_row]['name'])
    
    def action_remove(self) -> None:
        table = self.query_one("#pkg-table", DataTable)
        if table.cursor_row >= 0 and table.cursor_row < len(self._filtered):
            name = self._filtered[table.cursor_row]['name']
            if self._confirm_remove(name):
                self.remove_package(name)
    
    def action_update(self) -> None:
        self.update_package_lists()
    
    def action_search(self) -> None:
        self.query_one("#search-input", Input).focus()
    
    def action_close(self) -> None:
        self.app.pop_screen()


def register_plugin():
    """Register the Package Manager app plugin."""
    from plugins.base import AppPlugin, AppMetadata
    
    metadata = AppMetadata(
        id="pkgmanager",
        name="Package Manager",
        description="Visual package manager for Termux",
        category="System",
        icon="\uf1b2",
        screen_class="plugins.apps.pkgmanager.PackageManagerScreen",
    )
    return AppPlugin(metadata)


PLUGIN = register_plugin()