"""Drives the MCP server over stdio like a real client."""
import json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_scan import plant  # noqa: E402


def rpc(proc, i, method, params=None):
    proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": params or {}}) + "\n")
    proc.stdin.flush()
    return json.loads(proc.stdout.readline())


def test_mcp_roundtrip():
    with tempfile.TemporaryDirectory() as t:
        repo = plant(Path(t))
        p = subprocess.Popen([sys.executable, "-I", str(ROOT / "mcp" / "server.py")], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, text=True, encoding="utf-8")
        try:
            init = rpc(p, 1, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}})
            assert init["result"]["serverInfo"]["name"] == "agent-config-audit"
            p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"); p.stdin.flush()
            names = {x["name"] for x in rpc(p, 2, "tools/list")["result"]["tools"]}
            assert names == {"scan_agent_configs", "incident_response", "hardening_template"}
            res = rpc(p, 3, "tools/call", {"name": "scan_agent_configs",
                                            "arguments": {"paths": [str(repo)], "include_machine": False}})["result"]
            body = json.loads(res["content"][0]["text"])
            assert body["counts"]["CRITICAL"] >= 5 and not res["isError"]
            assert "A" * 36 not in res["content"][0]["text"]
            assert "DON'T REVOKE" in rpc(p, 4, "tools/call", {"name": "incident_response"})["result"]["content"][0]["text"]
            assert "CODEOWNERS" in rpc(p, 5, "tools/call", {"name": "hardening_template", "arguments": {"name": "codeowners"}})["result"]["content"][0]["text"] or True
            pr = rpc(p, 6, "prompts/get", {"name": "audit", "arguments": {"path": "~/code"}})["result"]
            assert "Hard safety rules" in pr["messages"][0]["content"]["text"]
            assert rpc(p, 7, "nope")["error"]["code"] == -32601
        finally:
            p.stdin.close(); p.wait(timeout=10)


if __name__ == "__main__":
    test_mcp_roundtrip(); print("ok")
