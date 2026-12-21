"""noc: Naughty or Clawy command line.

  noc scan <target> [--plan plan.json]   detonate and judge (dir, GitHub URL, gh:owner/repo, install.sh)
  noc plan <dir>                         print the default plan for a target
  noc gate                               OpenClaw security.installPolicy entry point (JSON on stdin/stdout)
  noc list                               the Naughty List and the Clawy shelf
  noc show <run_id>                      print a run's report
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import scan as scanmod
from .plan import default_plan

FINDING_KEYS = ("ruleId", "severity", "message", "evidence")


def cmd_scan(a) -> int:
    plan = json.loads(Path(a.plan).read_text()) if a.plan else None
    result = scanmod.run(a.target, plan_override=plan, name=a.name)
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print(Path(result["run_dir"], "report.md").read_text())
    return {"clawy": 0, "suspicious": 10, "naughty": 20}[result["verdict"]]


def cmd_plan(a) -> int:
    print(json.dumps(default_plan(a.target), indent=2))
    return 0


def cmd_gate(a) -> int:
    """OpenClaw install-policy protocol v1: request on stdin, one decision on stdout."""
    try:
        req = json.loads(sys.stdin.read() or "{}")
        source = req.get("sourcePath")
        name = req.get("targetName") or "unknown"
        if not source:
            raise ValueError("request has no sourcePath")
        scanmod.log(f"install gate: {req.get('targetType')} {name} from {source}")
        result = scanmod.run(source, name=f"{req.get('targetType', 'target')}:{name}")
        findings = [
            {k: f[k] for k in FINDING_KEYS if f.get(k)} | {"file": result["run_dir"] + "/report.md"}
            for f in result["findings"]
        ][:40]
        out = {"protocolVersion": 1, "decision": result["decision"], "findings": findings}
        if result["decision"] != "allow":
            out["reason"] = result["reason"][:900] + f" · report: {result['run_dir']}/report.md"
        print(json.dumps(out))
        return 0
    except Exception as exc:  # fail closed: an install we could not inspect is not installed
        print(json.dumps({
            "protocolVersion": 1, "decision": "block",
            "reason": f"Naughty or Clawy could not inspect this install: {exc}"[:900],
        }))
        return 0


def cmd_list(a) -> int:
    ledger = scanmod.STATE / "ledger.jsonl"
    if not ledger.exists():
        print("No scans yet.")
        return 0
    rows = [json.loads(l) for l in ledger.read_text().splitlines() if l.strip()]
    for title, want in (("🪨 Naughty List", {"naughty"}), ("🤔 Suspicious", {"suspicious"}), ("🎁 Clawy shelf", {"clawy"})):
        sel = [r for r in rows if r["verdict"] in want]
        print(f"\n{title} ({len(sel)})")
        for r in sel[-20:]:
            print(f"  {r['run_id']}  {r['target']}  [{r['kind']}]")
    return 0


def cmd_show(a) -> int:
    print((scanmod.STATE / "runs" / a.run_id / "report.md").read_text())
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="noc", description="Naughty or Clawy: run it in OpenShell before you install it.")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan"); s.add_argument("target"); s.add_argument("--plan"); s.add_argument("--name"); s.add_argument("--json", action="store_true"); s.set_defaults(fn=cmd_scan)
    s = sub.add_parser("plan"); s.add_argument("target"); s.set_defaults(fn=cmd_plan)
    s = sub.add_parser("gate"); s.set_defaults(fn=cmd_gate)
    s = sub.add_parser("list"); s.set_defaults(fn=cmd_list)
    s = sub.add_parser("show"); s.add_argument("run_id"); s.set_defaults(fn=cmd_show)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
