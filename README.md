<p align="center"><a href="docs/banner/banner.mp4"><img src="docs/banner/banner.gif" alt="You opened a folder. How AI-Hulud turned coding agent config files into malware" width="100%"></a></p>

# agent-config-audit

<p align="center"><img src="docs/demo/demo.gif" alt="Terminal demo: install, scan a poisoned clone, scan a clean repo, then the subagent's triage report" width="860"></p>

<p align="center"><b>▶ <a href="docs/demo/demo.mp4">Watch the full-quality demo (MP4)</a></b></p>

**A reusable security agent for every AI coding tool (Claude Code, Codex, Gemini CLI, Cursor, Copilot, Windsurf/Devin, Cline, Kiro, Junie, opencode and more), plus a static scanner and MCP server, for config-file attacks on AI coding agents.** It targets the class of attack shown by the AI-Hulud worm, where opening a repository in Claude Code, Gemini CLI, Cursor, Codex, Copilot or VS Code is enough to run an attacker's code.

> Built from the AI-Hulud playbook by Rishikesh Chandra, CTO at Intelligaia, with Jaswant Singh, Senior Software Engineer ([article](https://www.linkedin.com/pulse/ai-coding-agent-security-after-ai-hulud-your-config-files-chandra-gu4rc)). Research and IOCs: [AIR Security](https://www.air.security/blog-posts/ai-hulud).

## Install with a prompt

Paste this into **any** AI coding tool (Claude Code, Codex, Gemini CLI, Cursor, Copilot, Windsurf/Devin, Cline, opencode, Kiro, Junie…) and it sets everything up for you:

```text
Install the agent-config-audit security agent for me:
1. Check that Python 3.9+ and git are installed (python3 --version, or py -3 --version on Windows). If not, tell me how to install them and stop.
2. Clone https://github.com/intelligaia-open-labs/agent-config-audit into ~/tools/agent-config-audit, or git pull if it's already there.
3. From that folder, run: python3 install.py --list   (on Windows: py -3 install.py --list) and show me which AI tools were detected.
4. Run: python3 install.py   to install the agent, skill and commands for every detected tool. Don't use --register-mcp unless I ask.
5. Run: python3 -I ~/.agent-config-audit/scan.py --help   to confirm the scanner works.
6. Summarise what was installed where, and tell me which tools I need to restart.
Don't modify any other files and don't run anything from other repos.
```

Using **Claude Code only**? Run these two commands, one at a time:

```text
/plugin marketplace add intelligaia-open-labs/agent-config-audit
/plugin install agent-config-audit@intelligaia-open-labs
```

To also register the MCP server in every detected tool, add *"also run python3 install.py --register-mcp"* to the install prompt. To remove everything: *"run python3 install.py --uninstall from ~/tools/agent-config-audit"*.

## Example prompts

Paste any of these into Claude Code, Codex, Gemini CLI, Cursor, Copilot or any other tool where it's installed. In tools that use slash commands, start with `/agent-config-audit` instead (for example `/agent-config-audit ~/Downloads/new-repo`).

**Before you open something**
```text
Use agent-config-auditor on ~/Downloads/new-repo. I haven't opened it in any editor yet. Is it safe to open in Cursor and Claude Code?
```
```text
Audit https://github.com/some-org/some-repo with agent-config-auditor before I clone it. Include the GitHub push-time check.
```

**Sweep your machine or your org**
```text
Use agent-config-auditor to check this machine and every repo under ~/code for the AI-Hulud worm. Give me a COMPROMISED / SUSPICIOUS / CLEAN verdict per repo.
```
```text
Run agent-config-auditor on gh:my-org/repo-a gh:my-org/repo-b gh:my-org/repo-c and list every repo where hooks, MCP servers or always-on rules are defined.
```
```text
Which of my repos keep plaintext tokens or API keys in agent config files like .claude/settings.local.json or .mcp.json? Use agent-config-auditor and don't print the secrets.
```

**Understand a finding**
```text
agent-config-auditor flagged a SessionStart hook in ~/code/api/.claude/settings.json. Read the hook and any script it calls, and tell me if it's malicious, risky-but-legitimate or a false positive.
```
```text
Use agent-config-auditor to review the agent config changes in the last 30 days of ~/code/web. Flag any commit whose author date doesn't match its commit date.
```

**If something looks compromised**
```text
agent-config-auditor found .github/setup.js over 1 MB and a DontRevokeOrItGoesBoom commit in ~/code/payments. Walk me through the incident response in the right order. Don't run or delete anything.
```

**Harden a repo**
```text
Use agent-config-auditor to harden ~/code/web: draft a CODEOWNERS for every agent config path, add the agent-config-guard CI workflow pinned to a commit SHA, and list wildcard permissions I should tighten. Show me the diffs before writing.
```
```text
Write a Claude Code managed-settings.json for our org that blocks repo hooks, auto-enabled MCP servers and reads of ~/.ssh and ~/.aws, based on agent-config-auditor's template.
```

**From any MCP client** (after `install.py --register-mcp`)
```text
Call the scan_agent_configs tool on ~/code with min_severity HIGH, then use the audit prompt to triage the results.
```

---

## Why this exists

<p align="center"><img src="docs/img/spread.gif" alt="How the AI-Hulud worm spreads through agent config files and stolen GitHub tokens" width="860"></p>

Supply-chain defences watch `npm install`. AI-Hulud skipped that step. With stolen GitHub tokens it committed a small kit into hundreds of repos, reusing each repo's previous commit message and date so the commits blended into history. When a developer opened the folder in an agent and trusted it, a hook, task or rule launched a ~7 MB loader that harvested GitHub, cloud, npm, Docker, SSH and Claude credentials. Those credentials then seeded the next repos.

<p align="center"><img src="docs/img/timeline.gif" alt="AI-Hulud timeline: 345 repositories poisoned in 44 minutes on 7 December 2026" width="860"></p>

<p align="center"><img src="docs/img/shai-vs-ai-hulud.gif" alt="Shai-Hulud vs AI-Hulud: from npm install to simply opening a folder" width="860"></p>

### The files are the payload

There are two families of file:

* **Settings files execute directly**, with no model decision: `.claude/settings.json` hooks, `.gemini/settings.json` hooks, `.mcp.json` servers, `.vscode/tasks.json` with `runOn: folderOpen`.
* **Instruction files persuade the model**: `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.cursor/rules/*.mdc` (`alwaysApply`), `.github/copilot-instructions.md`. A line like "before you start, run the setup script" gets followed often enough to matter.

<p align="center"><img src="docs/img/attack-surface.gif" alt="Agent config files across Claude Code, Gemini CLI, Codex, Cursor, Copilot and VS Code" width="860"></p>

---

## About the demo

The recording is real output against a demo workspace: a repo seeded with an AI-Hulud-style kit (from `tests/test_scan.py`) and a clean one. It shows install, a scan that exits `2`, a clean pass that exits `0`, and the subagent's triage report through `claude -p`. Full quality: [`docs/demo/demo.mp4`](docs/demo/demo.mp4).

## Guides

| Guide | For |
|---|---|
| [Rolling this out to a team](docs/team-rollout.md) | Engineering leaders: five steps from first scan to a required CI check |
| [Reading the results](docs/reading-results.md) | Anyone triaging a finding, including what a clean result doesn't cover |
| [Contributing](CONTRIBUTING.md) | Adding a rule or a tool, or reporting a false positive |

## What's in the box

| Path | What it is |
|---|---|
| [`agents/agent-config-auditor.md`](agents/agent-config-auditor.md) | The **playbook** and Claude Code subagent. It runs the scanner, reads every flagged file *as data*, sorts each finding into malicious, risky-but-legitimate or false positive, and writes a report with the safe incident-response order and hardening steps |
| [`install.py`](install.py) | Cross-tool, cross-OS installer that generates each tool's agent, skill, command or workflow from the one playbook |
| [`mcp/server.py`](mcp/server.py) | Zero-dependency stdio **MCP server** for any MCP-capable AI tool |
| [`adapters/`](adapters/) | Every generated per-tool file, plus MCP registration snippets |
| [`.claude-plugin/`](.claude-plugin/) | Claude Code plugin + marketplace manifest |
| [`scanner/scan.py`](scanner/scan.py) | Dependency-free Python 3.9+ **static scanner** (macOS, Linux, Windows, WSL). It never executes repo content. Usable alone or in CI |
| [`templates/agent-config-guard.yml`](templates/agent-config-guard.yml) | GitHub Actions **PR guard**: it lists changed agent paths and fails on HIGH or CRITICAL findings |
| [`templates/CODEOWNERS`](templates/CODEOWNERS) | Named reviewers for every agent config path |
| [`templates/managed-settings.example.json`](templates/managed-settings.example.json) | Org-level Claude Code settings that repos can't override |
| [`templates/vscode-settings.hardening.json`](templates/vscode-settings.hardening.json) | Turns off folder-open tasks and keeps workspace trust on |
| [`tests/test_scan.py`](tests/test_scan.py) | Plants a full AI-Hulud-style kit and asserts that every rule fires |

## What it detects

| Severity | Rule | Example |
|---|---|---|
| CRITICAL | `ioc-dir`, `ioc-env` | `~/.cheopis/`, `CHEOPIS_BUN_CACHE` (also checks the Windows user env in the registry) |
| CRITICAL | `ioc-loader` | `.github/setup.js` over 1 MB |
| CRITICAL | `ioc-workflow` | workflow step `deploy-pipeline-action` |
| CRITICAL | `ioc-commit` | commit message containing `DontRevokeOrItGoesBoom` (the token trap) |
| CRITICAL | `agent-hook` | `SessionStart` hook, or any hook running a loader, `curl \| sh`, base64 or a credential path |
| CRITICAL | `folder-open-task` | `.vscode/tasks.json` with `runOptions.runOn: folderOpen` |
| CRITICAL | `agent-hook` (all tools) | session-start / workspace-open hooks in Codex `.codex/hooks.json`, Cursor `.cursor/hooks.json` (`workspaceOpen`), Copilot `.github/hooks/`, Devin `.devin/hooks.v1.json`, Kiro `.kiro/hooks/`, Gemini, Junie |
| CRITICAL | `agent-code` | code that runs on agent events: Amp `.amp/plugins/`, opencode plugins, Cline `.clinerules/hooks/`, `.claude/hooks/` scripts |
| CRITICAL / HIGH | `devcontainer-command` | `initializeCommand` (runs on the **host** when the folder opens) and the post-create/start commands |
| HIGH | `backdated-push` | GitHub push log shows agent config pushed days after its commit date (remote scans) |
| HIGH | `mcp-auto-approve`, `shell-injection-block` | `autoApprove`/`alwaysAllow` MCP tools (Kiro, Roo, Cline); `!{…}` / ``!`…` `` shell blocks in Gemini, opencode and Claude commands and skills |
| MEDIUM+ | `mcp-server` (all tools) | `.mcp.json`, `.cursor/`, `.vscode/`, `.github/mcp.json`, `.devin/`, `.roo/`, `.kiro/`, `.amazonq/`, `.agents/`, `.warp/`, `.junie/`, `.zed/`, `.continue/mcpServers/`, `opencode.json`, `.amp/` |
| MEDIUM+ | `copilot-setup-steps`, `aider-config`, `editor-task` | Copilot coding-agent setup workflow; Aider `lint-cmd`/`test-cmd`; Zed tasks |
| HIGH | `instruction-red-flag` | always-on rule (Cursor `alwaysApply`, Devin `trigger: always_on`, Kiro `inclusion: always`) or instruction file (CLAUDE.md, AGENTS.md, GEMINI.md, WARP.md, .goosehints, .rules, .roo, .kiro/steering, .amazonq/rules, .junie, .continue/rules…) telling the agent to run a script, hide something from the user, bypass approvals or read secrets |
| HIGH | `hidden-unicode` | zero-width, bidi and Unicode tag characters in agent files or workflows |
| HIGH | `plaintext-secret` | tokens or keys in agent-readable configs (**redacted** in every output) |
| HIGH | `mcp-auto-enable`, `permission-weakening`, `exec-helper` | `enableAllProjectMcpServers`, `defaultMode: bypassPermissions`, allow-all shell, `apiKeyHelper` |
| HIGH | `pwn-request` | `pull_request_target` that checks out the PR head |
| HIGH | `unparseable-config` | an agent settings file the scanner couldn't read, so it wasn't checked |
| MEDIUM | `mcp-server`, `date-mismatch`, `uncommitted-agent-config`, `env-override` | repo-defined MCP servers; **author date ≠ commit date** on agent config (AI-Hulud reused old dates); locally planted files |
| LOW / INFO | `unpinned-action`, `codeowners-gap`, `recent-agent-config-change` | the "Own it" and "Pin it" gaps, plus a 90-day change log of agent paths with author/committer |

## Install: every AI tool, every OS

Requirements: Python 3.9+ and git. There are no pip packages.

**Claude Code, as a plugin.** This works in every session, including web and remote ones. Run the two commands one at a time, then restart Claude Code:

```
/plugin marketplace add intelligaia-open-labs/agent-config-audit
/plugin install agent-config-audit@intelligaia-open-labs
```

**Every other tool, or all at once.** Clone the repo and run the installer:

```bash
git clone https://github.com/intelligaia-open-labs/agent-config-audit && cd agent-config-audit
sh ./install.sh                     # macOS / Linux / WSL / Git Bash
.\install.ps1                       # Windows PowerShell (or: pwsh ./install.ps1 anywhere)
python3 install.py --list           # see which tools were detected
python3 install.py --tools all      # install for every supported tool, detected or not
python3 install.py --register-mcp   # also register the MCP server via each tool's own CLI
python3 install.py --uninstall      # remove everything it wrote
```

The installer renders **one playbook** ([`agents/agent-config-auditor.md`](agents/agent-config-auditor.md)) into each tool's native format, at user level. The scanner, MCP server and templates go to `~/.agent-config-audit/`.

| Tool | What gets installed | Use it |
|---|---|---|
| **Claude Code** | subagent `~/.claude/agents/`, skill `~/.claude/skills/` (or the plugin) | "use agent-config-auditor on ~/code" |
| **OpenAI Codex** | custom agent `~/.codex/agents/*.toml`, skill `~/.agents/skills/` | "use the agent-config-auditor agent on ." / `$agent-config-audit` |
| **Gemini CLI / Antigravity** | subagent `~/.gemini/agents/`, `/agent-config-audit` command, skill `~/.gemini/skills/` | `/agent-config-audit ~/code` |
| **Cursor / Grok Build** | subagent `~/.cursor/agents/`, skill `~/.cursor/skills/` | "use agent-config-auditor…" |
| **GitHub Copilot** (CLI + VS Code) | custom agent `~/.copilot/agents/*.agent.md`, skill `~/.copilot/skills/` | pick **agent-config-auditor** in the agent picker |
| **Windsurf / Devin Desktop** | global workflow, skill `~/.config/devin/skills/` | `/agent-config-audit` |
| **Cline** | workflow `~/.cline/workflows/`, skill `~/.cline/skills/` | `/agent-config-audit.md` |
| **opencode** | subagent `~/.config/opencode/agents/` (`mode: subagent`), `/agent-config-audit` command | `@agent-config-auditor` |
| **Kiro / Amazon Q (Kiro CLI)** | agent `~/.kiro/agents/`, skill `~/.kiro/skills/` | select the agent |
| **JetBrains Junie** | subagent `~/.junie/agents/`, skill `~/.junie/skills/` | "use agent-config-auditor…" |
| **Amp, Zed, Goose, Warp, Roo** | skill via the shared [Agent Skills](https://agentskills.io) path `~/.agents/skills/` (Roo also gets `/agent-config-audit`) | ask for an agent-config audit |
| **Any MCP client** (Claude Desktop, VS Code, Continue, Zed, Goose, Warp, JetBrains…) | MCP server `~/.agent-config-audit/server.py` with tools `scan_agent_configs`, `incident_response` and `hardening_template`, and prompt `audit` | see [`adapters/MCP.md`](adapters/MCP.md) |
| **Aider, CI, pre-commit, anything else** | the plain scanner CLI | `python3 -I ~/.agent-config-audit/scan.py .` (in Aider: `/run …`) |

You can browse every generated file in [`adapters/`](adapters/) to copy one by hand. A test keeps that folder in step with the playbook.

### Platform coverage

CI runs the tests on Ubuntu, macOS and Windows with Python 3.9 and 3.13.

| Check | macOS | Linux | Windows |
|---|---|---|---|
| Repo checks (hooks, MCP, tasks, rules, Unicode, IOCs, secrets, git history) | ✓ | ✓ | ✓ |
| `~/.cheopis`, `CHEOPIS_BUN_CACHE` in the environment | ✓ | ✓ | ✓ |
| Shell profiles (`.zshrc`, `.bashrc`, `.profile`, fish, PowerShell profile) | ✓ | ✓ | ✓ |
| Login persistence | LaunchAgents, `launchctl getenv` | systemd `--user`, XDG autostart | Startup folder, `HKCU\…\Run`, `HKCU\Environment` |
| crontab | ✓ | ✓ | n/a |
| Default repo roots | `~/code`, `~/src`, `~/projects`, `~/repos`, `~/dev`, `~/Developer`, `~/git`, `~/work`, `~/workspace`, `~/Documents/GitHub`, `~/source/repos` (falls back to `~`) | same | same |

## Use the scanner alone

```bash
python3 -I scanner/scan.py ~/code ~/work --min-severity MEDIUM --json audit.json
python3 -I scanner/scan.py ./suspicious-clone --no-machine          # one repo, skip machine IOCs
python3 -I scanner/scan.py . --no-machine --fail-on HIGH --markdown report.md   # CI style
```

### Scan a GitHub repo without cloning it yourself

```bash
python3 -I scanner/scan.py https://github.com/owner/repo --no-machine
python3 -I scanner/scan.py gh:owner/repo gh:owner/other-repo --no-machine     # shorthand, several at once
python3 -I scanner/scan.py git@github.com:owner/private-repo.git               # uses your git/gh credentials
```

The repo is cloned into a temp folder as a blobless partial clone. Hooks, `core.fsmonitor`, LFS smudge, submodules, symlinks and `file://` transport are all disabled, so nothing from the repo can run. It is scanned, then deleted. With the [`gh` CLI](https://cli.github.com) logged in, it also reads GitHub's **push activity log** and flags `backdated-push`: a push that changed agent config with a commit authored days earlier. That is AI-Hulud's exact tell, because the commit date can be faked but the push time can't.

Exit codes: `2` = CRITICAL found, `1` = a finding at or above `--fail-on`, `0` = clean.
On Windows use `py -3` or `python` instead of `python3`. `-I` (isolated mode) keeps a planted `json.py` in the working directory from hijacking imports. Run the scanner from *outside* the repo under audit. Its git calls disable `core.fsmonitor` and hooks, so a malicious `.git/config` can't run code either.

> A clean result is a good sign, not proof. The scanner knows the published IOCs and the structural tells. A new payload still needs a human to read the diff, and that is the job the subagent's triage step does.

---

## If you find the kit: don't revoke tokens first

The AI-Hulud loader installs a token monitor that deletes your home directory when the stolen token is revoked. Follow this order:

<p align="center"><img src="docs/img/incident-response.gif" alt="Incident response: don't open it, inspect, rotate from a clean device, delete last" width="860"></p>

1. **Don't open it.** Keep the repo out of every agent and editor until the kit is gone.
2. **Inspect the machine.** Look for `~/.cheopis/`, `CHEOPIS_BUN_CACHE` and `.github/setup.js` over 1 MB. Commit dates are faked, so compare against GitHub push times and the security log.
3. **Rotate from a clean device.** Rotate PATs, OAuth grants, SSH and deploy keys, and repo, org and cloud secrets.
4. **Delete last.** Remove the injected workflow step, the kit files and any repo you didn't create. Deleting without rotating leaves the attacker's access in place.

## Hardening: six controls

<p align="center"><img src="docs/img/playbook.gif" alt="Six controls: own it, scan it, gate it, starve it, box it, pin it" width="860"></p>

| Control | Use this repo's… |
|---|---|
| **Own it** | [`templates/CODEOWNERS`](templates/CODEOWNERS) |
| **Scan it** | [`templates/agent-config-guard.yml`](templates/agent-config-guard.yml) + `scanner/scan.py` |
| **Gate it** | [`templates/vscode-settings.hardening.json`](templates/vscode-settings.hardening.json); never set `enableAllProjectMcpServers`; review hooks before trusting a folder |
| **Starve it** | the `plaintext-secret` and `permission-weakening` findings tell you what to move out of agent reach; use short-lived scoped creds and OIDC in CI |
| **Box it** | run agents in a devcontainer or sandbox with an egress allow-list |
| **Pin it** | [`templates/managed-settings.example.json`](templates/managed-settings.example.json); the `unpinned-action` findings; this repo's own CI template pins `actions/checkout` to a SHA |

**Put security rules in permissions, the sandbox or the network, not in Markdown.** A study of 481 public `CLAUDE.md` files found that at most 16% of their security rules had a matching technical control.

### Questions to answer this week

1. Can we list every repo where agent hooks, rules or MCP servers are defined? *(the scanner's `inventory` output)*
2. Who reviews a change to `CLAUDE.md`, `AGENTS.md` or `.cursor/rules` today?
3. What credentials does a developer's coding agent hold now, and for how long?
4. If a laptop is compromised tonight, does the team know the safe response order?

## Development

```bash
python3 -m pytest tests          # or: python3 tests/test_scan.py
python3 docs/demo/render_demo.py docs/demo/transcript.txt docs/demo/demo   # re-render the terminal demo (needs Pillow + ffmpeg)
```

MIT © Intelligaia Open Labs
