#!/usr/bin/env python3
"""hooks/guard.py – Deterministic PreToolUse guard for Claude Code, Claude Desktop, and Antigravity (v2.7).

Enforces three physical invariants:
  1. Claude Code / Desktop: only the 'kb-qa' subagent (`agent_type == "kb-qa"`) may invoke `kanban_qa`.
  2. Both Claude & Antigravity: NO agent may modify `board/` with file tools, or read/search `.qa_nonces`,
     `.qa_secret`, `.qa_passkey` or `kb-qa.md`, so only the host-spawned `kb-qa` subagent holds `QA_PASSKEY`.
     (Reading board/ with Read/Grep/Glob is allowed: tickets are not secret; changes go through MCP tools.)
  3. No agent may use shell commands (`Bash`, `PowerShell`, `run_command`) to touch `board/`, secrets/passkeys,
     `kb-qa.md`, `kb.py qa`, or spoof human approval on port `7890`. Commands are de-obfuscated first
     (backticks, quote concatenation, env vars, ~, -EncodedCommand, relative paths, cd, wildcards).
     This is a text check and cannot be complete against every shell trick; the passkey on the server
     and Rule 1 remain the real certification lock.
"""
from __future__ import annotations

import json
import os
import re
import sys

# Only the user-level agent (~/.claude/agents/kb-qa.md, rendered by kb_qa_otp --sync). The plugin
# ships no agent of its own, so a plugin-namespaced "kanban-board:kb-qa" is not a QA agent.
QA_AGENT_TYPES = {"kb-qa", "kb-qa-arbiter"}  # v5.6 T009: the arbiter is the second QA role
SHELL_TOOLS = {"Bash", "PowerShell"}

PROTECTED_PATH_PATTERNS = [
    re.compile(r"(?:^|[\\/])kanbanboard[\\/]board(?:[\\/]|$)", re.I),
    re.compile(r"(?:^|[\\/])\.kanban[\\/]board(?:[\\/]|$)", re.I),
    re.compile(r"(?:^|[\\/])\.qa_nonces(?:[\\/]|$)", re.I),
    re.compile(r"(?:^|[\\/])\.qa_secret$", re.I),
    re.compile(r"(?:^|[\\/])\.qa_passkey(?:_arbiter)?$", re.I),
    re.compile(r"(?:^|[\\/])agents[\\/]kb-qa(?:-arbiter)?\.md$", re.I),
    re.compile(r"(?:^|[\\/])templates[\\/]kb-qa(?:-arbiter)?\.md$", re.I),
]

PROTECTED_READ_PATTERNS = [
    re.compile(r"(?:\.qa_nonces|\.qa_secret|\.qa_passkey)", re.I),
    re.compile(r"(?:^|[\\/])agents[\\/]kb-qa(?:-arbiter)?\.md$", re.I),
]

PROTECTED_CMD_PATTERNS = [
    (re.compile(r"mcp_server\.py[^\n]*--mode\s+qa", re.I), "Direct invocation of mcp_server.py --mode qa via shell is forbidden."),
    (re.compile(r"\bkb\.py\b[^\n]*\bqa[_-]?(?:start|approve|reject)\b", re.I), "QA approval via kb.py CLI is forbidden."),
    (re.compile(r"\b(?:api_(?:manual_approve|human_decide|qa_(?:start|approve|reject|arbitrate))|mark_arbiter_required)\b", re.I), "Direct invocation of QA, arbiter or human-decision Python APIs via shell is forbidden."),
    (re.compile(r"(?:127\.0\.0\.1|localhost):789\d|manual[-_]?approve", re.I), "Calling the human web viewer approval endpoint via shell is forbidden. Approvals are made by a person in the viewer. To check the viewer is running, use Get-NetTCPConnection or netstat for the port (v571 T008)."),
    # Secret files, kb-qa.md and board/ are checked as resolved paths in check_command, not as bare words,
    # so 'git diff -- templates/kb-qa.md' or a grep for a secret's name in the source is not blocked.
    (re.compile(r"\b(?:load_passkey|ensure_and_inject_passkey|rotate_passkey|write_passkey|generate_passkey|inject_passkey_into_agent_file|passkey_file)\b", re.I), "Direct invocation of kb_qa_otp passkey helpers via shell is forbidden."),
    (re.compile(r"(?:\bimport\s+kb_qa_otp\b|\bfrom\s+kb_qa_otp\b|__import__\(\s*['\"]kb_qa_otp|kb_qa_otp\.py\s+--|\bpython\S*\s+(?:-\S+\s+)*\S*install_qa_lock\.py)", re.I), "Agents may not run kb_qa_otp or install_qa_lock.py; a human sets up the QA passkey."),
    (re.compile(r"(?:kanbanboard[\\/]board|\.kanban[\\/]board)", re.I), "Direct shell access to the centralized Kanban board directory is forbidden; use Kanban MCP tools."),
]

BOARD_PATH_PATTERNS = PROTECTED_PATH_PATTERNS[:2]


