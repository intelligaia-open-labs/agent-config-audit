"""Installs every adapter into a throwaway HOME, validates each format, then uninstalls."""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(home, *args):
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
    return subprocess.run([sys.executable, "-I", str(ROOT / "install.py"), "--home", str(home), *args], env=env,
                          capture_output=True, text=True, encoding="utf-8")


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert m, "missing frontmatter"
    try:
        import yaml
        return yaml.safe_load(m.group(1))
    except ImportError:
        return {l.split(":", 1)[0]: json.loads(l.split(":", 1)[1]) for l in m.group(1).splitlines()}


def test_install_all_and_uninstall():
    with tempfile.TemporaryDirectory() as t:
        home = Path(t)
        p = run(home, "--tools", "all")
        assert p.returncode == 0, p.stderr
        files = [f for f in home.rglob("*") if f.is_file()]
        assert (home / ".agent-config-audit" / "scan.py").exists()
        assert (home / ".agent-config-audit" / "server.py").exists()
        mds = [f for f in files if f.suffix == ".md" and ".agent-config-audit" not in f.parts]
        assert len(mds) >= 20, len(mds)
        for f in mds:
            txt = f.read_text("utf-8")
            assert "\r" not in txt
            assert "Hard safety rules" in txt, f
            if txt.startswith("---"):
                fm = frontmatter(txt)
                assert fm.get("description"), f
                if f.name == "SKILL.md":
                    assert fm["name"] == f.parent.name == "agent-config-audit"
        for f in [x for x in files if x.suffix == ".toml"]:
            if sys.version_info >= (3, 11):
                import tomllib
                d = tomllib.loads(f.read_text("utf-8"))
                assert d.get("developer_instructions") or d.get("prompt"), f
        # installed scanner runs from its shared location
        r = subprocess.run([sys.executable, "-I", str(home / ".agent-config-audit" / "scan.py"), "--help"],
                           capture_output=True, text=True)
        assert r.returncode == 0
        u = run(home, "--uninstall")
        assert u.returncode == 0, u.stderr
        left = [f for f in home.rglob("*") if f.is_file()]
        assert not left, left


def test_export_is_current():
    """adapters/ in the repo must match what install.py generates."""
    with tempfile.TemporaryDirectory() as t:
        p = subprocess.run([sys.executable, "-I", str(ROOT / "install.py"), "--export", t], capture_output=True, text=True)
        assert p.returncode == 0, p.stderr
        gen = {f.relative_to(t).as_posix(): f.read_text("utf-8") for f in Path(t).rglob("*") if f.is_file() and f.name != "MCP.md"}
        repo = {f.relative_to(ROOT / "adapters").as_posix(): f.read_text("utf-8").replace("\r\n", "\n")
                for f in (ROOT / "adapters").rglob("*") if f.is_file() and f.name not in ("MCP.md", "README.md")}
        assert gen == repo, "adapters/ is stale: run python3 install.py --export adapters"
        plugin_skill = (ROOT / "skills" / "agent-config-audit" / "SKILL.md").read_text("utf-8").replace("\r\n", "\n")
        assert plugin_skill == gen["agents-standard/.agents/skills/agent-config-audit/SKILL.md"], \
            "plugin skill is stale: copy adapters/agents-standard/.agents/skills/agent-config-audit/SKILL.md to skills/"


if __name__ == "__main__":
    test_install_all_and_uninstall(); test_export_is_current(); print("ok")
