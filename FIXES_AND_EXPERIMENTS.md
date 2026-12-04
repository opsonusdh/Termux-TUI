# Termux-TUI - bug-fix round (3.1.1)

Everything in one place: what was wrong, what I changed, what I could verify here, and
**every experiment for you to run on the phone** (section 3). Report a failure as the
experiment id + what you saw, e.g. "L5: no warning, edits were lost".

## 1. How this was checked (and what could not be)

This sandbox had no network, so I could not install Textual and could not run the real
TUI. Instead:

- **Static analysis of all 98 files**: syntax, undefined names, `self.x` that is never
  defined, `query_one("#id")` with no such widget, CSS variables/braces.
- **Ran the plugin system for real** (it only needs the standard library): 39 tools,
  24 system commands, 9 apps; found a plugin that silently never loaded.
- **Executed the screens' own logic** with stand-ins for Textual/Rich
  (`tests/stubs.py`): `python tests/run_tests.py` = **42 experiments**.
  Your original upload passes **0 of 42**, the fixed code passes **42 of 42**.
  Real processes were used where possible (shell snippets, a real `kill`).
- Whole-project scans for bug *classes* (`tests/classscan.py`): original had 3 two-argument
  `list.append`, 5 workers started from inside workers, 7 UI calls from worker threads;
  now 0 / 0 / 0.

**Not verifiable here** (that is what section 3 is for): layout and colours, icons, real
`pkg`/Termux:API output, the Orion screen's behaviour, anything that depends on the
installed Textual version. Three fixes rest on my knowledge of Textual internals rather
than on running it (marked "(Textual)" below); they are harmless if I am wrong.

I also retracted one false alarm: `main.py` `tick_sysinfo` looks like it does
`.split("")`, but the separator is the invisible Nerd Font glyph U+F06D. It works, I
left it alone.

## 2. What was fixed

### Crashes / features that could never work
- **System Dashboard crashed on open**: `TabbedContent`/`TabPane` were never imported.
- **Ctrl+R crashed**: it called `update_metrics()`/`load_details()`, which only exist on
  the System Dashboard screen. Now refreshes weather, battery and every plugin tab.
- **Tool INSTALL / system command buttons**: the handler was itself a worker and started
  another worker from its thread (Textual) - now plain methods that start the one worker.
  Same pattern fixed in Package Manager (update/upgrade) and YTmp3 (prefetch fallback).
- **Orion launcher** was gone (file deleted, Apps-tab button, handler and CSS dropped).
  Restored from your git history (`utils/apps/orion.py`, unchanged).
- **Command palette**: crashed on the 2nd keystroke (same ListItem ids re-added while the
  old ones were still being removed) (Textual); Up/Down crashed with no results;
  **Enter in the search box did nothing**; launching an app popped the app it had just
  opened; "Refresh" crashed; the palette opened from the Apps tab was empty.
- **Plugin loader**: `plugins/system/docker.py` was never loaded - modules were named by
  file name only, so `tools/docker.py` shadowed it. Also its id clashed with the tool id
  (now `docker-info`).
- **Network/Disks tabs of the System Dashboard** always showed an error
  (`list.append(a, b)`), and **Export JSON exported `{}`**.
- **Config Editor**: highlight names TextArea does not know (`sh`, `ini`, `text`, `lua`...)
  raised errors (Textual); auto-detect only worked for the first file; "Open any file...",
  New File and Search did nothing.
- **Theme Customizer**: "Save Theme" said "applied" but never applied custom colours.

### Wrong results
- **Every tool install was killed after 30 s** (new default step timeout; the old code had
  none). That also left dpkg half-configured. Default is now 30 min, stdin is detached.