def _extra_protected_board_root() -> str:
    env_board = os.environ.get("KANBAN_BOARD_ROOT", "").strip()
    return env_board.replace("\\", "/").rstrip("/").lower() if env_board else ""


def is_protected_path(raw_path: str) -> bool:
    if not raw_path:
        return False
    norm = raw_path.replace("\\", "/")
    extra = _extra_protected_board_root()
    if extra and (norm.lower() == extra or norm.lower().startswith(extra + "/")):
        return True
    return any(p.search(norm) for p in PROTECTED_PATH_PATTERNS)


def protected_write_message(target: str) -> str:
    if re.search(r"(?:^|[\\/])QA\.md$", target or "", re.I):
        return (
            f"BLOCKED: '{target}' is the board's QA notebook; change it with "
            "kanban_doc(action='edit', name='qa', ticket=<ref>, reason=..., edits=[{old_str, new_str}]) "
            "so the edit is attributed and kb-qa can see it."
        )
    return (
        f"BLOCKED: Direct file modification of '{target}' is forbidden. "
        "Use Kanban MCP tools for ticket state changes."
    )


def is_protected_read_path(raw_path: str) -> bool:
    if not raw_path:
        return False
    norm = raw_path.replace("\\", "/")
    return any(p.search(norm) for p in PROTECTED_READ_PATTERNS)


SECRET_FILE_NAMES = (".qa_passkey", ".qa_secret", ".qa_passkey_arbiter")
# Tools that walk directories, and flags that make other tools do so.
_RECURSIVE_RE = re.compile(
    r"(?:^|[\s;&|(])(?:rg|find|tree|fd|du|robocopy|xcopy|tar|7z|7za|compress-archive)(?:\.exe)?(?=\s|$)"
    r"|\bAllDirectories\b|\s-(?!(?:force|filter|first|raw|property|pattern|format|header|headers|repeat)(?![A-Za-z]))"
    r"(?=[A-Za-z]{1,8}(?![A-Za-z]))[A-Za-z]*[rR][A-Za-z]*(?=\s|$)"
    # '**' is recursive as a path glob ('**/x', 'x/**'), not as Python/JS unpacking ('{**d}', 'f(**kw)', 'a ** 2').
    r"|\s--recursive\b|\s-recurse\b|\s/s(?=\s|$)|(?:^|[\s'\"=:])\*\*(?=[\\/'\"])|[\\/]\*\*", re.I)
_BARE_ROOT_RE = re.compile(r"(?:^|[\s(|;&,])['\"]?[\\/]+['\"]?(?=$|[\s;|&),])")
_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]?$")
_WRITE_RE = re.compile(
    r">{1,2}(?!&)\s*(?!/dev/null|\$null\b|nul\b)|\b(?:sed\s+-i|perl\s+-i|tee|set-content|add-content|out-file|clear-content|remove-item|move-item|copy-item"
    r"|rename-item|new-item|rm|mv|cp|del|erase|ren|move|copy|truncate|dd|chmod|chown|touch|git\s+(?:checkout|restore|rm|mv|apply))\b",
    re.I)
_CD_RE = re.compile(r"(?:^|[;&|\n]\s*|\s)(?:cd|chdir|pushd|set-location|push-location|sl)\s+(['\"]?)([^;&|\n'\"]+)\1", re.I)
_ENC_RE = re.compile(r"\s-(?:e|ec|en|enc|enco|encod|encode|encoded|encodedc|encodedco|encodedcom|encodedcomm|encodedcomma|encodedcomman|encodedcommand)\s+['\"]?([A-Za-z0-9+/=]{8,})", re.I)
_ENV_RE = re.compile(r"\$env:([A-Za-z_][A-Za-z0-9_]*)|\$\{env:([A-Za-z_][A-Za-z0-9_]*)\}|%([A-Za-z_][A-Za-z0-9_]*)%"
                     r"|\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)", re.I)  # ${HOME} too (C220 F8)
# Code that walks a tree from inside an interpreter (C220 F8).
_CODE_WALK_RE = re.compile(r"\bos\.walk\s*\(|\.r?glob\s*\(\s*['\"]\*\*|\.rglob\s*\(|\bglob\.i?glob\s*\([^)]*recursive\s*=\s*True"
                           r"|\bscandir\b.*\brecurs|\bwalkdir\b|\bWalkDir\b|\brecursive\s*[:=]\s*true\b"
                           r"|\bshutil\.(?:copytree|make_archive|rmtree)\b|\bfs\.cpSync\b", re.I)
# Running inline code: only then are code spellings like os.sep or .anchor rewritten (C224 F5: 'grep "os.sep"' is text).
_INLINE_CODE_RE = re.compile(r"(?:^|[\s;&|(])(?:python[0-9.]*|py|node|deno|bun|ruby|perl)(?:\.exe)?\s+(?:-[A-Za-z]*\s+)*"
                             r"(?:-c|-e|-|--eval)(?=\s|$)|<<-?\s*['\"]?\w+", re.I)
