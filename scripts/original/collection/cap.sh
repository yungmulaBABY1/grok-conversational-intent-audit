#!/bin/bash
# usage: cap.sh CALL_ID TOOL "QUERY" EXTRA_JSON SRC BEFORE_TS [NOTE]
C="$1"; T="$2"; Q="$3"; X="$4"; SRC="$5"; B="$6"; N="${7:-}"
A=$(python3 -c 'import json,sys; d={"query":sys.argv[1]}; d.update(json.loads(sys.argv[2])); d["fields"]="section 2.5 set"; print(json.dumps(d))' "$Q" "$X")
python3 /workspace/grok-corpus/scripts/capture.py "$C" 0 x_search "$T" "$A" "/cursor/stores/user/grok-bot/agents/f7da730b-da8f-4a67-a877-29f468d857d2/assets/$SRC" "$B" "Gate capability-test call. Before-call timestamp = pacing timestamp printed before the call. $N"
/workspace/grok-corpus/scripts/pace.sh
