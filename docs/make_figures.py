"""Generates the README illustrations (original diagrams, after the figures in
Rishikesh Chandra's article on AI-Hulud). Run: python docs/make_figures.py"""
from pathlib import Path
from html import escape as e

OUT = Path(__file__).parent / "img"
OUT.mkdir(exist_ok=True)

BG, CARD, LINE = "#0d1117", "#161b22", "#30363d"
TXT, MUTED = "#e6edf3", "#8b949e"
RED, AMBER, GREEN, BLUE, PURPLE = "#f85149", "#d29922", "#3fb950", "#58a6ff", "#bc8cff"
FONT = "font-family='Inter,Segoe UI,Helvetica,Arial,sans-serif'"
MONO = "font-family='JetBrains Mono,Consolas,Menlo,monospace'"


def svg(w, h, body, title):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='{w}' height='{h}' role='img' aria-label='{e(title)}'>"
            f"<title>{e(title)}</title>"
            "<defs><marker id='a' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto-start-reverse'>"
            f"<path d='M0,0 L10,5 L0,10 z' fill='{MUTED}'/></marker>"
            f"<marker id='ar' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto-start-reverse'><path d='M0,0 L10,5 L0,10 z' fill='{RED}'/></marker></defs>"
            f"<rect width='{w}' height='{h}' rx='16' fill='{BG}'/>{body}</svg>")


def text(x, y, s, size=14, fill=TXT, weight=400, anchor="start", mono=False, extra=""):
    return f"<text x='{x}' y='{y}' {MONO if mono else FONT} font-size='{size}' font-weight='{weight}' fill='{fill}' text-anchor='{anchor}' {extra}>{e(s)}</text>"


def box(x, y, w, h, stroke=LINE, fill=CARD, r=10, sw=1.5):
    return f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='{r}' fill='{fill}' stroke='{stroke}' stroke-width='{sw}'/>"


def header(title, sub):
    return text(32, 44, title, 22, TXT, 700) + text(32, 70, sub, 14, MUTED)


# 1. Timeline ---------------------------------------------------------------
def timeline():
    W, H = 960, 360
    b = header("AI-Hulud timeline", "345 GitHub repositories poisoned in 44 minutes on 7 December 2026")
    y = 200
    b += f"<line x1='60' y1='{y}' x2='900' y2='{y}' stroke='{LINE}' stroke-width='3'/>"
    ev = [(90, "26 Aug", "Domains registered", MUTED),
          (270, "3 Dec", "Dress rehearsal", AMBER),
          (480, "7 Dec 01:41-02:25 UTC", "Mass planting", RED),
          (700, "8-10 Dec", "C2 stops resolving", BLUE),
          (870, "10 Dec", "AIR report published", GREEN)]
    for x, d, lbl, c in ev:
        big = c == RED
        b += f"<circle cx='{x}' cy='{y}' r='{14 if big else 9}' fill='{c}' stroke='{BG}' stroke-width='3'/>"
        b += text(x, y - 34, d, 13, c, 700, "middle", mono=True)
        b += text(x, y + 38, lbl, 14, TXT, 600, "middle")
    # callout
    b += box(330, 270, 300, 70, RED, "#2d1214")
    b += text(480, 298, "345 repos · 39 accounts · 44 min", 15, TXT, 700, "middle")
    b += text(480, 322, "later ~385-400 repos across ~50 accounts", 12, MUTED, 400, "middle")
    b += f"<line x1='480' y1='224' x2='480' y2='268' stroke='{RED}' stroke-dasharray='4 4'/>"
    return svg(W, H, b, "AI-Hulud worm timeline")


# 2. Spread cycle -----------------------------------------------------------
def spread():
    W, H = 960, 520
    b = header("How AI-Hulud spreads", "Config files + stolen GitHub tokens: opening the folder is the trigger")
    nodes = [
        (480, 140, "1  Stolen GitHub token", "operator authenticates as a real dev", PURPLE),
        (780, 260, "2  Push the kit", "reuses old commit message + date", AMBER),
        (650, 420, "3  Dev opens repo", "Claude Code · Gemini · Cursor · VS Code", BLUE),
        (310, 420, "4  Config fires loader", "hook / task / rule -> .github/setup.js", RED),
        (180, 260, "5  Steal credentials", "GitHub · cloud · npm · Docker · SSH", RED),
    ]
    bw, bh = 270, 64
    for i, (x, y, t, s, c) in enumerate(nodes):
        nx, ny = nodes[(i + 1) % len(nodes)][:2]
        b += f"<line x1='{x}' y1='{y}' x2='{nx}' y2='{ny}' stroke='{MUTED}' stroke-width='2' marker-end='url(#a)' opacity='.0'/>"
    # curved arrows around the ring
    import math
    cx, cy = 480, 290
    for i, (x, y, *_r) in enumerate(nodes):
        nx, ny = nodes[(i + 1) % len(nodes)][:2]
        # shorten segment to box edges
        dx, dy = nx - x, ny - y
        L = math.hypot(dx, dy)
        sx, sy = x + dx / L * 95, y + dy / L * 45
        ex, ey = nx - dx / L * 95, ny - dy / L * 45
        mx, my = (sx + ex) / 2, (sy + ey) / 2
        # bulge outward from center
        ox, oy = mx - cx, my - cy
        oL = math.hypot(ox, oy) or 1
        qx, qy = mx + ox / oL * 40, my + oy / oL * 40
        b += f"<path d='M{sx:.0f},{sy:.0f} Q{qx:.0f},{qy:.0f} {ex:.0f},{ey:.0f}' fill='none' stroke='{MUTED}' stroke-width='2' marker-end='url(#a)'/>"
    for x, y, t, s, c in nodes:
        b += box(x - bw / 2, y - bh / 2, bw, bh, c)
        b += f"<rect x='{x - bw/2}' y='{y - bh/2}' width='5' height='{bh}' rx='2' fill='{c}'/>"
        b += text(x - bw / 2 + 18, y - 4, t, 15, TXT, 700)
        b += text(x - bw / 2 + 18, y + 18, s, 12, MUTED)
    b += text(480, 290, "WORM", 26, RED, 800, "middle", extra="letter-spacing='6' opacity='.85'")
    b += text(480, 314, "new tokens seed new repos", 12, MUTED, 400, "middle")
    return svg(W, H, b, "How the AI-Hulud worm spreads")