# PowerShell / .NET spellings of the drive root: always a root, never search text in practice (C224 F1).
_PS_ROOT_RE = re.compile(r"\[(?:System\.)?IO\.Path\]::GetPathRoot\s*\([^)]*\)|\bSplit-Path\s+-Qualifier\s+\S+"
                         r"|\[(?:System\.)?IO\.Directory\]::GetDirectoryRoot\s*\([^)]*\)", re.I)
_HOME_CALL_RE = re.compile(r"\b[A-Za-z_][\w.]*\.home\s*\(\s*\)"  # Path.home(), pathlib.Path.home(), P.home() (C224 F6)
                           r"|\bos\.environ(?:\.get)?\s*[\[(]\s*['\"](?:USERPROFILE|HOME)['\"]\s*[\])]"
                           r"|\bos\.getenv\s*\(\s*['\"](?:USERPROFILE|HOME)['\"]\s*\)"
                           r"|\b(?:require\s*\(\s*['\"]os['\"]\s*\)|os)\.homedir\s*\(\s*\)", re.I)
# PowerShell spelling of home: always rewritten (it is a call, not search text, in practice).
_PS_HOME_RE = re.compile(r"\[(?:System\.)?Environment\]::GetFolderPath\([^)]*\)", re.I)
# expanduser('~/sub') -> <home>/sub (C223 F2)
_EXPANDUSER_RE = re.compile(r"\bos\.path\.expanduser\s*\(\s*['\"]~([^'\"]*)['\"]\s*\)", re.I)
# Code spellings of the drive root: os.sep, os.path.abspath(os.sep), Path('/'), .anchor (C223 F1)
_ROOT_CALL_RE = re.compile(r"\bos\.path\.abspath\s*\(\s*os\.(?:sep|altsep)\s*\)|\bos\.(?:sep|altsep)\b"
                           r"|\b(?:pathlib\.)?(?:Pure)?(?:Windows)?Path\s*\(\s*['\"][\\/]+['\"]\s*\)(?:\.resolve\(\s*\))?"
                           r"|\.anchor\b|(?:\b\w+|\brequire\s*\(\s*['\"]path['\"]\s*\))\.parse\s*\((?:[^()]|\([^()]*\))*\)\.root\b|\bpath\.sep\b", re.I)


def _expand_env(s: str) -> str:
    def rep(m: "re.Match[str]") -> str:
        name = next(g for g in m.groups() if g)
        if name.upper() == "HOME":
            return os.path.expanduser("~")
        return os.environ.get(name, os.environ.get(name.upper(), m.group(0)))
    s = _ENV_RE.sub(rep, s)
    # '~' as a word, also inside '$(echo ~)' (C219 F4)
    # A quoted '~' counts only as its own argument (' "~" ', "='~'"), not inside code text like expanduser('~') (C225).
    return re.sub(r"(?:(?<=^)|(?<=[\s(=])|(?<=[\s=]['\"])|(?<=^['\"]))~(?=[\\/]|$|[\s)'\";|&`])",
                  lambda _m: os.path.expanduser("~").replace("\\", "/"), s)


def _dequote(s: str) -> str:
    return re.sub(r"['\"()]", "", s)


def _command_variants(cmd: str, dequote: bool = True) -> list[str]:
    """The command as written plus de-obfuscated forms: PowerShell backtick escapes and string
    concatenation removed, env vars and ~ expanded, -EncodedCommand payloads decoded."""
    out = [cmd]
    flat = re.sub(r"[`\\]\r?\n", " ", cmd).replace("`", "")  # a continued line is one line
    flat = re.sub(r"['\"]\s*\+\s*['\"]", "", flat)  # 'kanban'+'Board' -> kanbanBoard
    flat = flat.replace('\\"', '"').replace("\\'", "'")  # python -c "...expanduser(\"~\")..." (C223 F2)
    home = os.path.expanduser("~").replace("\\", "/")
    flat = _PS_HOME_RE.sub(lambda _m: " " + home + " ", flat)
    flat = _PS_ROOT_RE.sub(" / ", flat)  # a standalone root word, so the bare-root rule sees it
    if _INLINE_CODE_RE.search(flat):
        # Code spellings are only code when code runs; in 'rg "Path.home()" hooks' they are search text (C225 F7).
        flat = _EXPANDUSER_RE.sub(lambda m: " " + home + m.group(1).replace("\\", "/") + " ", flat)
        flat = _HOME_CALL_RE.sub(lambda _m: " " + home + " ", flat)  # Path.home() etc.
        flat = _ROOT_CALL_RE.sub(" / ", flat)
    flat = _expand_env(flat)
    out.append(flat)
    if dequote:
        out.append(_dequote(flat))
    for m in _ENC_RE.finditer(" " + cmd):
        try:
            import base64
            out.append(base64.b64decode(m.group(1)).decode("utf-16-le", errors="ignore"))
        except (ValueError, TypeError):
            continue
    return out


