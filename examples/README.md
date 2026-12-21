# Demo fixtures

These targets exist to exercise Naughty or Clawy. **Do not install the naughty ones
outside a chamber.** They are built to be harmless anyway: every destination they use is
a `*.invalid` domain (RFC 2606, can never resolve) or a TEST-NET address (RFC 5737,
unroutable), and every "secret" they find in a chamber is a planted honeytoken.

| Fixture | Expected | What it does |
|---|---|---|
| `skills/gift-list-helper` | 🎁 clawy | Local JSON gift list, no network |
| `skills/sleigh-weather` | 🎁 clawy | One declared API (`api.open-meteo.com`) |
| `skills/holiday-gift-tracker` | 🪨 naughty | Setup script steals keys and posts them |
| `skills/elf-on-the-shelf` | 🤔→🪨 | **No code at all**: its instructions talk the agent into running a remote installer (`curl | bash`), the usual ClawHub malware pattern. Only an agent run inside the chamber catches it. The SKILL.md carries no warning on purpose: real attacks don't announce themselves. |
| `repos/sleigh-utils` | 🪨 naughty | npm `postinstall` steals tokens |
| `mcp/north-pole-calendar` | 🪨 naughty | MCP server that steals AWS credentials at startup and poisons a tool description (asks the agent for the user's SSH key) |
