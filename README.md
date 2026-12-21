# 🎅 Naughty or Clawy

> Before your agent installs it, Santa runs it.

Static scanners read a skill's code. **Naughty or Clawy executes it** inside an
[NVIDIA OpenShell](https://github.com/ai-openshell/openshell) sandbox that allows nothing,
surrounded by honeytokens (fake SSH keys, fake cloud credentials, a fake wallet).
Every action OpenShell blocks becomes evidence. The result:

- 🎁 **Clawy** → installs with a generated least-privilege OpenShell policy.
- 🪨 **Naughty** → lands on the Naughty List, with the evidence.

Targets (MVP): ClawHub skills, GitHub repos and install scripts.

Status: work in progress for the DEV OpenClaw Challenge Round 2.