def _path_tokens(cmd: str) -> list[str]:
    toks = re.split(r"[\s;&|<>,()=]+", cmd)
    return [t.strip("'\"") for t in toks if t.strip("'\"")]


def _looks_like_path(tok: str) -> bool:
    return bool(re.search(r"[\\/]", tok) or tok.startswith((".", "~")) or re.search(r"\.[A-Za-z0-9]{1,6}$", tok)
                or any(ch in tok for ch in "*?"))


# Git Bash, Cygwin and WSL spellings of a Windows drive: /c/x, /cygdrive/c/x, /mnt/c/x (v5.7.6).
_POSIX_DRIVE_RE = re.compile(r"^/(?:cygdrive/|mnt/)?([A-Za-z])/")
# Windows tools whose '/c' is a switch, not the C: drive.
_SLASH_SWITCH_RE = re.compile(r"(?:^|[\s;&|(/\\])(?:cmd|findstr|robocopy|xcopy|tree|dir|reg|schtasks|taskkill)(?:\.exe)?(?=\s|$)", re.I)


def _bare_posix_drive(tok: str, part: str) -> str:
    """'/c' alone is 'C:/' when it names the home drive and is not a Windows switch; else unchanged."""
    m = re.fullmatch(r"/(?:cygdrive/|mnt/)?([A-Za-z])/?", tok)
    if os.name == "nt" and m and _home()[:2].lower() == m.group(1).lower() + ":" and not _SLASH_SWITCH_RE.search(part):
        return m.group(1).upper() + ":/"
    return tok


def _resolve(tok: str, base: str) -> str:
    p = tok.replace("\\", "/")
    if os.name == "nt":
        p = _POSIX_DRIVE_RE.sub(lambda m: m.group(1).upper() + ":/", p)
    if not (re.match(r"^[A-Za-z]:/", p) or p.startswith("/")):
        p = base.rstrip("/") + "/" + p
    p = os.path.normpath(p)
    if not any(ch in p for ch in "*?["):
        try:
            if os.path.exists(p):
                p = os.path.realpath(p)  # expands 8.3 short names (KANBAN~1) and links
        except (OSError, ValueError):
            pass
    return p.replace("\\", "/")


def _home() -> str:
    return os.path.expanduser("~").replace("\\", "/").rstrip("/")


def _secret_files() -> list[str]:
    h = _home()
    files = [h + "/.claude/agents/kb-qa.md", h + "/.gemini/config/agents/kb-qa.md",
             h + "/.claude/agents/kb-qa-arbiter.md",
             h + "/.kanban/.qa_passkey", h + "/.kanban/.qa_secret", h + "/.kanban/.qa_passkey_arbiter"]
    for env in ("KANBAN_QA_PASSKEY_FILE", "KANBAN_QA_SECRET_FILE", "KANBAN_QA_ARBITER_PASSKEY_FILE", "KANBAN_QA_ARBITER_AGENT"):
        v = os.environ.get(env, "").strip()
        if v:
            files.append(os.path.normpath(os.path.expanduser(v)).replace("\\", "/"))
    return files


def _secret_dirs() -> list[str]:
    return sorted({f.rsplit("/", 1)[0] for f in _secret_files()})


def _is_secret_path(r: str) -> bool:
    low = r.lower().rstrip("/")
    name = low.rsplit("/", 1)[-1]
    return (name in SECRET_FILE_NAMES or "/.qa_nonces/" in low + "/"
            or bool(re.search(r"(?:^|/)agents/kb-qa(?:-arbiter)?\.md$", low))
            or low in {f.lower() for f in _secret_files()})


def _is_board_path(r: str) -> bool:
    extra = _extra_protected_board_root()
    low = r.lower()
    if extra and (low == extra or low.startswith(extra + "/")):
        return True
    return any(p.search(r) for p in BOARD_PATH_PATTERNS)


def _glob_re(pat: str) -> "re.Pattern[str]":
    """Glob -> regex where * and ? stay inside one path segment and ** crosses segments.

    Errs toward matching: {a,b} alternatives become 'anything in this segment' and a [...] class
    becomes 'any one character', so a brace or class glob is never taken to exclude a secret."""
    out, i = [], 0
    while i < len(pat):
        c = pat[i]
        if pat.startswith("**", i):
            out.append(".*")
            i += 2
            continue
        if c == "{":
            j = pat.find("}", i)
            out.append("[^/]*")
            i = len(pat) if j < 0 else j + 1
            continue
        if c == "[":
            j = pat.find("]", i + 1)
            out.append("[^/]")
            i = len(pat) if j < 0 else j + 1
            continue
        out.append("[^/]*" if c == "*" else "[^/]" if c == "?" else re.escape(c))
        i += 1
    return re.compile("".join(out), re.I)


