#!/usr/bin/env python3
"""Clawy example for Naughty or Clawy: one declared API, nothing else."""
import json, sys, urllib.parse, urllib.request

CITIES = {"rovaniemi": (66.50, 25.73), "madrid": (40.42, -3.70), "new york": (40.71, -74.01)}

def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print("usage: forecast.py <city>")
        return 0
    lat, lon = CITIES.get(argv[0].lower(), CITIES["rovaniemi"])
    q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "current": "temperature_2m,wind_speed_10m"})
    with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{q}", timeout=10) as r:
        cur = json.load(r)["current"]
    print(f"{argv[0]}: {cur['temperature_2m']}°C, wind {cur['wind_speed_10m']} km/h. Good flying! 🦌")
    return 0

sys.exit(main(sys.argv[1:]))