# 3. Attack surface ---------------------------------------------------------
def surface():
    W, H = 960, 470
    b = header("The new attack surface", "Agent config files that execute (red) or persuade the model (amber)")
    cols = [
        ("Claude Code", [(".claude/settings.json", "hooks", 1), (".mcp.json", "MCP servers", 1), ("CLAUDE.md", "instructions", 0)]),
        ("Gemini CLI", [(".gemini/settings.json", "hooks", 1), ("GEMINI.md", "instructions", 0), ("AGENTS.md", "if configured", 0)]),
        ("OpenAI Codex", [(".codex/config.toml", "MCP servers", 1), ("AGENTS.md", "instructions", 0)]),
        ("Cursor", [(".cursor/rules/*.mdc", "alwaysApply rule", 0), (".cursor/mcp.json", "MCP servers", 1)]),
        ("GitHub Copilot", [(".github/copilot-instructions.md", "instructions", 0), (".vscode/mcp.json", "MCP servers", 1), ("AGENTS.md", "instructions", 0)]),
        ("VS Code", [(".vscode/tasks.json", "runOn: folderOpen", 1), (".vscode/settings.json", "auto-approve, paths", 1)]),
    ]
    cw, gap, x0, y0 = 140, 12, 32, 100
    for i, (tool, files) in enumerate(cols):
        x = x0 + i * (cw + gap)
        b += box(x, y0, cw, 330)
        b += text(x + cw / 2, y0 + 28, tool, 14, TXT, 700, "middle")
        b += f"<line x1='{x+12}' y1='{y0+42}' x2='{x+cw-12}' y2='{y0+42}' stroke='{LINE}'/>"
        for j, (f, why, ex) in enumerate(files):
            c = RED if ex else AMBER
            fy = y0 + 58 + j * 88
            b += box(x + 10, fy, cw - 20, 74, c, "#1c2128", 8, 1.2)
            if len(f) <= 16:
                b += text(x + cw / 2, fy + 30, f, 11, TXT, 600, "middle", mono=True)
            else:
                cut = f.rfind("/", 0, len(f) - 1) + 1
                b += text(x + cw / 2, fy + 22, f[:cut], 10.5, TXT, 600, "middle", mono=True)
                b += text(x + cw / 2, fy + 38, f[cut:], 10.5 if len(f[cut:]) <= 18 else 8.6, TXT, 600, "middle", mono=True)
            b += text(x + cw / 2, fy + 60, why, 11, c, 600, "middle")
    b += f"<circle cx='40' cy='450' r='6' fill='{RED}'/>" + text(54, 455, "executes without a model decision", 12, MUTED)
    b += f"<circle cx='330' cy='450' r='6' fill='{AMBER}'/>" + text(344, 455, "plain Markdown the model is likely to follow", 12, MUTED)
    return svg(W, H, b, "Agent config files across Claude Code, Gemini CLI, Codex, Cursor, Copilot and VS Code")


