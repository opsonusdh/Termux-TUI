import os
import shutil
import subprocess

from utils import VERSION


def _make_splash(version): 
	inner_width=38 
	line=f"◈  TERMUX DASHBOARD  v{version}  ◈"
	padding=inner_width - len(line) 
	left=padding // 2
	right=padding - left 
	version_line=f"  ║{' ' * left}{line}{' ' * right}║"

	return ("\n\n"
		"  ╔══════════════════════════════════════╗\n"
		"  ║                                      ║\n"
		"  ║       ███                            ║\n"
		"  ║       ░░░███                         ║\n"
		"  ║         ░░░███                       ║\n"
		"  ║           ░░░███                     ║\n"
		"  ║            ███░                      ║\n"
		"  ║          ███░                        ║\n"
		"  ║        ███░        █████████         ║\n"
		"  ║        ░░░         ░░░░░░░░░         ║\n"
		"  ║                                      ║\n"
		f"{version_line}\n"
		"  ║     ◈   INITIALIZING SYSTEMS   ◈     ║\n"
		"  ║                                      ║\n"
		"  ╚══════════════════════════════════════╝\n"

	) 

SPLASH=_make_splash(VERSION)

FONT_DIR     = os.path.expanduser("~/.termux/")
FONT_PATH    = os.path.join(FONT_DIR, "font.ttf")
FONT_BAK     = os.path.join(FONT_DIR, "font.bak")
TUI_FONT     = os.path.join(os.path.dirname(__file__), "../termux-tui-font.bak")

def _reload_termux_settings():
    if shutil.which("termux-reload-settings"):
        subprocess.run(["termux-reload-settings"], capture_output=True)

def setup_font():
    os.makedirs(FONT_DIR, exist_ok=True)
    if not os.path.isfile(TUI_FONT):
        return False
    if os.path.isfile(FONT_PATH) and not os.path.isfile(FONT_BAK):
        shutil.copy2(FONT_PATH, FONT_BAK)
    shutil.copy2(TUI_FONT, FONT_PATH)
    _reload_termux_settings()
    return True

def restore_font():
    if os.path.isfile(FONT_PATH):
        os.remove(FONT_PATH)
    if os.path.isfile(FONT_BAK):
        shutil.move(FONT_BAK, FONT_PATH)
    _reload_termux_settings()

# CONSTANTS 
BASIC_COMMANDS= {
	'ls',
	'rm',
	'cd',
	'mv',
	'cp',
	'cat',
	'echo',
	'pwd',
	'clear',
	'exit',
	'mkdir',
	'touch',
	'grep',
	'find',
	'chmod',
	'ps',
	'kill',
	'top',
	'df',
	'du',
	'man',
	'which',
	'whoami',
	'history',
	'nano',
	'vi',
	'vim',
	'less',
	'more',
	'head',
	'tail',
	'sort',
	'uniq',
	'wc',
	'tar',
	'zip',
	'unzip',
	'python',
	'python3',
	'pip',
	'apt',
	'pkg',
	'bash',
	'sh',
	'env',
}

