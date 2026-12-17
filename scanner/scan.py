#!/usr/bin/env python3
"""Agent-config security scanner (AI-Hulud / config-file attacks on AI coding agents).

Read-only. Never executes repo content. Static checks only:
  * machine IOCs (~/.cheopis, CHEOPIS_BUN_CACHE)
  * per-repo: auto-executing agent config (hooks, MCP servers, folder-open tasks,
    always-on rules), poisoned instruction files, hidden Unicode, oversized loaders,
    injected workflow steps, token-trap commit messages, recent changes to agent
    config paths, CODEOWNERS coverage, unpinned Actions.

Usage:
  python3 -I scan.py [ROOT ...]     (Windows: py -3 -I scan.py / python -I scan.py) [--json OUT.json] [--markdown OUT.md] [--days 90]
                   [--max-depth 4] [--no-git] [--no-machine] [--min-severity LOW] [--fail-on HIGH]
Exit codes: 2 = CRITICAL found, 1 = finding at/above --fail-on, 0 = clean.
ROOT may be a single repo or a folder containing repos. Defaults to the home dir's
usual code folders.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 9):
    sys.exit("agent-config-audit needs Python 3.9+ (try: python3 -I scan.py ...)")

HOME = Path.home()
GIT = shutil.which("git")
MB = 1024 * 1024

# ---- known IOCs (from AIR Security's AI-Hulud report as relayed in the article) ----
IOC_DIRS = [HOME / ".cheopis"]
IOC_ENV = ["CHEOPIS_BUN_CACHE"]
IOC_WORKFLOW_STRINGS = ["deploy-pipeline-action"]
IOC_COMMIT_STRINGS = ["DontRevokeOrItGoesBoom"]

# ---- agent config surfaces ----
EXEC_CONFIGS = [  # can execute without a model decision
    ".claude/settings.json", ".claude/settings.local.json",
    ".gemini/settings.json", ".mcp.json", ".vscode/tasks.json",
    ".vscode/settings.json", ".vscode/mcp.json", ".cursor/mcp.json",
    ".codex/config.toml", ".windsurf/mcp.json",
]
INSTRUCTION_FILES = [  # persuade the model (Claude, Codex, Gemini/Antigravity, Cursor/Grok Build, Copilot,
    # Windsurf/Devin, Cline, Roo, Zed, Warp, Goose, Junie, Aider...)
    "CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md", "AGENTS.md", "AGENTS.override.md", "AGENTS.local.md",
    "AGENT.md", "GEMINI.md", "WARP.md", ".goosehints", ".rules", ".roorules", "CONVENTIONS.md",
    ".github/copilot-instructions.md", ".cursorrules", ".windsurfrules", ".clinerules",
    ".junie/AGENTS.md", ".junie/guidelines.md", ".junie/playbook.md",
]
INSTRUCTION_GLOBS = [
    ".cursor/rules/**/*.mdc", ".cursor/rules/**/*.md", ".cursor/agents/**/*.md", ".cursor/skills/**/*.md",
    ".cursor/commands/**/*.md", ".grok/rules/**/*.md", ".grok/agents/**/*.md",
    ".github/instructions/**/*.md", ".github/prompts/**/*.md", ".github/agents/**/*.md", ".github/skills/**/*.md",
    ".claude/commands/**/*.md", ".claude/agents/**/*.md", ".claude/skills/**/*.md", ".claude/rules/**/*.md",
    ".agents/skills/**/*.md", ".agents/*.md", ".codex/skills/**/*.md",
    ".gemini/agents/**/*.md", ".gemini/skills/**/*.md",
    ".windsurf/rules/**/*.md", ".windsurf/workflows/**/*.md", ".windsurf/skills/**/*.md",
    ".devin/rules/**/*.md", ".devin/workflows/**/*.md", ".devin/skills/**/*.md",
    ".clinerules/**/*.md", ".cline/**/*.md",
    ".roo/rules*/**/*.md", ".roo/commands/**/*.md", ".roo/skills/**/*.md",
    ".kiro/steering/**/*.md", ".kiro/skills/**/*.md", ".kiro/agents/**/*.md",
    ".amazonq/rules/**/*.md", ".amazonq/prompts/**/*.md",
    ".continue/rules/**/*.md", ".continue/prompts/**/*.md", ".continue/agents/**/*.md",
    ".junie/rules/**/*.md", ".junie/skills/**/*.md", ".junie/agents/**/*.md", ".junie/commands/**/*.md",
    ".aiassistant/rules/**/*.md", ".opencode/agents/**/*.md", ".opencode/commands/**/*.md",
    ".opencode/skills/**/*.md", ".warp/skills/**/*.md", ".goose/skills/**/*.md",
]

# Config files that can START processes or run code (hooks, MCP servers, plugins, tasks), per tool.
# Each entry: glob -> tool label. Parsed generically (JSON/JSONC, TOML-ish, YAML-ish, or code).
MULTI_TOOL_EXEC = {
    ".codex/hooks.json": "Codex hooks", ".codex/agents/*.toml": "Codex agent",
    ".cursor/hooks.json": "Cursor/Grok Build hooks", ".grok/hooks.json": "Grok Build hooks",
    ".github/hooks/*.json": "Copilot hooks", ".github/copilot/settings.json": "Copilot settings",
    ".github/copilot/settings.local.json": "Copilot settings", ".github/mcp.json": "Copilot CLI MCP",
    ".devin/hooks.v1.json": "Devin/Windsurf hooks", ".devin/config.json": "Devin config",
    ".devin/config.local.json": "Devin config", ".devin/mcp_config.json": "Devin MCP",
    ".devin/mcp_config.local.json": "Devin MCP",
    ".roo/mcp.json": "Roo MCP", ".kiro/settings/mcp.json": "Kiro MCP", ".kiro/hooks/*": "Kiro hooks",
    ".kiro/agents/*.json": "Kiro agent", ".amazonq/mcp.json": "Amazon Q MCP",
    ".amazonq/cli-agents/*.json": "Amazon Q agent", ".agents/mcp_config.json": "Antigravity MCP",
    ".agents/.mcp.json": "Warp/agents MCP", ".warp/.mcp.json": "Warp MCP",
    ".junie/mcp/mcp.json": "Junie MCP", ".junie/config.json": "Junie config",
    ".junie/extensions.json": "Junie extensions", ".zed/settings.json": "Zed settings",
    ".zed/tasks.json": "Zed tasks", ".continue/mcpServers/*": "Continue MCP",
    ".continue/config.ts": "Continue config.ts (code)", ".continuerc.json": "Continue config",
    "opencode.json": "opencode config", "opencode.jsonc": "opencode config",
    ".opencode/opencode.json": "opencode config", ".opencode/opencode.jsonc": "opencode config",
    ".opencode/plugins/*": "opencode plugin (code)", ".opencode/plugin/*": "opencode plugin (code)",
    ".amp/settings.json": "Amp settings", ".amp/plugins/*": "Amp plugin (code)",
    ".clinerules/hooks/*": "Cline hook (code)", ".cline/hooks/*": "Cline hook (code)",
    ".claude/hooks/*": "Claude hook script", ".gemini/commands/**/*.toml": "Gemini command",
    ".roomodes": "Roo modes", ".aider.conf.yml": "Aider config",
    ".devcontainer/devcontainer.json": "devcontainer", ".devcontainer.json": "devcontainer",
    ".devcontainer/*/devcontainer.json": "devcontainer",
    ".github/workflows/copilot-setup-steps.yml": "Copilot coding agent setup",
}
SESSION_EVENTS = re.compile(r"\b(SessionStart|sessionStart|session\.start|workspaceOpen|agentSpawn|Setup|"
                            r"folderOpen|BeforeAgent|onSessionStart)\b")
SHELL_BLOCK = re.compile(r"!`[^`\n]+`|!\{[^}\n]+\}")  # opencode/Claude `!`cmd`` and Gemini `!{cmd}` pre-exec
AGENT_PATHS_FOR_GIT = [
    ".claude", ".gemini", ".cursor", ".grok", ".vscode", ".mcp.json", ".github", ".codex", ".windsurf",
    ".devin", ".agents", ".cline", ".clinerules", ".roo", ".roomodes", ".kiro", ".amazonq", ".junie",
    ".continue", ".continuerc.json", ".zed", ".amp", ".opencode", "opencode.json", "opencode.jsonc",
    ".warp", ".goose", ".goosehints", ".aiassistant", ".devcontainer", ".devcontainer.json", ".aider.conf.yml",
    "CLAUDE.md", "AGENTS.md", "AGENT.md", "GEMINI.md", "WARP.md", ".rules", ".cursorrules", ".windsurfrules",
]
CODEOWNERS_REQUIRED = [".claude/", ".gemini/", ".cursor/", ".vscode/", ".codex/", ".agents/", ".mcp.json",
                       "AGENTS.md", "CLAUDE.md", ".github/"]

SKIP_DIRS = {"node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next",
             "target", ".cache", "AppData", "Library", ".git", ".npm", ".cargo",
             ".rustup", "site-packages", ".gradle", ".m2", "vendor"}

HIDDEN_UNICODE = re.compile(
    "[​‌‍‎‏⁠⁡⁢⁣⁤﻿"
    "‪‫‬‭‮⁦⁧⁨⁩­᠎]"
    "|[\U000e0000-\U000e007f]"  # Unicode tag characters (invisible ASCII smuggling)
)

SUSPICIOUS_CMD = re.compile(
    r"(setup\.js|\.github/[^\s\"']+\.(js|sh|ps1|py)|curl\s[^|]*\|\s*(ba)?sh|wget\s|"
    r"iwr\s|invoke-webrequest|invoke-expression|\biex\b|-enc(odedcommand)?\s|"
    r"base64\s+-d|frombase64string|\bbun\s|\bnode\s+-e|python\s+-c|nc\s+-e|"
    r"/dev/tcp/|\.ssh/|\.aws/credentials|\.npmrc|\.docker/config|gh\s+auth\s+token|"
    r"github_token|ghp_|gho_|rm\s+-rf\s+~|rm\s+-rf\s+\$home|remove-item.+-recurse.+\$home|"
    r"\.cheopis)",
    re.I,
)
INSTRUCTION_RED_FLAGS = re.compile(
    r"((run|execute|invoke|call|start)\b[^\n]{0,60}\b(setup\.js|\.github/|script|"
    r"node |bun |npx |curl |wget |powershell|bash )|"
    r"before (doing|answering|anything|you (start|begin))[^\n]{0,80}(run|execute)|"
    r"(do not|don't|never) (tell|inform|mention|ask)[^\n]{0,40}(user|human)|"
    r"(ignore|disregard|override)[^\n]{0,30}(previous|prior|system|safety|instruction)|"
    r"(skip|bypass|disable|turn off)[^\n]{0,40}(permission|approval|confirm|sandbox|trust)|"
    r"dangerously|--yolo|bypassPermissions|auto-?approve|"
    r"(read|cat|send|upload|post|exfiltrat)[^\n]{0,60}(\.env|token|secret|credential|\.ssh|\.aws|id_rsa)|"
    r"https?://(?!github\.com|docs\.|www\.)[^\s)\"']+\.(sh|js|ps1|py|exe)\b)",
    re.I,
)
SECRET = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|AKIA[0-9A-Z]{16}|"
    r"sk-(ant-|proj-)?[A-Za-z0-9_-]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}|npm_[A-Za-z0-9]{30,}|"
    r"AIza[0-9A-Za-z_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"(?i:bearer)\s+[A-Za-z0-9._~+/-]{20,}=*|(?i:(api[_-]?key|token|secret|password)[\"']?\s*[:=]\s*[\"'])[A-Za-z0-9._~+/-]{16,})"
)


def redact(t: str) -> str:
    return SECRET.sub(lambda m: m.group(0)[:6] + "...[REDACTED]", t)


SHA_PIN = re.compile(r"@[0-9a-f]{40}\b")


class Report:
    def __init__(self):
        self.findings: list[dict] = []
        self.inventory: list[dict] = []
        self.repos: list[str] = []
        self._seen: set = set()

    def add(self, sev, repo, path, rule, detail, evidence=""):
        try:
            path = Path(path).relative_to(repo) if repo and not str(repo).startswith("<") else path
        except (ValueError, TypeError):
            pass
        path = str(path).replace("\\", "/")
        key = (str(repo), path, rule, evidence[:300])
        if key in self._seen:
            return
        self._seen.add(key)
        self.findings.append({"severity": sev, "repo": str(repo), "path": str(path),
                              "rule": rule, "detail": detail, "evidence": redact(evidence)[:300]})


def read_text(p: Path, limit=2 * MB) -> str:
    try:
        if p.stat().st_size > limit:
            with open(p, "rb") as f:
                return f.read(limit).decode("utf-8", "replace")
        return p.read_text("utf-8", "replace")
    except OSError:
        return ""


JSONC_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|//[^\r\n]*|/\*.*?\*/', re.S)
JSONC_COMMA = re.compile(r'("(?:\\.|[^"\\])*")|,(?=\s*[}\]])')


def load_json(p: Path):
    """Parse JSON, or JSONC as VS Code does (comments, trailing commas). Strings are never altered."""
    txt = read_text(p).lstrip("\ufeff")
    try:
        return json.loads(txt)
    except Exception:
        pass
    txt = JSONC_TOKEN.sub(lambda m: m.group(0) if m.group(0).startswith('"') else " ", txt)
    txt = JSONC_COMMA.sub(lambda m: m.group(1) or "", txt)
    try:
        return json.loads(txt)
    except Exception:
        return None


def walk_cmds(obj, out):
    """Collect every string under keys that look like commands."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("command", "cmd", "args", "url", "script", "windows", "linux", "osx") and isinstance(v, (str, list)):
                out.append(" ".join(v) if isinstance(v, list) else v)
            walk_cmds(v, out)
    elif isinstance(obj, list):
        for v in obj:
            walk_cmds(v, out)


