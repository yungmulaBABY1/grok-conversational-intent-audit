#!/bin/bash
# e.sh CAT PASS POOL SRC NOTE  -> capture pending batch, record attempted, print next batch
cd /workspace/grok-corpus
A=$(python3 -c 'import json;print(json.dumps({"ids":json.load(open("state/enr_pending.json"))}))')
OUT=$(python3 scripts/cc.py "$1" "$2" get_posts_by_ids "$A" "$4" "$5") || { echo "$OUT"; exit 1; }
echo "$OUT"
CID=$(echo "$OUT" | head -1 | python3 -c 'import json,sys;print(json.loads(sys.stdin.readline())["call"])')
python3 scripts/enr.py "$3" record "$CID"
if [ -n "${6:-}" ]; then python3 scripts/enr.py "$3" "$6"; else python3 scripts/enr.py "$3"; fi
