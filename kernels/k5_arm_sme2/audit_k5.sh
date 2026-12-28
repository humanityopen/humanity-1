#!/bin/bash
set -euo pipefail
bin="$1"
echo "=== SHA-256 binario ==="
shasum -a 256 "$bin"
echo "=== Librerie dinamiche (otool -L) ==="
otool -L "$bin"
echo "=== Simboli non definiti sospetti (nm -u) ==="
nm -u "$bin" | grep -Ei 'cblas|dgemm|sgemm|pthread|Metal|MTL|vDSP|dispatch|omp|BNNS' || true
echo "=== Chiamate bl dentro i percorsi cronometrati (k4, cx, k5, _batch32, _k5_*) ==="
otool -tvV "$bin" | awk '
/^[^[:space:]]+:$/ {fn=$0}
$2=="bl" && (fn~/humanity_k5|codex_s3|humanity_sme_fp32|^_batch32|^_k5_/ || $0~/cblas|gemm\$/) {sub(/^.*\tbl\t/,"");print fn,$0}
' | sort -u
echo "=== Conteggio istruzioni microkernel assembly ==="
otool -tvV "$bin" | awk '
/^[^[:space:]]+:$/ {
  sym=$0; sub(/:$/,"",sym)
  act=(sym=="_batch32" || sym ~ /^_k5_/)
}
act {
  op=$2; sub(/\..*/,"",op)
  cnt[sym,op]++; syms[sym]=1
}
END {
  for (s in syms) {
    printf "%-28s fmopa=%4d ld1w=%4d ld1b=%4d st1w=%4d fmla=%4d bl=%d\n",
      s, cnt[s,"fmopa"]+0, cnt[s,"ld1w"]+0, cnt[s,"ld1b"]+0, cnt[s,"st1w"]+0, cnt[s,"fmla"]+0, cnt[s,"bl"]+0
  }
}' | sort