TOOLS=[ {
	"id": "apktool", "name":"APKTool", "desc":"Decompile & recompile Android APKs", "cat":"Reverse Eng",
		"steps":["pkg install wget -y",
			"wget https://raw.githubusercontent.com/iBotPeaches/Apktool/master/scripts/linux/apktool -O $PREFIX/bin/apktool",
			"wget https://bitbucket.org/iBotPeaches/apktool/downloads/apktool_2.9.3.jar -O $PREFIX/bin/apktool.jar",
			"chmod +x $PREFIX/bin/apktool"]
	}

	,
	{
	"id": "metasploit", "name":"Metasploit", "desc":"Full penetration testing framework", "cat":"Exploitation",
		"steps":["pkg install unstable-repo -y", "pkg install metasploit -y"]
	}

	,
	{
	"id": "termux-app-store", "name":"Termux-App-Store", "desc":"The first offline-first, source-based TUI package manager built natively for Termux.", "cat":"Package Manager",
		"steps":["pip install termux-app-store"]
	}

	,
	{
	"id": "nmap", "name":"Nmap", "desc":"Network scanner & port mapper", "cat":"Recon",
		"steps":["pkg install nmap -y"]
	}

	,
	{
	"id": "sqlmap", "name":"SQLMap", "desc":"Automatic SQL injection tool", "cat":"Exploitation",
		"steps":["pkg install sqlmap -y"]
	}

	,
	{
	"id": "hydra", "name":"Hydra", "desc":"Fast network login cracker", "cat":"Cracking",
		"steps":["pkg install hydra -y"]
	}

	,
	{
	"id": "john", "name":"John the Ripper", "desc":"Password hash cracker", "cat":"Cracking",
		"steps":["pkg install john -y"]
	}

	,
	{
	"id": "tshark", "name":"TShark", "desc":"Network packet analyzer", "cat":"Recon",
		"steps":["pkg install tshark -y"]
	}

	,
	{
	"id": "ytdlp", "name":"yt-dlp", "desc":"Download from YouTube & 1000+ sites", "cat":"Utilities",
		"steps":["pip install yt-dlp --break-system-packages"]
	}

	,
	{
	"id": "ffmpeg", "name":"FFmpeg", "desc":"Video & audio converter", "cat":"Utilities",
		"steps":["pkg install ffmpeg -y"]
	}

	,
	{
	"id": "nodejs", "name":"NodeJS", "desc":"JavaScript runtime", "cat":"Dev",
		"steps":["pkg install nodejs -y"]
	}

	,
	{
	"id": "golang", "name":"Golang", "desc":"Go programming language", "cat":"Dev",
		"steps":["pkg install golang -y"]
	}

	,
	{
	"id": "jadx", "name":"JADX", "desc":"Decompile APK to Java source", "cat":"Reverse Eng",
		"steps":["pkg install wget unzip -y",
		"wget https://github.com/skylot/jadx/releases/download/v1.5.0/jadx-1.5.0.zip -O /tmp/jadx.zip",
		"mkdir -p $HOME/jadx && unzip -o /tmp/jadx.zip -d $HOME/jadx",
		"chmod +x $HOME/jadx/bin/jadx",
		"ln -sf $HOME/jadx/bin/jadx $PREFIX/bin/jadx"]
	}

	,
	{
	"id": "aircrack", "name":"Aircrack-ng", "desc":"WiFi security auditing suite", "cat":"Wireless",
		"steps":["pkg install aircrack-ng -y"]
	}

	,
	{
	"id": "hashcat", "name":"Hashcat", "desc":"GPU-based hash cracker", "cat":"Cracking",
		"steps":["pkg install hashcat -y"]
	}

	,
	{
	"id": "scrcpy", "name":"Scrcpy", "desc":"Mirror & control Android via ADB", "cat":"Utilities",
		"steps":["pkg install scrcpy -y"]
	}

	,
	{
	"id": "openssh", "name":"OpenSSH", "desc":"SSH client & server", "cat":"Networking",
		"steps":["pkg install openssh -y"]
	}

	,
	{
	"id": "tor", "name":"Tor", "desc":"Anonymous network routing", "cat":"Networking",
		"steps":["pkg install tor -y"]
	}

	,
	{
	"id": "rust", "name":"Rust", "desc":"Systems programming language", "cat":"Dev",
		"steps":["pkg install rust -y"]
	}

	,
	{
	"id": "ruby", "name":"Ruby", "desc":"Dynamic scripting language", "cat":"Dev",
		"steps":["pkg install ruby -y"]
	}

	,
	{
	"id": "git", "name":"Git", "desc":"Version control system", "cat":"Dev",
		"steps":["pkg install git -y"]
	}

] 

