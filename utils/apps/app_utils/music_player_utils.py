import json
import os
import subprocess

MUSIC_CONFIG_PATH = os.path.expanduser("~/.termux_tui_music_config.json")
DEFAULT_MUSIC_DIRS=[ 
	os.path.expanduser("~/storage/music"),
	os.path.expanduser("~/storage/audio")
] 
MUSIC_EXTENSIONS= {
	'.mp3',
	'.flac',
	'.wav',
	'.ogg',
	'.m4a',
	'.aac',
	'.opus'
}

def load_music_config():
    default = {
        "music_dirs": list(DEFAULT_MUSIC_DIRS),
        "music_mode": "sequential",
        "music_stop_on_close": False,
    }
    try:
        with open(MUSIC_CONFIG_PATH, encoding="utf-8") as f:
            data = json.load(f)
        return {**default, **data}
    except (json.JSONDecodeError, OSError):
        return default

def save_music_config(cfg):
    try:
        with open(MUSIC_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except OSError:
        pass
        
def scan_music(dirs):
    songs, seen = [], set()
    for d in dirs:
        try:
            with os.scandir(d) as it:
                for e in sorted(it, key=lambda x: x.name.lower()):
                    if e.is_file() and e.path not in seen and \
                       any(e.name.lower().endswith(x) for x in MUSIC_EXTENSIONS):
                        seen.add(e.path)
                        songs.append(e.path)
        except Exception:
            pass
    return songs


def mp_run_checked(*args):
    """Run a media-player command and report failures, including soft failures."""
    try:
        r = subprocess.run(['termux-media-player', *args],
                           capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)

    output = (r.stdout or "").strip()
    error = (r.stderr or "").strip()
    if r.returncode != 0:
        return False, output or error
    if output.startswith(("No previous track to resume!", "No track currently!")):
        return False, output
    return True, output


def mp_run(*args):
    """Return command output for callers that only need parsed text."""
    return mp_run_checked(*args)[1]


def mp_info():
    out = mp_run('info')
    result = {}
    for line in out.splitlines():
        if line.startswith("Status:"):
            result['status'] = line.split(":", 1)[1].strip().lower()
        elif line.startswith("Track:"):
            result['track'] = line.split(":", 1)[1].strip()
        elif line.startswith("Current Position:"):
            times = line.split(":", 1)[1].strip().split("/")
            if len(times) == 2:
                def to_sec(t):
                    p = t.strip().split(":")
                    return int(p[0]) * 60 + int(p[1]) if len(p) == 2 else 0
                result['position'] = to_sec(times[0])
                result['duration'] = to_sec(times[1])
    return result
    
MUSIC_PLAYER_SETTING_CSS="""
 MusicPlayerSettingsScreen {
	background: $panel;
}

#set-header {
	height: 3;
	background: $panel;
	border-bottom: solid $primary-darken-3;
}

#set-title {
	width: 1fr;
	color: #00ffff;
	content-align: center middle;
}

#set-close {
	width: 12;
	background: $panel;
	color: $text-muted;
	border: none;
}

#set-close:hover {
	color: #00ffff;
}

#set-scroll {
	height: 1fr;
	background: $panel;
	padding: 1;
}

.set-section {
	color: #00ffff;
	margin: 1 0 0 0;
	height: 2;
	content-align: left middle;
}

.set-row {
	height: 3;
	margin: 0 0 0 2;
}

.set-label {
	width: 1fr;
	color: #00ff41;
	content-align: left middle;
}

.set-dir-btn {
	width: 100%;
	background: $panel;
	color: #00ff41;
	border: solid $primary-darken-3;
	height: 3;
	margin: 0 0 1 0;
	content-align: left middle;
}

.set-dir-btn:hover {
	border: solid #00ff41;
}

#set-add-dir {
	width: 80%;
	background: $panel;
	color: #00ff41;
	border: tall #00ff41;
	margin: 1 0;
}

#set-delete-dir {
	width: 20%;
	background: $panel;
	color: red;
	border: tall red;
	margin: 1 0;
}

#set-delete-dir:hover {
	background: red;
	color: #000000;
}

.set-dir-btn.selected {
	border: solid red;
	color: red;
}

#set-dir-input {
	display: none;
	background: $panel;
	color: #00ff41;
	border: tall $primary-darken-3;
}

#set-mode-row {
	height: 4;
	align: center middle;
}

#add-or-delete {
	height: auto;
}

.mode-btn {
	width: 14;
	background: $panel;
	color: $text-muted;
	border: tall $primary-darken-3;
	margin: 0 1;
}

.mode-btn.active {
	background: $panel;
	color: #00ff41;
	border: tall #00ff41;
}

#set-stop-row {
	height: 3;
	margin: 1 0;
}

#set-stop-label {
	width: 1fr;
	color: #00ff41;
	content-align: left middle;
}


/* DARK theme */
MusicPlayerSettingsScreen.theme-dark {
	background: $panel;
}

MusicPlayerSettingsScreen.theme-dark #set-header {
	background: $panel;
	border-bottom: solid $primary-darken-3;
}

MusicPlayerSettingsScreen.theme-dark #set-title {
	color: #c9b8f0;
}

MusicPlayerSettingsScreen.theme-dark #set-close {
	background: $panel;
	color: #555570;
}

MusicPlayerSettingsScreen.theme-dark #set-close:hover {
	color: #c9b8f0;
}

MusicPlayerSettingsScreen.theme-dark #set-scroll {
	background: $panel;
}

MusicPlayerSettingsScreen.theme-dark .set-section {
	color: #c9b8f0;
}

MusicPlayerSettingsScreen.theme-dark .set-dir-btn {
	background: $panel;
	color: #7ec8e3;
	border: solid $primary-darken-3;
}

MusicPlayerSettingsScreen.theme-dark .set-dir-btn:hover {
	border: solid #7c5cbf;
}

MusicPlayerSettingsScreen.theme-dark .set-dir-btn.selected {
	border: solid red;
	color: red;
}

MusicPlayerSettingsScreen.theme-dark #set-add-dir {
	background: $panel;
	color: #7ec8e3;
	border: tall #5b8dd9;
}

MusicPlayerSettingsScreen.theme-dark #set-delete-dir {
	background: $panel;
	color: red;
	border: tall red;
}

MusicPlayerSettingsScreen.theme-dark #set-delete-dir:hover {
	background: red;
	color: #000000;
}

MusicPlayerSettingsScreen.theme-dark #set-dir-input {
	background: $panel;
	color: #7ec8e3;
	border: tall $primary-darken-3;
}

MusicPlayerSettingsScreen.theme-dark .mode-btn {
	background: $panel;
	color: #555570;
	border: tall $primary-darken-3;
}

MusicPlayerSettingsScreen.theme-dark .mode-btn.active {
	background: $panel;
	color: #7ec8e3;
	border: tall #5b8dd9;
}

MusicPlayerSettingsScreen.theme-dark #set-stop-label {
	color: #7ec8e3;
}


/* LIGHT theme */
MusicPlayerSettingsScreen.theme-light {
	background: #f0f0f5;
}

MusicPlayerSettingsScreen.theme-light #set-header {
	background: #e0e0ec;
	border-bottom: solid #ccccdd;
}

MusicPlayerSettingsScreen.theme-light #set-title {
	color: #1a1a99;
}

MusicPlayerSettingsScreen.theme-light #set-close {
	background: #e8e8f5;
	color: #888899;
}

MusicPlayerSettingsScreen.theme-light #set-close:hover {
	color: #1a1a99;
}

MusicPlayerSettingsScreen.theme-light #set-scroll {
	background: #f0f0f5;
}

MusicPlayerSettingsScreen.theme-light .set-section {
	color: #1a1a99;
}

MusicPlayerSettingsScreen.theme-light .set-dir-btn {
	background: #ffffff;
	color: #116622;
	border: solid #ccccdd;
}

MusicPlayerSettingsScreen.theme-light .set-dir-btn:hover {
	border: solid #228833;
}

MusicPlayerSettingsScreen.theme-light .set-dir-btn.selected {
	border: solid red;
	color: red;
}

MusicPlayerSettingsScreen.theme-light #set-add-dir {
	background: #e8f5e8;
	color: #116622;
	border: tall #228833;
}

MusicPlayerSettingsScreen.theme-light #set-delete-dir {
	background: #fff0f0;
	color: red;
	border: tall red;
}

MusicPlayerSettingsScreen.theme-light #set-delete-dir:hover {
	background: red;
	color: #ffffff;
}

MusicPlayerSettingsScreen.theme-light #set-dir-input {
	background: #ffffff;
	color: #116622;
	border: tall #ccccdd;
}

MusicPlayerSettingsScreen.theme-light .mode-btn {
	background: #e8e8f5;
	color: #888899;
	border: tall #ccccdd;
}

MusicPlayerSettingsScreen.theme-light .mode-btn.active {
	background: #e8f5e8;
	color: #116622;
	border: tall #228833;
}

MusicPlayerSettingsScreen.theme-light #set-stop-label {
	color: #116622;
}

MusicPlayerSettingsScreen.theme-light #set-stop-switch {
	background: #b3b3b3;
	border: tall #999999;
}

"""


MUSIC_PLAYER_CSS="""
 MusicPlayerScreen {
	background: $panel;
}

/* header bar */
#mp-header {
	height: 4;
	background: $panel;
	border-bottom: double $primary-darken-3;
	padding: 0 1;
}
#mp-header-title {
	width: 1fr;
	color: #00ffff;
	content-align: center middle;
	text-style: bold;
}

/* search bar */
#mp-searchbar {
	height: 4;
	background: $panel;
	border-bottom: solid $primary-darken-3;
	padding: 0 1;
}

#mp-search {
	width: 1fr;
	background: $panel;
	color: #00ff41;
	border: tall $primary-darken-3;
}

#mp-settings-btn {
	width: 7;
	height: 3;
	background: $panel;
	color: #00ffff;
	border: tall $primary-darken-3;
	margin-left: 1;
	padding: 0;
}

#mp-settings-btn:hover {
	background: $panel;
}

/* search results overlay */
#mp-results {
	display: none;
	height: 1fr;
	background: $panel;
	border: solid $primary-darken-3;
}

#mp-results.visible {
	display: block;
}

.mp-result {
	width: 100%;
	background: $panel;
	color: #00ff41;
	border: none;
	height: 1;
	margin: 0;
	padding: 0 2;
}

.mp-result:hover {
	background: $panel;
}

/* main player area */
#mp-main {
	height: 1fr;
	align: center middle;
	background: $panel;
}

#mp-track {
	text-align: center;
	color: #00ffff;
	width: 100%;
	height: 3;
	content-align: center middle;
}

#mp-status {
	text-align: center;
	color: #00ff41;
	width: 100%;
	height: 2;
	content-align: center middle;
}

#mp-progress-row {
	height: 2;
	width: 100%;
	align: center middle;
}

#mp-time-pos {
	width: 7;
	color: $text-muted;
	content-align: right middle;
}

#mp-bar {
	width: 1fr;
	color: #00ffff;
	content-align: center middle;
}

#mp-time-dur {
	width: 7;
	color: $text-muted;
	content-align: left middle;
}

#mp-controls {
	height: 5;
	width: 100%;
	align: center middle;
}

#mp-prev {
	width: 11;
	background: $panel;
	color: #00ffff;
	border: tall #00ffff;
	margin: 0 1;
}

#mp-playpause {
	width: 13;
	background: $panel;
	color: #00ff41;
	border: tall #00ff41;
	margin: 0 1;
}

#mp-next {
	width: 11;
	background: $panel;
	color: #00ffff;
	border: tall #00ffff;
	margin: 0 1;
}

/* bottom bar */
#mp-bottombar {
	height: 3;
	background: $panel;
	border-top: solid $primary-darken-3;
}

#mp-back {
	width: 1fr;
	background: $panel;
	color: $text-muted;
	border: none;
}

#mp-back:hover {
	color: #00ffff;
}

#mp-nowplaying-bar {
	width: 2fr;
	color: $text-muted;
	content-align: center middle;
}

/* DARK */
MusicPlayerScreen.theme-dark {
	background: $panel;
}

MusicPlayerScreen.theme-dark #mp-searchbar {
	background: $panel;
	border-bottom: solid $primary-darken-3;
}

MusicPlayerScreen.theme-dark #mp-search {
	background: $panel;
	color: #7ec8e3;
	border: tall $primary-darken-3;
}

MusicPlayerScreen.theme-dark #mp-settings-btn {
	background: $panel;
	color: #c9b8f0;
	border: tall $primary-darken-3;
}

MusicPlayerScreen.theme-dark #mp-settings-btn:hover {
	background: $panel;
}

MusicPlayerScreen.theme-dark #mp-results {
	background: $panel;
	border: solid $primary-darken-3;
}

MusicPlayerScreen.theme-dark .mp-result {
	background: $panel;
	color: #7ec8e3;
}

MusicPlayerScreen.theme-dark .mp-result:hover {
	background: $panel;
}

MusicPlayerScreen.theme-dark #mp-main {
	background: $panel;
}

MusicPlayerScreen.theme-dark #mp-track {
	color: #c9b8f0;
}

MusicPlayerScreen.theme-dark #mp-status {
	color: #7ec8e3;
}

MusicPlayerScreen.theme-dark #mp-time-pos {
	color: #555570;
}

MusicPlayerScreen.theme-dark #mp-bar {
	color: #7c5cbf;
}

MusicPlayerScreen.theme-dark #mp-time-dur {
	color: #555570;
}

MusicPlayerScreen.theme-dark #mp-prev {
	background: $panel;
	color: #c9b8f0;
	border: tall #7c5cbf;
}

MusicPlayerScreen.theme-dark #mp-playpause {
	background: $panel;
	color: #7ec8e3;
	border: tall #5b8dd9;
}

MusicPlayerScreen.theme-dark #mp-next {
	background: $panel;
	color: #c9b8f0;
	border: tall #7c5cbf;
}

MusicPlayerScreen.theme-dark #mp-bottombar {
	background: $panel;
	border-top: solid $primary-darken-3;
}

MusicPlayerScreen.theme-dark #mp-back {
	background: $panel;
	color: #555570;
}

MusicPlayerScreen.theme-dark #mp-back:hover {
	color: #c9b8f0;
}

MusicPlayerScreen.theme-dark #mp-nowplaying-bar {
	color: #555570;
}


/* LIGHT */
MusicPlayerScreen.theme-light {
	background: #f0f0f5;
}

MusicPlayerScreen.theme-light #mp-searchbar {
	background: #e0e0ec;
	border-bottom: solid #ccccdd;
}

MusicPlayerScreen.theme-light #mp-search {
	background: #ffffff;
	color: #116622;
	border: tall #ccccdd;
}

MusicPlayerScreen.theme-light #mp-settings-btn {
	background: #e8e8f5;
	color: #1a1a99;
	border: tall #ccccdd;
}

MusicPlayerScreen.theme-light #mp-settings-btn:hover {
	background: #dde8ff;
}

MusicPlayerScreen.theme-light #mp-results {
	background: #fafafa;
	border: solid #ccccdd;
}

MusicPlayerScreen.theme-light .mp-result {
	background: #fafafa;
	color: #116622;
}

MusicPlayerScreen.theme-light .mp-result:hover {
	background: #ddffd8;
}

MusicPlayerScreen.theme-light #mp-main {
	background: #f0f0f5;
}

MusicPlayerScreen.theme-light #mp-track {
	color: #1a1a99;
}

MusicPlayerScreen.theme-light #mp-status {
	color: #116622;
}

MusicPlayerScreen.theme-light #mp-time-pos {
	color: #888899;
}

MusicPlayerScreen.theme-light #mp-bar {
	color: #3366cc;
}

MusicPlayerScreen.theme-light #mp-time-dur {
	color: #888899;
}

MusicPlayerScreen.theme-light #mp-prev {
	background: #e8e8f5;
	color: #1a1a99;
	border: tall #3366cc;
}

MusicPlayerScreen.theme-light #mp-playpause {
	background: #e8f5e8;
	color: #116622;
	border: tall #228833;
}

MusicPlayerScreen.theme-light #mp-next {
	background: #e8e8f5;
	color: #1a1a99;
	border: tall #3366cc;
}

MusicPlayerScreen.theme-light #mp-bottombar {
	background: #e0e0ec;
	border-top: solid #ccccdd;
}

MusicPlayerScreen.theme-light #mp-back {
	background: #e8e8f5;
	color: #888899;
}

MusicPlayerScreen.theme-light #mp-back:hover {
	color: #1a1a99;
}

MusicPlayerScreen.theme-light #mp-nowplaying-bar {
	color: #888899;
}

"""
