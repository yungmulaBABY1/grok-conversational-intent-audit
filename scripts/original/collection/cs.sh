#!/bin/bash
# cs.sh SRC NOTE ID1,ID2... -> capture slack ancestor lookup, record attempted, recheck
cd /workspace/grok-corpus
A=$(python3 -c 'import json,sys;print(json.dumps({"ids":sys.argv[1].split(",")}))' "$3")
OUT=$(python3 scripts/cc.py CS 8 get_posts_by_ids "$A" "$1" "$2") || { echo "$OUT"; exit 1; }
echo "$OUT"; CID=$(echo "$OUT"|head -1|python3 -c 'import json,sys;print(json.loads(sys.stdin.readline())["call"])')
python3 -c "import json,sys;att=json.load(open('state/enr_attempted.json'));att['$CID']=sys.argv[1].split(',');json.dump(att,open('state/enr_attempted.json','w'))" "$3"
python3 scripts/cs_check.py
