#!/bin/bash
# p5.sh HANDLE SRC
cd /workspace/grok-corpus && scripts/s.sh P5 5 "from:$1 @grok" P - "$2" "Pass 5 participant $1 (1 page)"
