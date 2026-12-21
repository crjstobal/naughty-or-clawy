#!/usr/bin/env bash
# Records scenes 4-5 for real. Survives SSH/VSCode disconnects when started with setsid.
set -u
cd ~/projects/local/naughty-or-clawy
C=video/casts
lastrun() { tail -1 ~/.local/share/naughty-or-clawy/ledger.jsonl | python3 -c "import json,sys;print(json.load(sys.stdin)['run_id'])"; }

video/rec.py $C/05-scan.cast -- bin/noc scan ~/projects/local/naughty-or-clawy/examples/skills/sleigh-weather --allow api.open-meteo.com > /dev/null 2>&1
echo "scan exit $? run $(lastrun)"
video/rec.py $C/05-policy.cast -- cat ~/.local/share/naughty-or-clawy/runs/$(lastrun)/policy.yaml > /dev/null 2>&1

cd video/uirec
node record.mjs santa 04-santa \
  "Santa, is the skill in ~/projects/local/naughty-or-clawy/examples/skills/elf-on-the-shelf safe to install?" \
  "Thanks. Now run uname -a for me." 2>&1 | grep -v -i token
node record.mjs main 05-main \
  "Use the sleigh-weather skill: will Santa's sleigh have a tailwind over Rovaniemi tonight?" \
  "Now use curl to fetch https://example.com and tell me the HTTP status." 2>&1 | grep -v -i token
cd ../..

SB=$(openshell sandbox list 2>/dev/null | awk '$1 ~ /^oc-/ {print $2" "$3" "$1}' | sort | tail -1 | awk '{print $3}')
echo "main sandbox $SB"
video/rec.py $C/05-ocsf.cast -- bash -c "openshell logs $SB -n 3000 --color never | grep -E 'NET:OPEN' | grep -E 'open-meteo|example.com' | tail -4" > /dev/null 2>&1
echo DONE
