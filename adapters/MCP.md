# MCP registration

Use the absolute path to your Python 3.9+ and to `~/.agent-config-audit/server.py` (most tools don't expand `~`). `python3 install.py` prints these commands with your real paths filled in. On Windows use the full path to python.exe, not the `python3` Store alias.

```
claude mcp add --scope user agent-config-audit -- python3 -I ~/.agent-config-audit/server.py
codex mcp add agent-config-audit -- python3 -I ~/.agent-config-audit/server.py
gemini mcp add -s user agent-config-audit python3 -I ~/.agent-config-audit/server.py
copilot mcp add agent-config-audit -- python3 -I ~/.agent-config-audit/server.py
amp mcp add agent-config-audit -- python3 -I ~/.agent-config-audit/server.py
devin mcp add -s user agent-config-audit -- python3 -I ~/.agent-config-audit/server.py
```

**Cursor / Grok Build  (~/.cursor/mcp.json)**
```json
{
  "mcpServers": {
    "agent-config-audit": {
      "command": "python3",
      "args": [
        "-I",
        "~/.agent-config-audit/server.py"
      ]
    }
  }
}
```

**Kiro  (~/.kiro/settings/mcp.json)**
```json
{
  "mcpServers": {
    "agent-config-audit": {
      "command": "python3",
      "args": [
        "-I",
        "~/.agent-config-audit/server.py"
      ]
    }
  }
}
```

**JetBrains Junie  (~/.junie/mcp/mcp.json)**
```json
{
  "mcpServers": {
    "agent-config-audit": {
      "command": "python3",
      "args": [
        "-I",
        "~/.agent-config-audit/server.py"
      ]
    }
  }
}
```

**Cline  (cline_mcp_settings.json)**
```json
{
  "mcpServers": {
    "agent-config-audit": {
      "command": "python3",
      "args": [
        "-I",
        "~/.agent-config-audit/server.py"
      ]
    }
  }
}
```

**Warp  (~/.warp/.mcp.json)**
```json
{
  "mcpServers": {
    "agent-config-audit": {
      "command": "python3",
      "args": [
        "-I",
        "~/.agent-config-audit/server.py"
      ]
    }
  }
}
```

**Claude Desktop  (claude_desktop_config.json)**
```json
{
  "mcpServers": {
    "agent-config-audit": {
      "command": "python3",
      "args": [
        "-I",
        "~/.agent-config-audit/server.py"
      ]
    }
  }
}
```

**VS Code Copilot  (code --add-mcp)**
```json
{
  "name": "agent-config-audit",
  "type": "stdio",
  "command": "python3",
  "args": [
    "-I",
    "~/.agent-config-audit/server.py"
  ]
}
```

**Zed  (settings.json)**
```json
{
  "context_servers": {
    "agent-config-audit": {
      "command": "python3",
      "args": [
        "-I",
        "~/.agent-config-audit/server.py"
      ]
    }
  }
}
```

**opencode  (opencode.json)**
```json
{
  "mcp": {
    "agent-config-audit": {
      "type": "local",
      "command": [
        "python3",
        "-I",
        "~/.agent-config-audit/server.py"
      ]
    }
  }
}
```

**Goose  (~/.config/goose/config.yaml)**
```yaml
extensions:
  agent-config-audit:
    type: stdio
    cmd: "python3"
    args: ["-I", "~/.agent-config-audit/server.py"]
    enabled: true
```

**Continue  (~/.continue/config.yaml)**
```yaml
mcpServers:
  - name: agent-config-audit
    type: stdio
    command: "python3"
    args: ["-I", "~/.agent-config-audit/server.py"]
```