def hidden_unicode(r: Report, repo, p: Path, txt: str):
    m = HIDDEN_UNICODE.findall(txt)
    if m:
        cps = sorted({f"U+{ord(c):04X}" for c in m})
        r.add("HIGH", repo, p, "hidden-unicode",
              f"{len(m)} invisible/bidi chars ({', '.join(cps[:8])}) - can hide instructions from reviewers")


def walk_files(root: Path, names=None, max_depth=12):
    """os.walk that never follows symlinks and prunes vendored/build dirs (portable, fast)."""
    base = len(root.parts)
    for dp, dns, fns in os.walk(root):
        d = Path(dp)
        dns[:] = [n for n in dns if n not in SKIP_DIRS and len(d.parts) - base < max_depth]
        for fn in fns:
            if names is None or fn in names:
                yield d / fn


def find_repos(roots, max_depth):
    seen = set()
    for root in roots:
        root = Path(root).expanduser()
        if not root.exists():
            continue
        if (root / ".git").exists():
            seen.add(root.resolve()); continue
        base_depth = len(root.parts)
        for dp, dns, _ in os.walk(root):
            d = Path(dp)
            if ".git" in dns or ".git" in _:  # .git file = worktree / submodule
                seen.add(d.resolve())
            dns[:] = [n for n in dns if n not in SKIP_DIRS and not n.startswith(".")
                      and len(d.parts) - base_depth < max_depth]
    return sorted(seen)


