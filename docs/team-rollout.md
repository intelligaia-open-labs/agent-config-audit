# Rolling this out to a team

A practical order for engineering leaders, by Rishikesh Chandra, CTO at Intelligaia. It turns the six controls in [AI Coding Agent Security After AI-Hulud](https://www.linkedin.com/pulse/ai-coding-agent-security-after-ai-hulud-your-config-files-chandra-gu4rc/) into steps you can assign.

Start by looking, not blocking. If you make the CI check mandatory before you know what your repos contain, the first thing it blocks will be someone's legitimate hook.

> **Found signs of the worm?** Stop here and follow the [incident response order](../README.md#if-you-find-the-kit-dont-revoke-tokens-first) first. Don't start by revoking tokens.

## Step 1: Find out what you have

Run the scanner from outside the repos you are checking:

```bash
python3 -I scanner/scan.py ~/code --json audit.json
```

Add `--no-machine` to skip the checks on the computer itself. To check repos you haven't cloned:

```bash
python3 -I scanner/scan.py gh:your-org/repo-a gh:your-org/repo-b --no-machine
```

The `inventory` section of `audit.json` lists the agent config files found in each repo. That answers the first question to ask: where are agent hooks, rules and MCP servers defined?

`audit.json` contains repo paths, commands and commit authors. Treat it as internal and don't commit it.

**Done when:** you have a list of repos with agent config, and someone has looked at every CRITICAL and HIGH finding. [Reading the results](reading-results.md) explains how.

## Step 2: Give the files an owner (Own it)

1. Copy [`templates/CODEOWNERS`](../templates/CODEOWNERS) to `.github/CODEOWNERS`, or merge it into the one you have.
2. Replace `@your-org/security` with a real team that has write access to the repo.
3. Add a line for any other tool you use. The scanner also expects `/.agents/`, which the template doesn't list yet.
4. In your branch rules, turn on **Require review from Code Owners**. Without it, GitHub requests the review but doesn't enforce it.

**Done when:** a test pull request that edits `CLAUDE.md` can't be merged without the named team.

## Step 3: Check every pull request (Scan it)

Copy [`templates/agent-config-guard.yml`](../templates/agent-config-guard.yml) to `.github/workflows/`.

The template downloads the scanner from `main`. Before relying on it, pin the download to a commit you have reviewed, so a change in this repo can't change your CI:

```bash
curl -fsSL "https://raw.githubusercontent.com/intelligaia-open-labs/agent-config-audit/663ea8761313502558ccf999150a6133ca67048c/scanner/scan.py" -o "$RUNNER_TEMP/scan.py"
```

To start in report-only mode, change `--fail-on HIGH` to `--fail-on NONE`. Switch back once the existing findings are sorted out, then make the check required in your branch rules.

**Done when:** the check is required and passes on `main`.

## Step 4: Turn off auto-run (Gate it, Pin it)

- **VS Code:** start from [`templates/vscode-settings.hardening.json`](../templates/vscode-settings.hardening.json).
- **Claude Code:** start from [`templates/managed-settings.example.json`](../templates/managed-settings.example.json). These are organisation-level settings that a repo can't override.

Try both on one or two machines first. They can switch off hooks a team relies on.

**Done when:** opening a test repo that contains a harmless hook doesn't run it.

## Step 5: Limit the damage (Starve it, Box it)

No scanner catches everything, so limit what an agent can reach:

- Move tokens out of agent-readable config. The `plaintext-secret` findings show where to start.
- Replace long-lived personal tokens with short-lived, scoped ones, and use OIDC in CI.
- Keep database dumps and customer samples out of folders that agents open.
- Run agents in a sandbox or devcontainer with an allow-list for outbound traffic.

**Done when:** you can say which credentials a developer's agent holds, and for how long.

## Keeping it going

- Run step 1 again on a schedule. New repos and new tools appear all the time.
- Review the pinned scanner commit when you update it, as you would any dependency.
- Make sure everyone on call knows the [incident response order](../README.md#if-you-find-the-kit-dont-revoke-tokens-first) before they need it.
