import shutil

BROWSERS = [
    ("browsh",  "browsh",       "pkg install browsh"),
    ("w3m",     "w3m",          "pkg install w3m"),
    ("lynx",    "lynx",         "pkg install lynx"),
    ("links",   "links",        "pkg install links"),
    ("elinks",  "elinks",       "pkg install elinks"),
]

def _which(cmd):
    return shutil.which(cmd) is not None

def _detect_browser():
    for cmd, name, _ in BROWSERS:
        if _which(cmd):
            return cmd, name
    return None, None

BROWSER_CSS = """
BrowserScreen {
	background: $panel;
	align: center middle;
}

#br-box {
	width: 1fr;
	height: 1fr;
	border: double #00ffff;
	background: $panel;
	padding: 2;
}

#br-title {
	color: #00ffff;
	text-align: center;
	height: 3;
	content-align: center middle;
}

#br-desc {
	color: $text-muted;
	text-align: center;
	height: 2;
	content-align: center middle;
}

/* Browser selector strip */
#br-tab-strip {
	height: 4;
	border-bottom: solid $primary-darken-3;
	margin-bottom: 1;
}

.br-tab {
	width: 1fr;
	min-width: 0;

	height: 3;
	background: $panel;
	color: $text-muted;
	border: none;
}

.br-tab.available {
	color: #00aa55;
}

.br-tab.active {
	background: $panel;
	color: #00ff41;
	border-bottom: tall #00ff41;
}

.br-tab.unavailable {
	color: #222233;
}

.br-tab:hover {
	color: #00ffff;
}

BrowserScreen.layout-compact #br-tab-strip {
	height: 5;
}
BrowserScreen.layout-compact .br-tab {
	width: auto;
	min-width: 8;
}
BrowserScreen.layout-short #br-box {
	padding: 1;
}
BrowserScreen.layout-short #br-title {
	height: 2;
}
BrowserScreen.layout-short #br-status,
BrowserScreen.layout-short #br-install-hint {
	height: 1;
}

/* URL row */
#br-url-row {
	height: 4;
}

#br-url {
	width: 1fr;
	background: $panel;
	color: #00ff41;
	border: tall $primary-darken-3;
}

#br-go {
	width: 10;
	background: $panel;
	color: #00ff41;
	border: tall #00ff41;
	margin-left: 1;
}

#br-go:hover {
	background: #00ff41;
	color: #000000;
}

#br-go:disabled {
	background: $panel;
	color: #333333;
	border: tall #222222;
}

#br-status {
	color: $text-muted;
	height: 2;
	content-align: center middle;
}

#br-install-hint {
	color: #664400;
	height: 2;
	content-align: center middle;
}

#br-back {
	width: 20;
	background: $panel;
	color: $text-muted;
	border: tall $primary-darken-3;
	margin-top: 1;
}

#br-back:hover {
	color: #00ffff;
}

/* Themes */
BrowserScreen.theme-dark {
	background: $panel;
}

BrowserScreen.theme-dark #br-box {
	background: $panel;
	border: double #7c5cbf;
}

BrowserScreen.theme-dark #br-title {
	color: #c9b8f0;
}

BrowserScreen.theme-dark #br-desc {
	color: #555570;
}

BrowserScreen.theme-dark #br-tab-strip {
	background: $panel;
	border-bottom: solid $primary-darken-3;
}

BrowserScreen.theme-dark .br-tab {
	background: $panel;
	color: #555570;
}

BrowserScreen.theme-dark .br-tab.available {
	color: #7ec8e3;
}

BrowserScreen.theme-dark .br-tab.active {
	background: $panel;
	color: #c9b8f0;
	border-bottom: tall #7c5cbf;
}

BrowserScreen.theme-dark #br-url {
	background: $panel;
	color: #7ec8e3;
	border: tall $primary-darken-3;
}

BrowserScreen.theme-dark #br-go {
	background: $panel;
	color: #7ec8e3;
	border: tall #5b8dd9;
}

BrowserScreen.theme-dark #br-status {
	color: #7ec8e3;
}

BrowserScreen.theme-dark #br-install-hint {
	color: #aa6633;
}

BrowserScreen.theme-dark #br-back {
	background: $panel;
	color: #555570;
	border: tall $primary-darken-3;
}

BrowserScreen.theme-light {
	background: #f0f0f5;
}

BrowserScreen.theme-light #br-box {
	background: #ffffff;
	border: double #3366cc;
}

BrowserScreen.theme-light #br-title {
	color: #1a1a99;
}

BrowserScreen.theme-light #br-desc {
	color: #888899;
}

BrowserScreen.theme-light #br-tab-strip {
	background: #e0e0ec;
	border-bottom: solid #ccccdd;
}

BrowserScreen.theme-light .br-tab {
	background: #e8e8f5;
	color: #888899;
}

BrowserScreen.theme-light .br-tab.available {
	color: #116622;
}

BrowserScreen.theme-light .br-tab.active {
	background: #d0d0e8;
	color: #1a1a99;
	border-bottom: tall #3366cc;
}

BrowserScreen.theme-light #br-url {
	background: #ffffff;
	color: #116622;
	border: tall #ccccdd;
}

BrowserScreen.theme-light #br-go {
	background: #e8f5e8;
	color: #116622;
	border: tall #228833;
}

BrowserScreen.theme-light #br-status {
	color: #116622;
}

BrowserScreen.theme-light #br-install-hint {
	color: #883300;
}

BrowserScreen.theme-light #br-back {
	background: #e8e8f5;
	color: #888899;
	border: tall #ccccdd;
}
    """
