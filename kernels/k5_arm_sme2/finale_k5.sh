#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
res=$(mktemp -d "$PWD/gara-XXXXXX")
echo "$res"
clang++ -O3 -mcpu=native -std=c++17 gara_k5.cpp write4.S k5_sme2.S -framework Accelerate -o "$res/gara_k5"
export VECLIB_MAXIMUM_THREADS=1
for set_case in "41027 1" "1227 1" "8844 1" "41027 0" "41027 10" "0 -1"; do
  set -- $set_case
  "$res/gara_k5" "$1" "$2" > "$res/$1-$2.csv" 2> "$res/$1-$2.txt"
  cat "$res/$1-$2.txt"
done