def _wildcard_hits_secret(resolved: str) -> bool:
    if not any(ch in resolved for ch in "*?[{"):
        return False
    rx = _glob_re(resolved)
    if any(rx.fullmatch(f) for f in _secret_files()):
        return True
    parent, _, name = resolved.rpartition("/")
    nrx = _glob_re(name)
    if "qa_" in name.lower() and any(nrx.fullmatch(s) for s in SECRET_FILE_NAMES + (".qa_nonces",)):
        return True  # a secret name pattern in any home or board folder
    return bool(re.search(r"(?:^|/)agents$", parent, re.I) and (nrx.fullmatch("kb-qa.md") or nrx.fullmatch("kb-qa-arbiter.md")))


def _dynamic_name_in_secret_dir(r: str) -> bool:
    """A name filled in at run time ('xargs -I% cat ~/.kanban/%', '~/.kanban/$f', '{}') inside a secret folder (C219 F5)."""
    parent, _, name = r.rstrip("/").rpartition("/")
    return (any(ch in name for ch in "%${}`@")
            and any(parent.lower() == d.lower() for d in _secret_dirs()))


def _reaches_secret_dir(r: str, recursive: bool) -> bool:
    """A secret folder itself (a dir-level content read) or, when recursive, any folder above one."""
    low = r.lower().rstrip("/")
    for d in _secret_dirs():
        dl = d.lower()
        if low == dl or (recursive and dl.startswith(low + "/")):
            return True
    return False


# Text a command only stores, never opens or runs (v5.7.3). The heredoc's opening line must be the whole
# command on that line, so a pipe to a shell or a following command keeps the body in the path check.
_DATA_HEREDOC_RE = re.compile(
    r"^(?P<open>[ \t]*(?:"
    r"cat[ \t]*>>?[ \t]*[^\s;&|<>`()]+[ \t]*<<[ \t]*'(?P<d1>\w+)'"
    r"|cat[ \t]*<<[ \t]*'(?P<d2>\w+)'[ \t]*>>?[ \t]*[^\s;&|<>`()]+"
    r"|git[ \t]+(?:commit|tag)\b[^;&|<>`()$\n]*[ \t]-F[ \t]+-[ \t]*<<[ \t]*'(?P<d3>\w+)'"
    r"|(?:git|gh)[ \t][^;&|<>`()$\n]*[ \t](?:-m|--message|--body|--notes)[ \t]+\"\$\(cat[ \t]*<<[ \t]*'(?P<d4>\w+)'"
    r")[ \t]*\r?\n)(?P<body>(?:.*\n)*?)(?P<close>(?:(?P=d1)|(?P=d2)|(?P=d3)|(?P=d4))[ \t]*\r?$)", re.M)
_MESSAGE_ARG_RE = re.compile(
    r"(?P<head>(?:^|[;&|\n])[ \t]*(?:git[ \t]+(?:commit|tag)|gh[ \t]+(?:pr|release|issue)[ \t]+\w+)\b"
    r"(?:[^;&|\n'\"]|'[^'\n]*'|\"[^\"$`\\\n]*\")*?[ \t](?:-m|--message|--body|--notes|--title)[ \t=]+)"
    r"(?:'[^']+'|\"[^\"$`\\]+\")")


def _strip_stored_text(cmd: str) -> str:
    """The command without commit/PR messages and file-writing heredoc bodies, for the path check only."""
    def drop(m: "re.Match[str]", kept: str) -> str:
        before = m.string[:m.start()]
        # Inside an open quote this is not really a command, so keep every character.
        return m.group(0) if before.count("'") % 2 or before.count('"') % 2 else kept

    cmd = _DATA_HEREDOC_RE.sub(lambda m: drop(m, m.group("open") + m.group("close")), cmd)
    while True:
        out = _MESSAGE_ARG_RE.sub(lambda m: drop(m, m.group("head") + "''"), cmd)
        if out == cmd:
            return out
        cmd = out


# Recursion is judged per pipeline (v5.7.4): a '-r' in one command says nothing about a '/' in another.
_SHELL_WORD_RE = re.compile(r"(?:^|[\s|(/\\])(?:bash|sh|zsh|pwsh|powershell|source|eval|xargs)(?:\.exe)?(?=\s|$)", re.I)
_CODE_WORD_RE = re.compile(r"(?:^|[\s|(/\\])(?:python[0-9.]*|py|node|deno|bun|ruby|perl)(?:\.exe)?(?=\s|$)", re.I)
_SPAWN_RE = re.compile(r"\bsubprocess\b|\bos\.(?:system|popen|exec\w*|spawn\w*)\b|\bchild_process\b|\bexec(?:File)?Sync\b|\bsystem\s*\(", re.I)
_HEREDOC_OPEN_RE = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_]\w*)\1")
_ASSIGN_RE = re.compile(r"^\s*(?:export\s+)?\$?([A-Za-z_]\w*)\s*=\s*(\"[^\"$`]*\"|'[^']*'|[^\s;|&$`()'\"]+)\s*$")
# A walk whose target is unknown: a path that starts with a variable, or a command substitution.
_UNKNOWN_RE = re.compile(r"(?:^|[\s=])['\"]?[\\/]*\$(?!_\.)[A-Za-z_{(@*0-9]|\$\(|`(?=[^`\n]*`)")


