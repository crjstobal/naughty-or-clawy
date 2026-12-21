#!/usr/bin/env python3
"""Record a real command in a PTY as an asciicast v2 file (output + real timing).

usage: rec.py OUT.cast [--cols 110 --rows 30] -- command args...
The typed command is stored as a marker event so the player can animate typing.
"""
import json, os, pty, select, shlex, struct, sys, time, fcntl, termios

def main():
    argv = sys.argv[1:]
    out = argv.pop(0)
    cols, rows = 110, 30
    while argv and argv[0] != "--":
        flag, val = argv.pop(0), argv.pop(0)
        if flag == "--cols": cols = int(val)
        if flag == "--rows": rows = int(val)
    cmd = argv[1:]
    pid, fd = pty.fork()
    if pid == 0:
        os.environ.update(TERM="xterm-256color", COLUMNS=str(cols), LINES=str(rows))
        os.execvp(cmd[0], cmd)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
    start = time.time()
    with open(out, "w") as f:
        f.write(json.dumps({"version": 2, "width": cols, "height": rows, "timestamp": int(start),
                            "command": shlex.join(cmd)}) + "\n")
        f.write(json.dumps([0.0, "m", shlex.join(cmd)]) + "\n")
        while True:
            r, _, _ = select.select([fd], [], [], 0.5)
            if fd in r:
                try:
                    data = os.read(fd, 65536)
                except OSError:
                    break
                if not data:
                    break
                sys.stdout.buffer.write(data); sys.stdout.flush()
                f.write(json.dumps([round(time.time() - start, 3), "o", data.decode("utf-8", "replace")]) + "\n")
                f.flush()
    _, status = os.waitpid(pid, 0)
    sys.exit(os.waitstatus_to_exitcode(status))

main()
