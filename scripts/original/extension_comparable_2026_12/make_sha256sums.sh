#!/bin/sh
# Regenerate package SHA256SUMS (all files except SHA256SUMS itself), format "hash  path".
cd /workspace/comparable-verification/package && find . -type f ! -name SHA256SUMS | sed 's|^\./||' | LC_ALL=C sort | xargs sha256sum > SHA256SUMS && wc -l SHA256SUMS