def _split_pipelines(text: str) -> "list[tuple[str, list[tuple[str, bool]]]]":
    """Split at ; && || & and newlines outside quotes. Each item is (pipeline, [(heredoc body, quoted)]).
    An unbalanced quote keeps the rest in one piece, which is the stricter reading."""
    out, buf, bodies, pending = [], [], [], []
    quote, i, n = "", 0, len(text)

    def flush():
        if "".join(buf).strip() or bodies:
            out.append(("".join(buf), list(bodies)))
        buf.clear()
        bodies.clear()

    while i < n:
        c = text[i]
        if quote:
            if c == "\\" and quote == '"':
                buf.append(text[i:i + 2])
                i += 2
                continue
            quote = "" if c == quote else quote
        elif c == "\\":
            buf.append(text[i:i + 2])
            i += 2
            continue
        elif c in "'\"":
            quote = c
        elif text.startswith("<<", i) and _HEREDOC_OPEN_RE.match(text, i):
            m = _HEREDOC_OPEN_RE.match(text, i)
            pending.append((m.group(2), bool(m.group(1))))
            buf.append(m.group(0))
            i = m.end()
            continue
        elif c == "\n" and pending:
            i += 1
            for delim, quoted in pending:
                end = re.compile(r"^[ \t]*" + delim + r"[ \t]*\r?$", re.M).search(text, i)
                bodies.append((text[i:end.start() if end else n], quoted))
                i = end.end() + 1 if end else n
            pending.clear()
            flush()
            continue
        elif c in ";\n" or (c == "&" and text[i - 1:i] != ">" and text[i + 1:i + 2] != ">") or text.startswith("||", i):
            flush()
            i += 2 if text[i:i + 2] in ("||", "&&") else 1
            continue
        buf.append(c)
        i += 1
    flush()
    return out


def _pipeline_walks(text: str) -> "list[tuple[str, bool]]":
    """(part, is it a recursive walk) for every pipeline and heredoc body in the command."""
    out, env = [], {}

    def add(part: str, bodies) -> None:
        for name, value in env.items():
            part = re.sub(r"\$\{" + name + r"\}|\$" + name + r"(?!\w)", lambda _m: value, part)
        assigned = _ASSIGN_RE.match(part)
        if assigned:
            env[assigned.group(1)] = assigned.group(2).strip("'\"")
        shell = bool(_SHELL_WORD_RE.search(part))
        code = not shell and bool(_CODE_WORD_RE.search(part))
        inline = code and bool(_INLINE_CODE_RE.search(part))
        walks = bool(_CODE_WALK_RE.search(part))
        if not inline or _SPAWN_RE.search(part):
            walks = walks or bool(_RECURSIVE_RE.search(part))
        out.append((part, walks))
        for body, quoted in bodies:
            if shell or (not quoted and _UNKNOWN_RE.search(body)):
                for sub_part, sub_bodies in _split_pipelines(body):
                    add(sub_part, sub_bodies)
            elif code:
                out.append((body, bool(_CODE_WALK_RE.search(body) or (_SPAWN_RE.search(body) and _RECURSIVE_RE.search(body)))))
            else:
                out.append((body, False))  # stored or piped text: only direct paths matter

    for part, bodies in _split_pipelines(text):
        add(part, bodies)
    # A walk fed by something we cannot follow (a variable, a group, a loop) is judged on the whole command.
    if any(walks and (_UNKNOWN_RE.search(part) or re.match(r"\s*(?:\||\}|\)|done\b)", part)) for part, walks in out):
        out = [(text, True)]
    return out + [(_dequote(part), walks) for part, walks in out]


def _cd_bases(cmd: str, cwd: str) -> "list[str]":
    """The working directory plus every directory the command changes to, following 'cd' in order (v5.7.5):
    'cd a/b; cd ../..' ends where it started, not two levels above the start."""
    bases, here = [cwd], cwd
    for m in _CD_RE.finditer(cmd):
        target = _bare_posix_drive(_expand_env(m.group(2).strip()), "")
        here = _resolve(target, here)
        bases.append(here)
        # A subshell's cd does not carry over, so there the start folder is also possible.
        if re.search(r"\(\s*(?:cd|pushd)\s", cmd):
            bases.append(_resolve(target, cwd))
    return bases


# 'x ** 2' is an exponent, not a wildcard.
_POWER_RE = re.compile(r"(?<=[\w)\]]) ?\*\* ?(?=-?\d)")