CAT_STYLE= {
	# Plugin categories (plugins/tools/*.py) use the long names; the short ones are kept
	# for the legacy TOOLS list. Without the long names these tags fell back to plain white.
	"Reverse Engineering": "bold magenta",
	"Reverse Eng": "bold magenta",
	"Exploitation": "bold red",
	"Reconnaissance": "bold cyan",
	"Recon": "bold cyan",
	"Cracking": "bold yellow",
	"Utilities": "bold green",
	"Development": "bold bright_blue",
	"Dev": "bold bright_blue",
	# "orange" is not a Rich colour name; dark_orange is.
	"Wireless": "bold dark_orange",
	"Networking": "bold bright_cyan",
	"Package Manager": "bold green",
}

SYSTEM_CMDS=[
    # timeout=seconds per command; omit to use default (15s)
    {
        "id": "battery", "name": " Battery",
        "cmd": "termux-battery-status", "json": True, "timeout": 8
    },
    {
        "id": "wifi", "name": " WiFi Info",
        "cmd": "termux-wifi-connectioninfo", "json": True, "timeout": 10
    },
    {
        # GPS can take 60s+ to get a fix; network provider is instant
        "id": "location", "name": " Location",
        "cmd": "termux-location -p network -r once", "json": True, "timeout": 20
    },
    {
        "id": "device", "name": " Telephony",
        "cmd": "termux-telephony-deviceinfo", "json": True, "timeout": 8
    },
    {
        # trigger a fresh scan first (fire-and-forget), then read cached results
        "id": "wifiscan", "name": " WiFi Scan",
        "cmd": "termux-wifi-enable true; sleep 2; termux-wifi-scaninfo", "json": True, "timeout": 20
    },
    {
        "id": "camera", "name": " Camera",
        "cmd": "termux-camera-info", "json": True, "timeout": 8
    },
    {
        # -n 1 = one sample; -c cleans up the sensor listener properly
        "id": "sensor", "name": " Sensors",
        "cmd": "termux-sensor -a -n 1 -d 500", "json": True, "timeout": 15
    },
    {
        # primary: fast API; fallback: curl ipinfo in same shell
        "id": "ip", "name": " Public IP",
        "cmd": "curl -s --max-time 8 https://ipinfo.io || curl -s --max-time 8 ifconfig.me",
        "json": False, "timeout": 12
    },
    {
        # show both internal storage and sdcard if present
        "id": "storage", "name": " Storage",
        "cmd": "df -h /data /sdcard 2>/dev/null || df -h /data", "json": False, "timeout": 6
    },
    {
        "id": "uptime", "name": "⏱ Uptime",
        "cmd": "uptime && echo '' && free -h", "json": False, "timeout": 5
    },
    {
        # ps -A can be huge; show top CPU consumers instead
        "id": "procs", "name": "⚡ Processes",
        "cmd": "ps -eo pid,pcpu,pmem,comm --sort=-pcpu 2>/dev/null | head -20 || ps -A | head -20",
        "json": False, "timeout": 8
    },
    {
        # netstat not available in Termux by default; use ss or /proc/net
        "id": "netstat", "name": " Connections",
        "cmd": "ss -tn 2>/dev/null | head -20 || cat /proc/net/tcp6 2>/dev/null | awk 'NR>1{print $3}' | head -15",
        "json": False, "timeout": 8
    },
    {
        "id": "speedtest", "name": " Speedtest",
        "cmd": "speedtest-cli", "json": False, "special": "speedtest"
    },
    {
        "id": "notifications", "name": " Notifications",
        "cmd": "termux-notification-list", "json": True, "timeout": 8
    },
    {
        "id": "sms", "name": " SMS Inbox",
        "cmd": "termux-sms-list -l 10", "json": True, "timeout": 12
    },
] 

CONFIG_PATH = os.path.expanduser("~/.termux_tui_config.json")




# CSS 

CSS_SPLASH_SCREEN="""
 SplashScreen {
	align: center middle;
	background: $background;
}

#splash-art {
	color: #00ffff;
	text-align: center;
}

#splash-sub {
	color: #00ff41;
	text-align: center;
	margin-top: 1;
}

"""

