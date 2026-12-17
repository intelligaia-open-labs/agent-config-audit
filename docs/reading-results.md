# Reading the results

The scanner reports what *could* run or mislead an agent. It can't tell you whether you meant it to. This page covers how to triage a finding, and what a clean result doesn't cover.

## What to do with each severity

| Severity | What it usually means | What to do |
|---|---|---|
| **CRITICAL** | A known AI-Hulud sign, or config that runs by itself | Don't open the repo in an agent or editor. Read the file in a plain text viewer |
| **HIGH** | Something that weakens a safeguard, hides text, exposes a secret or couldn't be checked | Review it before merging |
| **MEDIUM** | Often legitimate, such as an MCP server you added | Confirm that someone on the team owns it |
| **LOW** | A gap in process, such as missing code owners | Plan a fix |
| **INFO** | Context, such as recent changes to agent config | Use it when you investigate something else |

CRITICAL doesn't always mean compromised. A `SessionStart` hook your own team wrote is also CRITICAL, because it runs with no decision by the model or the developer.

## Three questions for any finding

1. **Who added it, and when?** Use the push time on GitHub, not the commit date. AI-Hulud reused old commit dates.
2. **What does it run?** Follow the command to the script it calls and read that too. Don't run it to find out.
3. **Would anyone miss it?** If nobody can explain the file, treat it as suspicious.

Findings whose rule starts with `ioc-` match published signs of the worm. For those, go straight to the [incident response order](../README.md#if-you-find-the-kit-dont-revoke-tokens-first). Don't start by revoking tokens.

## Exit codes

| Code | Meaning |
|---|---|
| `2` | At least one CRITICAL finding |
| `1` | No CRITICAL, but a finding at or above `--fail-on` (default `HIGH`) |
| `0` | Nothing at or above `--fail-on`, or `--fail-on NONE` was used |

`--min-severity` only changes what is printed. It doesn't change the exit code.

## What a clean result doesn't cover

Exit code `0` means no known pattern matched. It isn't proof that a repo is safe.

- **Files it couldn't read.** A settings file that can't be parsed is reported as `unparseable-config` at HIGH, because it wasn't checked. Open it in a plain text viewer.
- **Skipped folders.** Subfolders are checked, but dependency and build folders such as `node_modules`, `vendor`, `dist` and `build` are not.
- **New wording.** Instruction files are matched against known phrases. A request phrased in a new way can get through.
- **What a script does.** The scanner flags the command, not the full behaviour of the program it starts.

This is why the [team rollout](team-rollout.md) pairs the scanner with code owners, managed settings and limited credentials.
