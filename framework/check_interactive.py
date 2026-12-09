"""Interactive page check: how KB-VISUAL-005 is verified.

Answers one question: can each HTML page in the vault work when embedded in a note.

Default mode (static, whole vault):
  errors (exit code 1)
    - location: an .html/.htm file outside every `*/Interactive/` folder
    - unreferenced: no note embeds it
    - embed target not found
    - embed size the plugin does not accept (e.g. `100%x760`)
    - external resource: src/href/url()/@import/fetch pointing to http(s) or `//`
    - encoding: not UTF-8, or contains U+E000-U+F8FF / U+FFFD
    - broken note link: the target of an `obsidian://open?...&file=<target>` link
      written in the page does not exist in the vault
  notices (exit code 0)
    - file name does not start with the name of a note that embeds it
    - part of an embed size is ignored by the plugin (the rest still applies)
    - APIs that fail in the plugin's sandbox (allow-scripts allow-popups); the
      call may already sit in try/catch, which this script cannot tell
    - outbound hyperlinks and other URLs (SVG/XML namespaces excluded)
    - approval state on this machine, read from the HTML Frame settings file
    - note link that cannot be confirmed: a bare file name that several files
      share, a vault name different from this vault's folder name, `path=` (an
      absolute path on one machine), or a URL assembled by script with no
      literal `file=`

`--render <file> [--hash "#step=8" ...]`: takes one headless Chrome screenshot at
the note card width and one at the expanded view width; each `--hash` adds one
more pair, so a step-by-step page can be checked in its "last step reached"
state (KB-VISUAL-006, rule 9). The page also runs once in a sandboxed iframe
identical to the plugin's, to list what it prints to the console. It only
produces screenshots for a person to look at; it does not judge the layout.

Method:
  - Embed parsing follows the HTML Frame plugin, src/parse/embed-ref.ts at commit
    80ca160: the path runs to the first `|`, and `\\|` inside tables also
    separates; a size is either bare numbers `800x600` or `width:`/`height:` keys.
  - Embeds inside fenced code and inline code are syntax examples and not counted.
  - Embed targets match by vault-relative path or by file name, case-insensitive.
  - The approval digest matches the plugin: SHA-256 of the decoded text (BOM
    removed) as UTF-8 bytes, keyed by the vault-relative path with `/`.
  - Note links: only `obsidian://open` URLs written literally in the page.
    HTML entities are decoded and parameters percent-decoded (`+` stays `+`).
    `file=` is matched first as a vault-relative path (`.md` optional,
    case-insensitive), then, when it has no `/`, as a file name. Tested upstream
    (Obsidian desktop, HTML Frame 80ca160): both a full path and a bare note name
    open the note. A URL built by script shows no target and can only be
    flagged, so generators should write the URL into the page.

Third-party source:
  EMBED_RE, NATIVE_SIZE_RE, KEYED_SIZE_RE, LENGTH_RE and SIZE_SPLIT_RE are ported
  from HTML Frame (https://github.com/aStudyMachine/obsidian-html-frame),
  src/parse/embed-ref.ts at commit 80ca160, so that this check accepts exactly
  what the plugin accepts. HTML Frame is Copyright (c) 2026 HTML Frame
  contributors and released under the MIT License. If the plugin changes its
  parser, these patterns must follow.

Usage:
    python tools/check_interactive.py
    python tools/check_interactive.py --render Domain/Interactive/Note_topic.html
    python tools/check_interactive.py --render Domain/Interactive/Note_topic.html --hash "#step=8"
"""
import argparse
import hashlib
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse

SKIP_DIRS = {".git", ".obsidian", ".trash", "node_modules"}
HTML_EXTS = (".html", ".htm")
INTERACTIVE_DIR = "Interactive"
PLUGIN_SETTINGS = os.path.join(".obsidian", "plugins", "html-frame", "data.json")
RENDER_WIDTHS = (700, 1600)  # note card about 700 px; expanded view about 1700 px on a 1920 screen
RENDER_HEIGHT = 900
RENDER_BUDGET_MS = 3000

# ---------------------------------------------------------------------------
# Pure logic: strings in, results out
# ---------------------------------------------------------------------------

