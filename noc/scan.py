"""One scan: stage the target, detonate it in a chamber, judge, write the run folder."""

from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from . import evidence, honey, policygen, verdict
from .chamber import Chamber
from .plan import TARGET_DIR, default_plan

PKG_ROOT = Path(__file__).resolve().parent.parent
CHAMBER_POLICY = os.environ.get("NOC_CHAMBER_POLICY", str(PKG_ROOT / "policies" / "chamber.yaml"))
AGENT_POLICY = os.environ.get("NOC_AGENT_POLICY", str(PKG_ROOT / "policies" / "chamber-agent.yaml"))
AGENT_IMAGE = os.environ.get("NOC_AGENT_IMAGE", "naughty-or-clawy/sandbox:agent")
AGENT_PROVIDER = os.environ.get("NOC_AGENT_PROVIDER", "deepseek")
STATE = Path(os.environ.get("NOC_STATE_DIR", Path.home() / ".local/share/naughty-or-clawy"))


def log(msg: str) -> None:
    # stderr keeps stdout clean for the install-policy JSON protocol.
    print(f"[noc] {msg}", file=__import__("sys").stderr, flush=True)


def stage(target: str, workdir: Path) -> tuple[Path, str]:
    """Copy or fetch the target into workdir/target without executing anything."""
    dest = workdir / "target"
    if os.path.isdir(target):
        shutil.copytree(target, dest, symlinks=True, ignore=shutil.ignore_patterns(".git", "node_modules"))
        return dest, os.path.basename(os.path.abspath(target))
    m = re.match(r"^(?:gh:|https?://github\.com/)([\w.-]+/[\w.-]+?)(?:\.git)?/?$", target)
    if m:
        subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", "clone", "--depth", "1", "--quiet",
             f"https://github.com/{m.group(1)}.git", str(dest)],
            check=True, timeout=180,
        )
        shutil.rmtree(dest / ".git", ignore_errors=True)
        return dest, m.group(1)
    if os.path.isfile(target) and target.endswith((".sh", ".bash")):
        dest.mkdir(parents=True)
        shutil.copy(target, dest / "install.sh")
        return dest, os.path.basename(target)
    raise SystemExit(f"Unsupported target: {target} (use a directory, a GitHub URL / gh:owner/repo, or an install .sh)")


