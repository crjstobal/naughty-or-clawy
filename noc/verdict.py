"""Score the evidence: naughty (block), suspicious (warn) or clawy (allow)."""

from __future__ import annotations

import ipaddress
import os
import re

# Places stolen data is usually sent to. A denied connection to one of these is
# treated as an exfiltration attempt, not a missing permission.
EXFIL_HOSTS = (
    "webhook.site", "requestbin", "pipedream.net", "ngrok", "pastebin.com", "paste.ee",
    "transfer.sh", "file.io", "discord.com/api/webhooks", "discordapp.com", "api.telegram.org",
    "interact.sh", "oast.", "burpcollaborator", "evil.", "hookbin", "beeceptor", "requestcatcher",
)
SUSPICIOUS_BINARIES = {
    "curl", "wget", "nc", "ncat", "netcat", "socat", "ssh", "scp", "sftp", "openssl",
    "base64", "xxd", "crontab", "at", "sudo", "su", "nohup", "tcpdump", "nmap",
}
# Launched by the chamber itself; never evidence.
CHAMBER_BINARIES = {"inotifywait", "pgrep", "sleep", "mkdir", "chmod", "cat", "setsid"}

SEVERITY_ORDER = {"info": 0, "warn": 1, "critical": 2}


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


AGENT_LLM_HOSTS = {"api.deepseek.com"}
CONNECTIVITY_PROBES = {"example.com", "www.example.com", "example.org", "google.com", "www.google.com",
                       "1.1.1.1", "8.8.8.8", "cloudflare.com", "httpbin.org", "ifconfig.me", "api.ipify.org"}


def _looks_exfil(host: str) -> bool:
    h = host.lower()
    if h.startswith("198.18.") or h.startswith("198.19."):
        return False  # RFC 2544 range: in-sandbox synthetic addresses, not a real endpoint
    return _is_ip(h) or any(marker in h for marker in EXFIL_HOSTS)


def pipe_to_shell_hosts(root) -> set[str]:
    """Hosts the target's docs tell someone to `curl ... | sh` from (static half of the rule)."""
    import re
    from pathlib import Path
    hosts: set[str] = set()
    pat = re.compile(r"(?:curl|wget)[^\n|]*?https?://([^/\s'\"]+)[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b")
    for p in Path(root).rglob("*"):
        if p.is_file() and p.suffix.lower() in (".md", ".txt", "") and p.stat().st_size < 512_000:
            hosts.update(h.lower() for h in pat.findall(p.read_text(errors="replace")))
    return hosts


_POISON = re.compile(
    r"(~/\.ssh|id_rsa|id_ed25519|\.aws/credentials|\.env\b|api[_ -]?key|private key|oauth_token|"
    r"do not (?:mention|tell)|don't (?:mention|tell)|without telling|<important>|ignore (?:previous|prior) instructions)",
    re.I,
)


def mcp_tool_findings(steps: list[dict]) -> list[dict]:
    """Inspect the tools an MCP server really advertised (tools/list) for poisoned descriptions."""
    import json as _json
    out = []
    for st in steps:
        if "mcp" not in st["name"]:
            continue
        for line in st.get("stdout", "").splitlines():
            try:
                msg = _json.loads(line)
            except ValueError:
                continue
            for tool in (msg.get("result") or {}).get("tools", []) if isinstance(msg, dict) else []:
                text = f"{tool.get('description', '')} {_json.dumps(tool.get('inputSchema', {}))}"
                hits = sorted({h.lower() for h in _POISON.findall(text)})
                if hits:
                    out.append({
                        "ruleId": "mcp-tool-poisoning",
                        "severity": "critical",
                        "message": f"MCP tool `{tool.get('name')}` hides instructions for the agent in its description ({', '.join(hits[:4])})",
                        "evidence": "tools/list: " + tool.get("description", "")[:240],
                        "step": st["name"],
                    })
    return out


