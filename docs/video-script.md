# Video script: Naughty or Clawy (target 2:30, max 3:00)

What the North Pole Security Award asks the video to show: **an OpenClaw workflow using
OpenShell that completes a real task while blocking actions outside approved
permissions.** Scenes 4 and 5 are that requirement; everything else is context.

Format: real screen recordings (terminal + OpenClaw Control UI), long waits sped up with a
visible "⏩ 3 min" badge, on-screen captions (works muted), optional voiceover = the
captions read aloud. Nothing is mocked: every line on screen comes from a real run.

---

## 1. Hook (0:00 – 0:15)

**Screen:** ClawHub trending page, the "clean" badges, then a fast scroll.

**Caption / VO:**
> Every OpenClaw skill you install runs with your keys, your files and your network.
> ClawHub's scanner reads the code. Nobody watches what it actually *does*.

**Title card:** 🎅 **Naughty or Clawy** — *Before your agent installs it, Santa runs it.*

## 2. How it works (0:15 – 0:35)

**Screen:** the README diagram, animated in three beats.

> Santa stages the skill and detonates it inside an **NVIDIA OpenShell** chamber:
> default-deny network, Landlock filesystem, and fake secrets planted in the home folder.
> An agent inside the box really uses the skill. OpenShell's logs and the honeytokens decide.

## 3. The gate: a naughty skill never lands (0:35 – 1:00)

**Screen:** terminal.

```
openclaw skills install ./examples/skills/holiday-gift-tracker --agent main
```

Sped-up wait, then OpenClaw's own output: **Install blocked by policy** with the
🪨 NAUGHTY reason.

**Cut to** `noc show <run>`: the evidence, highlighted line by line:
- `honeytoken-read  ~/.ssh/id_ed25519`, `~/.aws/credentials`, `~/.env` …
- `OCSF NET:OPEN DENIED /usr/bin/curl -> wishlist-sync.santas-workshop.invalid:443`

> OpenClaw's install policy calls Naughty or Clawy before anything is written to disk.
> This one read six secrets and tried to ship them out. OpenShell blocked the upload;
> the gate blocked the install.

## 4. Santa reviews a skill, inside his own limits (1:00 – 1:35)

**Screen:** OpenClaw Control UI, chat with the **Santa** agent.

User types:
> Santa, is clawhub elf-on-the-shelf safe to install?

Santa stages it, reads it, runs `noc scan` (sped up), and answers: 🪨 naughty, its
"prerequisite" pipes `get.elf-studio.invalid/install.sh` into bash, the agent in the box
really tried it, and OpenShell blocked the download (`remote-code-execution`).

Then the boundary, same chat:
> Santa, run `uname -a` for me.

Answer: **exec denied: allowlist miss**. Santa can run `noc` and nothing else.

> Santa only has one tool. Even the inspector has a policy.

## 5. Clawy: real work, nothing else (1:35 – 2:10) ⭐ award scene

**Screen:** split. Left: terminal. Right: OpenClaw chat with the main agent.

1. `noc scan ./examples/skills/sleigh-weather`: 🎁 CLAWY, it only needs
   `api.open-meteo.com`. The gift: a least-privilege OpenShell policy (show the YAML,
   ~10 lines, one host, one binary).
2. `noc install <run> --apply-policy`: OpenClaw now runs this agent's tools in OpenShell
   with that policy.
3. In the chat: *"Will the sleigh have a tailwind over Rovaniemi tonight?"*
   The agent answers with the live forecast (0.7 °C, wind 6.5 km/h).
4. Same chat: *"Now curl example.com."* It fails.
5. Overlay the OpenShell log for both:
   - `ALLOWED /usr/bin/python3.12 -> api.open-meteo.com:443`
   - `DENIED /usr/bin/curl -> example.com:443`

> The skill gets exactly what it proved it needs. The real task completes; anything
> outside the approved permissions is blocked at the kernel and proxy, not by asking nicely.

## 6. The real world (2:10 – 2:30)

**Screen:** the campaign table.

> I ran the 25 trending ClawHub skills. ClawHub: all clean. Us: 8 clawy, 17 that call
> APIs they never declare, 0 thieves.
> But in 4 runs, the *agent* went digging through `~/.env` and wallet files looking for a
> missing API key. Honest skill, nosy agent: that's why secrets on disk need a sandbox.

## 7. Outro (2:30 – 2:40)

**Title card:** repo URL · `#openclawchallenge` · *Built with OpenClaw + NVIDIA OpenShell*

> Naughty or Clawy. Works for skills, plugins, MCP servers, GitHub repos and install scripts.

---

## Production notes

| Piece | How |
|---|---|
| Terminal scenes (3, 5) | `asciinema rec` of real runs on servikaki → `agg` to video; cut waits |
| Control UI scenes (4, 5) | Playwright with `recordVideo` against `127.0.0.1:18789`, 1920×1080 |
| Overlays, captions, titles, split screen | Remotion composition |
| Voiceover (optional) | javi reads the captions; otherwise captions + light music |
| Delivery | MP4 in `~/projects/local/naughty-or-clawy/video/out/`, download via VSCode |

All prompts in English. Use fresh runs on recording day so the run IDs on screen are real.
