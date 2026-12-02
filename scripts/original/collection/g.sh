#!/bin/bash
# usage: g.sh CALL_ID TOOL ARGS_JSON SRC_FILE BEFORE_TS [LIMITATIONS]
python3 /workspace/grok-corpus/scripts/capture.py "$1" 0 "x_search" "$2" "$3" "$4" "$5" "${6:-Gate (Pass 0) capability-test call; not a collection pass.}"