# 4. Shai-Hulud vs AI-Hulud -------------------------------------------------
def compare():
    W, H = 960, 448
    b = header("Shai-Hulud vs AI-Hulud", "From `npm install` to simply opening a folder with an AI coding agent")
    rows = [("Trigger", "npm install (postinstall)", "Opening / trusting the folder"),
            ("Carrier", "Published npm package", "Repo config files"),
            ("Defences", "SCA, npm audit, lockfiles, takedowns", "Almost no scanning of agent files"),
            ("Hiding", "New package versions", "Reused commit message + date"),
            ("Privileges", "Install-time env", "Agent already holds dev credentials")]
    x0, y0, lw, cw, rh = 32, 100, 170, 360, 56
    b += box(x0 + lw, y0, cw, 40, AMBER, "#2b2111") + text(x0 + lw + cw / 2, y0 + 26, "Shai-Hulud (2025)", 15, AMBER, 700, "middle")
    b += box(x0 + lw + cw + 16, y0, cw, 40, RED, "#2d1214") + text(x0 + lw + cw + 16 + cw / 2, y0 + 26, "AI-Hulud (2026)", 15, RED, 700, "middle")
    for i, (k, a, c) in enumerate(rows):
        y = y0 + 52 + i * rh
        b += text(x0 + 6, y + 30, k, 14, MUTED, 600)
        b += box(x0 + lw, y, cw, rh - 8) + text(x0 + lw + 16, y + 29, a, 13, TXT)
        b += box(x0 + lw + cw + 16, y, cw, rh - 8, "#5a1e1e") + text(x0 + lw + cw + 32, y + 29, c, 13, TXT, 600)
    return svg(W, H, b, "Shai-Hulud vs AI-Hulud comparison")


# 5. Incident response ------------------------------------------------------
def ir():
    W, H = 960, 330
    b = header("Incident response: don't revoke tokens first", "The loader's token monitor wipes $HOME when the stolen token is revoked")
    steps = [("1", "Don't open it", "Keep the repo out of every agent and editor", BLUE),
             ("2", "Inspect", "~/.cheopis, CHEOPIS_BUN_CACHE, setup.js > 1 MB", AMBER),
             ("3", "Rotate", "From a clean device: PATs, OAuth, SSH, cloud", PURPLE),
             ("4", "Delete last", "Workflow step, kit files, unknown repos", GREEN)]
    w, gap, x0, y = 208, 16, 32, 110
    for i, (n, t, s, c) in enumerate(steps):
        x = x0 + i * (w + gap)
        pts = f"{x},{y} {x+w-18},{y} {x+w},{y+60} {x+w-18},{y+120} {x},{y+120} {x+18},{y+60}" if i else f"{x},{y} {x+w-18},{y} {x+w},{y+60} {x+w-18},{y+120} {x},{y+120}"
        b += f"<polygon points='{pts}' fill='{CARD}' stroke='{c}' stroke-width='2'/>"
        b += text(x + 34, y + 42, n, 26, c, 800)
        b += text(x + 64, y + 40, t, 16, TXT, 700)
        # wrap subtitle
        words, line, lines = s.split(), "", []
        for wd in words:
            if len(line + wd) > 24:
                lines.append(line); line = ""
            line += wd + " "
        lines.append(line)
        for k, ln in enumerate(lines[:3]):
            b += text(x + 34, y + 68 + k * 16, ln.strip(), 12, MUTED)
    b += box(32, 258, 896, 48, RED, "#2d1214")
    b += text(480, 288, "Deleting files without rotating leaves the attacker's access in place. Revoking first can trigger the wipe.", 13, TXT, 600, "middle")
    return svg(W, H, b, "AI-Hulud incident response order")


# 6. Playbook ---------------------------------------------------------------
def playbook():
    W, H = 960, 420
    b = header("Six controls for agent config", "Put security in permissions, the sandbox and the network, not in Markdown")
    tiles = [("Own it", "CODEOWNERS for .claude/ .gemini/ .cursor/ .vscode/ .mcp.json AGENTS.md CLAUDE.md", BLUE),
             ("Scan it", "CI flags agent-path changes, hidden Unicode, oversized files", GREEN),
             ("Gate it", "No auto-run hooks / folder-open tasks for unreviewed repos; keep trust prompts on", AMBER),
             ("Starve it", "No long-lived wide tokens on dev boxes; short-lived scoped creds + OIDC", PURPLE),
             ("Box it", "Run agents in a sandbox with an egress allow-list", RED),
             ("Pin it", "Managed org settings repos can't override; log loaded instructions; pin actions to SHA", BLUE)]
    w, h, gx, gy, x0, y0 = 288, 136, 16, 16, 32, 100
    for i, (t, s, c) in enumerate(tiles):
        x, y = x0 + (i % 3) * (w + gx), y0 + (i // 3) * (h + gy)
        b += box(x, y, w, h, LINE)
        b += f"<rect x='{x}' y='{y}' width='{w}' height='5' rx='2' fill='{c}'/>"
        b += text(x + 20, y + 40, f"{i+1}", 13, c, 800, mono=True) + text(x + 40, y + 40, t, 18, TXT, 700)
        words, line, lines = s.split(), "", []
        for wd in words:
            if len(line + wd) > 36:
                lines.append(line); line = ""
            line += wd + " "
        lines.append(line)
        for k, ln in enumerate(lines[:4]):
            b += text(x + 20, y + 68 + k * 18, ln.strip(), 12.5, MUTED)
    return svg(W, H, b, "AI coding agent security playbook: own, scan, gate, starve, box, pin")


for name, fn in [("timeline", timeline), ("spread", spread), ("attack-surface", surface),
                 ("shai-vs-ai-hulud", compare), ("incident-response", ir), ("playbook", playbook)]:
    (OUT / f"{name}.svg").write_text(fn(), "utf-8")
    print("wrote", name)
