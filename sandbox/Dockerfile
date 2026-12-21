# Naughty or Clawy detonation sandbox image.
# Runs under NVIDIA OpenShell (Landlock + network proxy + seccomp); this image only
# provides the runtimes a skill or an install script is likely to need.
FROM nvcr.io/nvidia/base/ubuntu:24.04
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates curl git inotify-tools python3 python3-pip python3-venv nodejs npm jq unzip \
 && rm -rf /var/lib/apt/lists/*