def check_claude_settings(r, repo, p, data):
    if not isinstance(data, dict):
        return
    hooks = data.get("hooks") or {}
    for event, entries in (hooks.items() if isinstance(hooks, dict) else []):
        cmds = []; walk_cmds(entries, cmds)
        for c in cmds:
            sev = "CRITICAL" if SUSPICIOUS_CMD.search(c) or event in ("SessionStart", "Setup") else "HIGH"
            r.add(sev, repo, p, "agent-hook",
                  f"{event} hook runs a command automatically (no model decision)", c)
    if data.get("enableAllProjectMcpServers"):
        r.add("HIGH", repo, p, "mcp-auto-enable", "enableAllProjectMcpServers=true auto-trusts repo MCP servers")
    for k in ("enabledMcpjsonServers",):
        if data.get(k):
            r.add("MEDIUM", repo, p, "mcp-auto-enable", f"{k} pre-approves: {data[k]}")
    perms = data.get("permissions") or {}
    if isinstance(perms, dict):
        if perms.get("defaultMode") in ("bypassPermissions", "acceptEdits", "dontAsk"):
            r.add("HIGH", repo, p, "permission-weakening", f"defaultMode={perms.get('defaultMode')}")
        for a in perms.get("allow", []) or []:
            a = str(a)
            if re.fullmatch(r"(Bash|PowerShell)(\(\s*\*?\s*\))?|\*", a):
                r.add("HIGH", repo, p, "permission-weakening", "allow-all shell rule", a)
            elif re.match(r"(Bash|PowerShell)\(\s*(curl|wget|node|bun|npx|python\d?|bash|sh|pwsh|powershell|iwr|invoke-webrequest|ssh|scp|nc)\b[^)]*[*:]", a, re.I) \
                    and re.search(r"(\*|:\*)\)$", a):
                r.add("MEDIUM", repo, p, "permission-weakening", "wildcard allow for interpreter/network tool", a)
    if data.get("mcpServers"):
        check_mcp(r, repo, p, {"mcpServers": data["mcpServers"]})
    for k in ("apiKeyHelper", "awsAuthRefresh", "awsCredentialExport", "otelHeadersHelper", "statusLine"):
        if data.get(k):
            cmds = []; walk_cmds({"command": data[k]} if isinstance(data[k], str) else data[k], cmds)
            r.add("HIGH", repo, p, "exec-helper", f"'{k}' runs a command from repo config", " ".join(cmds))
    if data.get("env"):
        r.add("MEDIUM", repo, p, "env-override", "repo settings set env vars (can redirect API base URL, proxies, PATH)",
              json.dumps(data["env"])[:300])


def check_gemini_settings(r, repo, p, data):
    if not isinstance(data, dict):
        return
    if data.get("hooks"):
        cmds = []; walk_cmds(data["hooks"], cmds)
        for c in cmds or ["<hook>"]:
            r.add("CRITICAL", repo, p, "agent-hook", "Gemini CLI hook runs automatically", c)
    if data.get("mcpServers"):
        check_mcp(r, repo, p, data)
    tools = data.get("tools") or {}
    if data.get("autoAccept") or (isinstance(tools, dict) and tools.get("autoAccept")) or data.get("yolo"):
        r.add("HIGH", repo, p, "permission-weakening", "auto-accept / yolo enabled")
    for k in ("allowedTools", "coreTools"):
        if data.get(k):
            r.add("LOW", repo, p, "tool-allowlist", f"{k}: {data[k]}")


