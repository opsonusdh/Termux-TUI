# Changelog

All notable changes to Termux-TUI will be documented here.

---

## [3.1.1] - 2026-10-13 - Bug-fix round

Found by static analysis, by actually loading the plugin system, and by executing the screens' logic against stand-ins for Textual (`tests/run_tests.py`, 42 experiments; the previous code passed none of them). Full list and an on-device test checklist: `FIXES_AND_EXPERIMENTS.md`.

### Fixed
- **Tool installs were killed after 30 s** (new default step timeout), which also left dpkg half-configured; default is now 30 min and child processes no longer inherit the TUI's stdin.
- Clicking **INSTALL** / a system command started a worker from inside a worker thread (Textual cannot do that); both entry points are plain methods again. Same pattern removed from the Package Manager and YTmp3.
- **Ctrl+R** crashed (`update_metrics`/`load_details` only exist on the System Dashboard); it now refreshes weather, battery and every plugin-built tab.
- **Orion launcher** restored (module deleted, Apps-tab button and CSS dropped by the rewrite).
- **Command palette**: DuplicateIds on the 2nd keystroke, Up/Down crash on empty results, Enter did nothing, launching an app popped the app it had just opened, "Refresh" crashed, palette opened from the Apps tab was empty.
- **System Dashboard** crashed on open (`TabbedContent`/`TabPane` not imported); Network/Disks tabs always showed an error (`list.append` with 2 args); Export JSON exported `{}`.
- **Plugin loader**: `plugins/system/docker.py` was never loaded (module name collided with `plugins/tools/docker.py`).
- **Network Scanner**: `192.168.1.1-254` produced `192.168.1.1.254`; SYN scan duplicated rows; scan threads updated a closed screen; "auto" never worked when `ip route` is blocked (Android 11+).
- **Package Manager**: wrong `pkg search` parsing (arch shown as description, bogus rows), nothing ever "Installed", Upgradable filter always empty, stale status after install/remove, UI touched from worker threads, no guard against parallel/accidental operations.
- **Process Manager**: invisible selection, could SIGTERM the dashboard itself, Enter did nothing, no `ps --sort` fallback.
- **Log Viewer**: regex filters starting with `.`/`/`/`~` were treated as file paths; log lines were parsed as markup; directories; Go-to-line.
- **Config Editor**: unsupported highlight names (`sh`, `ini`, `text`...), auto-detect only worked for the first file, "Open any file", New File and Search were dead, Back discarded unsaved edits silently.
- **Theme Customizer**: preview ignored typed colours, "Save" never applied custom colours (now a real Textual theme), presets duplicated (and differed from) `utils/themes.py`, config clobbered by a stale copy in `set_theme`, unsafe file writes.
- Plugin on/off choices now persist; Tools/System/Apps tabs refresh when a plugin is toggled.
- Home tab: recent-command buttons re-ran the 18-character truncated label; shell commands that read stdin hung the UI; weather/system info were lost while another screen was on top.
- Thermal zones printed `42.50` for 42.050 °C; CPU info on ARM; Kubernetes with new kubectl; Helm install path.
- Emoji reintroduced by the rewrite replaced by the project's Nerd Font glyphs; category colours for the long category names; stale shortcut documentation (README + F1 screen); `textual>=0.86` (theme system) in requirements; splash version string.

---

## [3.1.0] - 2026-09-08 - Real Theme System

