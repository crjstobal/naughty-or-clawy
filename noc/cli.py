"""noc: Naughty or Clawy command line.

  noc stage <target>                     copy/fetch a target into the agent's inbox + default plan (no execution)
  noc scan <target> [--plan plan.json] [--allow host ...]
                                         detonate and judge (dir, GitHub URL, gh:owner/repo, install.sh)
  noc install <run_id> [--apply-policy]  install a clawy skill/plugin through OpenClaw and keep its policy
  noc plan <dir>                         print the default plan for a target
  noc gate                               OpenClaw security.installPolicy entry point (JSON on stdin/stdout)
  noc campaign [--limit N] [--out f.json] scan N trending ClawHub skills, compare with ClawHub's verdict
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
    result = scanmod.run(a.target, plan_override=plan, name=a.name, allow=a.allow)
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print(Path(result["run_dir"], "report.md").read_text())
    return {"clawy": 0, "suspicious": 10, "naughty": 20}[result["verdict"]]


def cmd_stage(a) -> int:
    import os, re, shutil
    inbox = Path(os.environ.get("NOC_INBOX", Path.home() / ".openclaw/workspace-santa/inbox"))
    inbox.mkdir(parents=True, exist_ok=True)
    tmp = inbox / ".staging"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    staged, label = scanmod.stage(a.target, tmp)
    slug = re.sub(r"[^\w.-]+", "-", label).strip("-") or "target"
    dest = inbox / slug
    shutil.rmtree(dest, ignore_errors=True)
    shutil.move(str(staged), dest)
    shutil.rmtree(tmp, ignore_errors=True)
    plan = default_plan(str(dest))
    plan_path = inbox / f"{slug}.plan.json"
    plan_path.write_text(json.dumps(plan, indent=2))
    files = sorted(str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file())
    print(json.dumps({
        "target": label, "staged_dir": str(dest), "plan": str(plan_path), "kind": plan["kind"],
        "files": files[:200], "file_count": len(files),
        "next": f"read the files, edit {plan_path.name} if needed, then: noc scan {dest} --plan {plan_path} [--allow host ...]",
    }, indent=2))
    return 0


def cmd_install(a) -> int:
    import shutil, subprocess
    run_dir = scanmod.STATE / "runs" / a.run_id
    result = json.loads((run_dir / "verdict.json").read_text())
    if result["verdict"] == "naughty":
        print(f"Refusing: {result['target']} is on the Naughty List ({result['reason']}).")
        return 20
    src = result["source"]
    kind = result.get("kind")
    cmd = ["openclaw", "plugins" if kind == "plugin" else "skills", "install", src]
    if kind != "plugin":
        cmd += ["--agent", a.agent]
    if kind == "plugin":
        cmd.append("--force")  # local path provenance; the install policy still runs
    print("$ " + " ".join(cmd))
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    print((proc.stdout + proc.stderr).strip()[-3000:])
    if proc.returncode != 0:
        return proc.returncode
    if result.get("policy"):
        # OpenClaw only accepts policy files whose whole path is private to the operator.
        pol_dir = Path.home() / ".openclaw" / "naughty-or-clawy" / "policies"
        pol_dir.mkdir(parents=True, exist_ok=True)
        pol_dir.chmod(0o700); pol_dir.parent.chmod(0o700)
        dest = pol_dir / f"{result['target'].split(':')[-1].replace('/', '_')}.yaml"
        shutil.copy(result["policy"], dest)
        dest.chmod(0o600)
        print(f"🎁 least-privilege policy kept at {dest}")
        if a.apply_policy:
            out = subprocess.run(
                ["openclaw", "config", "set", "plugins.entries.openshell.config.policy", str(dest)],
                capture_output=True, text=True, timeout=120,
            )
            print((out.stdout + out.stderr).strip()[-500:])
            print("OpenClaw's OpenShell sandbox now runs with this policy for new sessions.")
    return 0


def cmd_plan(a) -> int:
    print(json.dumps(default_plan(a.target), indent=2))
    return 0


def _tree_hash(root: Path) -> str:
    """Content hash of a target (paths + bytes)."""
    import hashlib
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file() and not p.is_symlink() and ".git" not in p.parts:
            h.update(str(p.relative_to(root)).encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


GATE_CACHE_SECONDS = 15 * 60


def cmd_gate(a) -> int:
    """OpenClaw install-policy protocol v1: request on stdin, one decision on stdout.

    OpenClaw re-runs the policy after an operator approves a warning and refuses to
    continue if the warning text changed. So the answer must be deterministic for the
    same content: no run ids or paths in the text, and a short-lived cache keyed by the
    content hash so the re-check sees the exact same decision (it does not skip the
    human approval; it only keeps the warning stable while they read it).
    """
    import time
    try:
        req = json.loads(sys.stdin.read() or "{}")
        source = req.get("sourcePath")
        name = req.get("targetName") or "unknown"
        if not source:
            raise ValueError("request has no sourcePath")
        content = _tree_hash(Path(source)) if Path(source).is_dir() else None
        cache = scanmod.STATE / "gate-cache" / f"{content}.json" if content else None
        if cache and cache.exists() and time.time() - cache.stat().st_mtime < GATE_CACHE_SECONDS:
            scanmod.log(f"install gate: {name} unchanged since last check, same decision")
            print(cache.read_text())
            return 0
        scanmod.log(f"install gate: {req.get('targetType')} {name} from {source}")
        result = scanmod.run(source, name=f"{req.get('targetType', 'target')}:{name}")
        findings = [{k: f[k] for k in FINDING_KEYS if f.get(k)} for f in result["findings"]][:40]
        out = {"protocolVersion": 1, "decision": result["decision"], "findings": findings}
        if result["decision"] != "allow":
            ref = f" · content {content[:12]} · details: noc list" if content else ""
            out["reason"] = result["reason"][:850] + ref
        text = json.dumps(out)
        if cache:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(text)
        print(text)
        return 0
    except Exception as exc:  # fail closed: an install we could not inspect is not installed
        print(json.dumps({
            "protocolVersion": 1, "decision": "block",
            "reason": f"Naughty or Clawy could not inspect this install: {exc}"[:900],
        }))
        return 0


def cmd_campaign(a) -> int:
    from . import campaign
    rows = campaign.run(a.limit, a.out)
    counts = {}
    for r in rows:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    print(json.dumps(counts))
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
    s = sub.add_parser("stage"); s.add_argument("target"); s.set_defaults(fn=cmd_stage)
    s = sub.add_parser("scan"); s.add_argument("target"); s.add_argument("--plan"); s.add_argument("--name")
    s.add_argument("--allow", nargs="*", default=[], help="hosts the target legitimately needs (after review)")
    s.add_argument("--json", action="store_true"); s.set_defaults(fn=cmd_scan)
    s = sub.add_parser("install"); s.add_argument("run_id"); s.add_argument("--apply-policy", action="store_true"); s.add_argument("--agent", default="main"); s.set_defaults(fn=cmd_install)
    s = sub.add_parser("plan"); s.add_argument("target"); s.set_defaults(fn=cmd_plan)
    s = sub.add_parser("gate"); s.set_defaults(fn=cmd_gate)
    s = sub.add_parser("campaign"); s.add_argument("--limit", type=int, default=25); s.add_argument("--out", default="campaign.json"); s.set_defaults(fn=cmd_campaign)
    s = sub.add_parser("list"); s.set_defaults(fn=cmd_list)
    s = sub.add_parser("show"); s.add_argument("run_id"); s.set_defaults(fn=cmd_show)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
