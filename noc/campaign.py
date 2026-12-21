"""Scan a batch of real ClawHub skills and summarise: our verdict next to ClawHub's."""

from __future__ import annotations

import json
import time
import urllib.parse

from . import scan as scanmod


def trending(limit: int) -> list[dict]:
    """Trending skills that live on ClawHub itself (skills.sh mirrors are skipped)."""
    out, cursor = [], None
    while len(out) < limit:
        q = {"kind": "skills", "limit": "100"}
        if cursor:
            q["cursor"] = cursor
        page = json.loads(scanmod.clawhub_get("/api/v1/trending?" + urllib.parse.urlencode(q)))
        for it in page.get("items", []):
            ref = (it.get("install") or {}).get("reference") or ""
            if it.get("source") == "clawhub" and "/" in ref:
                out.append({
                    "ref": ref, "name": it.get("displayName") or it["slug"],
                    "clawhub_verdict": (it.get("trust") or {}).get("clawHubVerdict"),
                    "downloads_24h": (it.get("metrics") or {}).get("trending24hDownloads"),
                })
        cursor = page.get("nextCursor")
        if not cursor:
            break
    return out[:limit]


def run(limit: int, out_path: str) -> list[dict]:
    rows = []
    for i, sk in enumerate(trending(limit), 1):
        scanmod.log(f"[{i}/{limit}] {sk['ref']}")
        t0 = time.time()
        try:
            r = scanmod.run(f"clawhub:{sk['ref']}")
            row = {**sk, "verdict": r["verdict"], "run_id": r["run_id"], "reason": r["reason"],
                   "findings": [f"{f['severity']}:{f['ruleId']}:{f['message']}" for f in r["findings"] if f["severity"] != "info"],
                   "allowed_egress": r["allowed_egress"], "seconds": round(time.time() - t0)}
        except Exception as exc:  # keep going; a failed scan is reported, not hidden
            row = {**sk, "verdict": "error", "reason": str(exc)[:300], "seconds": round(time.time() - t0)}
        rows.append(row)
        with open(out_path, "w") as fh:
            json.dump(rows, fh, indent=2)
    return rows