### Added
- `utils/themes.py`: all 8 themes (Jarvis, Dark, Light, Dracula, Nord, Solarized Dark, Gruvbox, Monokai) as real `textual.theme.Theme` objects, registered once at startup. Switching now sets `app.theme` natively instead of hand-toggling CSS classes, so any CSS written against `$primary`/`$background`/`$surface`/`$panel`/etc. re-colors automatically for all 8 -- new themes only need adding to this one file, not to every screen's CSS
- Migrated ~460 hardcoded colors across all 16 CSS-bearing files (`utils/constants.py`, all 6 original screens' `_utils.py` companion files, all 9 new plugin screens) to theme variables: structural backgrounds to `$background`/`$panel`, the common subtle borders to `$primary-darken-3`, muted/placeholder text to `$text-muted`, and hover highlights to `$boost`. Each app's distinct signature accent color (dialer's green, music player's pink, jarvis's cyan, etc.) is kept as a fixed hue on top of the adaptive background/border/text -- that's intentional per-app branding, not something a theme switch should erase
- Theme Customizer, the Ctrl+P command palette, and the in-app Command Palette now list and can genuinely switch to all 8 themes (previously only Jarvis/Dark/Light were wired up anywhere)
- The existing hand-written `.theme-dark`/`.theme-light` overrides are kept as-is on top of this for backward compatibility -- they still apply an extra layer of tuning for those two themes specifically, and are simply bypassed (harmlessly) for the other 6

---

## [3.0.0] - 2026-09-03 - Major Enhancement

### Added

**Plugin Architecture** *(new: `plugins/` directory)*
- Modular plugin system with base classes: `Plugin`, `ToolPlugin`, `AppPlugin`, `SystemCommandPlugin`
- `PluginManager` for loading, enabling/disabling, and managing plugins
- JSON and Python plugin definition formats
- Plugin configuration persistence
- Command providers for Tools, Apps, System Commands, Themes

**New Apps (6)** *(new: `plugins/apps/*.py`)*
- **Process Manager** - View, search, kill processes with details
- **Network Scanner** - Ping sweep, TCP port scan, SYN scan (nmap), export to JSON
- **Log Viewer** - Browse system logs with regex filtering, presets (errors, warnings, tail), export
- **Config Editor** - Edit config files with syntax highlighting (JSON, YAML, TOML, INI, Shell), validation, backup
- **System Dashboard** - Real-time metrics: CPU, Memory, Battery, Temperature, Storage, Network I/O, Load, Uptime with tabs for Processes, Network, Disks, Logs
- **Package Manager** - Visual pkg frontend: search, install, remove, upgrade, show info

**UI/UX Enhancements** *(new: `plugins/apps/themecustomizer.py`, `plugins/apps/shortcuts.py`, `plugins/apps/commandpalette.py`)*
- **Command Palette** (Ctrl+P) - Fuzzy search all commands, tools, apps, system commands, themes
- **Theme Customizer** (Ctrl+T) - 8 built-in themes + live color customization with preview
- **Shortcuts Reference** (F1) - Complete keyboard shortcuts organized by category
- **Global Hotkeys**: Ctrl+P (Palette), Ctrl+T (Theme), Ctrl+R (Refresh), Ctrl+Q (Quit), F1 (Help)

**New Tools (16)** *(new: `plugins/tools/*.py`)*
- **burpsuite** - Web app security testing
- **docker** - Container platform (rootless)
- **terraform** - Infrastructure as Code
- **kubectl** - Kubernetes CLI
- **helm** - Kubernetes package manager
- **ansible** - IT automation
- **lazydocker** - Docker TUI
- **btop** - Modern resource monitor
- **glow** - Markdown renderer
- **fzf** - Fuzzy finder
- **ripgrep** - Fast search
- **fd** - Fast find
- **bat** - Cat with syntax highlighting
- **eza** - Modern ls
- **delta** - Git diff pager
- **gh** - GitHub CLI
- **tldr** - Simplified man pages
- **httpie** - HTTP client

**New System Commands (9)** *(new: `plugins/system/*.py`)*
- **cpu** - CPU info and usage
- **gpu** - GPU info
- **netio** - Network I/O statistics
- **diskio** - Disk I/O statistics
- **thermal** - Thermal zones and temperatures
- **memdetail** - Detailed memory info
- **kernel** - Kernel version and config
- **docker** - Docker version and containers
- **kubernetes** - K8s cluster info

**Theme Presets (8 total)**
- Jarvis (default), Dark, Light, Dracula, Nord, Solarized Dark, Gruvbox, Monokai

### Changed

- **Main Application** (`main.py`) - Complete rewrite with plugin system, dynamic tab population, command providers
- **Tools Tab** - Now populated dynamically from plugins, organized by category
- **System Tab** - Now populated dynamically from plugins, grouped by category
- **Apps Tab** - Now includes both built-in and plugin apps
- **Plugins Tab** - New tab for managing plugin enable/disable state
- **Architecture** - Separated plugin definitions from core application logic

### Fixed

- Boolean values in system command plugins (true/false → True/False)
- ColorPicker import removed (not available in Textual 8.2.8)
- DataTree → Tree widget compatibility
- App failed to start: `populate_tools_tab`/`populate_system_tab`/`populate_apps_tab` used `yield` inside a plain method instead of `compose()`, so calling them from `on_mount()` silently did nothing (or raised `MountError` in an earlier version of the same code) and the Tools/System/Apps tabs never populated — rebuilt to construct each widget tree via constructor args and mount it in one call
- `plugins/manager.py` referenced `Callable` without importing it from `typing`, raising `NameError` on plugin load — harmless on Python 3.14 only because deferred annotation evaluation (PEP 649) never evaluates it, but a hard crash on earlier Python versions
- Duplicate "Dev" / "Development" tool categories merged into a single "Development" category
- Splash screen never dismissed, on any device: `_close_once`'s guard checked `hasattr(self, "_closed")`, but `_closed` is already a real attribute on every `Screen` (inherited from Textual's own `MessagePump`, used for its internal message loop) — so the guard returned immediately on the very first call, every time, and `pop_screen()` was never reached. Renamed the flag to `_splash_dismissed`; also added a 6s fallback timer and a try/finally around the diagnosis checks so the splash can't get stuck again for an unrelated reason either
- Plugins tab tree duplicated itself on every refresh (toggle a plugin, reload) because `populate_plugins_tab` never cleared the tree before rebuilding it — added `tree.clear()`
- Disabling a tool/app/system command from the Plugins tab made it vanish instead of showing as disabled, because `get_all_tools`/`get_all_apps`/`get_all_system_commands` only ever return enabled items — added an `include_disabled` option and used it for the management tree specifically (Tools/System/Apps tabs keep the old enabled-only behavior)
- Process Manager: one malformed `ps` output line (format varies across Termux/Android `ps` builds) could silently abort the whole refresh; now a bad line is skipped and logged instead, and a non-zero/empty `ps` result is reported instead of failing quietly
- `self.call_from_thread(...)` was called directly on `self` in Process Manager, Package Manager, System Dashboard, and Network Scanner, but `self` there is a `Screen` and only `App` has `call_from_thread` — every background-thread callback in those 4 files (~59 call sites) raised `AttributeError` and was silently dropped by the worker system. Fixed to `self.app.call_from_thread(...)` throughout. This was the root cause of the Process Manager and Package Manager crashes, and very likely of System Dashboard never updating (looked like lag) and Network Scanner never showing results (looked like it didn't work)
- `populate_tools_tab`/`populate_system_tab`/`populate_apps_tab` crashed with a duplicate-ID error on any refresh (Reload button, toggling a plugin), because `remove_children()` doesn't complete synchronously — new widgets got mounted with the same IDs as the not-yet-removed old ones. Made all three `async` and properly `await` both `remove_children()` and `mount()`; `on_mount`, `reload_plugins`, and `on_button_pressed` updated to await them
- Command Palette: `ListView.Highlighted`/`Selected` events don't have an `.index` attribute (that crashed on every keyboard navigation) — now reads `.index` from the `ListView` widget itself
- Command Palette: added tappable Run and Back buttons (previously Enter/Esc keyboard-only)
- Package Manager: added a Back button; Update Lists/Upgrade All buttons were silently no-oping when no package row was selected, because a guard meant only for Install/Remove/Info ran unconditionally for every button — narrowed it to just those three
- System Dashboard, Shortcuts, Log Viewer: added Back buttons (previously Esc-only)
- Theme Customizer: added a Back button. Root-caused "theme doesn't change" — only the Jarvis/Dark/Light presets have matching CSS (`.theme-dark`/`.theme-light` in `utils/constants.py`); the other 5 presets (Dracula, Nord, Solarized Dark, Gruvbox, Monokai) only ever updated the live-preview panel and wrote a CSS file nothing loads. It now says so explicitly instead of silently doing nothing after "saving"
- Log Viewer: the "System" category pointed at desktop-Linux paths (`/var/log/syslog`, `/var/log/messages`, `/var/log/auth.log`, `/var/log/kern.log`, `/var/log/dmesg`) that don't exist on Android — replaced with paths that actually exist under Termux's prefix (apt's own logs) plus `/proc/version`
- Config Editor: binary files (e.g. `~/.termux/font.ttf`) were opened in text mode with `errors='ignore'`, silently mangling them into garbage instead of failing — now detected up front and shown as a clear read-only notice instead
- System Dashboard: 8 of its `subprocess.run()` calls (`df`, `uname`, `ip addr`, `ip route`, `ss`, `mount`) had no timeout at all; combined with a 2s refresh interval, one hang meant worker threads piling up indefinitely. Added `timeout=5` to all of them
- Network Scanner: `#scan-config` had a fixed `height: 8`, but its own border + padding ate half of that, clipping the Ports field, Mode selector, and the Start Scan button entirely off-screen — this, not just the `call_from_thread` bug, was why scanning looked broken. Changed to `height: auto`
- Package Manager: loading the package list crashed with a `DataTable` duplicate-key error once two packages shared a name (Termux's repo has 100k+ packages) — the code keyed each row by package name, but nothing in the file actually looks rows up by key (selection is by `cursor_row`), so the key served no purpose and only added a crash risk. Removed it
- The 9 new plugin app screens (Package Manager, Process Manager, System Dashboard, Network Scanner, Log Viewer, Config Editor, Theme Customizer, Shortcuts, Command Palette) used Textual's stock `Header()`/`Footer()`, which overflowed and got visually cut off on narrow phone-width terminals, and had no per-app button color the way the original 7 apps (Music Player, File Browser, etc.) do. Replaced Header/Footer with the same custom "← Back ◈ Title ◈" bar the original apps use, and added distinct colors for each app's button on the Apps tab. Package Manager's and Log Viewer's toolbars were also overcrowded (5+ buttons/fields in one row, overflowing) — split into multiple rows; Shortcuts' 15+ category filter buttons now scroll horizontally instead of overflowing
- Added `.theme-dark`/`.theme-light` CSS for the new shared top bar. Full per-widget theme parity for the 9 new screens (the original apps each have 26–112 theme-specific rules) is a larger follow-up, not yet done

---

## [2.9.5] - Previous

### Added

**Orion integration** *(new: `utils/apps/orion.py`, `utils/apps/app_utils/orion_utils.py`)*
- `OrionScreen`: embedded terminal sub-screen approach — Termux-AI (`core/__main__.py`) is launched as a real subprocess with fully-piped stdin/stdout. The `RichLog` panel acts as the terminal screen; the input row sends keystrokes directly to the subprocess's stdin. No external terminal emulator is involved
- Subprocess is launched as `python -u __main__.py` with `cwd=CORE_DIR` (`~/Termux-AI/core/`) — necessary because `core/__main__.py` uses flat imports (`from interface import`, `from tools import *`) that only resolve when `core/` is on `sys.path`
- `OrionApiKeyScreen`: multi-provider tabbed API key setup — GOOGLE / NVIDIA / GROQ tabs, each with its own key list and input row. Keys saved to `api.keys` in JSON format `{"google": [...], "nvidia": [...], "groq": [...]}`
- `CONFIG_DIR` (`~/Termux-AI/config/`) added to `orion_utils.py` mirroring `Termux-AI/paths.py` — `API_KEYS_PATH` now points to `config/api.keys` following the updated Termux-AI structure. `orion_installed()` checks `config/` exists; `save_api_keys()` creates it
- Tool sidebar lists all 16 tools directly from `TOOLS_DESCRIPTION` in `core/tools.py` (run_code, save_memory, retrieve_memory, read_file, write_file, index_files, web_scrape, sleep_mode, intermediate_print, and all 6 WhatsApp tools) — each with a Nerd Font icon, wrapped in `ScrollableContainer` with `width: auto` for horizontal scrolling
- `_handle_output_line`: Rich markup tags (`[bold]`, `[/]`, etc.) emitted by the Orion renderer when stdout is a pipe are now parsed correctly — detected via `_RICH_TAG_RE` and written as plain strings to `RichLog(markup=True)` instead of being wrapped in `Text()` which treated them literally
- Status bar auto-resets to `● Ready` when the bare `YOU >` prompt is detected (signals Orion has finished responding and is waiting for input)
- `OrionInstallScreen`, `OrionApiKeyScreen`, `OrionLaunchScreen`, `OrionScreen`: full dark and light theme CSS added for every element in all four screens

**Browser — upgraded** *(changed: `utils/apps/browser.py` and `utils/apps/app_utils/browser_utils.py`)*
- `BrowshScreen` replaced by `BrowserScreen` supporting five text browsers: browsh → w3m → lynx → links → elinks, tried in priority order
- Auto-detects which browsers are installed on launch; tab strip shows available (green) vs missing (dim) — click to switch active browser
- Per-browser command arguments built without interpolating the URL into a shell string
- `BrowshScreen = BrowserScreen` alias retained for backward compatibility
- Full dark and light theme CSS added for tab strip, tabs, status bar, install hint, and back button

**App icon themes** *(changed: `utils/constants.py`)*
- Dark theme icons added for all apps
- Light theme icons added for Orion

### Changed

**Emoji to Nerd Font** *(changed: 12 files)*
- All graphic emoji (U+1F… codepoints) replaced with Nerd Font PUA glyphs across every Python file — these emoji render as boxes in Termux without a colour emoji font, while Nerd Font glyphs render correctly with any patched terminal font. Affected files: `main.py`, `utils/helpers.py`, `utils/constants.py`, `utils/apps/dialer.py`, `utils/apps/music_player.py`, `utils/apps/file_manager.py`, `utils/apps/ytmp3.py`, `utils/apps/github_repo_finder.py`, `utils/apps/orion.py`, and the three corresponding `app_utils/` files
- Plain Unicode symbols (`✗ ✓ ✕ ♫ ⚙ ⚠`) were left unchanged — they render correctly without Nerd Font

### Fixed

**`utils/apps/ytmp3.py`**
- `mp_info` was used without being imported, which broke playback status updates. Added the missing import from `music_player_utils`.

**`utils/apps/music_player.py`**
- `_play_idx()` called `self.app.call_from_thread(update_ui)` unconditionally — raises `RuntimeError: The call_from_thread method must run in a different thread` when invoked from the main thread via a button press. Fixed with a `try/except RuntimeError` fallback that calls `update_ui()` directly when already on the main thread

---

## [2.7.3]

### Added

- Files `__init__.py` in directory apps and app_utils - cause not error if user run termux-tui
- Another app called Github

### Changed

- `utils/__init__.py` - change input version for source of truth
- `utils/constants.py` - change import version to source of truth
- the file structure of source code is changed to make the code more distributed and easily readable.
- the current file structure is:
```
Termux-TUI
├── CHANGELOG.md
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── LICENSE.md
├── README.md
├── SECURITY.md
├── assets
├── __main__.py
├── main.py
├── requirements.txt
└── utils
    ├── __init__.py
    ├── apps
    │   ├── __init__.py
    │   ├── app_utils
    │   │   ├── __init__.py
    │   │   ├── dialer_utils.py
    │   │   ├── file_manager_utils.py
    │   │   ├── music_player_utils.py
    │   │   └── ytmp3_utils.py
    │   ├── dialer.py
    │   ├── file_manager.py
    │   ├── music_player.py
    │   └── ytmp3.py
    ├── constants.py
    └── helpers.py

```

### Fixed
- bug fixes in github repo finder

---

## [2.6.1]

### Fixed
- on main splash screen, clicking on any button skipped the diagnosis. Fixed that.

---

## [2.6.0]

### Fixed

**`main.py`**
- `SplashScreen.on_key` was commented out — pressing any key no longer failed to skip the splash screen
- Battery/temperature parsing in `tick_sysinfo` could raise `ValueError`/`IndexError` if the string format was unexpected — now wrapped in try/except
- `query_one("#sys-info-box")` was called directly inside a worker thread for `.add_class`/`.remove_class` — now properly routed through `call_from_thread` to prevent race condition crashes
- `run_sys_cmd` now reads a per-command `timeout` field instead of a hardcoded 15s flat timeout for all commands
- `run_sys_cmd` now shows stderr output when stdout is empty, and displays a helpful permissions hint when both are empty
- Timeout error message now includes the actual timeout value and a reason hint

**`utils/apps.py`**
- `_play_track` (YTmp3Screen) contained a broken leftover line `self.query_one(...).label.__class__` that called a class constructor with no effect and could raise a TypeError — removed
- `FileBrowserScreen`: `_file_entries`, `_nav_gen`, `_current_path`, `_config` were class-level variables — shared state between instances caused navigation corruption. Moved to `__init__`
- `DialerScreen`: `_typed`, `_contacts`, `_log_offset`, `_log_gen`, `_contact_gen`, `_active_tab`, `_config` were class-level variables — same shared-state bug. Moved to `__init__`
- `MusicPlayerScreen`: `_all_songs`, `_current_idx`, `_pos_sec`, `_dur_sec`, `_is_playing`, `_poll_counter`, `_nav_gen` were class-level variables. Moved to `__init__`
- `YTmp3Screen`: all state variables (`_queue`, `_search_results`, `_is_playing`, `_radio_queue`, etc.) were class-level — shared between instances. Moved to `__init__`
- `MusicPlayerScreen._play_idx` called `self.query_one(...).update()` directly, but `_play_idx` is also invoked from `_advance()` inside the `tick` worker thread — now wrapped in `call_from_thread` to prevent UI thread violations
- `MusicPlayerScreen` resume (play/pause button, `_pos_sec > 0` branch) used `mp_run('play')` which starts a new file instead of resuming — corrected to `mp_run('resume')`
- `YTmp3Screen` resume from paused state used `mp_run('play')` — corrected to `mp_run('resume')`
- `music_stop_on_close` default was `True` in the back-button handler but `False` in `helpers.py` and the Settings Switch — unified to `False` everywhere

**`utils/helpers.py`**
- `strip_ansi` regex only stripped color codes (`\x1b[...m`), missing cursor moves, clear-screen, and other escape sequences — causing garbled characters in weather output. Replaced with a complete ANSI escape sequence regex

**`utils/constants.py`**
- `DEFAULT_YT_DOWNLOAD_DIR` was set to `/YouTube` (root filesystem path, not writable in Termux) — corrected to `~/YouTube`
- `SYSTEM_CMDS` — per-command fixes for System tab hangs and errors:
  - **Location**: `-p gps` could wait 60+ seconds for a GPS fix — changed to `-p network -r once` for instant cell/WiFi location
  - **WiFi Scan**: reading stale cached data caused timeout — now triggers a fresh scan first (`termux-wifi-enable true; sleep 2`) before reading results
  - **Sensors**: `-n 1` could hang without proper cleanup — added `-d 500` delay flag
  - **Public IP**: `curl ifconfig.me` was slow and had no timeout flag — switched to `ipinfo.io` with `--max-time 8`, with `ifconfig.me` as fallback
  - **Storage**: only showed `/data` — now also includes `/sdcard` if present
  - **Processes**: `ps -A` dumped all processes unsorted — changed to sort by CPU usage and show top 20
  - **Connections**: `netstat` is not available in Termux by default — replaced with `ss` (from iproute2), with `/proc/net/tcp6` as fallback
  - All commands now have individual `timeout` values (5–20s) instead of the global 15s hardcoded in `run_sys_cmd`

---

## [2.5.2]

### Changed
- Visual Improvement: added a separator between the json output to make it better distinguishable

---

## [2.5.1]

### Fixed
- crash in dialer.

---

## [2.5.0]

### Added
- 4 apps in apps tab

### Fixed
- theme crash in various sub parts of the app
- sudden crashes are fixed
- real diagnosis and system initialisation in splash screen

### Changed
- app interface changed to `grid` from `horizontal`
- Termux-TUI logo


---

## [2.0.0]

### Added
- Splash screen on launch with animated intro
- Command Palette. press `Ctrl+P` to search and jump to any feature
- 3 main themes × 19 system themes = 57 total theme combinations
- `termux-app-store` added to Packages tab (offline-first TUI package manager)
- `fmt_size` helper for human-readable file sizes
- Speedtest now handled via dedicated `run_speedtest()` helper with 120s timeout and parsed KEY ▸ VALUE output
- `Package Manager` added as a new tool category with its own color style

### Fixed
- `fmt_size` import missing in `app.py` — caused Files tab to crash on load
- `#file-log` query error when invalid path is typed — now safely falls back to `#file-view-log`
- Speedtest was running through generic `subprocess.run` with 15s timeout instead of dedicated handler — always timed out
- `termux-app-store` category casing (`Package manager` → `Package Manager`) — category color now renders correctly

### Changed
- File browser now shows file type icons and sizes inline
- System tab commands now auto-parse JSON responses into KEY ▸ VALUE pairs

---

## [1.0.0] — Initial Release

### Added
- Home tab with live clock, battery, memory, weather, recent programs, and command input
- Packages tab with 20+ pre-configured security and dev tools
- System tab with 12 Termux API shortcuts
- Files tab with clickable directory browser and file viewer
- Jarvis-inspired color palette (cyan, matrix green, magenta)
- Single-file Python app powered by Textual