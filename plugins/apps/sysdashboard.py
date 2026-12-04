"""
System Dashboard App for Termux-TUI.
Comprehensive system overview with real-time metrics.
"""

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import (
    Header, Footer, Button, Static, RichLog, DataTable, ProgressBar,
    TabbedContent, TabPane,
)
from textual.containers import Horizontal, Vertical, Grid
from textual import work
import subprocess
import json
import os
import time
import threading


class SystemDashboardScreen(Screen):
    """System dashboard screen with real-time metrics."""
    
    CSS = """
    SystemDashboardScreen {
        background: $background;
    }
    
    #metrics-grid {
        grid-size: 2;
        grid-gutter: 1;
        padding: 1;
        height: 20;
    }
    
    .metric-card {
        border: double $primary-darken-3;
        background: $panel;
        padding: 1;
    }
    
    .metric-title {
        color: #00ffff;
        text-style: bold;
    }
    
    .metric-value {
        color: #00ff41;
        text-style: bold;
        text-align: center;
        margin: 1 0;
    }
    
    .metric-bar {
        height: 3;
    }
    
    #detail-tabs {
        height: 1fr;
    }
    
    #detail-content {
        height: 1fr;
        border: double $primary-darken-3;
        background: $panel;
    }
    
    #sys-log {
        height: 1fr;
        border: double $primary-darken-3;
        background: $panel;
        color: #00ff41;
    }
    """
    
    BINDINGS = [
        ("r", "refresh", "Refresh"),
        ("escape", "close", "Close"),
    ]
    
    def __init__(self):
        super().__init__()
        self._metrics = {}
        self._collecting = True
        self._metrics_lock = threading.Lock()
        self._details_lock = threading.Lock()
    
    def compose(self) -> ComposeResult:
        with Horizontal(classes="app-topbar"):
            yield Button("← Back", id="dash-back", classes="app-back-btn")
            yield Static("◈ SYSTEM DASHBOARD ◈", classes="app-topbar-title")
        with Vertical():
            with Grid(id="metrics-grid"):
                # CPU
                with Vertical(classes="metric-card"):
                    yield Static("\uf108 CPU", classes="metric-title")
                    yield Static("0%", id="cpu-value", classes="metric-value")
                    yield ProgressBar(id="cpu-bar", classes="metric-bar", show_eta=False)
                
                # Memory
                with Vertical(classes="metric-card"):
                    yield Static("\uf2db Memory", classes="metric-title")
                    yield Static("0/0 GB", id="mem-value", classes="metric-value")
                    yield ProgressBar(id="mem-bar", classes="metric-bar", show_eta=False)
                
                # Battery
                with Vertical(classes="metric-card"):
                    yield Static("\uf240 Battery", classes="metric-title")
                    yield Static("N/A", id="batt-value", classes="metric-value")
                    yield ProgressBar(id="batt-bar", classes="metric-bar", show_eta=False)
                
                # Temperature
                with Vertical(classes="metric-card"):
                    yield Static("\uf2c7 Temp", classes="metric-title")
                    yield Static("N/A", id="temp-value", classes="metric-value")
                    yield ProgressBar(id="temp-bar", classes="metric-bar", show_eta=False)
                
                # Storage
                with Vertical(classes="metric-card"):
                    yield Static("\uf0c7 Storage", classes="metric-title")
                    yield Static("0/0 GB", id="storage-value", classes="metric-value")
                    yield ProgressBar(id="storage-bar", classes="metric-bar", show_eta=False)
                
                # Network
                with Vertical(classes="metric-card"):
                    yield Static("\uf012 Network", classes="metric-title")
                    yield Static("↑0 ↓0 KB/s", id="net-value", classes="metric-value")
                    yield Static("", id="net-bar", classes="metric-bar")
                
                # Load
                with Vertical(classes="metric-card"):
                    yield Static("⚡ Load", classes="metric-title")
                    yield Static("0.00", id="load-value", classes="metric-value")
                    yield ProgressBar(id="load-bar", classes="metric-bar", show_eta=False)
                
                # Uptime
                with Vertical(classes="metric-card"):
                    yield Static("⏱ Uptime", classes="metric-title")
                    yield Static("0d 0h 0m", id="uptime-value", classes="metric-value")
                    yield Static("", id="uptime-bar", classes="metric-bar")
            
            with TabbedContent(id="detail-tabs"):
                with TabPane("\uf080 Overview", id="tab-overview"):
                    yield RichLog(id="overview-log", markup=True)
                with TabPane("⚙ Processes", id="tab-procs"):
                    yield DataTable(id="procs-table", cursor_type="row")
                with TabPane("\uf0ac Network", id="tab-net"):
                    yield RichLog(id="net-log", markup=True)
                with TabPane("\uf0c7 Disks", id="tab-disks"):
                    yield RichLog(id="disk-log", markup=True)
                with TabPane("\uf0ea Logs", id="tab-logs"):
                    yield RichLog(id="sys-log", markup=True)
            
            with Horizontal(id="action-row"):
                yield Button("\uf021 Refresh All", id="refresh-all", variant="primary")
                yield Button("\uf080 Export JSON", id="export-btn")
    
    def on_mount(self) -> None:
        # Setup process table
        table = self.query_one("#procs-table", DataTable)
        table.add_columns("PID", "User", "CPU%", "MEM%", "Command")
        table.zebra_stripes = True
        
        # A slow device/API must never cause overlapping collector workers.
        self.set_interval(5, self.update_metrics)
        self.update_metrics()
        self.load_details()
    
    @work(thread=True)
    def update_metrics(self) -> None:
        """Update metrics without ever overlapping an earlier refresh."""
        if not self._collecting or not self._metrics_lock.acquire(blocking=False):
            return
        try:
            # CPU
            cpu_percent = self._get_cpu_percent()
            self.app.call_from_thread(self._update_cpu, cpu_percent)

            # Memory
            mem_info = self._get_memory_info()
            self.app.call_from_thread(self._update_memory, mem_info)

            # Battery
            batt_info = self._get_battery_info()
            self.app.call_from_thread(self._update_battery, batt_info)

            # Temperature
            temp = self._get_temperature()
            self.app.call_from_thread(self._update_temperature, temp)

            # Storage
            storage = self._get_storage_info()
            self.app.call_from_thread(self._update_storage, storage)

            # Network
            net_speed = self._get_network_speed()
            self.app.call_from_thread(self._update_network, net_speed)

            # Load
            load = self._get_load_avg()
            self.app.call_from_thread(self._update_load, load)

            # Uptime
            uptime = self._get_uptime()
            self.app.call_from_thread(self._update_uptime, uptime)

        except Exception as e:
            self.app.call_from_thread(self._log_error, f"Metrics update error: {e}")
        finally:
            self._metrics_lock.release()

    @staticmethod
    def _run_command(args, timeout=3):
        """Run a local collector with bounded wait time and no interactive stdin."""
        return subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
    
    def _get_cpu_percent(self) -> float:
        """Get CPU usage percentage."""
        try:
            with open('/proc/stat', 'r') as f:
                line = f.readline()
            parts = line.split()
            if parts[0] == 'cpu':
                total = sum(int(x) for x in parts[1:])
                idle = int(parts[4])
                # We need previous values for delta
                if not hasattr(self, '_prev_cpu'):
                    self._prev_cpu = (total, idle)
                    return 0.0
                prev_total, prev_idle = self._prev_cpu
                self._prev_cpu = (total, idle)
                delta_total = total - prev_total
                delta_idle = idle - prev_idle
                if delta_total > 0:
                    return 100.0 * (1.0 - delta_idle / delta_total)
        except:
            pass
        return 0.0
    
    def _get_memory_info(self) -> dict:
        """Get memory information."""
        try:
            info = {}
            with open('/proc/meminfo', 'r') as f:
                for line in f:
                    parts = line.split()
                    if len(parts) >= 2:
                        info[parts[0].rstrip(':')] = int(parts[1])
            total = info.get('MemTotal', 0) / 1024 / 1024
            available = info.get('MemAvailable', 0) / 1024 / 1024
            used = total - available
            return {"total": total, "used": used, "percent": (used/total*100) if total > 0 else 0}
        except:
            return {"total": 0, "used": 0, "percent": 0}
    
    def _get_battery_info(self) -> dict:
        """Get battery information."""
        try:
            r = self._run_command(['termux-battery-status'])
            data = json.loads(r.stdout)
            return {
                "percentage": data.get('percentage', 0),
                "status": data.get('status', 'UNKNOWN'),
                "temperature": data.get('temperature', 0),
            }
        except:
            return {"percentage": 0, "status": "N/A", "temperature": 0}
    
    def _get_temperature(self) -> float:
        """Get CPU temperature."""
        try:
            # Try thermal zones
            max_temp = 0
            for zone in os.listdir('/sys/class/thermal'):
                if zone.startswith('thermal_zone'):
                    temp_path = f'/sys/class/thermal/{zone}/temp'
                    if os.path.exists(temp_path):
                        with open(temp_path, 'r') as f:
                            temp = int(f.read().strip()) / 1000
                            max_temp = max(max_temp, temp)
            return max_temp
        except:
            return 0
    
    def _get_storage_info(self) -> dict:
        """Get storage information."""
        try:
            r = self._run_command(['df', '-h', '/data'])
            lines = r.stdout.strip().split('\n')
            if len(lines) >= 2:
                parts = lines[1].split()
                return {
                    "total": parts[1],
                    "used": parts[2],
                    "available": parts[3],
                    "percent": parts[4].rstrip('%'),
                }
        except:
            pass
        return {"total": "0", "used": "0", "available": "0", "percent": "0"}
    
    def _get_network_speed(self) -> dict:
        """Get network speed."""
        try:
            with open('/proc/net/dev', 'r') as f:
                lines = f.readlines()
            rx_total = 0
            tx_total = 0
            for line in lines[2:]:
                parts = line.split()
                if len(parts) >= 10:
                    iface = parts[0].rstrip(':')
                    if iface not in ['lo', 'sit0', 'ip6tnl0']:
                        rx_total += int(parts[1])
                        tx_total += int(parts[9])
            
            if not hasattr(self, '_prev_net'):
                self._prev_net = (rx_total, tx_total, time.time())
                return {"rx": 0, "tx": 0}
            
            prev_rx, prev_tx, prev_time = self._prev_net
            now = time.time()
            dt = now - prev_time
            if dt > 0:
                rx_speed = (rx_total - prev_rx) / dt / 1024  # KB/s
                tx_speed = (tx_total - prev_tx) / dt / 1024
                self._prev_net = (rx_total, tx_total, now)
                return {"rx": rx_speed, "tx": tx_speed}
        except:
            pass
        return {"rx": 0, "tx": 0}
    
    def _get_load_avg(self) -> tuple:
        """Get load average."""
        try:
            with open('/proc/loadavg', 'r') as f:
                parts = f.read().split()
            return (float(parts[0]), float(parts[1]), float(parts[2]))
        except:
            return (0.0, 0.0, 0.0)
    
    def _get_uptime(self) -> str:
        """Get uptime string."""
        try:
            with open('/proc/uptime', 'r') as f:
                seconds = float(f.read().split()[0])
            days = int(seconds // 86400)
            hours = int((seconds % 86400) // 3600)
            minutes = int((seconds % 3600) // 60)
            return f"{days}d {hours}h {minutes}m"
        except:
            return "Unknown"
    
    def _update_cpu(self, percent: float) -> None:
        self._metrics["cpu_percent"] = round(percent, 1)
        self.query_one("#cpu-value", Static).update(f"{percent:.1f}%")
        bar = self.query_one("#cpu-bar", ProgressBar)
        bar.update(total=100, progress=percent)
    
    def _update_memory(self, info: dict) -> None:
        self._metrics["memory"] = dict(info)
        self.query_one("#mem-value", Static).update(f"{info['used']:.1f}/{info['total']:.1f} GB ({info['percent']:.0f}%)")
        bar = self.query_one("#mem-bar", ProgressBar)
        bar.update(total=100, progress=info['percent'])
    
    def _update_battery(self, info: dict) -> None:
        pct = info['percentage']
        status = info['status']
        temp = info['temperature']
        suffix = " ⚡" if status == "CHARGING" else ""
        self._metrics["battery"] = {"percentage": pct, "status": status, "temperature_c": temp}
        self.query_one("#batt-value", Static).update(f"{pct}%{suffix}  {temp}°C")
        bar = self.query_one("#batt-bar", ProgressBar)
        bar.update(total=100, progress=pct)
    
    def _update_temperature(self, temp: float) -> None:
        self._metrics["temperature_c"] = round(temp, 1)
        self.query_one("#temp-value", Static).update(f"{temp:.1f}°C")
        bar = self.query_one("#temp-bar", ProgressBar)
        bar.update(total=100, progress=min(temp, 100))
    
    def _update_storage(self, info: dict) -> None:
        self._metrics["storage"] = dict(info)
        self.query_one("#storage-value", Static).update(f"{info['used']}/{info['total']} ({info['percent']}%)")
        bar = self.query_one("#storage-bar", ProgressBar)
        bar.update(total=100, progress=float(info['percent']))
    
    def _update_network(self, speed: dict) -> None:
        self._metrics["network_kb_per_s"] = dict(speed)
        self.query_one("#net-value", Static).update(f"↑{speed['tx']:.0f} KB/s ↓{speed['rx']:.0f} KB/s")
    
    def _update_load(self, load: tuple) -> None:
        self._metrics["load_average"] = list(load)
        self.query_one("#load-value", Static).update(f"{load[0]:.2f} {load[1]:.2f} {load[2]:.2f}")
        # Use 1-min load as percentage of CPU cores
        try:
            cpu_count = os.cpu_count() or 1
            bar = self.query_one("#load-bar", ProgressBar)
            bar.update(total=cpu_count * 100, progress=load[0] * 100)
        except:
            pass
    
    def _update_uptime(self, uptime: str) -> None:
        self._metrics["uptime"] = uptime
        self.query_one("#uptime-value", Static).update(uptime)
    
    @work(thread=True)
    def load_details(self) -> None:
        """Load detail tabs sequentially instead of starting five command workers."""
        if not self._collecting or not self._details_lock.acquire(blocking=False):
            return
        try:
            for loader in (
                self.load_overview,
                self.load_processes,
                self.load_network,
                self.load_disks,
                self.load_logs,
            ):
                if not self._collecting:
                    break
                loader()
        finally:
            self._details_lock.release()
    
    def load_overview(self) -> None:
        """Load overview information."""
        try:
            overview = []
            overview.append("[bold cyan]System Overview[/bold cyan]")
            overview.append("─" * 40)
            
            # Kernel
            r = self._run_command(['uname', '-a'])
            overview.append(f"Kernel: {r.stdout.strip()}")
            
            # OS
            try:
                with open('/etc/os-release', 'r') as f:
                    for line in f:
                        if line.startswith('PRETTY_NAME='):
                            overview.append(f"OS: {line.split('=',1)[1].strip().strip('\"')}")
                            break
            except:
                overview.append("OS: Unknown")
            
            # Architecture
            r = self._run_command(['uname', '-m'])
            overview.append(f"Arch: {r.stdout.strip()}")
            
            # CPU cores
            overview.append(f"CPU Cores: {os.cpu_count()}")
            
            # Python version
            import sys
            overview.append(f"Python: {sys.version.split()[0]}")
            
            self.app.call_from_thread(self._update_overview, overview)
        except Exception as e:
            self.app.call_from_thread(self._log_error, f"Overview error: {e}")
    
    def _update_overview(self, lines: list) -> None:
        log = self.query_one("#overview-log", RichLog)
        log.clear()
        for line in lines:
            log.write(line)
    
    def load_processes(self) -> None:
        """Load process list."""
        try:
            r = self._run_command(
                ["ps", "-eo", "pid,user,pcpu,pmem,comm", "--sort=-pcpu"],
                timeout=4,
            )
            lines = r.stdout.strip().split('\n')
            processes = []
            for line in lines[1:21]:  # Top 20
                parts = line.split(None, 4)
                if len(parts) >= 5:
                    processes.append({
                        "pid": parts[0],
                        "user": parts[1],
                        "cpu": parts[2],
                        "mem": parts[3],
                        "comm": parts[4],
                    })
            self.app.call_from_thread(self._update_processes, processes)
        except Exception as e:
            self.app.call_from_thread(self._log_error, f"Processes error: {e}")
    
    def _update_processes(self, processes: list) -> None:
        table = self.query_one("#procs-table", DataTable)
        table.clear()
        for p in processes:
            table.add_row(p["pid"], p["user"], p["cpu"], p["mem"], p["comm"])
    
    def load_network(self) -> None:
        """Load network information."""
        try:
            lines = ["[bold cyan]Network Interfaces[/bold cyan]", "─" * 40]
            r = self._run_command(['ip', 'addr', 'show'])
            for line in r.stdout.split('\n'):
                if 'inet ' in line and '127.0.0.1' not in line:
                    lines.append(f"  {line.strip()}")
            
            lines.append("")
            lines.append("[bold cyan]Routing Table[/bold cyan]")
            lines.append("─" * 40)
            r = self._run_command(['ip', 'route'])
            for line in r.stdout.split('\n')[:10]:
                lines.append(f"  {line.strip()}")
            
            lines.append("")
            lines.append("[bold cyan]Listening Ports[/bold cyan]")
            lines.append("─" * 40)
            r = self._run_command(['ss', '-tln'])
            for line in r.stdout.split('\n')[:15]:
                lines.append(f"  {line.strip()}")
            
            self.app.call_from_thread(self._update_network_log, lines)
        except Exception as e:
            self.app.call_from_thread(self._log_error, f"Network error: {e}")
    
    def _update_network_log(self, lines: list) -> None:
        log = self.query_one("#net-log", RichLog)
        log.clear()
        for line in lines:
            log.write(line)
    
    def load_disks(self) -> None:
        """Load disk information."""
        try:
            lines = ["[bold cyan]Disk Usage[/bold cyan]", "─" * 40]
            r = self._run_command(['df', '-h'])
            for line in r.stdout.split('\n'):
                lines.append(f"  {line.strip()}")
            
            lines.append("")
            lines.append("[bold cyan]Mount Points[/bold cyan]")
            lines.append("─" * 40)
            r = self._run_command(['mount'])
            for line in r.stdout.split('\n')[:15]:
                lines.append(f"  {line.strip()}")
            
            self.app.call_from_thread(self._update_disk_log, lines)
        except Exception as e:
            self.app.call_from_thread(self._log_error, f"Disk error: {e}")
    
    def _update_disk_log(self, lines: list) -> None:
        log = self.query_one("#disk-log", RichLog)
        log.clear()
        for line in lines:
            log.write(line)
    
    def load_logs(self) -> None:
        """Load recent system logs."""
        try:
            lines = ["[bold cyan]Recent System Logs[/bold cyan]", "─" * 40]
            # Try dmesg
            r = self._run_command(['dmesg', '-T', '-l', 'err,warn'], timeout=4)
            for line in r.stdout.split('\n')[-20:]:
                if line.strip():
                    if 'error' in line.lower() or 'fail' in line.lower():
                        lines.append(f"[red]{line}[/red]")
                    else:
                        lines.append(f"[yellow]{line}[/yellow]")
            
            self.app.call_from_thread(self._update_sys_log, lines)
        except Exception as e:
            self.app.call_from_thread(self._log_error, f"Logs error: {e}")
    
    def _update_sys_log(self, lines: list) -> None:
        log = self.query_one("#sys-log", RichLog)
        log.clear()
        for line in lines:
            log.write(line)
    
    def _log_error(self, msg: str) -> None:
        log = self.query_one("#sys-log", RichLog)
        log.write(f"[red]✗ {msg}[/red]")
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "dash-back":
            self.action_close()
        elif event.button.id == "refresh-all":
            self.update_metrics()
            self.load_details()
        elif event.button.id == "export-btn":
            self.export_json()
    
    def export_json(self) -> None:
        """Export metrics as JSON."""
        import json
        from datetime import datetime
        data = {
            "timestamp": datetime.now().isoformat(),
            "metrics": self._metrics,
        }
        filename = f"system_dashboard_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        try:
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2)
            self._log_error(f"✓ Exported to {os.path.abspath(filename)}")
        except Exception as e:
            self._log_error(f"✗ Export failed: {e}")
    
    def action_refresh(self) -> None:
        self.update_metrics()
        self.load_details()
    
    def action_close(self) -> None:
        self._collecting = False
        self.app.pop_screen()

    def on_unmount(self) -> None:
        self._collecting = False


def register_plugin():
    """Register the System Dashboard app plugin."""
    from plugins.base import AppPlugin, AppMetadata
    
    metadata = AppMetadata(
        id="sysdashboard",
        name="System Dashboard",
        description="Real-time system monitoring dashboard",
        category="System",
        icon="\uf080",
        screen_class="plugins.apps.sysdashboard.SystemDashboardScreen",
    )
    return AppPlugin(metadata)


PLUGIN = register_plugin()