#!/usr/bin/env python3
"""Turn the real Control UI recordings into the 'live' demo beats.

For each beat of type "live" in beats.json, ANCHORS maps recording time -> beat time.
Between two anchors the recording plays at a constant speed (1x = real time, >1 = fast
forward). The script
  * cuts and re-times the recording with ffmpeg into ui/live/<id>.mp4 (cropped to the chat),
  * places every real OpenShell OCSF event at the beat time it happened on screen,
  * writes clip, speed segments and events back into the beat's visual.

Recording clock: t0 = file mtime - duration (the recorder closes the file on the last frame);
checked against the chat: the curl DENIED lands while 'Ran curl ...' is on screen.
"""
import json, re, subprocess, time
from pathlib import Path

HERE = Path(__file__).parent
FPS = 30

# (recording seconds, beat seconds). Beat seconds may be a word of the narration ("@word").
ANCHORS = {
    "d3": [(38.9, 0), (43.2, "@We"), (46.8, None), (58.8, "@Python"), (67.1, "@host"), (72.5, "@allows."), (77.0, "end")],
    "d4": [(134.6, 0), (136.4, 2.0), (139.4, None), (142.98, "@denies"), (147.6, "@and"), (171.5, "@request"), (176.5, "end")],
    "d5": [(51.5, 0), (56.4, "@We"), (60.4, None), (192.9, "@chamber,"), (279.87, "@Denied."), (291.5, "@Verdict:"), (296.5, "end")],
    "d6": [(327.5, 0), (332.6, "@Ask"), (334.4, None), (337.8, "@OpenClaw"), (347.0, "end")],
}
HOLD = {"d3": 2.0, "d4": 2.0, "d5": 2.5, "d6": 2.5}  # silent seconds after the sentence to read the reply

LOGS = {"main": HERE / "ui/live/main-sandbox.log", "santa": HERE / "ui/live/santa-chamber.log"}
LINE = re.compile(r"^\[(\d+\.\d+)\] \[sandbox\] \[OCSF \] \[ocsf\] (\S+) \[\w+\] (.*)$")


def fmt(kind, rest, allowed_bins, src):
    """One OCSF record -> (text, tone) for the panel, or None to skip it."""
    if kind == "NET:LISTEN":
        return (("detonation chamber up" if src == "santa" else "sandbox up") + " · egress proxy listening", "dim")
    if kind == "NET:REFUSE":  # the DNS half of a denial; the NET:OPEN line right after says it better
        return None
    if kind == "NET:OPEN":
        m = re.match(r"(ALLOWED|DENIED) (\S+?)\(\d+\) -> (\S+) \[policy:(\S+)", rest)
        if not m:
            return None
        verdict, binary, dest, policy = m.groups()
        b = binary.rsplit("/", 1)[-1]
        if verdict == "ALLOWED":
            why = "agent's LLM · key injected by provider" if "deepseek" in dest else f"policy {policy}"
            return (f"ALLOWED  {b} → {dest}   ({why})", "green")
        host = dest.rsplit(":", 1)[0]
        if host in allowed_bins:
            return (f"DENIED   {b} → {dest}   (host allowed only for {', '.join(sorted(allowed_bins[host]))})", "red")
        return (f"DENIED   {b} → {dest}   (not in policy)", "red")
    if kind.startswith("HTTP:") and "deepseek" not in rest:
        m = re.match(r"ALLOWED (\w+) https://(\S+)", rest)
        if m:
            return (f"ALLOWED  {m.group(1)} {m.group(2)}", "green")
    return None


def events(src):
    out, allowed_bins = [], {}
    for m in re.finditer(r"NET:OPEN \[\w+\] ALLOWED \S+/([^/(]+)\(\d+\) -> ([^:\s]+):", LOGS[src].read_text()):
        allowed_bins.setdefault(m.group(2), set()).add(m.group(1))
    for raw in LOGS[src].read_text().splitlines():
        m = LINE.match(raw)
        if not m:
            continue
        ts, kind, rest = float(m.group(1)), m.group(2), m.group(3)
        f = fmt(kind, rest, allowed_bins, src)
        if f:
            out.append({"epoch": ts, "clock": time.strftime("%H:%M:%S", time.localtime(ts)), "text": f[0], "tone": f[1]})
    return out


