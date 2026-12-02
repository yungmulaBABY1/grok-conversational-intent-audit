#!/bin/bash
# p6.sh BATCHIDX SRC -> capture current pending batch as P6, then print next batch
cd /workspace/grok-corpus
A=$(python3 -c 'import json;print(json.dumps({"ids":json.load(open("state/enr_pending.json"))}))')
python3 scripts/cc.py P6 6 get_posts_by_ids "$A" "$2" "Pass 6 re-fetch batch $(( $1 + 1 ))" && python3 scripts/p6.py $(( $1 + 1 ))
