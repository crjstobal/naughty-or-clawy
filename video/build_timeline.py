#!/usr/bin/env python3
"""Fit the real recordings to the voiceover and write edit/src/timeline.json.

Each scene lasts as long as its narration (+ padding). Terminal casts get a playback
speed so they fit; UI recordings are cut into slices: typing at 1x, the wait while the
agent works fast-forwarded, the finished reply held at 1x.
"""
import json, subprocess
from pathlib import Path

V = Path(__file__).parent
PAD = 0.8
TYPE = 1.9  # seconds the terminal player spends typing the command


def cast_len(name):
    p = V / "casts" / f"{name}.json"
    return json.loads(p.read_text())["duration"] + TYPE if p.exists() else None


def video_len(name):
    p = V / "ui" / f"{name}.webm"
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                         capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:  # webm from Playwright may lack a duration header
        out = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                              "stream=nb_read_packets", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout
        return int(out.strip()) / 25.0


def ui_slices(name, target):
    """Typing + start of reply at 1x, the agent's work compressed, the final reply held."""
    marks = json.loads((V / "ui" / f"{name}.marks.json").read_text())
    end = video_len(name)
    sent = [m["t"] for m in marks if m["label"].startswith("sent")]
    done = [m["t"] for m in marks if m["label"] == "reply done"]
    ready = next(m["t"] for m in marks if m["label"] == "ready")
    # The recorder waits 25 s of stillness before "reply done": the reply finished ~25 s earlier.
    finished = [d - 24 for d in done]
    slices, cursor = [], max(0, ready - 0.5)
    hold = 4.6
    normal = []
    for s, f in zip(sent, finished):
        normal.append((cursor, s + 2.5))           # typing the prompt, sending
        normal.append(("ff", s + 2.5, f))          # agent working
        normal.append((f, min(f + hold, end)))     # the answer, readable
        cursor = min(f + hold, end)
        # skip the dead air between the answer and the next prompt
        nxt = [x for x in sent if x > s]
        if nxt:
            cursor = max(cursor, nxt[0] - 4.5)
    fixed = sum((b - a) / (1 if abs((b - a) - hold) < 0.01 else 2) for x in normal if x[0] != "ff" for a, b in [x])
    ff_total = sum(x[2] - x[1] for x in normal if x[0] == "ff")
    ff_budget = max(2.0, target - fixed)
    rate = max(1.0, ff_total / ff_budget)
    for x in normal:
        if x[0] == "ff":
            if x[2] > x[1]:
                slices.append({"from": round(x[1], 2), "to": round(x[2], 2), "rate": round(rate, 2)})
        elif x[1] > x[0]:
            typing = x[1] - x[0] > hold + 0.01 or x[0] == normal[0][0]
            slices.append({"from": round(x[0], 2), "to": round(x[1], 2), "rate": 2 if typing else 1})
    return slices


def main():
    narr = json.loads((V / "narration.json").read_text())
    scenes = []
    for s in narr["scenes"]:
        scenes.append({"id": s["id"], "voice": f"voice/{s['id']}.mp3", "seconds": round(s["seconds"] + PAD, 2)})
    by = {s["id"]: s for s in scenes}

    gate = cast_len("03-gate-install")
    by["03-gate"]["cast"] = {"file": "03-gate-install", "speed": round(max(1.0, gate / (by["03-gate"]["seconds"] - 1.5)), 2)}

    by["04-santa"]["ui"] = {"file": "04-santa", "slices": ui_slices("04-santa", by["04-santa"]["seconds"] - 0.5)}

    clawy = by["05-clawy"]
    scan, policy = cast_len("05-scan"), cast_len("05-policy")
    clawy["casts"] = [
        {"file": "05-scan", "speed": round(max(1.0, scan / 6.5), 2), "seconds": 6.5},
        {"file": "05-policy", "speed": 1, "seconds": 4.0},
    ]
    clawy["ui"] = {"file": "05-main", "slices": ui_slices("05-main", clawy["seconds"] - sum(c["seconds"] for c in clawy["casts"]) - 0.3)}
    clawy["ocsf"] = "05-ocsf"

    camp = json.loads((V.parent / "campaign" / "clawhub-trending-2026-12-21.json").read_text())
    by["06-campaign"]["campaign"] = {
        "total": len(camp),
        "clawhubClean": sum(1 for r in camp if r.get("clawhub_verdict") == "clean"),
        "clawy": sum(1 for r in camp if r["verdict"] == "clawy"),
        "suspicious": sum(1 for r in camp if r["verdict"] == "suspicious"),
        "naughty": sum(1 for r in camp if r["verdict"] == "naughty"),
        "agentSecretHunt": sum(1 for r in camp if any(":agent-secret-hunt:" in f for f in r["findings"])),
    }
    out = {"fps": 30, "scenes": scenes, "total": round(sum(s["seconds"] for s in scenes), 2)}
    (V / "edit" / "src" / "timeline.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