FENCE_RE = re.compile(r"^[ \t]*(```|~~~)[^\n]*\n.*?^[ \t]*\1[^\n]*$", re.M | re.S)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
# HTML Frame readWikiEmbed: /^!\[\[([^\]\r\n|]+?)(?:(\\?\|)([^\]\r\n]*))?\]\]/
EMBED_RE = re.compile(r"!\[\[([^\]\r\n|]+?)(?:(\\?\|)([^\]\r\n]*))?\]\]")
NATIVE_SIZE_RE = re.compile(r"^\s*(\d+)\s*(?:x\s*(\d+)\s*)?$", re.I)
KEYED_SIZE_RE = re.compile(r"^\s*(width|height)\s*[:=]?\s*(.+?)\s*$", re.I)
LENGTH_RE = re.compile(r"^-?\d+(\.\d+)?(px|%|em|rem|vh|vw|ch|pt)?$", re.I)
SIZE_SPLIT_RE = re.compile(r";|\\?\|")


def strip_code(md_text):
    """Remove fenced code blocks and inline code, keeping what renders as embeds."""
    return INLINE_CODE_RE.sub("", FENCE_RE.sub("", md_text))


def is_html_target(target):
    clean = re.sub(r"[?#].*$", "", target.strip())
    return clean.lower().endswith(HTML_EXTS)


def find_html_embeds(md_text):
    """Return [(target path, size token)] for .html/.htm embeds only."""
    out = []
    for m in EMBED_RE.finditer(strip_code(md_text)):
        target = m.group(1).strip()
        if is_html_target(target):
            out.append((re.sub(r"[?#].*$", "", target), (m.group(3) or "").strip()))
    return out


def _valid_length(raw):
    return bool(LENGTH_RE.match(raw.strip()))


def parse_size_token(token):
    """Parse a size token the way HTML Frame's parseSizeToken does.

    Returns (size, invalid_parts): size is the {'width', 'height'} the plugin
    applies; invalid_parts are the pieces the plugin silently drops.
    """
    size, invalid = {}, []
    if not token.strip():
        return size, invalid
    for part in SIZE_SPLIT_RE.split(token):
        if not part.strip():
            continue
        native = NATIVE_SIZE_RE.match(part)
        if native:
            size["width"] = f"{int(native.group(1))}px"
            if native.group(2):
                size["height"] = f"{int(native.group(2))}px"
            continue
        keyed = KEYED_SIZE_RE.match(part)
        if keyed and _valid_length(keyed.group(2)):
            size[keyed.group(1).lower()] = keyed.group(2).strip()
            continue
        invalid.append(part.strip())
    return size, invalid


def classify_size(token):
    """'none' no size written; 'ok'; 'partial' applies but drops pieces; 'invalid' written but has no effect."""
    size, invalid = parse_size_token(token)
    if not token.strip():
        return "none"
    if not size:
        return "invalid"
    return "partial" if invalid else "ok"


NAMESPACE_PREFIX = "http://www.w3.org/"
URL_RE = re.compile(r"""https?://[A-Za-z0-9][^\s"'<>`)\\\u0080-\uffff]*""")
TAG_RE = re.compile(r"<([A-Za-z][\w:-]*)\b([^>]*)>", re.S)
ATTR_URL_RE = re.compile(
    r"""\b(src|href|xlink:href|action|poster|data|srcset|background)\s*=\s*["']?\s*((?:https?:)?//[^"'\s>]+)""",
    re.I)
CSS_URL_RE = re.compile(r"""url\(\s*["']?\s*((?:https?:)?//[^"')\s]+)""", re.I)
IMPORT_RE = re.compile(r"""@import\s+["']\s*((?:https?:)?//[^"'\s]+)""", re.I)
JS_LOAD_RE = re.compile(
    r"""\b(fetch|import|new\s+WebSocket|new\s+EventSource|\.open)\s*\(\s*(?:["'`]\s*[A-Z]+\s*["'`]\s*,\s*)?["'`]\s*((?:https?:)?//[^"'`\s]+)""",
    re.I)


def _is_namespace(url):
    return url.startswith(NAMESPACE_PREFIX)


def scan_urls(html_text):
    """Return (loads, links, others): external resources loaded, outbound hyperlinks, other URLs."""
    loads, links = [], []
    for tag, attrs in TAG_RE.findall(html_text):
        for name, url in ATTR_URL_RE.findall(attrs):
            if _is_namespace(url):
                continue
            if name.lower() == "href" and tag.lower() in ("a", "area"):
                links.append(url)
            else:
                loads.append((f"<{tag.lower()} {name.lower()}>", url))
    for url in CSS_URL_RE.findall(html_text):
        if not _is_namespace(url):
            loads.append(("css url()", url))
    for url in IMPORT_RE.findall(html_text):
        if not _is_namespace(url):
            loads.append(("@import", url))
    for call, url in JS_LOAD_RE.findall(html_text):
        if not _is_namespace(url):
            loads.append((re.sub(r"\s+", " ", call.strip()) + "()", url))
    # Other URLs: only http(s)://, since a bare `//` cannot be told apart from a JS comment
    seen = {u for _, u in loads} | set(links)
    others = []
    for url in URL_RE.findall(html_text):
        url = url.rstrip(".,;")
        if _is_namespace(url) or url in seen or url in others:
            continue
        others.append(url)
    return loads, links, others


