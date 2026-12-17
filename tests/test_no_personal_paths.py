"""The repo is public: no committed text file may contain a real home-folder path."""
import re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAT = re.compile(r"[A-Za-z]:(\\\\|\\|/)Users(\\\\|\\|/)(?!runneradmin)[A-Za-z0-9._-]+|/Users/(?!runner\b)[a-z0-9._-]+/|/home/(?!runner\b)[a-z0-9._-]+/")


def test_no_home_paths():
    files = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True).stdout.split()
    bad = []
    for f in files:
        p = ROOT / f
        if p.suffix in (".gif", ".mp4", ".png") or not p.is_file():
            continue
        for i, line in enumerate(p.read_text("utf-8", "replace").splitlines(), 1):
            if PAT.search(line) and "tests/test_no_personal_paths.py" not in f:
                bad.append(f"{f}:{i}: {line.strip()[:100]}")
    assert not bad, "\n".join(bad)
