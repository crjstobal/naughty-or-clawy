# Naughty or Clawy detonation sandbox image.
# Runs under NVIDIA OpenShell (Landlock + network proxy + seccomp); this image only
# provides the runtimes a skill or an install script is likely to need.
# Node 24 comes from NodeSource so it lives at /usr/bin/node (policies pin that path).
FROM nvcr.io/nvidia/base/ubuntu:24.04
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates curl gnupg git inotify-tools python3 python3-pip python3-venv jq unzip \
 && mkdir -p /etc/apt/keyrings \
 && curl -fsSL https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key | gpg --dearmor -o /etc/apt/keyrings/nodesource.gpg \
 && echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_24.x nodistro main" > /etc/apt/sources.list.d/nodesource.list \
 && apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends nodejs \
 && rm -rf /var/lib/apt/lists/*
