"""
Process Manager App for Termux-TUI.
"""

from textual.app import ComposeResult
from utils.responsive import ResponsiveScreen
from textual.widgets import (
    Header, Footer, Button, Static, DataTable, Input, RichLog
)
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual import work
import subprocess
import json
import os
import signal
import time
from rich.text import Text


class ProcessManagerScreen(ResponsiveScreen):
    """Process manager screen."""
    
    CSS = """
    ProcessManagerScreen {
        background: $background;
    }
    
    #proc-table {
        height: 1fr;
        border: double $primary-darken-3;
        background: $panel;
    }
    
    #proc-table > .datatable--cursor {
        background: $primary 40%;
        color: $text;
        text-style: bold;
    }
    
    #search-input {
        width: 1fr;
        min-width: 8;
        margin: 0 0 0 1;
        background: $panel;
        color: #00ff41;
        border: tall $primary-darken-3;
    }
    
    #action-row {
        height: 5;
        padding: 1;
    }
    
    .action-btn {
        min-width: 0;
        
        margin: 0 1 0 0;
    }
    
    ProcessManagerScreen.layout-compact #action-row {
        layout: grid;
        grid-size: 2 2;
        grid-columns: 1fr 1fr;
        grid-rows: 3 3;
        height: 8;
    }
    ProcessManagerScreen.layout-compact .action-btn {
        width: 100%;
        height: 3;
        margin: 0;
    }
    ProcessManagerScreen.layout-compact #search-input {
        width: 100%;
        height: 3;
        margin: 0;
    }
    ProcessManagerScreen.layout-compact #proc-log {
        height: 8;
    }

    #proc-log {
        height: 12;
        border: double $primary-darken-3;
        background: $panel;
        color: #00ff41;
    }
    """
    
    BINDINGS = [
        ("r", "refresh", "Refresh"),
        ("k", "kill_process", "Kill Process"),
        ("s", "search", "Search"),
        ("escape", "close", "Close"),
    ]
    
    def __init__(self):
        super().__init__()
        self._processes = []
        self._filtered_processes = []
        self._search_term = ""
        self._pending_kill = None     # (pid, time) of the first Kill press
    
    def compose(self) -> ComposeResult:
        with Horizontal(classes="app-topbar"):
            yield Button("← Back", id="procman-back-btn", classes="app-back-btn")
            yield Static("◈ PROCESS MANAGER ◈", classes="app-topbar-title")
        with Vertical():
            with Horizontal(id="action-row"):
                yield Button("\uf021 Refresh", id="refresh-btn", classes="action-btn", variant="primary")
                yield Button("⛔ Kill", id="kill-btn", classes="action-btn", variant="error")
                yield Button("\uf0ea Details", id="details-btn", classes="action-btn")
                yield Input(placeholder="Search processes...", id="search-input")
            yield DataTable(id="proc-table", cursor_type="row")
            yield RichLog(id="proc-log", markup=True)
    
    def on_mount(self) -> None:
        table = self.query_one("#proc-table", DataTable)
        table.add_columns("PID", "USER", "CPU%", "MEM%", "COMMAND")
        table.zebra_stripes = True
        self.refresh_processes()
    
    @work(thread=True)
    def refresh_processes(self) -> None:
        """Refresh the process list."""
        try:
            # Use ps to get process list
            cmd = ["ps", "-eo", "pid,user,pcpu,pmem,comm,args", "--sort=-pcpu"]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)
            if r.returncode != 0:
                # toybox/busybox ps does not know --sort: retry without it (sorted below)
                r = subprocess.run(cmd[:-1], capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)

            if r.returncode != 0:
                self.app.call_from_thread(
                    self._log,
                    f"✗ ps exited with code {r.returncode}: {r.stderr.strip()[:200]}"
                )
                return

            lines = r.stdout.strip().split('\n')
            if len(lines) < 2:
                self.app.call_from_thread(self._log, "✗ ps returned no process rows")
                return
            
            processes = []
            skipped = 0
            for line in lines[1:]:  # Skip header
                parts = line.split(None, 5)
                if len(parts) < 5:
                    skipped += 1
                    continue
                try:
                    pid, user, cpu, mem, comm = parts[0], parts[1], parts[2], parts[3], parts[4]
                    args = parts[5] if len(parts) > 5 else ""
                    processes.append({
                        "pid": int(pid),
                        "user": user,
                        "cpu": float(cpu),
                        "mem": float(mem),
                        "comm": comm,
                        "args": args,
                        "display_cmd": f"{comm} {args}".strip()[:80]
                    })
                except (ValueError, IndexError):
                    # A line this ps flavor formatted differently than expected --
                    # skip just this row instead of losing the whole refresh.
                    skipped += 1
                    continue

            processes.sort(key=lambda p: p["cpu"], reverse=True)
            self._processes = processes
            self._apply_filter()
            self.app.call_from_thread(self._update_table)
            if skipped:
                self.app.call_from_thread(self._log, f"⚠ Skipped {skipped} unparsable row(s) from ps output")
            
        except Exception as e:
            self.app.call_from_thread(self._log, f"✗ Error: {e}")
    
    def _apply_filter(self) -> None:
        """Apply search filter."""
        if not self._search_term:
            self._filtered_processes = self._processes[:100]  # Limit to top 100
        else:
            term = self._search_term.lower()
            self._filtered_processes = [
                p for p in self._processes
                if term in str(p["pid"]) or term in p["comm"].lower() or term in p["args"].lower()
            ][:100]
    
    def _update_table(self) -> None:
        """Update the data table."""
        table = self.query_one("#proc-table", DataTable)
        table.clear()
        for proc in self._filtered_processes:
            # Text cells: a command line such as "find [/sdcard]" must not be parsed as markup
            table.add_row(
                Text(str(proc["pid"])),
                Text(proc["user"]),
                Text(f"{proc['cpu']:.1f}"),
                Text(f"{proc['mem']:.1f}"),
                Text(proc["display_cmd"]),
                key=str(proc["pid"])
            )
        self._log(f"Showing {len(self._filtered_processes)} processes")
    
    def _log(self, message: str) -> None:
        log = self.query_one("#proc-log", RichLog)
        log.write(Text(str(message)))
    
    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "search-input":
            self._search_term = event.value.strip()
            self._apply_filter()
            self._update_table()
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "procman-back-btn":
            self.action_close()
        elif bid == "refresh-btn":
            self.refresh_processes()
        elif bid == "kill-btn":
            self.action_kill_process()
        elif bid == "details-btn":
            self.action_show_details()
    
    def action_refresh(self) -> None:
        self.refresh_processes()
    
    def action_kill_process(self) -> None:
        table = self.query_one("#proc-table", DataTable)
        if not (0 <= table.cursor_row < len(self._filtered_processes)):
            return
        proc = self._filtered_processes[table.cursor_row]
        pid = proc["pid"]

        # SIGTERM to ourselves (or to the shell that owns this session) just looks like the app
        # crashing. The cursor starts on row 0 -- often exactly one of these.
        if pid in (os.getpid(), os.getppid()):
            self._log(f"✗ Refusing to kill PID {pid} ({proc['comm']}): that is this dashboard / its shell")
            return

        # Two presses within 5 s (the `k` key used to kill the highlighted row at once)
        now = time.monotonic()
        pending = self._pending_kill
        if not (pending and pending[0] == pid and now - pending[1] <= 5):
            self._pending_kill = (pid, now)
            self._log(f"⚠ Press Kill again within 5 s to send SIGTERM to PID {pid} ({proc['comm']})")
            return
        self._pending_kill = None

        try:
            os.kill(pid, signal.SIGTERM)
            self._log(f"✓ Sent SIGTERM to PID {pid} ({proc['comm']})")
            self.refresh_processes()
        except ProcessLookupError:
            self._log(f"✗ Process {pid} not found")
        except PermissionError:
            self._log(f"✗ Permission denied for PID {pid}")
        except Exception as e:
            self._log(f"✗ Error killing process: {e}")

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Enter on a row shows its details (this is what the Shortcuts screen documents)."""
        self.action_show_details()

    def action_show_details(self) -> None:
        table = self.query_one("#proc-table", DataTable)
        if table.cursor_row >= 0 and table.cursor_row < len(self._filtered_processes):
            proc = self._filtered_processes[table.cursor_row]
            self._log(f"\n--- Process Details ---")
            self._log(f"PID: {proc['pid']}")
            self._log(f"User: {proc['user']}")
            self._log(f"CPU: {proc['cpu']}%")
            self._log(f"MEM: {proc['mem']}%")
            self._log(f"Command: {proc['comm']}")
            self._log(f"Args: {proc['args']}")
            
            # Try to get more details from /proc
            try:
                with open(f"/proc/{proc['pid']}/status", 'r') as f:
                    status = f.read()
                self._log(f"\n--- /proc/{proc['pid']}/status ---")
                for line in status.split('\n')[:20]:
                    if line.strip():
                        self._log(f"  {line}")
            except OSError as e:
                self._log(f"  (/proc details unavailable: {e.strerror or e})")
    
    def action_search(self) -> None:
        self.query_one("#search-input", Input).focus()
    
    def action_close(self) -> None:
        self.app.pop_screen()


def register_plugin():
    """Register the Process Manager app plugin."""
    from plugins.base import AppPlugin, AppMetadata
    
    metadata = AppMetadata(
        id="procman",
        name="Process Manager",
        description="View and manage running processes",
        category="System",
        icon="⚙",
        screen_class="plugins.apps.procman.ProcessManagerScreen",
    )
    return AppPlugin(metadata)


PLUGIN = register_plugin()