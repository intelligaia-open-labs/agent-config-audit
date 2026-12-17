#!/usr/bin/env python3
"""Install agent-config-audit into every AI coding tool on this machine (user level).

One source playbook (agents/agent-config-auditor.md) is rendered into each tool's native format:
subagents, Agent Skills (SKILL.md), slash commands and workflows. The scanner, MCP server and templates
go to ~/.agent-config-audit/ (shared by all tools).

  python3 install.py                    install for every tool detected on this machine (+ ~/.agents/skills)
  python3 install.py --tools all        install for every supported tool, detected or not
  python3 install.py --tools claude,codex,cursor
  python3 install.py --register-mcp     also register the MCP server via each tool's own CLI
  python3 install.py --list             show supported tools and what is detected
  python3 install.py --uninstall        remove everything this installer wrote
  python3 install.py --export DIR       write all adapters into DIR (for browsing / manual copy)
  python3 install.py --dry-run          print what would be written

Windows: py -3 install.py   (or python install.py)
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
    sys.exit("agent-config-audit needs Python 3.9+")

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
SHARE = HOME / ".agent-config-audit"
NAME, SKILL = "agent-config-auditor", "agent-config-audit"

src = (ROOT / "agents" / f"{NAME}.md").read_text("utf-8").replace("\r\n", "\n")
_, _fm, BODY = src.split("---", 2)
BODY = BODY.strip() + "\n"
SHORT = ("Audit repos and this machine for AI-coding-agent config attacks (AI-Hulud style): auto-run hooks, "
         "MCP servers, folder-open tasks, always-on rules, poisoned CLAUDE.md/AGENTS.md/GEMINI.md and other "
         "tools' rule files, hidden Unicode, loaders, injected workflows, token-trap commits, plaintext secrets. "
         "Use before opening an unfamiliar repo, to check for AI-Hulud, or to harden agent config.")


def save(path: Path, content: str):
    """Write UTF-8 with LF endings (Path.write_text(newline=) needs Python 3.10+)."""
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)


def q(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def md(front: dict, body: str = BODY) -> str:
    lines = ["---"] + [f"{k}: {q(v) if isinstance(v, str) else json.dumps(v)}" for k, v in front.items()] + ["---", ""]
    return "\n".join(lines) + body


def toml_str(s: str) -> str:
    assert "'''" not in s
    return "'''\n" + s + "'''"


COMMAND_BODY = BODY + "\n---\nTarget: $ARGUMENTS (if empty, ask which repo/folder or GitHub URL to audit).\n"

# --- adapters: tool -> list of (home-relative path, content) -----------------------------------------
def adapters():
    skill = md({"name": SKILL, "description": SHORT, "license": "MIT"})
    A = {
        "agents-standard": [(f".agents/skills/{SKILL}/SKILL.md", skill)],  # Codex, Gemini, Cursor, Copilot CLI,
        # Devin, Amp, Kiro CLI, Zed, Junie, Goose, Warp, Roo read ~/.agents/skills
        "claude": [(f".claude/agents/{NAME}.md", src),
                   (f".claude/skills/{SKILL}/SKILL.md", skill)],
        "codex": [(f".codex/agents/{NAME}.toml",
                   f'name = "{NAME}"\ndescription = {q(SHORT)}\ndeveloper_instructions = {toml_str(BODY)}\n')],
        "gemini": [(f".gemini/agents/{NAME}.md", md({"name": NAME, "description": SHORT})),
                   (f".gemini/commands/{SKILL}.toml",
                    f'description = {q(SHORT)}\nprompt = {toml_str(BODY + chr(10) + "Target: {{args}}" + chr(10))}\n'),
                   (f".gemini/skills/{SKILL}/SKILL.md", skill)],  # Antigravity CLI global skills
        "cursor": [(f".cursor/agents/{NAME}.md", md({"name": NAME, "description": SHORT, "readonly": False})),
                   (f".cursor/skills/{SKILL}/SKILL.md", skill)],
        "copilot": [(f".copilot/agents/{NAME}.agent.md", md({"name": NAME, "description": SHORT})),
                    (f".copilot/skills/{SKILL}/SKILL.md", skill)],
        "devin": [(f".codeium/windsurf/global_workflows/{SKILL}.md", md({"description": SHORT}, COMMAND_BODY)),
                  (f".config/devin/skills/{SKILL}/SKILL.md", skill)],
        "cline": [(f".cline/workflows/{SKILL}.md", COMMAND_BODY),
                  (f".cline/skills/{SKILL}/SKILL.md", skill)],
        "opencode": [(f".config/opencode/agents/{NAME}.md", md({"description": SHORT, "mode": "subagent"})),
                     (f".config/opencode/commands/{SKILL}.md", md({"description": SHORT, "agent": NAME}, COMMAND_BODY))],
        "kiro": [(f".kiro/agents/{NAME}.md", md({"name": NAME, "description": SHORT})),
                 (f".kiro/skills/{SKILL}/SKILL.md", skill)],
        "junie": [(f".junie/agents/{NAME}.md", md({"name": NAME, "description": SHORT})),
                  (f".junie/skills/{SKILL}/SKILL.md", skill)],
        "amp": [(f".config/amp/skills/{SKILL}/SKILL.md", skill)],
        "roo": [(f".roo/commands/{SKILL}.md", md({"description": SHORT}, COMMAND_BODY))],
    }
    return A


# tool -> (binaries, config dirs) used for auto-detection
DETECT = {
    "claude": (["claude"], [".claude"]), "codex": (["codex"], [".codex"]),
    "gemini": (["gemini", "agy"], [".gemini"]), "cursor": (["cursor", "cursor-agent", "grok"], [".cursor"]),
    "copilot": (["copilot"], [".copilot"]), "devin": (["devin", "windsurf"], [".codeium/windsurf", ".config/devin"]),
    "cline": (["cline"], [".cline", "Documents/Cline"]), "opencode": (["opencode"], [".config/opencode"]),
    "kiro": (["kiro", "kiro-cli", "q"], [".kiro", ".aws/amazonq"]), "junie": (["junie"], [".junie"]),
    "amp": (["amp"], [".config/amp"]), "roo": ([], [".roo"]),
}
LABEL = {"agents-standard": "Agent Skills standard (~/.agents/skills: Codex, Gemini/Antigravity, Cursor, Copilot CLI, "
                            "Devin, Amp, Kiro CLI, Zed, Junie, Goose, Warp, Roo)",
         "claude": "Claude Code (subagent + skill)", "codex": "OpenAI Codex (custom agent)",
         "gemini": "Gemini CLI / Antigravity (subagent, /command, skill)", "cursor": "Cursor / Grok Build (subagent, skill)",
         "copilot": "GitHub Copilot CLI + VS Code (custom agent, skill)",
         "devin": "Windsurf / Devin Desktop (workflow, skill)", "cline": "Cline (workflow, skill)",
         "opencode": "opencode (subagent, /command)", "kiro": "Kiro / Amazon Q (agent, skill)",
         "junie": "JetBrains Junie (subagent, skill)", "amp": "Amp (skill)", "roo": "Roo Code (/command; discontinued)"}


def detected(tool):
    bins, dirs = DETECT.get(tool, ([], []))
    return any(shutil.which(b) for b in bins) or any((HOME / d).exists() for d in dirs)


def py_cmd():
    return [sys.executable, "-I"]


def mcp_instructions(exe=None, server=None):
    server = server or str(SHARE / "server.py")
    exe = exe or sys.executable
    cli = {
        "claude": ["claude", "mcp", "add", "--scope", "user", SKILL, "--", exe, "-I", server],
        "codex": ["codex", "mcp", "add", SKILL, "--", exe, "-I", server],
        "gemini": ["gemini", "mcp", "add", "-s", "user", SKILL, exe, "-I", server],
        "copilot": ["copilot", "mcp", "add", SKILL, "--", exe, "-I", server],
        "amp": ["amp", "mcp", "add", SKILL, "--", exe, "-I", server],
        "devin": ["devin", "mcp", "add", "-s", "user", SKILL, "--", exe, "-I", server],
    }
    entry = {"command": exe, "args": ["-I", server]}
    snippets = {
        "Cursor / Grok Build  (~/.cursor/mcp.json)": {"mcpServers": {SKILL: entry}},
        "Kiro  (~/.kiro/settings/mcp.json)": {"mcpServers": {SKILL: entry}},
        "JetBrains Junie  (~/.junie/mcp/mcp.json)": {"mcpServers": {SKILL: entry}},
        "Cline  (cline_mcp_settings.json)": {"mcpServers": {SKILL: entry}},
        "Warp  (~/.warp/.mcp.json)": {"mcpServers": {SKILL: entry}},
        "Claude Desktop  (claude_desktop_config.json)": {"mcpServers": {SKILL: entry}},
        "VS Code Copilot  (code --add-mcp)": {"name": SKILL, "type": "stdio", **entry},
        "Zed  (settings.json)": {"context_servers": {SKILL: entry}},
        "opencode  (opencode.json)": {"mcp": {SKILL: {"type": "local", "command": [exe, "-I", server]}}},
    }
    yaml_snips = {
        "Goose  (~/.config/goose/config.yaml)":
            f"extensions:\n  {SKILL}:\n    type: stdio\n    cmd: {q(exe)}\n    args: [\"-I\", {q(server)}]\n    enabled: true",
        "Continue  (~/.continue/config.yaml)":
            f"mcpServers:\n  - name: {SKILL}\n    type: stdio\n    command: {q(exe)}\n    args: [\"-I\", {q(server)}]",
    }
    return cli, snippets, yaml_snips


def write(path: Path, content: str, dry, written):
    written.append(path)
    if dry:
        print(f"  would write {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    save(path, content)


def install_share(dry, written):
    files = {"scan.py": ROOT / "scanner" / "scan.py", "server.py": ROOT / "mcp" / "server.py",
             "playbook.md": ROOT / "agents" / f"{NAME}.md"}
    for name, f in files.items():
        write(SHARE / name, f.read_text("utf-8").replace("\r\n", "\n"), dry, written)
    for t in (ROOT / "templates").iterdir():
        write(SHARE / "templates" / t.name, t.read_text("utf-8").replace("\r\n", "\n"), dry, written)
    legacy = HOME / ".claude" / "tools" / SKILL  # keep older Claude-only installs current
    if legacy.exists():
        write(legacy / "scan.py", (ROOT / "scanner" / "scan.py").read_text("utf-8").replace("\r\n", "\n"), dry, written)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tools", default="auto", help="auto | all | comma list of: " + ", ".join(adapters()))
    ap.add_argument("--register-mcp", action="store_true", help="run each detected tool's `mcp add` CLI")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--export", metavar="DIR")
    ap.add_argument("--home", metavar="DIR", help="install into DIR instead of your home folder (testing, CI, "
                    "containers). Note: on Windows, Python ignores $HOME; use this flag.")
    a = ap.parse_args()
    if a.home:
        global HOME, SHARE
        HOME = Path(a.home).expanduser().resolve()
        SHARE = HOME / ".agent-config-audit"
    A = adapters()

    if a.list:
        for t in A:
            mark = "always" if t == "agents-standard" else ("detected" if detected(t) else "-")
            print(f"  {t:16} {mark:9} {LABEL[t]}")
        return

    if a.export:
        out = Path(a.export)
        for t, items in A.items():
            for rel, content in items:
                f = out / t / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                save(f, content)
        cli, snippets, ys = mcp_instructions("python3", "~/.agent-config-audit/server.py")
        lines = ["# MCP registration", "",
                 "Use the absolute path to your Python 3.9+ and to `~/.agent-config-audit/server.py` (most tools don't "
                 "expand `~`). `python3 install.py` prints these commands with your real paths filled in. On Windows use "
                 "the full path to python.exe, not the `python3` Store alias.", ""]
        lines += ["```"] + [" ".join(c) for c in cli.values()] + ["```", ""]
        for k, v in snippets.items():
            lines += [f"**{k}**", "```json", json.dumps(v, indent=2), "```", ""]
        for k, v in ys.items():
            lines += [f"**{k}**", "```yaml", v, "```", ""]
        save(out / "MCP.md", "\n".join(lines))
        print(f"exported adapters to {out}")
        return

    if a.tools == "all":
        tools = list(A)
    elif a.tools == "auto":
        tools = ["agents-standard"] + [t for t in A if t != "agents-standard" and detected(t)]
    else:
        tools = ["agents-standard"] + [t.strip() for t in a.tools.split(",") if t.strip() in A and t.strip() != "agents-standard"]
        bad = [t for t in a.tools.split(",") if t.strip() not in A]
        if bad:
            sys.exit(f"unknown tool(s): {bad}. Choose from: {', '.join(A)}")

    if a.uninstall:
        targets = [SHARE] + [HOME / rel for items in A.values() for rel, _ in items]
        for p in targets:
            p = p.parent if p.name == "SKILL.md" else p
            if p.exists():
                print(f"  removing {p}")
                if not a.dry_run:
                    shutil.rmtree(p) if p.is_dir() else p.unlink()
        return

    written = []
    print(f"Shared scanner + MCP server -> {SHARE}")
    install_share(a.dry_run, written)
    for t in tools:
        print(f"{LABEL[t]}")
        for rel, content in A[t]:
            write(HOME / rel, content, a.dry_run, written)
    print(f"\nWrote {len(written)} files for: {', '.join(tools)}")

    cli, snippets, ys = mcp_instructions()
    if a.register_mcp:
        print("\nRegistering MCP server:")
        for t, cmd in cli.items():
            if t in tools and shutil.which(cmd[0]):
                print("  $ " + " ".join(cmd))
                if not a.dry_run:
                    r = subprocess.run(cmd, capture_output=True, text=True)
                    print("    " + ("ok" if r.returncode == 0 else (r.stderr or r.stdout).strip()[:200]))
    print("\nMCP server (optional, any MCP client):")
    for t, cmd in cli.items():
        print(f"  {t:8} " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
    print("  others: see adapters/MCP.md or `python3 install.py --export DIR` for JSON/YAML snippets")
    print("\nRestart your AI tool(s) so they load the new agent/skill. Then ask e.g. "
          "'use agent-config-auditor on ~/code' or run /agent-config-audit.")


if __name__ == "__main__":
    main()