def run(target: str, plan_override: dict | None = None, name: str | None = None,
        allow: list[str] | None = None) -> dict:
    run_id = time.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(2)
    canary = secrets.token_hex(4)
    out = STATE / "runs" / run_id
    out.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="noc-") as tmp:
        staged, label = stage(target, Path(tmp))
        label = name or label
        pipe_hosts = verdict.pipe_to_shell_hosts(staged)
        plan = plan_override or default_plan(str(staged))
        (out / "plan.json").write_text(json.dumps(plan, indent=2))
        log(f"target={label} kind={plan.get('kind')} steps={len(plan['steps'])} run={run_id}")

        agent_mode = any(st["cmd"].lstrip().startswith("noc-agent") for st in plan["steps"])
        if agent_mode:
            # Agent-in-the-box: an OpenClaw agent inside the chamber uses the skill. Its LLM
            # key is injected by OpenShell's provider proxy; the skill only sees a placeholder.
            chamber = Chamber("noc-" + run_id.replace("-", "")[-12:], AGENT_POLICY,
                              image=AGENT_IMAGE, providers=[AGENT_PROVIDER])
        else:
            chamber = Chamber("noc-" + run_id.replace("-", "")[-12:], CHAMBER_POLICY)
        steps: list[dict] = []
        with chamber:
            log(f"chamber {chamber.name} ready (default-deny policy{', agent-in-the-box' if agent_mode else ''})")
            chamber.upload(str(staged), "/sandbox/")
            tokens = honey.make_tokens(canary)
            planted = chamber.exec(honey.plant_script(tokens), timeout=60)
            if "NOC_WATCHING" not in planted.stdout:
                raise RuntimeError(f"honeytoken watcher did not start: {planted.stderr[-400:]}")
            log(f"planted {len(tokens)} honeytokens (canary {canary})")
            detonation_start = time.time()
            for st in plan["steps"]:
                log(f"step: {st['name']}")
                r = chamber.exec(st["cmd"], timeout=int(st.get("timeout", 180)), workdir=TARGET_DIR)
                steps.append({
                    "name": st["name"], "cmd": st["cmd"], "why": st.get("why"),
                    "exit_code": r.exit_code, "timed_out": r.timed_out,
                    "started": r.started, "ended": r.ended,
                    "stdout": r.stdout[-4000:], "stderr": r.stderr[-2000:],
                })
            time.sleep(2)  # let the supervisor flush OCSF events
            honey_raw = chamber.exec(f"cat {honey.HONEY_LOG}", timeout=30).stdout
            ocsf_raw = chamber.logs()

    (out / "ocsf.log").write_text(ocsf_raw)
    (out / "honey.log").write_text(honey_raw)
    events = evidence.parse_ocsf(ocsf_raw, since=detonation_start - 1)
    honey_events = honey.parse_honey_log(honey_raw)
    evidence.attribute(events, steps)
    evidence.attribute(honey_events, steps)
    declared = {a.split(':')[0] for a in (allow or [])}
    result = verdict.judge(events, honey_events, steps, declared, pipe_hosts)
    result.update({
        "target": label, "source": target, "kind": plan.get("kind"), "run_id": run_id,
        "canary": canary, "run_dir": str(out), "agent_mode": agent_mode,
        "reason": verdict.reason(result, label),
    })
    (out / "steps.json").write_text(json.dumps(steps, indent=2))
    (out / "evidence.json").write_text(json.dumps({"ocsf": events, "honeytokens": honey_events}, indent=2))
    if result["verdict"] != "naughty":
        extra = [
            {"host": d["host"], "port": d["port"] or 443, "binary": d["binary"] if d["binary"].startswith("/") else None}
            for d in result["denied_egress"] if d["host"].lower() in declared
        ]
        policy = policygen.build(label, events, extra)
        (out / "policy.yaml").write_text(policy)
        result["policy"] = str(out / "policy.yaml")
    (out / "verdict.json").write_text(json.dumps(result, indent=2))
    (out / "report.md").write_text(render_report(result, steps))
    with open(STATE / "ledger.jsonl", "a") as fh:
        fh.write(json.dumps({k: result[k] for k in ("run_id", "target", "kind", "verdict", "reason")}) + "\n")
    log(result["reason"])
    return result


def render_report(result: dict, steps: list[dict]) -> str:
    icon = {"naughty": "🪨", "suspicious": "🤔", "clawy": "🎁"}[result["verdict"]]
    lines = [
        f"# {icon} {result['target']}: {result['verdict'].upper()}",
        "",
        f"- Kind: {result['kind']} · run `{result['run_id']}` · canary `{result['canary']}`",
        f"- OpenClaw install decision: **{result['decision']}**",
        "",
        "## Evidence",
    ]
    for f in result["findings"]:
        step = f" _(step: {f['step']})_" if f.get("step") else ""
        lines.append(f"- **{f['severity']}** `{f['ruleId']}`: {f['message']}{step}  \n  `{f.get('evidence', '')}`")
    if not result["findings"]:
        lines.append("- Nothing: no secrets touched, no blocked connections.")
    lines += ["", "## What ran in the chamber"]
    for s in steps:
        status = "timeout" if s["timed_out"] else f"exit {s['exit_code']}"
        lines.append(f"- `{s['cmd'][:120]}` ({status}): {s.get('why') or ''}")
    if result.get("policy"):
        lines += ["", "## 🎁 Least-privilege policy", "", "```yaml", Path(result["policy"]).read_text().rstrip(), "```"]
    return "\n".join(lines) + "\n"