CSS_MAIN="""
 Screen {
	background: $background;
}

/*  HOME  */
#info-row {
	height: 18;
}

#sys-info-box {
	width: 1fr;
	border: double cyan;
	align: center middle;
	background: $panel;
}

#sys-info-box.alert {
	border: double red;
}

#sys-info {
	text-align: center;
	color: #00ffff;
}

#weather {
	width: 1fr;
	border: double #00ff41;
	padding: 1;
	height: 100%;
	background: $panel;
	color: #00ff41;
}

#recent {
	height: 7;
	border: tall #1a1a2e;
	padding: 1;
	background: $panel;
}

.recent-btn {
	margin: 0 1;
	background: $panel;
	color: #00ffff;
	border: tall #00ffff;
}

.recent-btn:hover {
	background: #00ffff;
	color: #000000;
}

#action-row {
	height: 5;
}

#update-btn {
	width: 1fr;
	background: $panel;
	color: #00ff41;
	border: tall #00ff41;
}

#update-btn:hover {
	background: #00ff41;
	color: #000000;
}

#install-btn {
	width: 1fr;
	background: $panel;
	color: #00ffff;
	border: tall #00ffff;
}

#install-btn:hover {
	background: #00ffff;
	color: #000000;
}

#pkg-input {
	display: none;
}

#cmd-input {
	margin-top: 1;
	background: $panel;
	color: #00ff41;
	border: tall $primary-darken-3;
}

#log-view {
	border: double $primary-darken-3;
	background: $panel;
	color: #00ff41;
	height: 1fr;
}

/*  PACKAGES  */
#pkg-scroll {
	height: 1fr;
	background: $panel;
}

.tool-card {
	height: 7;
	border: solid $primary-darken-3;
	margin: 0 0 1 0;
	padding: 0 1;
	background: $panel;
}

.tool-card:hover {
	border: solid #00ffff;
	background: $boost;
}

.tool-info {
	width: 1fr;
}

.tool-name {
	color: #00ffff;
}

.tool-desc {
	color: $text-muted;
}

.install-btn {
	width: 14;
	background: $panel;
	color: #00ff41;
	border: tall #00ff41;
	margin: 1 0;
}

.install-btn:hover {
	background: #00ff41;
	color: #000000;
}

#pkg-log {
	height: 14;
	border: double $primary-darken-3;
	background: $panel;
}

/*  SYSTEM  */
#sys-scroll {
	height: 1fr;
}

.sys-row {
	height: 5;
}

.sys-btn {
	width: 1fr;
	margin: 0 1 1 0;
	background: $panel;
	color: #00ffff;
	border: tall $primary-darken-3;
}

.sys-btn:hover {
	background: #00ffff;
	color: #000000;
}

#sys-log {
	height: 1fr;
	border: double $primary-darken-3;
	background: $panel;
}


/*  GLOBAL  */
/* Textual 8 gives buttons a 16-cell minimum. The app's explicit narrow and
   fractional widths are intentional; without this reset they overflow phones. */
Button {
	min-width: 0;
}

Header {
	background: $panel;
	color: #00ffff;
}

Footer {
	background: $panel;
	color: $text-muted;
}

TabbedContent {
	background: $background;
}

Tab {
	color: #333366;
}

Tab.-active {
	color: #00ffff;
	background: $panel;
}

/* APPS */
#apps-grid {
	grid-size: 2;
	grid-columns: 1fr 1fr;
	grid-gutter: 1 2;
	padding: 2;
}

.apps {
	width: 100%;
	min-width: 0;
}

#app-music {
	background: $panel;
	color: #ff66cc;
	border: tall #ff66cc;
}

#app-music:hover {
	background: #ff66cc;
	color: #000000;
}

#app-files {
	background: $panel;
	color: #ffd700;
	border: tall #ffd700;
}

#app-files:hover {
	background: #ffd700;
	color: #000000;
}

#app-dialer {
	background: $panel;
	color: #00ff41;
	border: tall #00ff41;
}

#app-dialer:hover {
	background: #00ff41;
	color: #000000;
}

#app-ytmp3 {
	background: $panel;
	color: #ff0000;
	border: tall #ff0000;
}

#app-ytmp3:hover {
	background: #ff0000;
	color: #000000;
}

#app-github {
    background: $panel;
	color: #e0e0e0;
	border: tall #e0e0e0;
}

#app-github:hover {
	background: #e0e0e0;
	color: #000000;
}
#app-browser {
    background: $panel;
    color: #5b8dd9;
    border: tall #5b8dd9;
}
#app-browser:hover {
    background: #5b8dd9;
    color: #000000;
}
#app-orion {
    background: #000a1a;
    color: #00ffff;
    border: tall #00ffff;
}
#app-orion:hover {
    background: #00ffff;
    color: #000000;
}

#plugin-app-pkgmanager {
	background: $panel;
	color: #ff9500;
	border: tall #ff9500;
}
#plugin-app-pkgmanager:hover {
	background: #ff9500;
	color: #000000;
}

#plugin-app-procman {
	background: $panel;
	color: #a855f7;
	border: tall #a855f7;
}
#plugin-app-procman:hover {
	background: #a855f7;
	color: #000000;
}

#plugin-app-sysdashboard {
	background: $panel;
	color: #14b8a6;
	border: tall #14b8a6;
}
#plugin-app-sysdashboard:hover {
	background: #14b8a6;
	color: #000000;
}

#plugin-app-netscan {
	background: $panel;
	color: #6366f1;
	border: tall #6366f1;
}
#plugin-app-netscan:hover {
	background: #6366f1;
	color: #000000;
}

#plugin-app-logviewer {
	background: $panel;
	color: #eab308;
	border: tall #eab308;
}
#plugin-app-logviewer:hover {
	background: #eab308;
	color: #000000;
}

#plugin-app-configeditor {
	background: $panel;
	color: #84cc16;
	border: tall #84cc16;
}
#plugin-app-configeditor:hover {
	background: #84cc16;
	color: #000000;
}

#plugin-app-themecustomizer {
	background: $panel;
	color: #f43f5e;
	border: tall #f43f5e;
}
#plugin-app-themecustomizer:hover {
	background: #f43f5e;
	color: #000000;
}

#plugin-app-shortcuts {
	background: $panel;
	color: #a8a29e;
	border: tall #78716c;
}
#plugin-app-shortcuts:hover {
	background: #78716c;
	color: #000000;
}

#plugin-app-commandpalette {
	background: $panel;
	color: #d946ef;
	border: tall #d946ef;
}
#plugin-app-commandpalette:hover {
	background: #d946ef;
	color: #000000;
}

/* ── Shared top bar for plugin app screens (replaces Header()/Footer(),
   which overflow and get cut off on narrow phone-width terminals).
   Uses theme variables so it adapts to every registered theme
   automatically -- no .theme-xxx overrides needed here. ── */
.app-topbar {
	height: 3;
	dock: top;
	background: $panel;
	border-bottom: solid $primary;
	padding: 0 1;
}

.app-back-btn {
	width: auto;
	min-width: 10;
	background: $surface;
	color: $text;
	border: none;
}

.app-back-btn:hover {
	background: $primary;
	color: $text;
}

.app-topbar-title {
	width: 1fr;
	content-align: center middle;
	text-style: bold;
	color: $primary;
}

/* ── DARK theme ── */
.theme-dark Screen {
	background: $panel;
}

.theme-dark #sys-info-box {
	border: double #7c5cbf;
	background: $panel;
}

.theme-dark #sys-info {
	color: #c9b8f0;
}

.theme-dark #weather {
	border: double #5b8dd9;
	background: $panel;
	color: #7ec8e3;
}

.theme-dark #recent {
	border: tall $primary-darken-3;
	background: $panel;
}

.theme-dark .recent-btn {
	background: $panel;
	color: #c9b8f0;
	border: tall #7c5cbf;
}

.theme-dark .recent-btn:hover {
	background: #7c5cbf;
	color: #ffffff;
}

.theme-dark #update-btn {
	background: $panel;
	color: #7ec8e3;
	border: tall #5b8dd9;
}

.theme-dark #update-btn:hover {
	background: #5b8dd9;
	color: #ffffff;
}

.theme-dark #install-btn {
	background: $panel;
	color: #c9b8f0;
	border: tall #7c5cbf;
}

.theme-dark #install-btn:hover {
	background: #7c5cbf;
	color: #ffffff;
}

.theme-dark #cmd-input {
	background: $panel;
	color: #7ec8e3;
	border: tall $primary-darken-3;
}

.theme-dark #log-view {
	border: double $primary-darken-3;
	background: $panel;
	color: #7ec8e3;
}

.theme-dark #pkg-scroll {
	background: $panel;
}

.theme-dark .tool-card {
	border: solid $primary-darken-3;
	background: $panel;
}

.theme-dark .tool-card:hover {
	border: solid #7c5cbf;
	background: $panel;
}

.theme-dark .tool-name {
	color: #c9b8f0;
}

.theme-dark .tool-desc {
	color: #555570;
}

.theme-dark .install-btn {
	background: $panel;
	color: #7ec8e3;
	border: tall #5b8dd9;
}

.theme-dark .install-btn:hover {
	background: #5b8dd9;
	color: #ffffff;
}

.theme-dark #pkg-log {
	border: double $primary-darken-3;
	background: $panel;
}

.theme-dark .sys-btn {
	background: $panel;
	color: #c9b8f0;
	border: tall $primary-darken-3;
}

.theme-dark .sys-btn:hover {
	background: #7c5cbf;
	color: #ffffff;
}

.theme-dark #sys-log {
	border: double $primary-darken-3;
	background: $panel;
}

.theme-dark Header {
	background: $panel;
	color: #c9b8f0;
}

.theme-dark Footer {
	background: $panel;
	color: #444460;
}

.theme-dark TabbedContent {
	background: $panel;
}

.theme-dark Tab {
	color: #444460;
}

.theme-dark Tab.-active {
	color: #c9b8f0;
	background: $panel;
}

.theme-dark #app-music {
	background: $panel;
	color: #cc44aa;
	border: tall #cc44aa;
}
.theme-dark #app-music:hover {
	background: #cc44aa;
	color: #000000;
}

.theme-dark #app-files {
	background: $panel;
	color: #ccaa00;
	border: tall #ccaa00;
}
.theme-dark #app-files:hover {
	background: #ccaa00;
	color: #000000;
}

.theme-dark #app-dialer {
	background: $panel;
	color: #33aa55;
	border: tall #33aa55;
}
.theme-dark #app-dialer:hover {
	background: #33aa55;
	color: #000000;
}

.theme-dark #app-ytmp3 {
	background: $panel;
	color: #cc3333;
	border: tall #cc3333;
}
.theme-dark #app-ytmp3:hover {
	background: #cc3333;
	color: #000000;
}

.theme-dark #app-github {
	background: $panel;
	color: #9090b0;
	border: tall #9090b0;
}
.theme-dark #app-github:hover {
	background: #9090b0;
	color: #000000;
}

.theme-dark #app-browser {
	background: $panel;
	color: #5b8dd9;
	border: tall #5b8dd9;
}
.theme-dark #app-browser:hover {
	background: #5b8dd9;
	color: #000000;
}
.theme-dark #app-orion {
	background: #0d0d2e;
	color: #7ec8e3;
	border: tall #7ec8e3;
}
.theme-dark #app-orion:hover {
	background: #7ec8e3;
	color: #000000;
}


/* ── LIGHT theme ── */
.theme-light Screen {
	background: #f0f0f5;
}

.theme-light #sys-info-box {
	border: double #3366cc;
	background: #ffffff;
}

.theme-light #sys-info {
	color: #1a1a99;
}

.theme-light #weather {
	border: double #228833;
	background: #ffffff;
	color: #116622;
}

.theme-light #recent {
	border: tall #ccccdd;
	background: #ffffff;
}

.theme-light .recent-btn {
	background: #e8e8f5;
	color: #1a1a99;
	border: tall #3366cc;
}

.theme-light .recent-btn:hover {
	background: #3366cc;
	color: #ffffff;
}

.theme-light #update-btn {
	background: #e8f5e8;
	color: #116622;
	border: tall #228833;
}

.theme-light #update-btn:hover {
	background: #228833;
	color: #ffffff;
}

.theme-light #install-btn {
	background: #e8e8f5;
	color: #1a1a99;
	border: tall #3366cc;
}

.theme-light #install-btn:hover {
	background: #3366cc;
	color: #ffffff;
}

.theme-light #cmd-input {
	background: #ffffff;
	color: #116622;
	border: tall #ccccdd;
}

.theme-light #log-view {
	border: double #ccccdd;
	background: #fafafa;
	color: #116622;
}

.theme-light #pkg-scroll {
	background: #ffffff;
}

.theme-light .tool-card {
	border: solid #ccccdd;
	background: #ffffff;
}

.theme-light .tool-card:hover {
	border: solid #3366cc;
	background: #e8e8f5;
}

.theme-light .tool-name {
	color: #1a1a99;
}

.theme-light .tool-desc {
	color: #888899;
}

.theme-light .install-btn {
	background: #e8f5e8;
	color: #116622;
	border: tall #228833;
}

.theme-light .install-btn:hover {
	background: #228833;
	color: #ffffff;
}

.theme-light #pkg-log {
	border: double #ccccdd;
	background: #fafafa;
}

.theme-light .sys-btn {
	background: #e8e8f5;
	color: #1a1a99;
	border: tall #ccccdd;
}

.theme-light .sys-btn:hover {
	background: #3366cc;
	color: #ffffff;
}

.theme-light #sys-log {
	border: double #ccccdd;
	background: #fafafa;
}

.theme-light Header {
	background: #e0e0ec;
	color: #1a1a99;
}

.theme-light Footer {
	background: #e0e0ec;
	color: #8888aa;
}

.theme-light TabbedContent {
	background: #f0f0f5;
}

.theme-light Tab {
	color: #8888aa;
}

.theme-light Tab.-active {
	color: #1a1a99;
	background: #e0e0ec;
}

.theme-light #app-music {
	background: #d7b4e4;
	color: #ff66cc;
	border: tall #ff66cc;
}

.theme-light #app-music:hover {
	background: #ff66cc;
	color: #000000;
}

.theme-light #app-files {
	background: #f6e1a2;
	color: #b39800;
	border: tall #ffd700;
}

.theme-light #app-files:hover {
	background: #ffd700;
	color: #000000;
}

.theme-light #app-dialer {
	background: #99ff99;
	color: #00cc33;
	border: tall #00cc33;
}

.theme-light #app-dialer:hover {
	background: #00cc33;
	color: #000000;
}

.theme-light #app-ytmp3 {
	background: #ff9999;
	color: #ff0000;
	border: tall #ff0000;
}

.theme-light #app-ytmp3:hover {
	background: #ff0000;
	color: #000000;
}

.theme-light #app-github {
	background: hsl(0, 0%, 88%); 
	color: #333333; 
	border: tall #333333; 
}

.theme-light #app-github:hover {
	background: #666666; 
	color: #000000; 
}

.theme-light #app-browser {
	background: #b3d4f5;
	color: #1a66cc;
	border: tall #1a66cc;
}
.theme-light #app-browser:hover {
	background: #1a66cc;
	color: #ffffff;
}
.theme-light #app-orion {
	background: #b3eeee;
	color: #007777;
	border: tall #007777;
}
.theme-light #app-orion:hover {
	background: #007777;
	color: #ffffff;
}
"""