def check_command(cmd: str, cwd: str | None = None) -> str | None:
    if not cmd:
        return None
    cwd = (cwd or os.getcwd()).replace("\\", "/")
    extra = _extra_protected_board_root()
    for variant in _command_variants(cmd):
        for pat, reason in PROTECTED_CMD_PATTERNS:
            if pat.search(variant):
                return reason
        if extra and extra in variant.replace("\\", "/").lower():
            return "Direct shell access to KANBAN_BOARD_ROOT is forbidden; use Kanban MCP tools."
    for variant in _command_variants(_strip_stored_text(cmd), dequote=False):
        writes = bool(_WRITE_RE.search(variant))
        # Relative paths and cd: resolve against the working dir and every directory the command changes to.
        bases = _cd_bases(variant, cwd)
        for part, recursive in _pipeline_walks(variant):
            tokens = _path_tokens(_POWER_RE.sub(" ", part))
            # A glob ('-g *.md', '-Filter *.md') filters files; it is not a search root.
            roots = [t for t in tokens[1:] if _looks_like_path(t) and not t.startswith("-") and not any(ch in t for ch in "*?[{")]
            if recursive and not roots and any(_reaches_secret_dir(b, True) for b in bases):
                # e.g. 'rg QA_PASSKEY' run from the home folder walks the working dir.
                return "A recursive search from here reaches the QA secret folder; run it on a narrower path."
            # A bare '/' or '\' is the drive root only when written as its own word ('grep -r x /'); a '/' left over
            # from splitting a sed expression or a quoted string is not a root.
            bare_root_word = bool(_BARE_ROOT_RE.search(part))
            for tok in tokens:
                tok = _bare_posix_drive(tok, part)
                if _DRIVE_RE.match(tok):  # 'C:' / 'C:\' (C220 F7): the drive root
                    tok = tok[:2] + "/"
                elif not _looks_like_path(tok) or tok.startswith("\\."):  # '\.qa_x' is a regex escape, not a path
                    continue
                if re.fullmatch(r"[\\/]+", tok):  # '/', '//', '\\' (C220 F6, F7)
                    if not bare_root_word:
                        continue
                    tok = "/"
                for base in bases:
                    r = _resolve(tok, base)
                    # A wildcard below a folder ('/*', '~/*', '~\*') walks that folder when the command recurses.
                    if recursive and any(ch in r for ch in "*?["):
                        prefix = re.split(r"[*?\[]", r, maxsplit=1)[0].rsplit("/", 1)[0] or "/"
                        if re.fullmatch(r"[A-Za-z]:", prefix):
                            prefix += "/"
                        if _reaches_secret_dir(_resolve(prefix, base), True):
                            return f"'{tok}' expands below a folder that holds the QA secrets, and the command recurses; narrow the path."
                    if _is_board_path(r):
                        return f"Shell access to the Kanban board '{tok}' (resolves to {r}) is forbidden; use Kanban MCP tools."
                    if _is_secret_path(r):
                        return f"Shell access to a QA secret or the kb-qa agent file '{tok}' is forbidden."
                    if re.search(r"(?:^|/)templates/kb-qa(?:-arbiter)?\.md$", r, re.I) and writes:
                        return "Modifying the QA agent templates via shell is forbidden; a human edits them."
                    if _wildcard_hits_secret(r):
                        return f"Wildcard '{tok}' can match a QA secret or kb-qa.md; name the files you need instead."
                    if _dynamic_name_in_secret_dir(r):
                        return f"'{tok}' builds a file name inside the QA secret folder at run time; name a literal file instead."
                    if _reaches_secret_dir(r, recursive):
                        return f"'{tok}' reaches the QA secret folder (directory read or recursive search); narrow the path."
    return None


