#!/usr/bin/env python3
"""Narrate beats.json with ElevenLabs (Victoria), one mp3 per beat, with word timings.

Only beats whose text changed since the last run are regenerated (voice2/manifest.json).
Writes voice2/<id>.mp3 and voice2/<id>.words.json, and updates each beat's "seconds".
Needs ELEVENLABS_API_KEY in the environment (set -a; . ~/.config/secrets/elevenlabs.env).
"""
import base64, hashlib, json, os, subprocess, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
VOICE = "qSeXEcewz7tA0Q0qk9fH"  # Victoria
MODEL = "eleven_multilingual_v2"
SETTINGS = {"stability": 0.45, "similarity_boost": 0.8, "style": 0.2}
OUT = HERE / "voice2"


def words(al):
    chars, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    out, cur, s = [], "", None
    for c, a, b in zip(chars, st, en):
        if c.isspace():
            if cur:
                out.append({"w": cur, "s": s, "e": prev})
            cur, s = "", None
            continue
        if not cur:
            s = a
        cur += c
        prev = b
    if cur:
        out.append({"w": cur, "s": s, "e": prev})
    return out


def tts(text, prev, nxt):
    body = {"text": text, "model_id": MODEL, "voice_settings": SETTINGS, "previous_text": prev, "next_text": nxt}
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_128",
        data=json.dumps(body).encode(), headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.load(r)
    return base64.b64decode(d["audio_base64"]), words(d["alignment"])


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))


def main():
    spec = json.loads((HERE / "beats.json").read_text())
    man_p = OUT / "manifest.json"
    man = json.loads(man_p.read_text()) if man_p.exists() else {}
    bs = spec["beats"]
    for i, b in enumerate(bs):
        h = hashlib.sha1(b["text"].encode()).hexdigest()[:12]
        mp3 = OUT / f"{b['id']}.mp3"
        need_words = b["visual"]["type"] == "live"
        fresh = man.get(b["id"]) == h and mp3.exists() and (not need_words or (OUT / f"{b['id']}.words.json").exists())
        if fresh:
            continue
        prev = bs[i - 1]["text"] if i else ""
        nxt = bs[i + 1]["text"] if i + 1 < len(bs) else ""
        audio, ws = tts(b["text"], prev, nxt)
        mp3.write_bytes(audio)
        (OUT / f"{b['id']}.words.json").write_text(json.dumps(ws, indent=1))
        man[b["id"]] = h
        print("voiced", b["id"], f"{dur(mp3):.2f}s")
    for b in bs:
        b["seconds"] = round(dur(OUT / f"{b['id']}.mp3"), 2)
    man_p.write_text(json.dumps(man, indent=1))
    (HERE / "beats.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n")
    print("total", round(sum(b["seconds"] + spec["gap"] for b in bs), 1), "s")


if __name__ == "__main__":
    main()