# The plugin's script sandbox grants only allow-scripts allow-popups: an opaque
# origin with no modals, forms or downloads.
SANDBOX_APIS = [
    ("localStorage", re.compile(r"\blocalStorage\b"), "throws SecurityError in an opaque origin"),
    ("sessionStorage", re.compile(r"\bsessionStorage\b"), "throws SecurityError in an opaque origin"),
    ("indexedDB", re.compile(r"\bindexedDB\b"), "unavailable in an opaque origin"),
    ("document.cookie", re.compile(r"document\.cookie\b"), "throws SecurityError in an opaque origin"),
    ("history.pushState/replaceState", re.compile(r"history\.(pushState|replaceState)\b"),
     "changing the URL of a srcdoc document throws SecurityError"),
    ("parent/top", re.compile(r"\bwindow\.(parent|top)\b|(?<![\w.$])(parent|top)\.(document|location|window)\b"),
     "cross-origin; the outer page is unreachable"),
    ("alert/confirm/prompt", re.compile(r"(?<![\w.$])(alert|confirm|prompt)\s*\(|\bwindow\.(alert|confirm|prompt)\s*\("),
     "no allow-modals; the call is ignored"),
    ("<form> submit", re.compile(r"<form\b", re.I), "no allow-forms; submitting is blocked"),
    ("download", re.compile(r"""\bdownload\s*=\s*["']|\.download\s*=""", re.I), "no allow-downloads; downloads are blocked"),
]


def scan_sandbox_apis(html_text):
    """Return [(API, count, consequence)]."""
    out = []
    for name, pattern, effect in SANDBOX_APIS:
        n = len(pattern.findall(html_text))
        if n:
            out.append((name, n, effect))
    return out


SCRIPT_TAG_RE = re.compile(r"<script\b[^>]*?(?:\bsrc\s*=|>(?!\s*</script)\s*\S)", re.I | re.S)
HANDLER_RE = re.compile(r"<[A-Za-z][^>]*\son[a-z]+\s*=", re.I | re.S)
JS_URL_RE = re.compile(r"""href\s*=\s*["']?\s*javascript:""", re.I)


def has_script(html_text):
    """Approximates the plugin's hasExecutableScript: <script>, on* handlers or javascript: links."""
    return bool(SCRIPT_TAG_RE.search(html_text) or HANDLER_RE.search(html_text) or JS_URL_RE.search(html_text))


BAD_CHAR_RE = re.compile("[\\ue000-\\uf8ff\\ufffd]")


def count_bad_chars(text):
    return len(BAD_CHAR_RE.findall(text))


def decode_html(data):
    """Strict UTF-8 decode with the BOM removed, as TextDecoder does; None on failure."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None


def text_digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def name_matches(html_name, note_names):
    """Does the file name start with the name of an embedding note plus an underscore."""
    stem = os.path.splitext(html_name)[0]
    return any(stem.startswith(n + "_") for n in note_names)


NOT_NEEDED = "not needed (no scripts)"
APPROVED = "approved"


def approval_status(needs_script, settings, rel_path, digest):
    """One phrase for the approval state on this machine; settings None means no settings file."""
    if not needs_script:
        return NOT_NEEDED
    if settings is None:
        return "not approved (no plugin settings file on this machine)"
    if not settings.get("allowHtmlScripts"):
        return "not approved (scripts switched off)"
    approved = (settings.get("approvedScriptFiles") or {}).get(rel_path)
    if approved is None:
        return "not approved"
    if approved != digest:
        return "content changed, approve again"
    return APPROVED


def in_interactive_dir(rel_path):
    parts = rel_path.split("/")
    return len(parts) >= 2 and parts[-2] == INTERACTIVE_DIR


OBSIDIAN_OPEN_RE = re.compile(r"""obsidian://open\?[^"'`\s<>]*""", re.I)


