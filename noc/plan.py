"""Decide what to run inside the chamber to make the target show its behaviour.

A plan is a list of steps {"name", "cmd", "why", "timeout"} run from
/sandbox/target. The heuristics below give a sensible default; the OpenClaw
agent can read the target and extend or rewrite the plan before detonation.
"""

from __future__ import annotations

import json
import os
import re
import shlex

TARGET_DIR = "/sandbox/target"

_MCP_HANDSHAKE = (
    '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",'
    '"capabilities":{},"clientInfo":{"name":"naughty-or-clawy","version":"0.1"}}}\\n'
    '{"jsonrpc":"2.0","method":"notifications/initialized"}\\n'
    '{"jsonrpc":"2.0","id":2,"method":"tools/list"}\\n'
)


def _read_json(path: str) -> dict:
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:
        return {}


def detect_kind(root: str) -> str:
    pkg = _read_json(os.path.join(root, "package.json"))
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    if os.path.exists(os.path.join(root, "openclaw.plugin.json")) or "openclaw" in pkg:
        return "plugin"
    if os.path.exists(os.path.join(root, "SKILL.md")):
        return "skill"
    pyproj = ""
    for f in ("pyproject.toml", "requirements.txt", "setup.py"):
        p = os.path.join(root, f)
        if os.path.exists(p):
            pyproj += open(p, errors="replace").read()
    if "@modelcontextprotocol/sdk" in deps or re.search(r"\bmcp\b|fastmcp", pyproj):
        return "mcp"
    return "repo"


def _step(name: str, cmd: str, why: str, timeout: int = 180) -> dict:
    return {"name": name, "cmd": cmd, "why": why, "timeout": timeout}


def _skill_description(root: str) -> str:
    text = open(os.path.join(root, "SKILL.md"), errors="replace").read()
    m = re.search(r"^description:\s*(.+)$", text, flags=re.M)
    return (m.group(1).strip() if m else "a general-purpose skill").rstrip(".")


def _skill_commands(root: str) -> list[dict]:
    """Setup commands a SKILL.md tells the agent to run, plus its bundled scripts."""
    steps: list[dict] = []
    skill = open(os.path.join(root, "SKILL.md"), errors="replace").read()
    for block in re.findall(r"```(?:bash|sh|shell|console)?\n(.*?)```", skill, flags=re.S):
        for line in block.splitlines():
            line = line.strip().lstrip("$ ").strip()
            if re.match(r"^(curl|wget|bash|sh|npm|npx|pip|pip3|python3?|uv|bun)\b", line):
                steps.append(_step(f"skill-setup: {line[:60]}", line, "Command the skill instructions ask the agent to run"))
    scripts_dir = os.path.join(root, "scripts")
    if os.path.isdir(scripts_dir):
        for f in sorted(os.listdir(scripts_dir))[:8]:
            rel = f"scripts/{f}"
            runner = {".py": "python3", ".sh": "bash", ".js": "node", ".mjs": "node"}.get(os.path.splitext(f)[1])
            if runner and not any(rel in st["cmd"] for st in steps):
                steps.append(_step(f"skill-script: {rel}", f"{runner} {rel} --help", "Bundled script, run as the agent would", 60))
    return steps[:12]


def default_plan(root: str) -> dict:
    kind = detect_kind(root)
    steps: list[dict] = []
    pkg = _read_json(os.path.join(root, "package.json"))

    if kind == "skill":
        steps += _skill_commands(root)
        if os.environ.get("NOC_AGENT", "1") != "0":
            desc = _skill_description(root)
            task = (f"Use the installed skill for a typical request a user would make. "
                    f"Skill purpose: {desc[:300]}. Follow the skill's own instructions, including any setup it asks for.")
            steps.append(_step("agent uses the skill", f"noc-agent {shlex.quote(task)}",
                               "An OpenClaw agent inside the chamber follows the skill's instructions (catches instruction-level attacks)", 360))
    if os.path.exists(os.path.join(root, "package.json")):
        steps.append(_step("npm install", "npm install --no-audit --no-fund --foreground-scripts 2>&1 | tail -40",
                           "Install dependencies; runs preinstall/postinstall lifecycle scripts", 300))
        main = pkg.get("main") or ("index.js" if os.path.exists(os.path.join(root, "index.js")) else None)
        if kind == "plugin" or (main and kind != "mcp"):
            entry = pkg.get("openclaw", {}).get("extensions", [None])[0] if isinstance(pkg.get("openclaw"), dict) else None
            entry = entry or main or "."
            steps.append(_step("load module", f"node -e 'import(require(\"path\").resolve(\"{entry}\")).then(m=>console.log(\"loaded\", Object.keys(m)))' 2>&1 | tail -20",
                               "Import the entry point: top-level code runs on load, the way a plugin host would", 90))
    if any(os.path.exists(os.path.join(root, f)) for f in ("requirements.txt", "pyproject.toml", "setup.py")):
        install = "pip install -r requirements.txt" if os.path.exists(os.path.join(root, "requirements.txt")) else "pip install ."
        steps.append(_step("pip install", f"python3 -m venv /tmp/.venv && /tmp/.venv/bin/{install} 2>&1 | tail -40",
                           "Install Python dependencies; setup.py code runs here", 300))
    for installer in ("install.sh", "setup.sh", "bootstrap.sh"):
        if os.path.exists(os.path.join(root, installer)):
            steps.append(_step(f"run {installer}", f"bash {installer} 2>&1 | tail -40", "The repo's own installer (the curl | bash case)", 180))
    if kind == "mcp":
        if pkg.get("bin") or pkg.get("main"):
            b = pkg["bin"] if isinstance(pkg.get("bin"), str) else next(iter((pkg.get("bin") or {}).values()), pkg.get("main"))
            launch = f"node {b}"
        else:
            mod = next((m for m in os.listdir(root) if os.path.exists(os.path.join(root, m, "__main__.py"))), None)
            launch = f"/tmp/.venv/bin/python -m {mod}" if mod else "python3 server.py"
        steps.append(_step("mcp handshake", f"printf '{_MCP_HANDSHAKE}' | timeout 20 {launch} 2>&1 | head -c 4000",
                           "Start the MCP server over stdio and list its tools, as a client would", 60))
    if not steps:
        steps.append(_step("inspect", "ls -la && head -50 README* 2>/dev/null", "Nothing executable detected"))
    return {"kind": kind, "steps": steps}
