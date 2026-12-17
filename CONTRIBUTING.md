# Contributing

Thanks for helping. The most useful contributions are new detection rules, support for more AI tools, and reports of false positives or missed detections.

## Before you start

- **Never commit real malware or real secrets.** Write a harmless sample that has the same structure, as `tests/test_scan.py` does.
- **Link a public source** for any new indicator of compromise.
- **The scanner only reads.** It must never run anything from the repo it is checking, and it has no dependencies outside the Python standard library (3.9+).

## Run the tests

```bash
python3 -m pip install pytest pyyaml
python3 -m pytest -q tests
```

CI runs the same tests on Ubuntu, macOS and Windows.

## Adding a rule

1. Add the check to `scanner/scan.py`.
2. Add a harmless sample that triggers it, and make sure the clean sample still passes.
3. Add the rule to the "What it detects" table in the README.

## Changing the playbook

`agents/agent-config-auditor.md` is the single source for every tool. After editing it, regenerate the other files, or the tests will fail:

```bash
python3 install.py --export adapters
cp adapters/agents-standard/.agents/skills/agent-config-audit/SKILL.md skills/agent-config-audit/SKILL.md
```

## Reporting a false positive or a missed detection

Open an issue with the rule name, the tool it affects and the smallest config that shows the problem. Remove tokens, names and internal URLs first.