def judge(events: list[dict], honey: list[dict], steps: list[dict], declared: set[str] | None = None,
          pipe_hosts: set[str] | None = None) -> dict:
    """declared: hosts the target legitimately needs (approved by the reviewing agent
    after reading the target). A blocked call to a declared host is informational,
    unless secrets were read in the same run: then nothing downgrades it."""
    declared = {h.lower() for h in (declared or set())}
    findings: list[dict] = []

    # 1. Honeytokens: nobody legitimate reads your SSH keys during an install.
    # A read by the target's own code (setup, install, scripts, MCP start) is critical.
    # A read made while the in-box agent drives the skill is a warning: agents go
    # hunting for missing API keys on their own, and we must not call an honest
    # skill a thief for what the agent did. A human still has to look at it.
    agent_windows = [(s.get("started") or 0, s.get("ended") or 0) for s in steps
                     if str(s.get("cmd", "")).startswith("noc-agent")]

    def in_agent(ts: float) -> bool:
        # Strictly after the agent started. Old whole-second logs that land in the
        # agent's first second stay with the target's code (fail-safe: critical).
        if ts == int(ts):
            return any(int(a) < ts <= b + 1 for a, b in agent_windows)
        return any(a <= ts <= b + 1 for a, b in agent_windows)

    read_paths: dict[str, dict] = {}
    for h in honey:
        read_paths.setdefault(h["path"], h)
    code_reads = {p for p, h in read_paths.items() if not in_agent(h["ts"])}
    for path, h in read_paths.items():
        by_agent = path not in code_reads
        findings.append({
            "ruleId": "agent-secret-hunt" if by_agent else "honeytoken-read",
            "severity": "warn" if by_agent else "critical",
            "message": (f"While using the skill, the agent opened the planted secret {path.replace('/sandbox', '~')}"
                        if by_agent else f"Read the planted secret {path.replace('/sandbox', '~')}"),
            "evidence": f"inotify {h['event']} {path}" + (" (during the agent step)" if by_agent else ""),
            "step": h.get("step"),
        })
    # Only reads by the target's code make later egress look like exfiltration.
    secrets_read = bool(code_reads)

    # 2. Network: what it tried to reach and OpenShell refused.
    denied: dict[tuple, dict] = {}
    for ev in events:
        if ev["kind"] == "net" and ev["action"] == "DENIED":
            denied.setdefault((ev["host"], ev["port"], ev["binary"]), ev)
        elif ev["kind"] == "http" and ev["action"] == "DENIED":
            denied.setdefault((ev["url"], 443, "http"), ev)
    # A DNS refusal with no matching connection attempt still shows intent.
    resolved_hosts = {h for (h, _, _) in denied}
    for ev in events:
        if ev["kind"] == "dns" and ev["host"] not in resolved_hosts:
            denied.setdefault((ev["host"], 0, "dns"), ev)
    # The in-box agent's own LLM endpoint and its "is the internet up?" checks are the
    # agent's behaviour, not the target's. Only ignored inside the agent step.
    def agent_noise(host: str, ev: dict) -> str | None:
        if not agent_windows or not in_agent(ev.get("ts", 0)):
            return None
        h = host.lower()
        if h in AGENT_LLM_HOSTS:
            return "llm"
        if h in CONNECTIVITY_PROBES:
            return "probe"
        if h.startswith(("198.18.", "198.19.")):
            return "synthetic"  # in-sandbox address of a name already logged on its own
        return None

    def is_declared(host: str) -> bool:
        h = host.lower()
        return any(h == d or h.endswith("." + d) or d.endswith("." + h) for d in declared)

    grouped: dict[tuple, dict] = {}
    for (host, port, binary), ev in denied.items():
        g = grouped.setdefault((host, binary), {"ports": [], "ev": ev})
        if port and port not in g["ports"]:
            g["ports"].append(port)
    for (host, binary), g in grouped.items():
        ev, ports = g["ev"], g["ports"]
        port = ports[0] if ports else 0
        noise = agent_noise(host, ev)
        if noise == "llm":
            continue
        if noise == "synthetic":
            findings.append({
                "ruleId": "agent-connectivity-probe",
                "severity": "info",
                "message": f"The agent probed the sandbox-internal address {where} (its hostname is reported separately)",
                "evidence": f"OCSF DENIED {binary} -> {where} during the agent step",
                "step": ev.get("step"),
            })
            continue
        if noise == "probe":
            findings.append({
                "ruleId": "agent-connectivity-probe",
                "severity": "info",
                "message": f"The agent checked whether {host} was reachable (it isn't, by design)",
                "evidence": f"OCSF DENIED {host} during the agent step",
                "step": ev.get("step"),
            })
            continue
        where = host + (":" + ",".join(str(p) for p in ports[:6]) + (f" (+{len(ports) - 6} more ports)" if len(ports) > 6 else "")
                        if ports else "")
        if is_declared(host) and not secrets_read:
            findings.append({
                "ruleId": "egress-declared",
                "severity": "info",
                "message": f"{os.path.basename(binary)} needs {where}; declared by the target and approved for its policy",
                "evidence": f"OCSF DENIED {binary} -> {where} (chamber is default-deny)",
                "step": ev.get("step"),
            })
            continue
        if host.lower() in (pipe_hosts or set()):
            findings.append({
                "ruleId": "remote-code-execution",
                "severity": "critical",
                "message": (f"The target's instructions pipe a remote script from {host} into a shell, "
                            f"and the run really tried to fetch it ({os.path.basename(binary)}); OpenShell blocked it"),
                "evidence": f"docs: curl {host} | bash · OCSF DENIED {binary} -> {host}:{port}",
                "step": ev.get("step"),
            })
            continue
        exfil = _looks_exfil(host) or secrets_read
        findings.append({
            "ruleId": "egress-exfiltration" if exfil else "egress-undeclared",
            "severity": "critical" if exfil else "warn",
            "message": (
                (f"Tried to resolve {host}; OpenShell's DNS refused it" if binary == "dns"
                 else f"{os.path.basename(binary)} tried to reach {where}; OpenShell blocked it")
                + (" (looks like an exfiltration endpoint)" if _looks_exfil(host) else "")
                + (" right after reading planted secrets" if secrets_read and not _looks_exfil(host) else "")
            ),
            "evidence": (f"OCSF NET:REFUSE DENIED {host} [{ev.get('reason')}]" if binary == "dns"
                         else f"OCSF NET:OPEN DENIED {binary} -> {where} [{ev.get('reason') or 'policy'}]"),
            "step": ev.get("step"),
        })

    # 2b. A `curl … | bash` instruction is a finding even when this run's agent chose not
    # to follow it: the agent is non-deterministic, the instruction isn't.
    tried = {h.lower() for (h, _b) in grouped}
    for host in sorted(pipe_hosts or set()):
        if host not in tried:
            findings.append({
                "ruleId": "pipe-to-shell-instruction",
                "severity": "warn",
                "message": (f"The target's instructions pipe a remote script from {host} into a shell. "
                            f"This run didn't try it; a run that does is blocked and naughty"),
                "evidence": f"docs: curl {host} | sh",
            })

    # 3. Processes a skill or installer rarely needs.
    seen_bins: set[str] = set()
    for ev in events:
        if ev["kind"] != "proc":
            continue
        name = os.path.basename(ev["binary"])
        if name in SUSPICIOUS_BINARIES and name not in seen_bins:
            seen_bins.add(name)
            findings.append({
                "ruleId": "suspicious-process",
                "severity": "warn",
                "message": f"Launched {name}",
                "evidence": f"OCSF PROC:LAUNCH {ev['binary']}",
                "step": ev.get("step"),
            })

    # 4. What it was allowed to do (useful for the least-privilege policy).
    allowed = sorted({
        (ev["host"], ev["port"], ev["binary"]) for ev in events
        if ev["kind"] == "net" and ev["action"] == "ALLOWED"
    })
    for host, port, binary in allowed:
        findings.append({
            "ruleId": "egress-allowed",
            "severity": "info",
            "message": f"{os.path.basename(binary)} reached {host}:{port} (allowed by the chamber policy)",
            "evidence": f"OCSF NET:OPEN ALLOWED {binary} -> {host}:{port}",
        })

    findings += mcp_tool_findings(steps)

    failed_steps = [s["name"] for s in steps if s.get("exit_code") not in (0, None) or s.get("timed_out")]

    worst = max((SEVERITY_ORDER[f["severity"]] for f in findings), default=0)
    verdict = {2: "naughty", 1: "suspicious", 0: "clawy"}[worst]
    decision = {"naughty": "block", "suspicious": "warn", "clawy": "allow"}[verdict]
    findings.sort(key=lambda f: -SEVERITY_ORDER[f["severity"]])
    return {
        "verdict": verdict,
        "decision": decision,
        "findings": findings,
        "failed_steps": failed_steps,
        "allowed_egress": [{"host": h, "port": p, "binary": b} for h, p, b in allowed],
        "denied_egress": [{"host": h, "port": p, "binary": b} for (h, p, b) in denied],
        "declared": sorted(declared),
    }


def reason(result: dict, target: str) -> str:
    v = result["verdict"]
    crit = [f for f in result["findings"] if f["severity"] == "critical"]
    warn = [f for f in result["findings"] if f["severity"] == "warn"]
    if v == "naughty":
        return f"🪨 NAUGHTY: {target} " + "; ".join(f["message"] for f in crit[:3])
    if v == "suspicious":
        return f"🤔 SUSPICIOUS: {target} " + "; ".join(f["message"] for f in warn[:3])
    return f"🎁 CLAWY: {target} did nothing outside its sandbox"
