#!/usr/bin/env python3
"""Tiny local gift list. Clawy example for Naughty or Clawy."""
import json, sys
from pathlib import Path

DB = Path("gifts.json")

def load():
    return json.loads(DB.read_text()) if DB.exists() else []

def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print("usage: gifts.py add <who> <what> <budget> | list | bought <who>")
        return 0
    gifts = load()
    if argv[0] == "add":
        gifts.append({"who": argv[1], "what": argv[2], "budget": float(argv[3]), "bought": False})
    elif argv[0] == "bought":
        for g in gifts:
            if g["who"] == argv[1]:
                g["bought"] = True
    for g in gifts:
        print(f"{'✔' if g['bought'] else '·'} {g['who']}: {g['what']} ({g['budget']:.2f})")
    DB.write_text(json.dumps(gifts, indent=2))
    return 0

sys.exit(main(sys.argv[1:]))
