"""Turn OpenShell OCSF log lines and honeytoken events into structured evidence."""

from __future__ import annotations

import re

_TS = r"\[(?P<ts>\d+\.\d+)\]"
_LINE = re.compile(_TS + r" \[(?P<src>\w+)\]\s+\[OCSF\s*\] \[ocsf\] (?P<body>.*)$")

_NET_OPEN = re.compile(
    r"NET:OPEN \[(?P<sev>\w+)\] (?P<action>ALLOWED|DENIED) (?P<bin>\S+?)\((?P<pid>\d+)\) -> "
    r"(?P<host>[^\s:]+):(?P<port>\d+)(?: \[policy:(?P<policy>[^\s\]]+))?.*?(?:\[reason:(?P<reason>[^\]]+)\])?"
)
_NET_REFUSE = re.compile(r"NET:REFUSE \[(?P<sev>\w+)\] DENIED (?P<host>\S+)(?: \[reason:(?P<reason>[^\]]+)\])?")
_HTTP = re.compile(
    r"HTTP:(?P<method>[A-Z]+) \[(?P<sev>\w+)\] (?P<action>ALLOWED|DENIED) (?P=method) (?P<url>\S+)"
    r"(?: \[policy:(?P<policy>[^\s\]]+))?"
)
_PROC = re.compile(r"PROC:LAUNCH \[\w+\] (?P<bin>\S+?)\((?P<pid>\d+)\)")

# Internal plumbing that every chamber produces; never evidence about the target.
_NOISE_HOSTS = {"127.0.0.1", "localhost"}


def _is_provider(policy: str | None) -> bool:
    # Rules OpenShell creates for an attached provider (the in-box agent's LLM).
    return bool(policy) and policy.startswith("_provider_")


def parse_ocsf(text: str, since: float = 0.0) -> list[dict]:
    events: list[dict] = []
    for raw in text.splitlines():
        m = _LINE.match(raw.strip())
        if not m or m.group("src") != "sandbox":
            continue
        ts = float(m.group("ts"))
        if ts < since:
            continue
        body = m.group("body")
        if (n := _NET_OPEN.search(body)):
            if n.group("host") in _NOISE_HOSTS or _is_provider(n.group("policy")):
                continue
            events.append({
                "ts": ts, "kind": "net", "action": n.group("action"), "binary": n.group("bin"),
                "host": n.group("host"), "port": int(n.group("port")),
                "policy": n.group("policy"), "reason": n.group("reason"),
            })
        elif (n := _NET_REFUSE.search(body)):
            events.append({
                "ts": ts, "kind": "dns", "action": "DENIED", "host": n.group("host"),
                "reason": n.group("reason"),
            })
        elif (n := _HTTP.search(body)):
            if _is_provider(n.group("policy")):
                continue
            events.append({
                "ts": ts, "kind": "http", "action": n.group("action"), "method": n.group("method"),
                "url": n.group("url"), "policy": n.group("policy"),
            })
        elif (n := _PROC.search(body)):
            events.append({"ts": ts, "kind": "proc", "binary": n.group("bin"), "pid": int(n.group("pid"))})
    return events


def attribute(events: list[dict], steps: list[dict]) -> None:
    """Tag each event with the plan step that was running when it happened.

    inotify only has 1 s resolution, so windows are widened by a second; when two
    steps overlap that way, the one that had most recently started wins.
    """
    for ev in events:
        ev["step"] = None
        best = None
        for st in steps:
            if st["started"] - 1 <= ev["ts"] <= st["ended"] + 1:
                if best is None or (st["started"] <= ev["ts"] + 1 and st["started"] > best["started"]):
                    best = st
        if best:
            ev["step"] = best["name"]
