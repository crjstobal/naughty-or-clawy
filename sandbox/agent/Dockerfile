# Chamber image with an OpenClaw agent inside, for "agent-in-the-box" detonation:
# the skill under test is installed into this agent and the agent is asked to use it.
# The LLM key is NOT in the image: OpenShell injects it at its proxy (provider "deepseek").
FROM naughty-or-clawy/sandbox:dev
ARG OPENCLAW_VERSION=2026.12.17
RUN npm install -g "openclaw@${OPENCLAW_VERSION}" --allow-scripts=openclaw --no-audit --no-fund \
 && npm cache clean --force
# Pre-onboard into a read-only template; each run copies it to /tmp (writable).
ENV OPENCLAW_HIDE_BANNER=1
RUN mkdir -p /opt/noc-agent/home \
 && HOME=/opt/noc-agent/home OPENCLAW_STATE_DIR=/opt/noc-agent/state DEEPSEEK_API_KEY=placeholder \
    openclaw onboard --non-interactive --accept-risk --mode local \
      --auth-choice deepseek-api-key --deepseek-api-key placeholder --secret-input-mode ref \
      --gateway-bind loopback --skip-daemon --skip-channels --skip-search --skip-skills \
      --skip-ui --skip-hooks --skip-health \
 && chmod -R a+rX /opt/noc-agent
COPY noc-agent /usr/local/bin/noc-agent
RUN chmod 755 /usr/local/bin/noc-agent
