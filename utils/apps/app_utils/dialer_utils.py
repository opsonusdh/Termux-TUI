import json
import re
import subprocess

def run_cmd(*args, timeout=10):
    try:
        r = subprocess.run(list(args), capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "[]"

def call_number(number):
    try:
        subprocess.run(['termux-telephony-call', number])
    except OSError:
        pass

def fetch_contacts():
    out = run_cmd('termux-contact-list', timeout=15)
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        return []
    # An error comes back as a JSON object/str; iterating that later raised AttributeError
    # (str has no .get) inside a button handler.
    return [c for c in data if isinstance(c, dict)] if isinstance(data, list) else []

def fetch_call_log(limit=20, offset=0):
    out = run_cmd('termux-call-log', '-l', str(limit), '-o', str(offset), timeout=10)
    try:
        logs = json.loads(out)
    except json.JSONDecodeError:
        return []
    if not isinstance(logs, list):
        return []
    return list(reversed([entry for entry in logs if isinstance(entry, dict)]))

def type_icon(t):
    t = t.upper()
    if t == "INCOMING":  return "↓"
    if t == "OUTGOING":  return "↑"
    if t == "MISSED":    return "×"
    return ""

def clean_number(n):
    return re.sub(r'[^\d+]', '', n)

def match_contacts(typed, contacts):
    if not typed:
        return []
    digits = re.sub(r'\D', '', typed)
    if not digits:
        return []
    matches = []
    for c in contacts:
        num = re.sub(r'\D', '', c.get('number', ''))
        if digits in num:
            matches.append(c)
        if len(matches) >= 5:
            break
    return matches

# CSS
DIALER_CSS="""
 DialerScreen {
	background: $background;
}

/* header */
#dial-header {
	height: 3;
	background: $panel;
	border-bottom: solid $primary-darken-3;
}

#dial-header-title {
	width: 1fr;
	color: #00ffff;
	content-align: center middle;
	text-style: bold;
}

#dial-back {
	width: 12;
	background: $panel;
	color: $text-muted;
	border: none;
}

#dial-back:hover {
	color: #00ffff;
}

/* tab bar */
#dial-tabs {
	height: 4;
	background: $panel;
	border-bottom: solid $primary-darken-3;
}

.dial-tab {
	width: 1fr;
	min-width: 0;
	background: $panel;
	color: $text-muted;
	border: none;
	height: 3;
}

.dial-tab.active {
	color: #00ffff;
	background: $panel;
	border-bottom: tall #00ffff;
}

.dial-tab:hover {
	color: #00ffff;
}

/* panels */
#panel-dialer {
	height: 1fr;
	display: block;
}

#panel-logs {
	height: 1fr;
	display: none;
}

#panel-contacts {
	height: 1fr;
	display: none;
}

/* dialer display */
#dial-display {
	height: 6;
	background: $panel;
	border-bottom: solid $primary-darken-3;
	padding: 0 2;
}

#dial-number {
	width: 1fr;
	color: #00ffff;
	content-align: left middle;
	height: 3;
}

#dial-suggestions {
	height: 2;
}

.dial-suggest {
	width: 1fr;
	min-width: 0;

	background: $panel;
	color: $text-muted;
	border: none;
	height: 2;
	margin: 0 1 0 0;
}

.dial-suggest:hover {
	color: #00ffff;
	background: $panel;
}

/* numpad */
#dial-pad {
	height: 1fr;
	align: center middle;
	background: $background;
}

#dial-grid-row {
	height: 1fr;
	width: 100%;
	align: center middle;
}

#dial-grid {
	display: block;
	grid-size: 3 4;
	grid-gutter: 0 1;
	width: 44;
	max-width: 100%;
	height: 1fr;
	min-height: 12;
	max-height: 20;
	padding: 0 1;
}

.dial-key {
	width: 100%;
	min-width: 0;
	height: 100%;

	background: $panel;
	color: #00ffff;
	border: tall $primary-darken-3;
	margin: 0;
}

.dial-key:hover {
	background: $panel;
	border: tall #00ffff;
}

#dial-call-row {
	height: 5;
	align: center middle;
}

#dial-call {
	width: 22;
	height: 4;
	background: $panel;
	color: #00ff41;
	border: tall #00ff41;
}

#dial-call:hover {
	background: #00ff41;
	color: #000000;
}

#dial-del {
	width: 10;
	height: 4;
	background: $panel;
	color: red;
	border: tall red;
	margin-left: 2;
}

#dial-del:hover {
	background: red;
	color: #000000;
}

DialerScreen.layout-narrow #dial-call {
	width: 16;
}
DialerScreen.layout-narrow #dial-del {
	width: 8;
	margin-left: 1;
}

DialerScreen.layout-short #dial-display {
	height: 5;
}
DialerScreen.layout-short #dial-number {
	height: 2;
}
DialerScreen.layout-short #dial-grid {
	min-height: 8;
	max-height: 12;
}
DialerScreen.layout-short #dial-call-row {
	height: 4;
}
DialerScreen.layout-short .dial-key {
	border: none;
	border-bottom: tall $primary-darken-3;
}
DialerScreen.layout-short .dial-key:hover {
	border: none;
	border-bottom: tall #00ffff;
}

DialerScreen.layout-short #dial-call {
	height: 3;
}
DialerScreen.layout-short #dial-del {
	height: 3;
}

/* logs */
#logs-scroll {
	height: 1fr;
	background: $panel;
}

.log-row {
	height: 6;
	border-bottom: solid $primary-darken-3;
	padding: 0 1;
}

.log-info {
	width: 1fr;
}

.log-name {
	color: #00ffff;
	height: 2;
	content-align: left middle;
}

.log-meta {
	color: $text-muted;
	height: 2;
	content-align: left middle;
}

.log-call-btn {
	width: 10;
	background: $panel;
	color: #00ff41;
	border: tall #00ff41;
	margin: 1 0;
}

.log-call-btn:hover {
	background: #00ff41;
	color: #000000;
}

.logs-load-more-btn {
	width: 100%;
	height: 3;
	background: $panel;
	color: $text-muted;
	border: tall $primary-darken-3;
}

.logs-load-more-btn:hover {
	color: #00ffff;
}

#logs-loading {
	color: $text-muted;
	text-align: center;
	content-align: center middle;
	height: 3;
}

/* contacts */
#contacts-search {
	background: $panel;
	color: #00ff41;
	border: tall $primary-darken-3;
}

#contacts-scroll {
	height: 1fr;
	background: $panel;
}

.contact-row {
	height: 6;
	border-bottom: solid $primary-darken-3;
	padding: 0 1;
}

.contact-info {
	width: 1fr;
}

.contact-name {
	color: #00ffff;
	height: 2;
	content-align: left middle;
}

.contact-num {
	color: $text-muted;
	height: 2;
	content-align: left middle;
}

.contact-call-btn {
	width: 10;
	background: $panel;
	color: #00ff41;
	border: tall #00ff41;
	margin: 1 0;
}

.contact-call-btn:hover {
	background: #00ff41;
	color: #000000;
}

#contacts-loading {
	color: $text-muted;
	text-align: center;
	content-align: center middle;
	height: 3;
}

/* themes */
DialerScreen.theme-dark {
	background: $panel;
}

DialerScreen.theme-dark #dial-header {
	background: $panel;
	border-bottom: solid $primary-darken-3;
}

DialerScreen.theme-dark #dial-back {
	background: $panel;
	color: #555570;
}

DialerScreen.theme-dark #dial-back:hover {
	color: #c9b8f0;
}

DialerScreen.theme-dark #dial-tabs {
	background: $panel;
	border-bottom: solid $primary-darken-3;
}

DialerScreen.theme-dark .dial-tab {
	background: $panel;
	color: #555570;
}

DialerScreen.theme-dark .dial-tab.active {
	color: #c9b8f0;
	background: $panel;
	border-bottom: tall #7c5cbf;
}

DialerScreen.theme-dark #dial-display {
	background: $panel;
	border-bottom: solid $primary-darken-3;
}

DialerScreen.theme-dark #dial-number {
	color: #c9b8f0;
}

DialerScreen.theme-dark .dial-suggest {
	background: $panel;
	color: #555570;
}

DialerScreen.theme-dark .dial-suggest:hover {
	color: #c9b8f0;
	background: $panel;
}

DialerScreen.theme-dark #dial-pad {
	background: $panel;
}

DialerScreen.theme-dark .dial-key {
	background: $panel;
	color: #c9b8f0;
	border: tall $primary-darken-3;
}

DialerScreen.theme-dark .dial-key:hover {
	background: $panel;
	border: tall #7c5cbf;
}

DialerScreen.theme-dark #dial-call {
	background: $panel;
	color: #7ec8e3;
	border: tall #5b8dd9;
}

DialerScreen.theme-dark #dial-call:hover {
	background: #5b8dd9;
	color: #000000;
}

DialerScreen.theme-dark #dial-del {
	background: $panel;
	color: #ff6666;
	border: tall #ff6666;
}

DialerScreen.theme-dark #dial-del:hover {
	background: #ff6666;
	color: #ffffff;
}

DialerScreen.theme-dark #logs-scroll {
	background: $panel;
}

DialerScreen.theme-dark .log-row {
	border-bottom: solid $primary-darken-3;
}

DialerScreen.theme-dark .log-name {
	color: #c9b8f0;
}

DialerScreen.theme-dark .log-meta {
	color: #555570;
}

DialerScreen.theme-dark .log-call-btn {
	background: $panel;
	color: #7ec8e3;
	border: tall #5b8dd9;
}

DialerScreen.theme-dark .log-call-btn:hover {
	background: #5b8dd9;
	color: #000000;
}

DialerScreen.theme-dark #contacts-search {
	background: $panel;
	color: #7ec8e3;
	border: tall $primary-darken-3;
}

DialerScreen.theme-dark #contacts-scroll {
	background: $panel;
}

DialerScreen.theme-dark .contact-row {
	border-bottom: solid $primary-darken-3;
}

DialerScreen.theme-dark .contact-name {
	color: #c9b8f0;
}

DialerScreen.theme-dark .contact-num {
	color: #555570;
}

DialerScreen.theme-dark .contact-call-btn {
	background: $panel;
	color: #7ec8e3;
	border: tall #5b8dd9;
}

DialerScreen.theme-dark .contact-call-btn:hover {
	background: #5b8dd9;
	color: #000000;
}

DialerScreen.theme-light {
	background: #f0f0f5;
}

DialerScreen.theme-light #dial-header {
	background: #e0e0ec;
	border-bottom: solid #ccccdd;
}

DialerScreen.theme-light #dial-back {
	background: #e8e8f5;
	color: #888899;
}

DialerScreen.theme-light #dial-back:hover {
	color: #1a1a99;
}

DialerScreen.theme-light #dial-tabs {
	background: #e0e0ec;
	border-bottom: solid #ccccdd;
}

DialerScreen.theme-light .dial-tab {
	background: #e8e8f5;
	color: #888899;
}

DialerScreen.theme-light .dial-tab.active {
	color: #1a1a99;
	background: #ffffff;
	border-bottom: tall #3366cc;
}

DialerScreen.theme-light #dial-display {
	background: #ffffff;
	border-bottom: solid #ccccdd;
}

DialerScreen.theme-light #dial-number {
	color: #1a1a99;
}

DialerScreen.theme-light .dial-suggest {
	background: #ffffff;
	color: #888899;
}

DialerScreen.theme-light .dial-suggest:hover {
	color: #1a1a99;
	background: #dde8ff;
}

DialerScreen.theme-light #dial-pad {
	background: #f0f0f5;
}

DialerScreen.theme-light .dial-key {
	background: #e8e8f5;
	color: #1a1a99;
	border: tall #ccccdd;
}

DialerScreen.theme-light .dial-key:hover {
	background: #dde8ff;
	border: tall #3366cc;
}

DialerScreen.theme-light #dial-call {
	background: #e8f5e8;
	color: #116622;
	border: tall #228833;
}

DialerScreen.theme-light #dial-call:hover {
	background: #228833;
	color: #ffffff;
}

DialerScreen.theme-light #dial-del {
	background: #ffcccc;
	color: #cc0000;
	border: tall #ff6666;
}

DialerScreen.theme-light #dial-del:hover {
	background: #ff6666;
	color: #ffffff;
}

DialerScreen.theme-light #logs-scroll {
	background: #fafafa;
}

DialerScreen.theme-light .log-row {
	border-bottom: solid #ccccdd;
}

DialerScreen.theme-light .log-name {
	color: #1a1a99;
}

DialerScreen.theme-light .log-meta {
	color: #888899;
}

DialerScreen.theme-light .log-call-btn {
	background: #e8f5e8;
	color: #116622;
	border: tall #228833;
}

DialerScreen.theme-light .log-call-btn:hover {
	background: #228833;
	color: #ffffff;
}

DialerScreen.theme-light #contacts-search {
	background: #ffffff;
	color: #116622;
	border: tall #ccccdd;
}

DialerScreen.theme-light #contacts-scroll {
	background: #fafafa;
}

DialerScreen.theme-light .contact-row {
	border-bottom: solid #ccccdd;
}

DialerScreen.theme-light .contact-name {
	color: #1a1a99;
}

DialerScreen.theme-light .contact-num {
	color: #888899;
}

DialerScreen.theme-light .contact-call-btn {
	background: #e8f5e8;
	color: #116622;
	border: tall #228833;
}

DialerScreen.theme-light .contact-call-btn:hover {
	background: #228833;
	color: #ffffff;
}

"""
