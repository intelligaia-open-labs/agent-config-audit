# MCP registration (paths shown for the machine that ran --export; re-run install.py for yours)

```
claude mcp add --scope user agent-config-audit -- python3 -I ~\.agent-config-audit\server.py
codex mcp add agent-config-audit -- python3 -I ~\.agent-config-audit\server.py
gemini mcp add -s user agent-config-audit python3 -I ~\.agent-config-audit\server.py
copilot mcp add agent-config-audit -- python3 -I ~\.agent-config-audit\server.py
amp mcp add agent-config-audit -- python3 -I ~\.agent-config-audit\server.py
devin mcp add -s user agent-config-audit -- python3 -I ~\.agent-config-audit\server.py
```

**Cursor / Grok Build  (~/.cursor/mcp.json)**
```json
{
  "mcpServers": {
    "agent-config-audit": {
      "command": "C:\\Python314\\python.exe",
      "args": [
        "-I",
        "C:\\Users\\jaswa\\.agent-config-audit\\server.py"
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
      "command": "C:\\Python314\\python.exe",
      "args": [
        "-I",
        "C:\\Users\\jaswa\\.agent-config-audit\\server.py"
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
      "command": "C:\\Python314\\python.exe",
      "args": [
        "-I",
        "C:\\Users\\jaswa\\.agent-config-audit\\server.py"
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
      "command": "C:\\Python314\\python.exe",
      "args": [
        "-I",
        "C:\\Users\\jaswa\\.agent-config-audit\\server.py"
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
      "command": "C:\\Python314\\python.exe",
      "args": [
        "-I",
        "C:\\Users\\jaswa\\.agent-config-audit\\server.py"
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
      "command": "C:\\Python314\\python.exe",
      "args": [
        "-I",
        "C:\\Users\\jaswa\\.agent-config-audit\\server.py"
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
  "command": "C:\\Python314\\python.exe",
  "args": [
    "-I",
    "C:\\Users\\jaswa\\.agent-config-audit\\server.py"
  ]
}
```

**Zed  (settings.json)**
```json
{
  "context_servers": {
    "agent-config-audit": {
      "command": "C:\\Python314\\python.exe",
      "args": [
        "-I",
        "C:\\Users\\jaswa\\.agent-config-audit\\server.py"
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
        "C:\\Python314\\python.exe",
        "-I",
        "C:\\Users\\jaswa\\.agent-config-audit\\server.py"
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
    cmd: "C:\\Python314\\python.exe"
    args: ["-I", "C:\\Users\\jaswa\\.agent-config-audit\\server.py"]
    enabled: true
```

**Continue  (~/.continue/config.yaml)**
```yaml
mcpServers:
  - name: agent-config-audit
    type: stdio
    command: "C:\\Python314\\python.exe"
    args: ["-I", "C:\\Users\\jaswa\\.agent-config-audit\\server.py"]
```
