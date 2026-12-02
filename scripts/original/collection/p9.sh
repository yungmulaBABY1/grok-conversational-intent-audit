#!/bin/bash
# p9.sh N [SRC] : if SRC given, capture batch N (state/enr_pending.json) as P9 (or CS when N>=12), then print batch N+1
cd /workspace/grok-corpus
N=$1
if [ -n "${2:-}" ]; then
  CAT=P9; [ "$N" -ge 12 ] && CAT=CS
  A=$(python3 -c 'import json;print(json.dumps({"ids":json.load(open("state/enr_pending.json"))}))')
  python3 scripts/cc.py $CAT 9 get_posts_by_ids "$A" "$2" "Pass 9 comparable verification re-fetch batch $((N+1))$([ $CAT = CS ] && echo ' (slack overflow)')" || exit 1
  N=$((N+1))
fi
python3 -c "
import json;ids=json.load(open('state/p9_ids.json'));n=$N;b=ids[n*75:(n+1)*75];json.dump(b,open('state/enr_pending.json','w'));print('batch',n+1,len(b));print(json.dumps(b))"
