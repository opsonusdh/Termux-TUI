"""
Network Scanner App for Termux-TUI.
"""

from textual.app import ComposeResult
from utils.responsive import ResponsiveScreen
from textual.widgets import (
    Header, Footer, Button, Static, DataTable, Input, RichLog, Select
)
from textual.containers import Horizontal, Vertical
from textual import work
import subprocess
import socket
from rich.text import Text
import ipaddress
import re
import os
import threading
import time


def parse_ports(spec: str) -> list:
    """"22,80,1000-1010" -> sorted unique port list (raises ValueError when invalid)."""
    ports = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = (int(x) for x in part.split("-", 1))
            if lo > hi:
                lo, hi = hi, lo
            ports.extend(range(lo, hi + 1))
        else:
            ports.append(int(part))
    if not ports or any(p < 1 or p > 65535 for p in ports):
        raise ValueError("ports must be between 1 and 65535")
    return sorted(set(ports))


_RANGE_RE = re.compile(r"^(\d{1,3}\.\d{1,3}\.\d{1,3})\.(\d{1,3})-(?:\d{1,3}\.\d{1,3}\.\d{1,3}\.)?(\d{1,3})$")


def expand_targets(target: str) -> list:
    """Turn a target spec into a list of hosts.

    Supported: CIDR (192.168.1.0/24), last-octet range (192.168.1.1-254, exactly what the
    input's placeholder suggests), full range (192.168.1.1-192.168.1.254), a single
    IP or hostname. The last-octet form used to produce "192.168.1.1.254".
    """
    target = target.strip()
    if "/" in target:
        return [str(ip) for ip in ipaddress.IPv4Network(target, strict=False).hosts()]
    m = _RANGE_RE.match(target)
    if m:
        prefix, start, end = m.group(1), int(m.group(2)), int(m.group(3))
        if start > 255 or end > 255:
            raise ValueError("octets must be between 0 and 255")
        if start > end:
            start, end = end, start
        return [f"{prefix}.{i}" for i in range(start, end + 1)]
    return [target]   # single IP or hostname (hostnames may legitimately contain "-")