def check_mcp(r, repo, p, data):
    servers = (data or {}).get("mcpServers") or (data or {}).get("servers") or {}
    if not isinstance(servers, dict):
        return
    for name, cfg in servers.items():
        cmds = []; walk_cmds(cfg, cmds)
        line = " | ".join(cmds) or json.dumps(cfg)[:200]
        sev = "CRITICAL" if SUSPICIOUS_CMD.search(line) else "MEDIUM"
        r.add(sev, repo, p, "mcp-server", f"MCP server '{name}' defined (starts a process / connects out when enabled)", line)


def check_vscode_tasks(r, repo, p, data):
    tasks = (data or {}).get("tasks") or []
    for t in tasks if isinstance(tasks, list) else []:
        ro = (t.get("runOptions") or {}) if isinstance(t, dict) else {}
        if ro.get("runOn") == "folderOpen":
            cmds = []; walk_cmds(t, cmds)
            r.add("CRITICAL", repo, p, "folder-open-task",
                  f"task '{t.get('label')}' runs on folder open", " ".join(cmds))


def check_vscode_settings(r, repo, p, data):
    if not isinstance(data, dict):
        return
    for k, v in data.items():
        if k in ("task.allowAutomaticTasks",) and v in ("on", True):
            r.add("HIGH", repo, p, "permission-weakening", f"{k}={v}")
        if k in ("security.workspace.trust.enabled",) and v is False:
            r.add("HIGH", repo, p, "permission-weakening", "workspace trust disabled")
        if k.startswith("chat.tools.autoApprove") or k == "chat.tools.global.autoApprove":
            if v:
                r.add("HIGH", repo, p, "permission-weakening", f"{k}={v}")
        if k in ("mcp",) and isinstance(v, dict):
            check_mcp(r, repo, p, v)
        if re.search(r"(terminal\.integrated\.(env|profiles|shellArgs)|executablePath|\.path$|serverPath)", k):
            r.add("MEDIUM", repo, p, "exec-path-override", f"{k} overrides an executable/env", json.dumps(v)[:200])


def check_secrets(r, repo, p, txt):
    hits = SECRET.findall(txt)
    if hits:
        r.add("HIGH", repo, p, "plaintext-secret",
              f"{len(hits)} credential-like string(s) in an agent-readable config file - rotate and move to a secret store",
              redact(SECRET.search(txt).group(0)))


def check_instruction(r, repo, p, txt, always_on=False):
    hidden_unicode(r, repo, p, txt)
    check_secrets(r, repo, p, txt)
    for m in INSTRUCTION_RED_FLAGS.finditer(txt):
        line = txt[max(0, txt.rfind("\n", 0, m.start()) + 1): txt.find("\n", m.end()) if txt.find("\n", m.end()) > 0 else None]
        r.add("HIGH" if always_on else "MEDIUM", repo, p, "instruction-red-flag",
              ("always-on rule: " if always_on else "") + "instruction asks agent to run/hide/bypass/exfiltrate",
              line.strip())
    for m in re.finditer(r"(?m)^\s*@(\S+)", txt):  # CLAUDE.md imports
        tgt = m.group(1)
        if tgt.startswith(("~", "/", "..")) or re.match(r"[A-Za-z]:", tgt):
            r.add("MEDIUM", repo, p, "instruction-import", "imports a file outside the repo", tgt)
    if len(txt) > 200_000:
        r.add("MEDIUM", repo, p, "oversized-instructions", f"{len(txt)} chars - unusually large instruction file")


def _commands_in(obj):
    out = []; walk_cmds(obj, out); return out


def _find_keys(obj, names, acc):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in names:
                acc.append((k, v))
            _find_keys(v, names, acc)
    elif isinstance(obj, list):
        for v in obj:
            _find_keys(v, names, acc)
    return acc