def scan_obsidian_links(html_text):
    """Return [(url, vault, file, path)] for literal obsidian://open URLs, parameters decoded."""
    out = []
    for m in OBSIDIAN_OPEN_RE.finditer(html_text):
        raw = m.group(0)
        params = {}
        for pair in html_lib.unescape(raw.split("?", 1)[1]).split("&"):
            if not pair:
                continue
            key, _, value = pair.partition("=")
            params.setdefault(urllib.parse.unquote(key).lower(), urllib.parse.unquote(value))
        out.append((raw, params.get("vault"), params.get("file"), params.get("path")))
    return out


def resolve_obsidian_file(target, vault_files):
    """Find the file an obsidian://open `file=` value names. vault_files are vault-relative, `/`-separated.

    Returns (status, hits): 'ok', 'ambiguous' (bare name shared by several files) or 'missing'.
    """
    t = target.strip().replace("\\", "/").lstrip("/").lower()
    lowered = {f.lower(): f for f in vault_files}
    for cand in (t, t + ".md"):
        if cand in lowered:
            return "ok", [lowered[cand]]
    if "/" in t:
        return "missing", []
    hits = [f for f in vault_files
            if f.rsplit("/", 1)[-1].lower() in (t, t + ".md")]
    if len(hits) == 1:
        return "ok", hits
    return ("ambiguous", hits) if hits else ("missing", [])


def check_obsidian_links(html_text, vault_files, vault_name):
    """Return (errors, notices, n_links) for the note links written in a page."""
    errs, warns = [], []
    links = scan_obsidian_links(html_text)
    for raw, vault, target, path in links:
        if vault and vault_name and vault != vault_name:
            warns.append(f"note link names vault '{vault}', but this vault's folder is '{vault_name}': {raw}")
        if path is not None and target is None:
            warns.append(f"note link uses path= (an absolute path on one machine): {raw}")
            continue
        if not target:
            warns.append(f"note link has no literal file=; it may be built by script and cannot be checked: {raw}")
            continue
        status, hits = resolve_obsidian_file(target, vault_files)
        if status == "missing":
            errs.append(f"broken note link: '{target}' not found")
        elif status == "ambiguous":
            warns.append(f"note link gives only the name '{target}', shared by {len(hits)} files: "
                         + ", ".join(hits))
    return errs, warns, len(links)


# ---------------------------------------------------------------------------
# I/O
# ---------------------------------------------------------------------------

def walk_vault(root):
    md, htmls, every = [], [], []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            full = os.path.join(dp, fn)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            every.append(rel)
            low = fn.lower()
            if low.endswith(".md"):
                md.append(rel)
            elif low.endswith(HTML_EXTS) and rel != "tools/moc_overview_template.html":
                htmls.append(rel)
    return sorted(md), sorted(htmls), every


def read_bytes(root, rel):
    with open(os.path.join(root, rel), "rb") as f:
        return f.read()


def read_settings(root):
    path = os.path.join(root, PLUGIN_SETTINGS)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def plugin_installed(root):
    return os.path.isfile(os.path.join(root, ".obsidian", "plugins", "html-frame", "main.js"))


def collect(root):
    md_files, html_files, every = walk_vault(root)
    by_rel = {h.lower(): h for h in html_files}
    by_name = {}
    for h in html_files:
        by_name.setdefault(h.rsplit("/", 1)[-1].lower(), []).append(h)

    embeds = {h: [] for h in html_files}   # html -> [(note, token)]
    unresolved = []                         # (note, target)
    for note in md_files:
        try:
            text = read_bytes(root, note).decode("utf-8", errors="replace")
        except OSError:
            continue
        for target, token in find_html_embeds(text):
            key = target.replace("\\", "/").lstrip("/").lower()
            hit = by_rel.get(key)
            if hit is None:
                cands = by_name.get(key.rsplit("/", 1)[-1], [])
                hit = cands[0] if len(cands) == 1 else None
            if hit is None:
                unresolved.append((note, target))
            else:
                embeds[hit].append((note, token))
    return html_files, embeds, unresolved, every


def find_chrome():
    env = os.environ.get("CHROME_PATH")
    if env and os.path.isfile(env):
        return env
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome"):
        found = shutil.which(name)
        if found:
            return found
    return None


CONSOLE_RE = re.compile(r'CONSOLE[^\]]*\]\s*"(.*)", source: (.*)$')


def hash_slug(h):
    """A file-name-safe form of a URL hash; 'start' when there is none."""
    s = re.sub(r"[^A-Za-z0-9]+", "-", (h or "").lstrip("#")).strip("-")
    return s or "start"


