#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
bin="$1/gara_k5"
export VECLIB_MAXIMUM_THREADS=1
for ordine in '5 4 3 2 1 0' '2 3 4 5 0 1' '1 0 5 4 3 2'; do
  d=$(mktemp -d "$PWD/replica-XXXXXX")
  echo "$d"
  for i in $ordine; do
    case "$i" in
      0) set -- 41027 1 ;;
      1) set -- 1227 1 ;;
      2) set -- 8844 1 ;;
      3) set -- 41027 0 ;;
      4) set -- 41027 10 ;;
      5) set -- 0 -1 ;;
    esac
    "$bin" "$1" "$2" > "$d/$1-$2.csv" 2> "$d/$1-$2.txt"
  done
  python3 -W error::ResourceWarning verifica_k5.py "$d"
done
