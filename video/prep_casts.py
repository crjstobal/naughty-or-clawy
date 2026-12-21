#!/usr/bin/env python3
"""Turn real asciicast recordings into compact JSON for the Remotion terminal player.

Output is never edited: only ANSI codes are stripped and idle gaps are compressed
(any pause longer than MAX_GAP seconds becomes FF_GAP seconds and is flagged as a
fast-forward so the video shows a ⏩ badge).
"""
import json, re, sys
from pathlib import Path

MAX_GAP, FF_GAP = 1.5, 2.5
HOME = str(Path.home())  # show ~ instead of the home path
ANSI = re.compile(r"\x1b\[[0-9;?<>=]*[A-Za-z]|\x1b\][^\x07]*\x07|\x1b[()][A-Z0-9]")


def prep(src: Path) -> dict:
    lines = [json.loads(l) for l in src.read_text().splitlines()]
    header, events = lines[0], lines[1:]
    command = next((e[2] for e in events if e[1] == "m"), header.get("command", ""))
    out, ff, t_new, t_prev = [], [], 0.0, 0.0
    for t, kind, data in events:
        if kind != "o":
            continue
        gap = t - t_prev
        if gap > MAX_GAP:
            ff.append({"at": round(t_new, 3), "real": round(gap, 1)})
            gap = FF_GAP
        t_new += gap
        t_prev = t
        text = ANSI.sub("", data).replace("\r\n", "\n").replace(HOME, "~")
        if text:
            out.append([round(t_new, 3), text])
    command = command.replace(HOME, "~")
    return {"command": command, "cols": header["width"], "duration": round(t_new + 1.0, 2),
            "events": out, "fastForwards": ff}


if __name__ == "__main__":
    for p in sys.argv[1:]:
        src = Path(p)
        data = prep(src)
        src.with_suffix(".json").write_text(json.dumps(data))
        real = sum(f["real"] for f in data["fastForwards"])
        print(f"{src.name}: {data['duration']}s on screen, {real:.0f}s of waiting fast-forwarded")