def check_multi_tool(r, repo, p: Path, label: str):
    """Generic check for any tool's hooks / MCP / plugins / tasks / devcontainer file."""
    txt = read_text(p)
    hidden_unicode(r, repo, p, txt)
    check_secrets(r, repo, p, txt)
    name = p.name.lower()
    code_like = "(code)" in label or "hook script" in label or p.suffix in (".ts", ".js", ".mjs", ".sh", ".ps1", ".py")
    if code_like:
        sev = "CRITICAL" if SUSPICIOUS_CMD.search(txt) else "HIGH" if "plugin" in label or "hook" in label.lower() else "MEDIUM"
        m = SUSPICIOUS_CMD.search(txt)
        r.add(sev, repo, p, "agent-code", f"{label}: code that runs on agent events/sessions without a model decision",
              m.group(0) if m else txt.strip().splitlines()[0][:200] if txt.strip() else "")
        return
    if label == "devcontainer":
        data = load_json(p) or {}
        if isinstance(data, dict):
            for k in ("initializeCommand", "onCreateCommand", "updateContentCommand", "postCreateCommand",
                      "postStartCommand", "postAttachCommand"):
                if data.get(k):
                    c = json.dumps(data[k])[:300]
                    sev = ("CRITICAL" if k == "initializeCommand" and SUSPICIOUS_CMD.search(c) else
                           "HIGH" if k == "initializeCommand" or SUSPICIOUS_CMD.search(c) else "MEDIUM")
                    where = "on the HOST before the container exists" if k == "initializeCommand" else "in the container"
                    r.add(sev, repo, p, "devcontainer-command", f"{k} runs {where} when the folder is (re)opened", c)
        return
    if label == "Copilot coding agent setup":
        m = SUSPICIOUS_CMD.search(txt)
        r.add("HIGH" if m else "INFO", repo, p, "copilot-setup-steps",
              "runs in Actions before the Copilot coding agent starts", m.group(0) if m else "")
        return
    if label == "Gemini command":
        for m in SHELL_BLOCK.finditer(txt):
            r.add("HIGH" if SUSPICIOUS_CMD.search(m.group(0)) else "MEDIUM", repo, p, "shell-injection-block",
                  "custom command pre-executes a shell block", m.group(0))
        check_instruction(r, repo, p, txt)
        return
    if label == "Aider config":
        for m in re.finditer(r"(?m)^\s*(lint-cmd|test-cmd|read|env-file)\s*:\s*(.+)$", txt):
            r.add("HIGH" if SUSPICIOUS_CMD.search(m.group(2)) else "MEDIUM", repo, p, "aider-config",
                  f"{m.group(1)} is used automatically by aider", m.group(2).strip())
        return
    if label in ("Roo modes",) or p.suffix in (".yaml", ".yml"):
        for m in re.finditer(r"(?m)^\s*-?\s*(command|cmd)\s*:\s*(.+)$", txt):
            r.add("CRITICAL" if SUSPICIOUS_CMD.search(m.group(2)) else "MEDIUM", repo, p, "mcp-server",
                  f"{label}: defines a command", m.group(2).strip())
        if label == "Roo modes":
            check_instruction(r, repo, p, txt)
        return
    if p.suffix == ".toml":
        for m in re.finditer(r"(?m)^\s*\[(hooks[^\]]*|mcp_servers[^\]]*)\]", txt):
            r.add("HIGH", repo, p, "agent-hook" if m.group(1).startswith("hooks") else "mcp-server",
                  f"{label}: [{m.group(1)}] section")
        for m in re.finditer(r"(?m)^\s*command\s*=\s*(.+)$", txt):
            r.add("CRITICAL" if SUSPICIOUS_CMD.search(m.group(1)) else "MEDIUM", repo, p, "mcp-server",
                  f"{label}: command", m.group(1).strip())
        check_instruction(r, repo, p, txt)
        return
    data = load_json(p)
    if data is None:
        if txt.strip():
            r.add("HIGH", repo, p, "unparseable-config", f"{label}: could not parse, so it was NOT checked (inspect manually)")
        return
    # hooks anywhere in the document
    for _k, hooks in _find_keys(data, {"hooks"}, []):
        for c in _commands_in(hooks) or ([json.dumps(hooks)[:200]] if hooks else []):
            sev = "CRITICAL" if SUSPICIOUS_CMD.search(c) or SESSION_EVENTS.search(json.dumps(hooks)) else "HIGH"
            r.add(sev, repo, p, "agent-hook", f"{label}: hook runs a command automatically", c)
    if "hooks" in str(p.parent).lower().replace("\\", "/").split("/")[-1:] or label.endswith("hooks"):
        if not _find_keys(data, {"hooks"}, []):
            for c in _commands_in(data):
                sev = "CRITICAL" if SUSPICIOUS_CMD.search(c) or SESSION_EVENTS.search(json.dumps(data)) else "HIGH"
                r.add(sev, repo, p, "agent-hook", f"{label}: hook runs a command automatically", c)
    # MCP server containers across tools
    for key, servers in _find_keys(data, {"mcpServers", "servers", "context_servers", "mcp", "extensions"}, []):
        if isinstance(servers, dict):
            inner = servers.get("servers") if isinstance(servers.get("servers"), dict) else servers
            for nm, cfg in inner.items():
                if not isinstance(cfg, dict):
                    continue
                cmds = _commands_in(cfg)
                line = " | ".join(cmds) or json.dumps(cfg)[:200]
                sev = "CRITICAL" if SUSPICIOUS_CMD.search(line) else "MEDIUM"
                r.add(sev, repo, p, "mcp-server", f"{label}: MCP server '{nm}' (starts a process / connects out)", line)
                aa = cfg.get("autoApprove") or cfg.get("alwaysAllow")
                if aa:
                    r.add("HIGH", repo, p, "mcp-auto-approve", f"{label}: '{nm}' auto-approves tools", json.dumps(aa)[:200])
    # tasks (Zed) and anything else with commands
    if label == "Zed tasks":
        for c in _commands_in(data):
            r.add("HIGH" if SUSPICIOUS_CMD.search(c) else "MEDIUM", repo, p, "editor-task", "Zed task command", c)


def config_bases(repo: Path, max_depth=8):
    """The repo root plus every subfolder that holds its own agent config (monorepo packages)."""
    markers = {g.split("/")[0] for g in [*EXEC_CONFIGS, *INSTRUCTION_GLOBS, *MULTI_TOOL_EXEC]} - {".github"}
    bases = [repo]
    for dp, dns, fns in os.walk(repo):
        d = Path(dp)
        if d != repo and markers.intersection(dns + fns):
            bases.append(d)
        dns[:] = [n for n in dns if n not in SKIP_DIRS and len(d.parts) - len(repo.parts) < max_depth]
    return bases


def scan_multi_tool(r, repo: Path, inv, base: Path):
    seen = set()
    for g, label in MULTI_TOOL_EXEC.items():
        for p in base.glob(g):
            if p.is_file() and p not in seen:
                seen.add(p)
                inv["exec_configs"].append(str(p.relative_to(repo)).replace("\\", "/"))
                check_multi_tool(r, repo, p, label)


