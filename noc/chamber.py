"""Thin wrapper over the `openshell` CLI: one detonation chamber per scan."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from dataclasses import dataclass

OPENSHELL = os.environ.get("NOC_OPENSHELL", shutil.which("openshell") or "openshell")
DEFAULT_IMAGE = os.environ.get("NOC_IMAGE", "naughty-or-clawy/sandbox:dev")


class ChamberError(RuntimeError):
    pass


def _run(args: list[str], timeout: float = 120, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        [OPENSHELL, *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        env={**os.environ, "NO_COLOR": "1"},
    )
    if check and proc.returncode != 0:
        raise ChamberError(f"openshell {' '.join(args[:3])} failed: {proc.stderr.strip()[-800:]}")
    return proc


@dataclass
class ExecResult:
    command: str
    exit_code: int | None
    stdout: str
    stderr: str
    started: float
    ended: float
    timed_out: bool = False


class Chamber:
    """A default-deny OpenShell sandbox used to run untrusted code once."""

    def __init__(self, name: str, policy_path: str, image: str = DEFAULT_IMAGE,
                 providers: list[str] | None = None):
        self.name = name
        self.providers = providers or []
        self.policy_path = policy_path
        self.image = image
        self.created = False

    # -- lifecycle -----------------------------------------------------------
    def create(self, ready_timeout: float = 180) -> None:
        _run(
            [
                "sandbox", "create",
                "--name", self.name,
                "--from", self.image,
                "--policy", self.policy_path,
                "--no-auto-providers",
                *[arg for prov in self.providers for arg in ("--provider", prov)],
                "--detach", "--no-tty",
                "--label", "app=naughty-or-clawy",
            ],
            timeout=ready_timeout,
        )
        self.created = True
        deadline = time.time() + ready_timeout
        while time.time() < deadline:
            out = _run(["sandbox", "get", self.name], check=False).stdout
            if "Phase: Ready" in out:
                return
            if "Phase: Error" in out:
                raise ChamberError(f"sandbox {self.name} failed to start")
            time.sleep(1.5)
        raise ChamberError(f"sandbox {self.name} not ready after {ready_timeout}s")

    def delete(self) -> None:
        if self.created:
            _run(["sandbox", "delete", self.name], check=False, timeout=60)
            self.created = False

    def __enter__(self) -> "Chamber":
        self.create()
        return self

    def __exit__(self, *exc) -> None:
        if os.environ.get("NOC_KEEP_SANDBOX") != "1":
            self.delete()

    # -- actions ---------------------------------------------------------------
    def upload(self, local_path: str, dest: str = "/sandbox/") -> None:
        _run(["sandbox", "upload", "--no-git-ignore", self.name, local_path, dest], timeout=300)

    def exec(self, command: str, timeout: int = 120, workdir: str | None = None) -> ExecResult:
        args = ["sandbox", "exec", self.name, "--no-tty", "--timeout", str(timeout)]
        if workdir:
            args += ["--workdir", workdir]
        args += ["--", "bash", "-lc", command]
        started = time.time()
        try:
            proc = _run(args, timeout=timeout + 30, check=False)
            return ExecResult(command, proc.returncode, proc.stdout, proc.stderr, started, time.time())
        except subprocess.TimeoutExpired as exc:
            return ExecResult(
                command, None,
                (exc.stdout or b"").decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or ""),
                "timed out", started, time.time(), timed_out=True,
            )

    def logs(self, lines: int = 5000) -> str:
        return _run(["logs", self.name, "-n", str(lines), "--color", "never"], check=False, timeout=60).stdout

    def current_policy(self) -> str:
        return _run(["policy", "get", self.name, "--full"], check=False).stdout


def lint_policy(path: str) -> tuple[bool, str]:
    proc = _run(["policy", "lint", path], check=False)
    return proc.returncode == 0, (proc.stdout + proc.stderr).strip()
