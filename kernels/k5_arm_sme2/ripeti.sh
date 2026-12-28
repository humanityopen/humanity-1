#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
shasum -a 256 -c impronte_k5.txt
python3 -W error::ResourceWarning traccia.py
python3 -W error::ResourceWarning traccia_k5.py
res=$(mktemp -d "$PWD/esecuzione-XXXXXX")
echo "$res"
cp common.hpp fast.hpp sme.hpp humanity_k4_sme_fp32.hpp batch.hpp write4.S \
   humanity_k5_sme2_fp32.hpp k5_sme2.S gara_k5.cpp \
   finale_k5.sh repliche_k5.sh verifica_k5.py audit_k5.sh "$res"
cd "$res"
bash finale_k5.sh
first=(gara-*)
bash audit_k5.sh "$first/gara_k5" | tee audit_binario_k5.txt
bash repliche_k5.sh "$first"
python3 -W error::ResourceWarning verifica_k5.py "$first" replica-* | tee RISULTATI_K5.txt
echo "=== Test ciechi extra (271226 1, 990011 1) e stress 100x (41027 100) ==="
export VECLIB_MAXIMUM_THREADS=1
for extra in "271226 1" "990011 1" "41027 100"; do
  set -- $extra
  "$first/gara_k5" "$1" "$2" > "$res/extra-$1-$2.csv" 2> "$res/extra-$1-$2.txt"
  cat "$res/extra-$1-$2.txt"
done
