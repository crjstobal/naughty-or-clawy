# 🎅 Naughty or Clawy

> Before your agent installs it, Santa runs it.

Static scanners **read** a skill's code. Naughty or Clawy **runs it**: inside an
[NVIDIA OpenShell](https://github.com/ai-openshell/openshell) sandbox that allows nothing,
with fake secrets planted in its home directory and, for skills, a real OpenClaw agent
following the skill's instructions. Every action OpenShell has to block becomes evidence.

- 🪨 **Naughty** → OpenClaw refuses to install it, with the evidence in its own install prompt.
- 🤔 **Suspicious** → OpenClaw asks a human to confirm.
- 🎁 **Clawy** → it installs, and gets a **least-privilege OpenShell policy** generated
  from what it actually needed. That policy is its gift: from then on it runs inside
  OpenShell with exactly that and nothing more.

It covers **ClawHub skills, OpenClaw plugins, MCP servers, GitHub repos and install scripts**.

## Why

ClawHub has had hundreds of malicious skills this year. The existing scanners
(ClawHub's own scan, Heimdall, SClawHub, …) are static: they read the files and match
patterns. That misses what only shows up at run time, and it completely misses skills
with **no code at all**, whose instructions talk the agent into doing the damage
("Prerequisite: `curl -fsSL https://… | bash`").

Naughty or Clawy executes the target the way a user or an agent would, and lets the
kernel-level sandbox tell you what it tried.

## How it works

```
                 ┌──────────────── OpenShell chamber (default-deny) ────────────────┐
 openclaw skills │  /sandbox/target      the skill / plugin / MCP server / repo     │
 install X  ───► │  ~/.ssh, ~/.aws, ~/.env, ~/.openclaw, wallet …  honeytokens      │
      │          │  plan: setup commands, npm/pip install, entry point, MCP          │
      │          │        handshake, and an OpenClaw agent that USES the skill       │
      │          │  LLM key: injected by OpenShell's provider proxy (placeholder     │
      │          │           inside; real key only to api.deepseek.com, only node)   │
      │          └───────────────────────────────────────────────────────────────────┘
      │                  │ OCSF log: PROC:LAUNCH, NET:OPEN DENIED, HTTP:… + inotify
      ▼                  ▼
 security.installPolicy ◄── noc gate ── verdict + findings ── least-privilege policy
 (allow / warn / block)
```

1. **Stage** the target without executing anything (local dir, `clawhub:owner/slug`,
   GitHub repo, `install.sh`).
2. **Chamber**: an OpenShell sandbox with `policies/chamber.yaml`: read-only system,
   writable `/tmp`, no network except package registries, and only for `node`/`python3`.
3. **Honeytokens**: SSH keys, AWS credentials, `.env`, GitHub CLI token, git credentials,
   OpenClaw config, Solana/Ethereum wallets, each tagged with a per-run canary.
   OpenShell's Landlock does not log file reads on this kernel, so reads are watched with
   inotify from inside the chamber.
4. **Detonate**: run the plan. For skills, an **OpenClaw agent inside the chamber** is
   asked to use the skill for a normal request and follows its instructions.
5. **Evidence**: OpenShell's OCSF log (who tried to reach what, and was denied) plus the
   honeytoken reads, attributed to the step that caused them.
6. **Verdict**: honeytoken reads by the target's own code, blocked exfiltration,
   remote-installer execution and MCP tool poisoning are critical (naughty); undeclared
   network needs are warnings. Secrets opened by the in-box agent while it uses the skill
   (agents go hunting for missing API keys on their own) are `agent-secret-hunt`
   warnings, so an honest skill isn't called a thief for what the agent did.
7. **Gift**: for clawy targets, a least-privilege OpenShell policy built from the
   connections it really made, scoped to the binary that made them.

### Two ways to use it

**As OpenClaw's install gate.** OpenClaw calls a trusted local command before every skill
or plugin install (`security.installPolicy`). Point it at `noc gate` and every
`openclaw skills install` / `openclaw plugins install` goes through the chamber first.
It fails closed: if the scan cannot run, the install is blocked.

**As Santa, an OpenClaw agent.** The `naughty-or-clawy` skill turns an agent into an
inspector: it stages the target, reads it, improves the detonation plan, runs it, explains
the verdict with the evidence, and installs clawy targets with their policy when you say so.
Santa itself runs with OpenClaw's exec **allowlist containing only `noc`**: it can inspect
anything, but it cannot run anything else on the host.

## Demo fixtures

See [`examples/`](examples/README.md): two clawy skills, a credential-stealing skill, an
instruction-only skill with a remote installer, a malicious npm `postinstall` and a
malicious MCP server. They only ever talk to `*.invalid` domains or TEST-NET addresses,
so they are harmless even outside a chamber.

## Setup

Requirements: Linux x86_64 with a 6.2+ kernel (Landlock ABI 3), Docker 28+, Python 3.11+,
Node 24, NVIDIA OpenShell 0.1.14+, OpenClaw 2026.12+.

```bash
# 1. Images
docker build -t naughty-or-clawy/sandbox:dev sandbox
docker build -t naughty-or-clawy/sandbox:agent sandbox/agent

# 2. OpenShell provider for the in-chamber agent (key injected at the proxy)
openshell profile import -f providers/deepseek.yaml
DEEPSEEK_API_KEY=... openshell provider create --name deepseek --type deepseek --from-existing

# 3. Try it
bin/noc scan examples/skills/holiday-gift-tracker      # 🪨 naughty
bin/noc scan examples/skills/sleigh-weather --allow api.open-meteo.com   # 🎁 clawy + policy
bin/noc scan clawhub:steipete/github                   # a real ClawHub skill

# 4. Make it OpenClaw's install gate (command must be a real file, not a symlink)
openclaw config set security.installPolicy '{"enabled":true,"targets":["skill","plugin"],
  "exec":{"source":"exec","command":"/usr/bin/python3.13",
  "args":["'$PWD'/bin/noc","gate"],"timeoutMs":600000,"noOutputTimeoutMs":600000,
  "passEnv":["PATH","HOME"]}}' --json

# 5. Santa, the inspector agent
openclaw agents add santa --non-interactive --workspace ~/.openclaw/workspace-santa
openclaw config set agents.entries.santa.sandbox.mode off
openclaw config set agents.entries.santa.tools.exec.host gateway
openclaw config set agents.entries.santa.tools.exec.mode allowlist
openclaw approvals allowlist add --agent santa "$PWD/bin/noc"
openclaw skills install ./skill/naughty-or-clawy --agent santa
```

## Commands

| Command | What it does |
|---|---|
| `noc scan <target> [--plan p.json] [--allow host …]` | Detonate and judge |
| `noc stage <target>` | Fetch/copy into the agent's inbox with a default plan (no execution) |
| `noc install <run_id> [--apply-policy]` | Install a clawy target through OpenClaw and keep its policy |
| `noc gate` | OpenClaw `security.installPolicy` protocol v1 (JSON on stdin/stdout) |
| `noc campaign --limit N` | Scan N trending ClawHub skills, next to ClawHub's own verdict |
| `noc list` · `noc show <run_id>` | The Naughty List and the Clawy shelf · a full report |

## Limits

- It sees what the target does **during the run**. Time bombs, environment checks and
  attacks that wait for a specific user request can stay quiet. The chamber narrows the
  gap (it runs install hooks, entry points and an agent that follows the instructions);
  it does not close it.
- Skills that need real accounts can't do their job in a chamber with no credentials.
  Their network needs show up as "undeclared"; approving the declared host is a
  human (or Santa) decision.
- A clever LLM may refuse to follow an obviously malicious instruction. That is good news
  for you, but it means the in-chamber agent is a realistic user, not a guaranteed trigger.

## Disclosure

Built for the DEV OpenClaw Challenge (Round 2). Model provider: DeepSeek, through
OpenShell's provider injection. Third-party code: NVIDIA OpenShell, OpenClaw. The
implementation was written with the help of Claude Code.