def resolve(anchors, words, total):
    def word(w):
        hits = [x["s"] for x in words if x["w"] == w]
        if not hits:
            raise SystemExit(f"word {w!r} not in narration")
        return hits[0]
    pts = []
    for v, b in anchors:
        if b == "end":
            b = total
        elif isinstance(b, str):
            b = word(b[1:])
        elif b is None:  # real time since the previous anchor
            b = pts[-1][1] + (v - pts[-1][0])
        pts.append((v, round(b, 3)))
    for (v1, b1), (v2, b2) in zip(pts, pts[1:]):
        if b2 <= b1 or v2 <= v1:
            raise SystemExit(f"anchors not increasing: {(v1, b1)} -> {(v2, b2)}")
    return pts


def v2b(pts, v):
    if v <= pts[0][0]:
        return None
    for (v1, b1), (v2, b2) in zip(pts, pts[1:]):
        if v <= v2:
            return b1 + (v - v1) * (b2 - b1) / (v2 - v1)
    return None


def render(src, crop, pts, out):
    x, y, w, h = crop
    parts, labels = [], []
    for i, ((v1, b1), (v2, b2)) in enumerate(zip(pts, pts[1:])):
        sp = (v2 - v1) / (b2 - b1)
        parts.append(f"[0:v]trim={v1}:{v2},setpts=(PTS-STARTPTS)/{sp:.6f},fps={FPS}[s{i}]")
        labels.append(f"[s{i}]")
    total = pts[-1][1]
    fc = ";".join(parts) + f";{''.join(labels)}concat=n={len(labels)}:v=1:a=0,crop={w}:{h}:{x}:{y},tpad=stop_mode=clone:stop_duration=1[o]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(HERE / src), "-filter_complex", fc, "-map", "[o]", "-t", f"{total + 0.5:.3f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(out)], check=True)


def main():
    spec = json.loads((HERE / "beats.json").read_text())
    for b in spec["beats"]:
        v = b["visual"]
        if v["type"] != "live":
            continue
        bid = b["id"]
        b["hold"] = HOLD[bid]
        total = b["seconds"] + spec["gap"] + b["hold"]
        words = json.loads((HERE / f"voice2/{bid}.words.json").read_text())
        pts = resolve(ANCHORS[bid], words, total)
        out = HERE / f"ui/live/{bid}.mp4"
        render(v["src"], v["crop"], pts, out)
        v["clip"] = f"ui/live/{bid}.mp4"
        v["speeds"] = [{"from": b1, "to": b2, "x": round((v2 - v1) / (b2 - b1), 1)} for (v1, b1), (v2, b2) in zip(pts, pts[1:])]
        evs = []
        if v["log"] in LOGS:
            for e in events(v["log"]):
                vt = e["epoch"] - v["t0"]
                if vt > pts[-1][0]:
                    continue
                bt = v2b(pts, vt)
                e = {k: e[k] for k in ("clock", "text", "tone")}
                e["t"] = round(bt, 3) if bt is not None else -1  # -1: already on screen when the beat starts
                evs.append(e)
        elif v["log"] == "exec":
            # OpenClaw's exec refusal is not in a log file; it is the tool result shown in the chat.
            bt = v2b(pts, 337.8)
            evs = [{"t": round(bt, 3), "clock": "", "text": "DENIED   exec uname -a   (exec denied: allowlist miss)", "tone": "red"}]
        v["events"] = evs
        print(bid, f"{total:.2f}s", " ".join(f"{s['x']}x" for s in v["speeds"]), f"{sum(1 for e in evs if e['t'] >= 0)} live events")
    (HERE / "beats.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