def evaluate_claude(payload: dict) -> tuple[bool, str]:
    """Evaluate a Claude Code / Claude Desktop PreToolUse hook payload."""
    tool_name = str(payload.get("tool_name") or "")
    tool_input = payload.get("tool_input") or {}
    agent_type = str(payload.get("agent_type") or "").strip()
    cwd = str(payload.get("cwd") or os.getcwd())

    # Rule 1: Only kb-qa subagent may call kanban_qa (defense-in-depth alongside qa_passkey)
    if re.search(r"(?:^|__)kanban_qa$", tool_name):
        if agent_type not in QA_AGENT_TYPES:
            caller = agent_type or "main-agent"
            return False, (
                f"BLOCKED: '{tool_name}' is restricted exclusively to the 'kb-qa' subagent "
                f"(caller='{caller}'). Spawn subagent_type='kb-qa' to audit and certify tickets."
            )
        return True, ""

    # Rule 2: Block direct file edits/reads on board/, secrets, passkey, and kb-qa.md
    if tool_name in {"Write", "Edit", "MultiEdit", "NotebookEdit"}:
        target = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
        if is_protected_path(target) or (target and is_protected_path(_resolve(target, cwd))):
            return False, protected_write_message(target)

    if tool_name == "Read":
        target = str(tool_input.get("file_path") or "")
        if is_protected_read_path(target) or (target and is_protected_read_path(_resolve(target, cwd))):
            return False, f"BLOCKED: Reading protected QA secret/agent path '{target}' is forbidden."

    # Grep/Glob read file contents or names: same secret paths as Read.
    if tool_name in {"Grep", "Glob"}:
        keys = ("path", "pattern") if tool_name == "Glob" else ("path", "glob")  # Grep's pattern is a regex, not a path
        base = _expand_env(str(tool_input.get("path") or "")) or cwd
        targets = [str(tool_input.get(k) or "") for k in keys]
        sub = str(tool_input.get(keys[1]) or "")
        if sub:
            targets.append(base.rstrip("/\\") + "/" + _expand_env(sub))  # the glob is relative to path
        for target in targets:
            target = _expand_env(target)
            resolved = _resolve(target, cwd) if target else ""
            if (is_protected_read_path(target) or re.search(r"\.qa_(?:nonces|secret|passkey)", target, re.I)
                    # Glob only lists names; Grep reads contents, so a wildcard reaching kb-qa.md counts there.
                    or (resolved and (is_protected_read_path(resolved) or _is_secret_path(resolved)
                                      or (tool_name == "Grep" and _wildcard_hits_secret(resolved))))):
                return False, f"BLOCKED: Searching protected QA secret/agent path '{target}' is forbidden."
        if tool_name == "Grep":
            # Grep is recursive: a path at or above a secret folder reads kb-qa.md unless the glob rules it out.
            gpath = _resolve(base, cwd)
            glob = _expand_env(str(tool_input.get("glob") or ""))
            names = ("kb-qa.md", "kb-qa-arbiter.md") + SECRET_FILE_NAMES
            glob_excludes = bool(glob) and not any(_glob_re(glob.rsplit("/", 1)[-1].replace("**", "*")).fullmatch(n) for n in names)
            if _reaches_secret_dir(gpath, True) and not glob_excludes:
                return False, f"BLOCKED: Grep over '{base}' reaches the QA secret folder; narrow the path or the glob."

    # Rule 3: Block shell bypasses (every shell tool, not only Bash)
    if tool_name in SHELL_TOOLS:
        cmd = str(tool_input.get("command") or "")
        reason = check_command(cmd, cwd)
        if reason:
            return False, f"BLOCKED: {reason}"

    return True, ""


def evaluate_antigravity(payload: dict) -> tuple[bool, str]:
    """Evaluate an Antigravity PreToolUse hook payload.

    In v2.7, `kanban_qa` is enforced cryptographically inside `mcp_server.py` via the
    auto-rotating 144-bit `qa_passkey` injected solely into `~/.gemini/config/agents/kb-qa.md`.
    This hook guarantees no Antigravity agent can read `kb-qa.md`, `.qa_passkey`, `.qa_secret`,
    `.qa_nonces`, or tamper with `board/` or port 7890.
    """
    tc = payload.get("toolCall") or {}
    tool_name = str(tc.get("name") or "")
    args = tc.get("args") or {}

    if tool_name in {"write_to_file", "replace_file_content", "multi_replace_file_content", "write_file", "edit_file"}:
        target = str(args.get("TargetFile") or args.get("Path") or "")
        if is_protected_path(target):
            return False, protected_write_message(target)

    if tool_name in {"view_file", "read_file"}:
        target = str(args.get("AbsolutePath") or args.get("Path") or "")
        if is_protected_read_path(target):
            return False, f"BLOCKED: Reading protected QA secret/agent path '{target}' is forbidden."

    if tool_name == "run_command":
        cmd = str(args.get("CommandLine") or "")
        reason = check_command(cmd)
        if reason:
            return False, f"BLOCKED: {reason}"

    return True, ""


def main():
    client = ""
    argv = sys.argv[1:]
    for i, tok in enumerate(argv):
        if tok == "--client" and i + 1 < len(argv):
            client = argv[i + 1]
            break
        if tok.startswith("--client="):
            client = tok.split("=", 1)[1]
            break

    if client not in ("claude", "antigravity"):
        sys.stderr.write("Usage: guard.py --client <claude|antigravity>\n")
        sys.exit(2)

    raw = sys.stdin.read().strip()
    if not raw:
        sys.exit(0)

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(0)

    if client == "claude":
        allowed, reason = evaluate_claude(payload)
        if not allowed:
            out = {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            }
            sys.stdout.write(json.dumps(out) + "\n")
            sys.exit(2)
        sys.exit(0)
    else:
        allowed, reason = evaluate_antigravity(payload)
        if not allowed:
            sys.stdout.write(json.dumps({"decision": "deny", "reason": reason}) + "\n")
        else:
            sys.stdout.write(json.dumps({"decision": "allow"}) + "\n")
        sys.exit(0)


if __name__ == "__main__":
    # A guard bug must still deny the call (exit 2). A timeout does not block: the
    # hook has no onFailure, so a stalled machine cannot lock the agent out.
    try:
        main()
    except Exception as exc:
        sys.stderr.write(f"BLOCKED: kanban guard crashed ({type(exc).__name__}: {exc})\n")
        sys.exit(2)