class NetworkScannerScreen(ResponsiveScreen):
    """Network scanner screen."""
    
    CSS = """
    NetworkScannerScreen {
        background: $background;
    }
    
    #scan-config {
        height: auto;
        border: double $primary-darken-3;
        padding: 1;
        background: $panel;
    }
    
    #results-table {
        height: 1fr;
        border: double $primary-darken-3;
        background: $panel;
    }
    
    #scan-log {
        height: 6;
        border: double $primary-darken-3;
        background: $panel;
        color: #00ff41;
    }
    
    .config-row {
        height: 3;
        margin: 0;
    }
    
    .config-label {
        width: 12;
        color: #00ffff;
    }

    .config-row Input, .config-row Select {
        width: 1fr;
        min-width: 0;
    }

    #action-row {
        height: 3;
    }

    #action-row Button {
        min-width: 0;
        
    }

    NetworkScannerScreen.layout-short #scan-config {
        padding: 0 1;
    }
    NetworkScannerScreen.layout-short #scan-log {
        height: 4;
    }
    """
    
    BINDINGS = [
        ("escape", "close", "Close"),
    ]
    
    def __init__(self):
        super().__init__()
        self._scanning = False
        self._results = []
    
    def compose(self) -> ComposeResult:
        with Horizontal(classes="app-topbar"):
            yield Button("← Back", id="netscan-back-btn", classes="app-back-btn")
            yield Static("◈ NETWORK SCANNER ◈", classes="app-topbar-title")
        with Vertical():
            with Vertical(id="scan-config"):
                with Horizontal(classes="config-row"):
                    yield Static("Target:", classes="config-label")
                    yield Input(placeholder="192.168.1.0/24 or 192.168.1.1-254", id="target-input", value="auto")
                with Horizontal(classes="config-row"):
                    yield Static("Ports:", classes="config-label")
                    yield Input(placeholder="22,80,443,8080 or 1-1000", id="ports-input", value="22,80,443,8080,3306,5432,6379,27017")
                with Horizontal(classes="config-row"):
                    yield Static("Mode:", classes="config-label")
                    yield Select([
                        ("Ping Sweep (fast)", "ping"),
                        ("Port Scan (TCP connect)", "tcp"),
                        ("Port Scan (SYN - needs root)", "syn"),
                    ], id="mode-select", value="ping")
                with Horizontal(id="action-row"):
                    yield Button("\uf002 Start Scan", id="scan-btn", variant="success")
                    yield Button("⏹ Stop", id="stop-btn", variant="error", disabled=True)
                    yield Button("\uf0c7 Export", id="export-btn", disabled=True)
            yield DataTable(id="results-table", cursor_type="row")
            yield RichLog(id="scan-log", markup=True)
    
    def on_mount(self) -> None:
        table = self.query_one("#results-table", DataTable)
        table.add_columns("IP", "Hostname", "Status", "Open Ports", "MAC Vendor")
        table.zebra_stripes = True
        self._log("Ready. Enter target network and click Start Scan.")
        self._detect_local_network()
    
    def _detect_local_network(self) -> None:
        """Auto-detect local network."""
        try:
            # Get default route interface
            r = subprocess.run(["ip", "route", "show", "default"], capture_output=True, text=True)
            if r.stdout:
                # Parse to get interface and gateway
                parts = r.stdout.split()
                if "dev" in parts:
                    idx = parts.index("dev")
                    iface = parts[idx + 1]
                    
                    # Get IP of that interface
                    r2 = subprocess.run(["ip", "addr", "show", iface], capture_output=True, text=True)
                    for line in r2.stdout.split('\n'):
                        if "inet " in line and not "127.0.0.1" in line:
                            parts = line.strip().split()
                            for p in parts:
                                if '/' in p and '.' in p:
                                    net = ipaddress.IPv4Network(p, strict=False)
                                    self.query_one("#target-input", Input).value = str(net)
                                    self._log(f"Auto-detected network: {net}")
                                    return
        except Exception:
            pass
        # Fallback: Android blocks `ip route` for apps. Asking the kernel which local address
        # would be used to reach the internet needs no permission and sends no packets.
        try:
            probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                probe.connect(("8.8.8.8", 80))
                local_ip = probe.getsockname()[0]
            finally:
                probe.close()
            net = ipaddress.IPv4Network(f"{local_ip}/24", strict=False)
            self.query_one("#target-input", Input).value = str(net)
            self._log(f"Auto-detected network: {net}")
        except Exception:
            self._log("Could not detect the local network - enter a target such as 192.168.1.0/24")

    def _log(self, message: str) -> None:
        log = self.query_one("#scan-log", RichLog)
        log.write(Text(message))
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "netscan-back-btn":
            self.action_close()
        elif bid == "scan-btn":
            self.start_scan()
        elif bid == "stop-btn":
            self.stop_scan()
        elif bid == "export-btn":
            self.export_results()
    
    def start_scan(self) -> None:
        if self._scanning:
            return
        
        target = self.query_one("#target-input", Input).value.strip()
        ports_str = self.query_one("#ports-input", Input).value.strip()
        mode = self.query_one("#mode-select", Select).value
        
        if not target or target == "auto":
            self._log("✗ Please enter a target network")
            return
        
        # Parse ports (not needed for a plain ping sweep)
        ports = []
        try:
            if ports_str or mode != "ping":
                ports = parse_ports(ports_str)
        except ValueError as e:
            self._log(f"✗ Invalid port specification: {e}")
            return

        # Parse target network
        try:
            ips = expand_targets(target)
        except Exception as e:
            self._log(f"✗ Invalid target: {e}")
            return

        if not ips:
            self._log("✗ That target contains no hosts")
            return

        if len(ips) > 256:
            self._log(f"⚠ Large scan ({len(ips)} IPs). This may take a while.")
        
        self._scanning = True
        self._results = []
        self.query_one("#scan-btn", Button).disabled = True
        self.query_one("#stop-btn", Button).disabled = False
        self.query_one("#export-btn", Button).disabled = True
        self.query_one("#results-table", DataTable).clear()
        
        self._log(f"Starting {mode} scan of {len(ips)} hosts...")
        self._scan_thread = threading.Thread(target=self._run_scan, args=(ips, ports, mode), daemon=True)
        self._scan_thread.start()
    
    def stop_scan(self) -> None:
        self._scanning = False
        self._log("⏹ Scan stopped by user")
        self.query_one("#scan-btn", Button).disabled = False
        self.query_one("#stop-btn", Button).disabled = True
        self.query_one("#export-btn", Button).disabled = len(self._results) == 0
    
    def _run_scan(self, ips: list, ports: list, mode: str) -> None:
        """Run the scan in a background thread."""
        if mode == "ping":
            self._ping_sweep(ips)
        elif mode == "tcp":
            self._tcp_scan(ips, ports)
        elif mode == "syn":
            self._syn_scan(ips, ports)
        
        self._ui(self._scan_complete)
    
    def _ping_sweep(self, ips: list) -> None:
        """Ping sweep - fast host discovery."""
        import concurrent.futures
        
        def ping_host(ip):
            try:
                r = subprocess.run(
                    ["ping", "-c", "1", "-W", "1", ip],
                    capture_output=True, timeout=2
                )
                return ip, r.returncode == 0
            except:
                return ip, False
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=50) as executor:
            futures = {executor.submit(ping_host, ip): ip for ip in ips}
            for future in concurrent.futures.as_completed(futures):
                if not self._scanning:
                    break
                ip, alive = future.result()
                if alive:
                    hostname = self._get_hostname(ip)
                    result = {
                        "ip": ip,
                        "hostname": hostname,
                        "status": "Up",
                        "ports": "",
                        "mac": ""
                    }
                    self._results.append(result)
                    self._ui(self._add_result, result)
    
    def _tcp_scan(self, ips: list, ports: list) -> None:
        """TCP connect scan."""
        import concurrent.futures
        
        def scan_host(ip):
            open_ports = []
            for port in ports:
                if not self._scanning:
                    break
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(0.5)
                    result = sock.connect_ex((ip, port))
                    sock.close()
                    if result == 0:
                        open_ports.append(port)
                except:
                    pass
            return ip, open_ports
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=30) as executor:
            futures = {executor.submit(scan_host, ip): ip for ip in ips}
            for future in concurrent.futures.as_completed(futures):
                if not self._scanning:
                    break
                ip, open_ports = future.result()
                if open_ports:
                    hostname = self._get_hostname(ip)
                    result = {
                        "ip": ip,
                        "hostname": hostname,
                        "status": "Up",
                        "ports": ", ".join(map(str, open_ports)),
                        "mac": ""
                    }
                    self._results.append(result)
                    self._ui(self._add_result, result)
    
    def _syn_scan(self, ips: list, ports: list) -> None:
        """SYN scan using nmap if available."""
        self._ui(self._log, "SYN scan requires nmap and root privileges")
        try:
            port_str = ",".join(map(str, ports))
            cmd = ["nmap", "-sS", "-p", port_str, "--open", "-oG", "-", *ips]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            # nmap -oG prints one "Host:" line for the status and another for the ports of
            # the SAME host; merge them by IP (they used to become two table rows) and strip
            # BOTH parentheses of the hostname (rstrip left a leading "(").
            hosts = {}
            for line in r.stdout.split("\n"):
                if not line.startswith("Host:"):
                    continue
                parts = line.split()
                if len(parts) < 2:
                    continue
                ip = parts[1]
                hostname = parts[2].strip("()") if len(parts) > 2 else ""
                entry = hosts.setdefault(ip, {"ip": ip, "hostname": "", "status": "Up", "ports": "", "mac": ""})
                if hostname:
                    entry["hostname"] = hostname
                open_ports = [p.split("/")[0] for p in parts if "/open/" in p]
                if open_ports:
                    entry["ports"] = ", ".join(open_ports)
            for result in hosts.values():
                self._results.append(result)
                self._ui(self._add_result, result)
        except FileNotFoundError:
            self._ui(self._log, "✗ nmap not installed. Install with: pkg install nmap")
        except Exception as e:
            self._ui(self._log, f"✗ SYN scan error: {e}")

    def _ui(self, fn, *args) -> None:
        """Run fn(*args) on the UI thread. Scan threads keep running after Back is pressed;
        updating a closed screen raised NoMatches inside the thread (traceback on the terminal)."""
        try:
            self.app.call_from_thread(fn, *args)
        except Exception:
            pass

    def _get_hostname(self, ip: str) -> str:
        """Get hostname for IP."""
        try:
            return socket.gethostbyaddr(ip)[0]
        except:
            return ""
    
    def _add_result(self, result: dict) -> None:
        table = self.query_one("#results-table", DataTable)
        table.add_row(
            result["ip"],
            result["hostname"] or "-",
            result["status"],
            result["ports"] or "-",
            result["mac"] or "-",
            key=result["ip"]
        )
    
    def _scan_complete(self) -> None:
        self._scanning = False
        self.query_one("#scan-btn", Button).disabled = False
        self.query_one("#stop-btn", Button).disabled = True
        self.query_one("#export-btn", Button).disabled = len(self._results) == 0
        self._log(f"\n✓ Scan complete. Found {len(self._results)} hosts.")
    
    def export_results(self) -> None:
        """Export results to JSON file."""
        import json
        from datetime import datetime
        filename = f"netscan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        try:
            with open(filename, 'w') as f:
                json.dump(self._results, f, indent=2)
            self._log(f"✓ Results exported to {os.path.abspath(filename)}")
        except Exception as e:
            self._log(f"✗ Export failed: {e}")
    
    def action_close(self) -> None:
        self._scanning = False   # let the scan threads wind down instead of updating a closed screen
        self.app.pop_screen()


def register_plugin():
    """Register the Network Scanner app plugin."""
    from plugins.base import AppPlugin, AppMetadata
    
    metadata = AppMetadata(
        id="netscan",
        name="Network Scanner",
        description="Scan networks for hosts and open ports",
        category="Network",
        icon="\uf012",
        screen_class="plugins.apps.netscan.NetworkScannerScreen",
    )
    return AppPlugin(metadata)


PLUGIN = register_plugin()