def page_url(path, h=""):
    """file:// URL of a local file, optionally with a hash such as #step=8."""
    if h and not h.startswith("#"):
        h = "#" + h
    return "file:///" + os.path.abspath(path).replace(os.sep, "/").lstrip("/") + (h or "")


def _chrome_run(chrome, url, width, shot, work):
    profile = tempfile.mkdtemp(prefix="chrome_profile_", dir=work)
    cmd = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
           "--enable-logging=stderr", "--v=0",
           f"--window-size={width},{RENDER_HEIGHT}",
           f"--virtual-time-budget={RENDER_BUDGET_MS}",
           f"--user-data-dir={profile}", f"--screenshot={shot}", url]
    proc = subprocess.run(cmd, capture_output=True, timeout=120)
    shutil.rmtree(profile, ignore_errors=True)
    if not os.path.isfile(shot):
        raise RuntimeError(f"Chrome produced no screenshot at width {width}: "
                           f"{proc.stderr.decode('utf-8', 'replace')[-400:]}")
    return proc.stderr.decode("utf-8", "replace")


def render(path, out_dir, hashes=()):
    """Screenshots for a person to look at, plus the console messages the page
    prints inside the plugin's sandbox.

    Two channels, kept apart:
      - Console messages: the page runs in a sandboxed iframe identical to the
        plugin's (allow-scripts allow-popups); calls that fail only there, such
        as history.replaceState, are visible only this way.
      - Screenshots: the page file is opened directly. Timers inside a
        sandboxed iframe do not fire before a headless screenshot (measured
        upstream on a minimal page: a 60 ms setTimeout never ran), so any state
        reached through a timer would be captured in its initial form.
    Each state (on open, plus one per hash) is captured at both widths.
    Returns ([(state, width, screenshot path)], console messages).
    """
    chrome = find_chrome()
    if chrome is None:
        raise RuntimeError("Chrome or Edge not found: install one, or point CHROME_PATH at the executable")
    with open(path, "rb") as f:
        text = decode_html(f.read())
    if text is None:
        raise RuntimeError(f"{path} is not UTF-8 and cannot be rendered")
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(path))[0]
    shots, messages = [], []
    for h in ("",) + tuple(hashes):
        for width in RENDER_WIDTHS:
            shot = os.path.join(out_dir, f"{stem}_{hash_slug(h)}_{width}.png")
            _chrome_run(chrome, page_url(path, h), width, shot, out_dir)
            shots.append((h or "on open", width, shot))
    wrapper = os.path.join(out_dir, f"{stem}__sandbox.html")
    with open(wrapper, "w", encoding="utf-8") as f:
        f.write('<!DOCTYPE html><html><head><meta charset="utf-8"></head>'
                '<body style="margin:0;background:#fff">'
                '<iframe sandbox="allow-scripts allow-popups" '
                'style="border:0;width:100vw;height:100vh;display:block" srcdoc="'
                + html_lib.escape(text, quote=True) + '"></iframe></body></html>')
    err = _chrome_run(chrome, page_url(wrapper), RENDER_WIDTHS[0],
                      os.path.join(out_dir, f"{stem}__sandbox.png"), out_dir)
    for line in err.splitlines():
        m = CONSOLE_RE.search(line)
        if m and m.group(1) not in messages:
            messages.append(m.group(1))
    return shots, messages


# ---------------------------------------------------------------------------
# Shell
# ---------------------------------------------------------------------------

