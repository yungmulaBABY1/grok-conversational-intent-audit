#!/usr/bin/env bash
# Replay the ORIGINAL deterministic scripts against the PRIVATE master archive and compare
# their outputs byte-for-byte with the archived outputs.
# Usage: replay_private_originals.sh /path/to/master /path/to/scratch [python-with-scikit-learn]
# The master archive is only read. All work happens in copies under the scratch directory.
# Requires: python3 >= 3.10, unzip, scikit-learn (only for the interim compare.py).
set -euo pipefail
MASTER=$(realpath "$1"); S=$(realpath -m "$2"); PY=${3:-python3}
rm -rf "$S"; mkdir -p "$S/x"; cd "$S"
for z in $(cd "$MASTER" && find . -name '*.zip' | sort); do d="$S/x/$(basename "$z" .zip)"; mkdir -p "$d"; unzip -q "$MASTER/$z" -d "$d"; done
echo "== 1. master archive checksums"; (cd "$MASTER" && sha256sum -c SHA256SUMS --quiet && echo "SHA256SUMS: all OK")
echo "== 2. nested package checksums (as shipped)"
for d in x/*; do for s in "$d/SHA256SUMS" "$d/step1/SHA256SUMS"; do [ -f "$s" ] || continue
  ok=$(cd "$d" && sha256sum -c "${s#$d/}" 2>/dev/null | grep -c ': OK$' || true); bad=$(cd "$d" && sha256sum -c "${s#$d/}" 2>/dev/null | grep -vc ': OK$' || true)
  echo "$s: $ok OK, $bad not OK (run from package root)"; done; done
P3="x/Grok_Phase_3_Adversarial_Adjudication_2026-12-02(2)"
echo "== 3. Phase 3 reproducible_analysis.py"
"$PY" "$P3/reproducible_analysis.py" --out "$S/phase3_out" | tail -1
n=0; for f in "$S"/phase3_out/*; do cmp -s "$f" "$P3/$(basename "$f")" && n=$((n+1)) || echo "DIFF $(basename "$f")"; done; echo "byte-identical outputs: $n of $(ls "$S/phase3_out" | wc -l)"
echo "== 4. Interim comparison compare.py (needs scikit-learn)"
mkdir -p compare_out; cp x/Grok_Classification_Comparison_and_Interim_Review/compare.py compare_out/
"$PY" compare_out/compare.py "$MASTER/06_independent_classification"
for f in compare_out/*.csv; do cmp -s "$f" "x/Grok_Classification_Comparison_and_Interim_Review/$(basename "$f")" && echo "SAME $(basename "$f")" || echo "DIFF $(basename "$f")"; done
echo "== 5. Classifier A controller verify.py (quotes verbatim, rule consistency)"
mkdir -p a_verify/out a_verify/packet; cp x/Classifier_A_outputs/controller/verify.py a_verify/; cp x/Classifier_A_outputs/classification_A.csv a_verify/out/
cp x/Grok_Independent_Classification_Packet/* a_verify/packet/; sed -i "s#P='/home/claude/packet'#P='packet'#" a_verify/verify.py
(cd a_verify && "$PY" verify.py | grep -v '^NOTE')
for pkg in grok_verification_package:/workspace/grok-verify grok_final16_verification_package:/workspace/grok-final16; do
  name=${pkg%%:*}; old=${pkg#*:}; echo "== 6. offline replay of $name comparison scripts (fetch_embed.py NOT run: network)"
  cp -r "x/$name" "rp_$name"; sed -i "s#'$old'#'$S/rp_$name'#; s#Path('$old')#Path('$S/rp_$name')#" rp_$name/scripts/{compare,compare_browser,build_final}.py
  [ "$name" = grok_verification_package ] && : > "rp_$name/embed_results.jsonl"   # compare.py appends; start empty
  (cd "rp_$name" && for s in compare compare_browser build_final; do "$PY" scripts/$s.py > "../$name.$s.log" 2>&1; echo "$s exit=$?"; done)
  diff -rq "x/$name" "rp_$name" | grep -v '/scripts' || echo "all non-script files byte-identical to archived package"
done