- **Network Scanner**: `192.168.1.1-254` (the box's own example) became `192.168.1.1.254`;
  SYN scan showed every host twice; "auto" never filled in when `ip route` is blocked
  (Android 11+) - now falls back to a socket probe; scan threads kept writing to a closed
  screen.
- **Package Manager**: `pkg search` has two lines per package, so the description column
  showed `aarch64` and descriptions containing `/` became fake packages; nothing was ever
  "Installed" (the `/stable,now` suffix broke the match); **Upgradable filter was always
  empty**; status did not change after install/remove; UI was touched from worker threads.
- **Log Viewer**: a regex filter starting with `.`, `/` or `~` (e.g. `.*error`) was treated
  as a file path; log lines were parsed as markup (`[/data/x]` raises, `[error]` vanishes).
- **Theme Customizer**: preview ignored typed colours; presets were a second, different
  copy of the themes (preview != result); Save wrote a `.css` nothing reads; the colour
  boxes showed Jarvis values under every theme; `set_theme` re-saved a stale config and
  erased `custom_colors`.
- **Home tab**: recent-command buttons re-ran the 18-character truncated label; a command
  that reads stdin (`python`, `cat`) hung the UI; weather/system info were lost while the
  splash or any other screen was on top.
- Thermal printed `42.50` for 42.050 C; CPU info was empty on ARM; Kubernetes command broke
  on new kubectl (`--short`); Helm install used `linux_arm64` (real folder: `linux-arm64`).
- Tool category tags were white for Development / Reconnaissance / Reverse Engineering.
- Docs: README and the F1 screen listed shortcuts that are not bound (`Ctrl+1-9`,
  Music Player keys, "Go to line (planned)"). `requirements.txt` allowed Textual 0.52 but the
  theme system needs 0.86. Splash showed v2.9.6 (changelog was at 3.1.0; now 3.1.1).

### Safety / data loss
- Process Manager could SIGTERM **the dashboard itself**; the selected row was invisible
  (same colour as the table); Kill and package Remove now need a second press within 5 s.
- Package Manager: only one pkg operation at a time (dpkg lock).
- Config Editor: Back / Reload / opening another file **silently discarded unsaved edits**
  - now needs a second action.
- Plugin on/off choices now persist across restarts and rebuild the tabs immediately.
- Export/theme file writes no longer crash on a read-only folder; exports show the full path.

### Consistency
- Emoji reintroduced by the rewrite are back to the Nerd Font glyphs you standardised on
  (Font Awesome codes, e.g. `U+F015` home). If an icon looks wrong tell me which one.
- Names/paths/descriptions that come from outside (history, file names like
  `song [live].mp3`, apt text) are shown as literal text, never parsed as markup.

## 3. Experiments for you (all of them)

Format: **id** do -> expect. `(was: ...)` = what the old code did.

### A. Start-up and global keys
- **A1** start the app -> splash closes by itself, Home tab appears, no traceback, icons are icons (not boxes).
- **A2** wait ~15 s on Home -> info box shows time/PWR/MEM; weather line leaves "Loading weather..." (was: could stay forever if the splash was still open).
- **A3** `Ctrl+R` -> Plugins-tab log says "All data refreshed" (was: crash).
- **A4** `F1` -> shortcut list; Tabs section has no Ctrl+1-9; `Esc` closes.
- **A5** `Ctrl+T` -> Theme Customizer opens. **A6** `Ctrl+P` -> palette opens. **A7** `Ctrl+Q` quits.

### B. Home tab
- **B1** tap a recent-command button with a long label (ends in ...) -> the FULL command runs (was: cut at 18 chars).
- **B2** command box: `python` + Enter -> returns immediately (was: hung and ate keys). Then `echo [/tmp] [bold]x` -> printed literally.
- **B3** tap Update -> runs `pkg update`, log streams, ends with "Done".
- **B4** package box: type a small package + tap Install -> streams, no cut-off.

### C. Tools tab
- **C1** category tags are coloured (Development blue, Reconnaissance cyan, Reverse Engineering magenta).
- **C2** tap INSTALL on **Nmap** -> `[1/1] $ pkg install ...` streams, then "Verifying installation", "installed" (was: crash or "timed out after 30 seconds").
- **C3** tap INSTALL on something big (APKTool/Ruby) and wait > 30 s -> keeps running.
- **C4** tap INSTALL twice quickly -> no crash.

### D. System tab (24 buttons now)
- **D1** "Docker" button exists -> shows docker output or "Docker not running" (was: missing).
- **D2** "CPU Info" -> Cores online + Hardware/CPU lines (was: only `processor` lines).
- **D3** "Thermal" -> `thermal_zone0 (cpu): 42.050C` style (3 decimals) or "Thermal info not available".
- **D4** "Kubernetes" -> "kubectl not installed ..." (or real output). **D5** "GPU Info", "Network I/O" -> text, no crash.
- **D6** a Termux:API one (Battery/WiFi) -> unchanged behaviour.

### E. Plugins tab
- **E1** tap a tool in the tree -> circle toggles; go to Tools tab -> it vanished/reappeared with no Reload (was: needed Reload).
- **E2** quit and restart -> the toggle persisted. **E3** Reload -> "Plugins reloaded". **E4** Config -> list with filled/empty circles.

### F. Apps tab
- **F1** "Orion" button is there; tap -> Orion screen (or a red notification if Termux-AI is missing; never a crash).
- **F2** open each plugin app once: System Dashboard, Process Manager, Network Scanner, Log Viewer, Config Editor, Package Manager, Theme Customizer, Shortcuts, Command Palette -> all open.

### G. System Dashboard
- **G1** opens without error (was: NameError). **G2** Network tab shows interfaces / routes / ports; Disks tab shows `df` + mounts (was: an error line).
- **G3** Export JSON -> message shows the full path; open the file: `metrics` has cpu/memory/battery/... (was: `{}`).

### H. Process Manager
- **H1** move with up/down -> the selected row is clearly highlighted.
- **H2** in another session run `sleep 300 &`; here select it, press Kill/`k` -> "Press Kill again within 5 s"; press again -> "Sent SIGTERM".
- **H3** select the dashboard's own python process or your shell, Kill -> "Refusing to kill ...".
- **H4** Enter on a row -> details appear. **H5** `s`, type `python`, Enter -> list filtered.

### I. Package Manager
- **I1** after loading: many rows say Installed; descriptions are real text, not `aarch64`; no fake rows named "Tools", "Library"...
- **I2** filter Installed / Not installed / **Upgradable** (run `pkg update` first) -> sensible, Upgradable no longer always empty.
- **I3** type `net` in the search box -> filters live. **I4** select a row, Info -> package details.
- **I5** install a tiny package (e.g. cowsay) -> row flips to Installed without Reload.
- **I6** Remove it -> warning; press Remove again within 5 s -> removed, row flips to Available. Press `r` once -> only a warning.
- **I7** tap Update twice quickly -> second says "Another package operation is still running".

### J. Network Scanner
- **J1** open -> Target is auto-filled with your /24 (message "Auto-detected network").
- **J2** target `192.168.1.1-254` (use your subnet), ping mode -> hosts found (was: scanned `192.168.1.1.254`).
- **J3** also try `192.168.1.10-192.168.1.20`, one IP, `192.168.1.0/24`, a hostname with `-`.
- **J4** ports `70000` -> "Invalid port specification". **J5** start a scan, press Back -> no stray text on screen.
- **J6** Export -> full path shown.

### K. Log Viewer
- **K1** open a log from the tree; lines with `[error]` or `[/path]` show literally; errors red.
- **K2** filter box: `.*error` + Enter -> filters (was: "File not found").
- **K3** Open File button (or "Add custom log file...") -> type a path + Enter -> loads; afterwards a regex filter works again.
- **K4** press `g`, type 50, Enter -> scrolls. **K5** pick a directory entry -> lists its files instead of an error.

### L. Config Editor
- **L1** open `~/.bashrc` -> loads, no error text in the status bar. **L2** then open a `.json` -> format follows the file (was: stuck).
- **L3** tree -> Custom Files -> "Open any file..." -> a box appears; type a path + Enter -> loads (missing files are created).
- **L4** New File button -> same box. **L5** edit text, press Back/`Esc` -> warning; again -> leaves. `Ctrl+S` saves and writes `.bak`.
- **L6** Search -> type a word + Enter repeatedly -> jumps match to match, wraps; empty Enter closes the box.
- **L7** break a `.json` and save with the dropdown on "auto" -> refused with "Invalid JSON".

### M. Theme Customizer
- **M1** switch to Nord first, then open -> colour boxes and preview show Nord (was: Jarvis values).
- **M2** tap a preset + Save Theme -> the whole app recolours; restart -> still applied.
- **M3** set primary to `#ff00ff` -> preview "Primary" turns magenta at once; type `[x` -> preview notes it is invalid, no crash; Save refuses.
- **M4** Save with a custom colour -> app recolours ("custom"); restart -> still custom; reopen -> your colours are in the boxes.
- **M5** Reset -> Jarvis, custom colours gone. **M6** Export -> path shown; Import -> type that path + Enter -> boxes filled.

### N. Command palette (Ctrl+P)
- **N1** type `ni`, then more letters fast -> list filters, no crash. **N2** type `zzzz` then up/down -> no crash.
- **N3** `dialer` + Enter -> Dialer opens (was: palette stayed). **N4** "Refresh" -> works. **N5** "Install: Nmap" -> jumps to Tools tab, notification, installs.
- **N6** `orion` + Enter -> Orion. **N7** open the palette from Apps tab's "Command Palette" button -> still lists commands. **N8** tap an entry with a finger -> it runs.

### O. Older screens I touched
- **O1** Dialer: deny the contacts permission -> "No contact found", no crash; Logs tab with fewer than 20 calls -> no "Load More".
- **O2** File Browser: a folder with `song [live].mp3` -> listed literally; open a text file (no timing glitch).

## 4. Noticed, not changed (your call)
- `utils/constants.py` still holds the old `TOOLS`/`SYSTEM_CMDS` lists and the three
  `create_*`/`fix_*` generator scripts (only used to generate plugins once).
- `main.py` still defines `ThemeCommand`/`ToolCommand`/`AppCommand`/`SystemCommandProvider`;
  Ctrl+P uses the custom palette screen, so they are unused.
- Unused leftovers: `fmt_speed`, `BASIC_COMMANDS` import in `main.py`, `#splash-sub` CSS.
- The GitHub finder keeps its country-flag emoji (they may show as letters on some terminals).
- Plugin screens' `_log()` helpers are called from the UI thread only; older screens
  (Music, YTmp3, Orion) already hand UI work to `call_from_thread` correctly.
