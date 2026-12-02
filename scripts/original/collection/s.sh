#!/bin/bash
# s.sh CAT PASS "QUERY" WIN(P|C) TOKEN(or -) SRC [NOTE]
cd /workspace/grok-corpus
if [ "$4" = "P" ]; then S=2026-11-30T00:00:00Z; E=2026-12-02T05:55:57Z; else S=2026-11-01T10:02:58Z; E=2026-12-01T10:02:58Z; fi
A=$(python3 -c 'import json,sys; d={"query":sys.argv[1],"max_results":25,"sort_order":"recency","start_time":sys.argv[2],"end_time":sys.argv[3]}
if sys.argv[4]!="-": d["pagination_token"]=sys.argv[4]
print(json.dumps(d))' "$3" "$S" "$E" "$5")
python3 scripts/cc.py "$1" "$2" search_posts_all "$A" "$6" "${7:-}"