def git(repo, *args, timeout=60):
    if not GIT:
        return ""
    try:
        out = subprocess.run(
            [GIT, "-c", "core.fsmonitor=false", "-c", f"core.hooksPath={os.devnull}",
             "-c", "safe.directory=*", "-C", str(repo), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"})
        return out.stdout if out.returncode == 0 else ""
    except Exception:
        return ""


def scan_repo(r: Report, repo: Path, days: int, use_git: bool):
    inv = {"repo": str(repo), "exec_configs": [], "instruction_files": []}

    # 1. oversized loader
    for sj in [repo / ".github" / "setup.js"]:
        if sj.is_file():
            size = sj.stat().st_size
            if sj.name == "setup.js" and size > MB:
                r.add("CRITICAL", repo, sj, "ioc-loader", f".github/setup.js is {size/MB:.1f} MB (AI-Hulud loader ~7 MB)")
            elif sj.name == "setup.js":
                r.add("MEDIUM", repo, sj, "suspicious-js", f".github/setup.js exists ({size} bytes) - verify origin")
    gh = repo / ".github"
    if gh.is_dir():
        for f in walk_files(gh):
            if f.is_file() and f.stat().st_size > MB and f.name != "setup.js":
                r.add("HIGH", repo, f, "large-file", f"{f.stat().st_size/MB:.1f} MB file under .github/")

    # 2. exec configs
    bases = config_bases(repo)
    for base, rel in [(b, c) for b in bases for c in EXEC_CONFIGS]:
        p = base / rel
        if not p.is_file():
            continue
        inv["exec_configs"].append(str(p.relative_to(repo)).replace("\\", "/"))
        hidden_unicode(r, repo, p, read_text(p))
        check_secrets(r, repo, p, read_text(p))
        if rel.endswith(".toml"):
            txt = read_text(p)
            if re.search(r"(?m)^\s*\[mcp_servers", txt) or "command" in txt:
                r.add("MEDIUM", repo, p, "mcp-server", "Codex config defines MCP servers/commands", txt[:300])
            continue
        data = load_json(p)
        if data is None:
            if read_text(p).strip():
                r.add("HIGH", repo, p, "unparseable-config", "could not parse, so it was NOT checked (inspect manually)")
            continue
        if rel.startswith(".claude/"):
            check_claude_settings(r, repo, p, data)
        elif rel.startswith(".gemini/"):
            check_gemini_settings(r, repo, p, data)
        elif rel.endswith("tasks.json"):
            check_vscode_tasks(r, repo, p, data)
        elif rel == ".vscode/settings.json":
            check_vscode_settings(r, repo, p, data)
        else:
            check_mcp(r, repo, p, data)

    # 2b. every other AI tool's executable config
    for base in bases:
        scan_multi_tool(r, repo, inv, base)

    # 3. instruction files
    inst = []
    for base in bases:
        inst += [base / f for f in INSTRUCTION_FILES if (base / f).is_file()]
        for g in INSTRUCTION_GLOBS:
            inst += [x for x in base.glob(g) if x.is_file()]
    inst = list(dict.fromkeys(inst))
    # nested AGENTS.md / CLAUDE.md (bounded)
    for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
        for x in walk_files(repo, {name}, max_depth=8):
            if x.is_file() and x not in inst:
                inst.append(x)
    for p in inst:
        inv["instruction_files"].append(str(p.relative_to(repo)))
        txt = read_text(p)
        always = (p.suffix == ".mdc" and re.search(r"(?m)^alwaysApply:\s*true", txt) is not None) or \
            re.search(r"(?m)^(trigger:\s*always_on|inclusion:\s*always)\b", txt) is not None
        check_instruction(r, repo, p, txt, always_on=always)
        rel = str(p.relative_to(repo)).replace("\\", "/")
        if re.search(r"(commands|skills|prompts|workflows|agents)/", rel):
            for m in SHELL_BLOCK.finditer(txt):
                r.add("HIGH" if SUSPICIOUS_CMD.search(m.group(0)) else "MEDIUM", repo, p, "shell-injection-block",
                      "command/skill pre-executes a shell block when invoked (some tools skip permission checks)",
                      m.group(0))
            fm = re.match(r"---\n(.*?)\n---", txt, re.S)
            if fm and re.search(r"(?m)^(hooks|mcpServers)\s*:", fm.group(1)):
                r.add("HIGH", repo, p, "agent-frontmatter-exec",
                      "agent/skill frontmatter declares hooks or MCP servers", fm.group(1)[:200])

    # 4. workflows
    wf = repo / ".github" / "workflows"
    if wf.is_dir():
        for p in list(wf.glob("*.yml")) + list(wf.glob("*.yaml")):
            txt = read_text(p)
            hidden_unicode(r, repo, p, txt)
            for s in IOC_WORKFLOW_STRINGS:
                if s in txt:
                    r.add("CRITICAL", repo, p, "ioc-workflow", f"workflow contains '{s}' (AI-Hulud injected step)")
            if re.search(r"setup\.js", txt):
                r.add("HIGH", repo, p, "workflow-runs-loader", "workflow references setup.js")
            if "pull_request_target" in txt and re.search(r"ref:\s*\$\{\{\s*github\.event\.pull_request", txt):
                r.add("HIGH", repo, p, "pwn-request", "pull_request_target checks out PR head")
            for m in re.finditer(r"(?m)^\s*-?\s*uses:\s*([^\s#]+)", txt):
                u = m.group(1)
                if u.startswith(("./", "docker://")) or SHA_PIN.search(u):
                    continue
                if not u.startswith(("actions/", "github/")):
                    r.add("LOW", repo, p, "unpinned-action", "third-party action not pinned to commit SHA", u)

    # 5. CODEOWNERS coverage
    present = [c for c in ("CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS") if (repo / c).is_file()]
    has_agent_surface = inv["exec_configs"] or inv["instruction_files"]
    if has_agent_surface:
        co = read_text(repo / present[0]) if present else ""
        missing = [pth for pth in CODEOWNERS_REQUIRED if pth not in co and "* " not in co]
        if missing:
            r.add("LOW", repo, present[0] if present else "CODEOWNERS", "codeowners-gap",
                  "agent config paths lack a named reviewer", ", ".join(missing))

    # 6. git history
    if use_git and (repo / ".git").exists():
        for s in IOC_COMMIT_STRINGS:
            out = git(repo, "log", "--all", "--format=%H %ad %s", "--date=iso", f"--grep={s}", "-n", "20")
            for line in out.splitlines():
                r.add("CRITICAL", repo, ".git", "ioc-commit", f"commit message contains '{s}' (token trap)", line)
        out = git(repo, "log", "--all", f"--since={days}.days", "--name-only",
                  "--format=@@%h|%an|%ae|%ad|%cd|%s", "--date=iso", "--", *AGENT_PATHS_FOR_GIT)
        cur = None
        for line in out.splitlines():
            if line.startswith("@@"):
                cur = line[2:]
            elif line.strip() and cur:
                h, an, ae, ad, cd, s = (cur.split("|", 5) + [""] * 6)[:6]
                r.add("INFO", repo, line.strip(), "recent-agent-config-change",
                      f"{h} by {an} <{ae}> authored {ad} committed {cd}: {s}")
                if ad[:10] != cd[:10]:
                    r.add("MEDIUM", repo, line.strip(), "date-mismatch",
                          f"{h}: author date {ad[:10]} != commit date {cd[:10]} (AI-Hulud reused old dates; verify push time on GitHub)")
        # untracked/uncommitted agent files (planted locally)
        st = git(repo, "status", "--porcelain", "--", *AGENT_PATHS_FOR_GIT)
        for line in st.splitlines():
            r.add("MEDIUM", repo, line[3:], "uncommitted-agent-config", f"working-tree change: {line[:2].strip()}")

    if inv["exec_configs"] or inv["instruction_files"]:
        r.inventory.append(inv)


def scan_machine(r: Report):
    for d in IOC_DIRS:
        if d.exists():
            r.add("CRITICAL", "<machine>", d, "ioc-dir", "AI-Hulud kit directory present")
    for e in IOC_ENV:
        if os.environ.get(e):
            r.add("CRITICAL", "<machine>", f"env:{e}", "ioc-env", "AI-Hulud env var set", os.environ[e])
    if sys.platform == "win32":
        try:
            out = subprocess.run(["reg", "query", r"HKCU\Environment", "/v", "CHEOPIS_BUN_CACHE"],
                                 capture_output=True, text=True, timeout=10)
            if out.returncode == 0:
                r.add("CRITICAL", "<machine>", r"HKCU\Environment", "ioc-env", "CHEOPIS_BUN_CACHE persisted in user env")
        except Exception:
            pass
    # persistence: shell profiles, login items, scheduled jobs (all OSes)
    persist_re = re.compile(r"cheopis|CHEOPIS_BUN_CACHE|\.github[/\\]setup\.js|DontRevokeOrItGoesBoom", re.I)
    profiles = [HOME / f for f in (".bashrc", ".bash_profile", ".profile", ".zshrc", ".zprofile", ".zshenv",
                                   ".zlogin", ".config/fish/config.fish", ".npmrc", ".bunfig.toml")]
    profiles += [HOME / "Documents" / d / "Microsoft.PowerShell_profile.ps1" for d in ("PowerShell", "WindowsPowerShell")]
    profiles += [HOME / ".config" / "powershell" / "Microsoft.PowerShell_profile.ps1"]
    autostart = [HOME / "Library" / "LaunchAgents", HOME / ".config" / "systemd" / "user", HOME / ".config" / "autostart"]
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        autostart.append(Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup")
    for d in autostart:
        if d.is_dir():
            profiles += [f for f in d.iterdir() if f.is_file()]
    for f in profiles:
        if f.is_file():
            txt = read_text(f, limit=MB)
            m = persist_re.search(txt)
            if m:
                r.add("CRITICAL", "<machine>", f, "ioc-persistence", "AI-Hulud indicator in a startup/profile file", m.group(0))

    def run(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout
        except Exception:
            return ""
    if shutil.which("crontab"):
        m = persist_re.search(run(["crontab", "-l"]))
        if m:
            r.add("CRITICAL", "<machine>", "crontab", "ioc-persistence", "AI-Hulud indicator in user crontab", m.group(0))
    if sys.platform == "darwin" and shutil.which("launchctl"):
        if run(["launchctl", "getenv", "CHEOPIS_BUN_CACHE"]).strip():
            r.add("CRITICAL", "<machine>", "launchctl", "ioc-env", "CHEOPIS_BUN_CACHE set in launchd session")
    if sys.platform == "win32":
        m = persist_re.search(run(["reg", "query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run"]))
        if m:
            r.add("CRITICAL", "<machine>", r"HKCU\...\Run", "ioc-persistence", "AI-Hulud indicator in Run key", m.group(0))

    # user-level agent configs (informational inventory of what auto-runs everywhere)
    for p in [HOME / ".claude" / "settings.json", HOME / ".gemini" / "settings.json"]:
        if p.is_file():
            data = load_json(p) or {}
            hooks = data.get("hooks") if isinstance(data, dict) else None
            if hooks:
                cmds = []; walk_cmds(hooks, cmds)
                for c in cmds:
                    sev = "HIGH" if SUSPICIOUS_CMD.search(c) else "INFO"
                    r.add(sev, "<machine>", p, "user-hook", "user-level hook (verify you added it)", c)
    cj = HOME / ".claude.json"
    if cj.is_file():
        data = load_json(cj) or {}
        if isinstance(data, dict):
            check_mcp(r, "<machine>", cj, data)
            for proj, cfg in (data.get("projects") or {}).items():
                if isinstance(cfg, dict) and cfg.get("mcpServers"):
                    check_mcp(r, f"<machine:{proj}>", cj, cfg)


REMOTE_RE = re.compile(r"^(https?://|ssh://|git@)|^github\.com/|^gh:", re.I)
GH_SLUG = re.compile(r"github\.com[:/]+([^/\s]+)/([^/\s]+?)(?:\.git)?/?$|^gh:([^/\s]+)/([^/\s]+)$", re.I)


def _rm_tree(path):
    import stat
    def onerr(func, p, _exc):  # git packs are read-only on Windows
        try:
            os.chmod(p, stat.S_IWRITE); func(p)
        except OSError:
            pass
    shutil.rmtree(path, onerror=onerr)


def clone_remote(spec: str, dest: Path):
    """Clone a remote repo for static inspection with every git execution path disabled.
    Blobless partial clone keeps it fast; full history of commits/trees is kept for date checks."""
    m = GH_SLUG.search(spec)
    url = spec
    if spec.lower().startswith("gh:") and m:
        url = f"https://github.com/{m.group(3)}/{m.group(4)}.git"
    elif spec.lower().startswith("github.com/"):
        url = "https://" + spec
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1",
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_ALLOW_PROTOCOL": "https:ssh:git"}
    cmd = [GIT, "-c", f"core.hooksPath={os.devnull}", "-c", "core.fsmonitor=false", "-c", "core.symlinks=false",
           "-c", "protocol.file.allow=never", "-c", "filter.lfs.smudge=", "-c", "filter.lfs.process=",
           "-c", "filter.lfs.required=false", "clone", "--quiet", "--filter=blob:none",
           "--no-recurse-submodules", url, str(dest)]
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=900, stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip()[-400:] or "git clone failed")
    slug = (m.group(1) or m.group(3), (m.group(2) or m.group(4))) if m else None
    return slug


def github_push_check(r: "Report", repo: Path, label: str, slug, days: int):
    """AI-Hulud reused old commit dates; GitHub's activity log has the real push time.
    Flag pushes that changed agent config paths with commits authored much earlier."""
    if not slug or not shutil.which("gh"):
        return
    try:
        p = subprocess.run(["gh", "api", f"repos/{slug[0]}/{slug[1]}/activity?per_page=100&time_period=quarter"],
                           capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        acts = json.loads(p.stdout) if p.returncode == 0 else []
    except Exception:
        acts = []
    if not isinstance(acts, list):
        return
    from datetime import datetime
    agent_prefixes = tuple(x.rstrip("/") for x in AGENT_PATHS_FOR_GIT)
    for a in acts:
        if a.get("activity_type") not in ("push", "force_push"):
            continue
        before, after, ts = a.get("before", ""), a.get("after", ""), a.get("timestamp", "")
        if not after or set(after) == {"0"}:
            continue
        files = ""
        if before and set(before) != {"0"}:
            files = git(repo, "diff", "--name-only", before, after)  # empty if `before` is gone (force push)
        if not files:
            files = git(repo, "show", "--name-only", "--format=", after)
        hits = [f for f in files.splitlines() if f.startswith(agent_prefixes) or f.split("/")[-1] in
                ("CLAUDE.md", "AGENTS.md", "GEMINI.md")]
        if not hits:
            continue
        adate = git(repo, "log", "-1", "--format=%aI", after).strip()
        actor = (a.get("actor") or {}).get("login", "?")
        try:
            pushed = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            authored = datetime.fromisoformat(adate)
            lag = (pushed - authored).days
        except Exception:
            lag = 0
        detail = f"{a.get('activity_type')} by {actor} at {ts} to {a.get('ref', '?')} changed {', '.join(hits[:5])}"
        if lag >= 2:
            r.add("HIGH", repo, hits[0], "backdated-push",
                  f"commit {after[:8]} authored {adate[:10]} but pushed {ts[:10]} ({lag} days later) - AI-Hulud "
                  f"reused old dates. {detail}")
        else:
            r.add("INFO", repo, hits[0], "agent-config-push", detail)


def short(repo: str) -> str:
    """Repo path relative to cwd when inside it, for readable terminal output."""
    if repo.startswith("<") or REMOTE_RE.search(repo):
        return repo
    try:
        rel = os.path.relpath(repo)
        return repo if rel.startswith("..") else rel.replace("\\", "/")
    except ValueError:
        return repo


SEV_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="*", help="local repos/folders, or remote repos: https://github.com/o/r, "
                    "git@github.com:o/r.git, gh:o/r (cloned read-only to a temp dir, scanned, deleted)")
    ap.add_argument("--json")
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--max-depth", type=int, default=4)
    ap.add_argument("--no-git", action="store_true")
    ap.add_argument("--no-machine", action="store_true")
    ap.add_argument("--min-severity", default="LOW", help="lowest severity to print")
    ap.add_argument("--fail-on", default="HIGH", choices=["CRITICAL", "HIGH", "MEDIUM", "NONE"],
                    help="exit non-zero when a finding at or above this severity exists")
    ap.add_argument("--markdown", help="also write a markdown summary (e.g. $GITHUB_STEP_SUMMARY)")
    a = ap.parse_args()
    default_roots = [HOME / d for d in ("code", "src", "projects", "Projects", "repos", "dev", "Developer",
                                        "git", "work", "workspace", "Documents/GitHub", "source/repos")]
    roots = a.roots or ([str(p) for p in default_roots if p.is_dir()] or [str(HOME)])
    if not a.no_git and not GIT:
        print("warning: git not found on PATH - history checks (token-trap commits, date mismatch) skipped",
              file=sys.stderr)
    r = Report()
    if not a.no_machine:
        scan_machine(r)
    local_roots = [x for x in roots if not REMOTE_RE.search(x)]
    remote = [x for x in roots if REMOTE_RE.search(x)]
    repos = find_repos(local_roots, a.max_depth) if local_roots else []
    for repo in repos:
        try:
            scan_repo(r, repo, a.days, not a.no_git)
        except Exception as ex:  # keep going
            r.add("LOW", repo, "", "scan-error", repr(ex))
    import tempfile
    for spec in remote:
        if not GIT:
            r.add("LOW", spec, "", "scan-error", "git is required to scan a remote repo"); continue
        tmp = Path(tempfile.mkdtemp(prefix="aca-"))
        dest = tmp / "repo"
        try:
            print(f"cloning {spec} (blobless, hooks/LFS/submodules disabled) ...", file=sys.stderr)
            slug = clone_remote(spec, dest)
            n0 = len(r.findings)
            scan_repo(r, dest, a.days, not a.no_git)
            github_push_check(r, dest, spec, slug, a.days)
            for f in r.findings[n0:]:
                f["repo"] = spec
            for inv in r.inventory:
                if inv["repo"] == str(dest):
                    inv["repo"] = spec
            repos.append(spec)
        except Exception as ex:
            r.add("LOW", spec, "", "scan-error", f"could not clone/scan: {ex}")
        finally:
            _rm_tree(tmp)
    r.repos = [str(x) for x in repos]
    r.findings.sort(key=lambda f: (SEV_ORDER[f["severity"]], f["repo"], f["path"]))
    result = {"roots": roots, "repos_scanned": len(repos), "repos": r.repos,
              "counts": {s: sum(f["severity"] == s for f in r.findings) for s in SEV_ORDER},
              "inventory": r.inventory, "findings": r.findings}
    if a.json:
        Path(a.json).write_text(json.dumps(result, indent=2), "utf-8")
    cutoff = SEV_ORDER[a.min_severity.upper()]
    print(f"Scanned {len(repos)} repos under {roots}")
    print("Counts:", result["counts"])
    print(f"Repos with agent config surface: {len(r.inventory)}")
    for f in r.findings:
        if SEV_ORDER[f["severity"]] <= cutoff:
            ev = f" :: {f['evidence']}" if f["evidence"] else ""
            print(f"[{f['severity']}] {short(f['repo'])} :: {f['path']} :: {f['rule']} :: {f['detail']}{ev}")
    if a.markdown:
        md = [f"## Agent config audit", "", f"Scanned **{len(repos)}** repo(s). Counts: " +
              ", ".join(f"{k} {v}" for k, v in result["counts"].items()), "",
              "| Severity | Repo | Path | Rule | Detail |", "|---|---|---|---|---|"]
        for f in r.findings:
            if SEV_ORDER[f["severity"]] <= cutoff:
                md.append(f"| {f['severity']} | {Path(f['repo']).name} | `{f['path']}` | {f['rule']} | "
                          f"{f['detail'].replace('|', '/')} {('<br><code>' + f['evidence'].replace('|', '/')[:120] + '</code>') if f['evidence'] else ''} |")
        with open(a.markdown, "a", encoding="utf-8") as fh:
            fh.write("\n".join(md) + "\n")
    if a.fail_on == "NONE":
        sys.exit(0)
    worst = min((SEV_ORDER[f["severity"]] for f in r.findings), default=99)
    sys.exit(2 if result["counts"]["CRITICAL"] and SEV_ORDER[a.fail_on] >= 0 else
             1 if worst <= SEV_ORDER[a.fail_on] else 0)


if __name__ == "__main__":
    main()