def check(root):
    html_files, embeds, unresolved, every = collect(root)
    vault_name = os.path.basename(os.path.abspath(root))
    settings = read_settings(root)
    installed = plugin_installed(root)
    n_err = n_warn = 0
    lines = []

    for rel in html_files:
        errs, warns, info = [], [], []
        data = read_bytes(root, rel)
        text = decode_html(data)
        users = embeds[rel]
        note_names = sorted({u[0].rsplit("/", 1)[-1][:-3] for u in users})

        if not in_interactive_dir(rel):
            errs.append(f"location: not under `*/{INTERACTIVE_DIR}/`")
        if not users:
            errs.append("unreferenced: no note embeds it")
        elif not name_matches(rel.rsplit("/", 1)[-1], note_names):
            warns.append("file name does not start with an embedding note's name: " + ", ".join(note_names))
        for note, token in users:
            kind = classify_size(token)
            info.append(f"embedded by: {note} ({token or 'no size'})")
            if kind == "invalid":
                errs.append(f"embed size not accepted by the plugin: `{token}` in {note}; "
                            "use `height: 640px` or `800x600`")
            elif kind == "partial":
                bad = ", ".join(parse_size_token(token)[1])
                warns.append(f"part of the embed size is ignored: `{bad}` in {note}")

        if text is None:
            errs.append("encoding: not UTF-8")
        else:
            bad = count_bad_chars(text)
            if bad:
                errs.append(f"encoding: {bad} corrupted characters (U+E000-U+F8FF, U+FFFD)")
            loads, links, others = scan_urls(text)
            for where, url in loads:
                errs.append(f"external resource: {where} {url}")
            for url in links:
                warns.append(f"outbound hyperlink: {url}")
            for url in others:
                warns.append(f"URL present (confirm it is not loaded): {url}")
            for name, n, effect in scan_sandbox_apis(text):
                warns.append(f"sandbox API: {name} x{n}, {effect}")
            link_errs, link_warns, n_links = check_obsidian_links(text, every, vault_name)
            if n_links:
                info.append(f"note links: {n_links}, {len(link_errs)} broken")
            errs += link_errs
            warns += link_warns
            data_tag = re.search(r'<script type="application/json" id="data">(.*?)</script>', text, re.S)
            if data_tag:
                try:
                    overview = json.loads(data_tag[1])
                except ValueError:
                    overview = None
                if isinstance(overview, dict) and overview.get("generator") == "tools/moc_overview.py":
                    source = overview.get("mocPath")
                    if not isinstance(source, str) or source not in every or not source.endswith(".md"):
                        errs.append(f"overview source missing: {source}")
                    else:
                        with open(os.path.join(root, source), encoding="utf-8") as stream:
                            current = hashlib.sha256(stream.read().encode("utf-8")).hexdigest()
                        if current != overview.get("mocSha256"):
                            warns.append(f"overview is stale: {source}; rerun tools/moc_overview.py")
            needs = has_script(text)
            if installed:
                status = approval_status(needs, settings, rel, text_digest(text))
            else:
                status = "HTML Frame not installed on this machine" if needs else NOT_NEEDED
            info.append(f"approval (this machine): {status}")
            if status not in (APPROVED, NOT_NEEDED):
                warns.append(f"approval: {status}")

        lines.append(f"{rel}  {len(data) / 1024:.0f} KB")
        lines += [f"  {s}" for s in info]
        lines += [f"  x error   {s}" for s in errs]
        lines += [f"  ! notice  {s}" for s in warns]
        n_err += len(errs)
        n_warn += len(warns)

    if unresolved:
        lines.append("embed target not found")
        for note, target in unresolved:
            lines.append(f"  x error   {note} -> {target}")
        n_err += len(unresolved)

    n_embeds = sum(len(v) for v in embeds.values())
    print(f"{len(html_files)} HTML files, {n_embeds} embeds; {n_err} errors, {n_warn} notices")
    for line in lines:
        print(line)
    return 1 if n_err else 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Interactive page check (KB-VISUAL-005)")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    help="vault root (default: the parent of this script's folder)")
    ap.add_argument("--render", metavar="HTML", help="screenshot this page and collect its console messages in the plugin's sandbox")
    ap.add_argument("--hash", action="append", default=[], metavar="#HASH",
                    help='also capture the state at this URL hash, e.g. "#step=8"; repeatable')
    args = ap.parse_args(argv)

    if args.render:
        path = args.render
        if not os.path.isabs(path) and not os.path.isfile(path):
            path = os.path.join(args.root, path)  # relative: current folder first, then the vault root
        if not os.path.isfile(path):
            print(f"file not found: {path}", file=sys.stderr)
            return 1
        out_dir = os.path.join(tempfile.gettempdir(), "obsidian-interactive-check")
        try:
            shots, messages = render(path, out_dir, args.hash)
        except (RuntimeError, subprocess.TimeoutExpired) as e:
            print(f"render failed: {e}", file=sys.stderr)
            return 1
        print("Screenshots (check the layout by eye; each state at card width and at expanded width):")
        for state, width, s in shots:
            print(f"  {state}  {width} px  {s}")
        if messages:
            print(f"{len(messages)} console messages (in the sandbox):")
            for m in messages:
                mark = "x" if m.startswith("Uncaught") else "-"
                print(f"  {mark} {m}")
        else:
            print("console messages (in the sandbox): none")
        return 0
    return check(args.root)


if __name__ == "__main__":
    sys.exit(main())
