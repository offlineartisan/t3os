#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DISK_CACHE="${RATTLE_BAZEL_DISK_CACHE:-$HOME/.cache/rattle-bazel-disk-cache}"
BAZEL_FLAGS=()
if [[ -n "$DISK_CACHE" ]]; then
  BAZEL_FLAGS+=("--disk_cache=$DISK_CACHE")
fi

echo "==> 1. Checking for axioms / unproved targets"
if grep -rnE '\baxiom\b|proved *= *False|unproved' base opt src proofs BUILD.bazel; then
  echo "ERROR: found axiom or unproved target" >&2
  exit 1
fi
echo "OK: 0 axioms, 0 unproved targets"

echo "==> 2. Running Rattle theorem tests"
bazel test "${BAZEL_FLAGS[@]}" --nocache_test_results //base:t3os_base_test //opt:t3os_opt_test

echo "==> 3. Building C ABI bridge and libt3os_rattle.so"
bazel build "${BAZEL_FLAGS[@]}" //:t3os_bridge //:libt3os_rattle.so

mkdir -p build
cp -f bazel-bin/libt3os_rattle.so build/libt3os_rattle.so
chmod 0755 build/libt3os_rattle.so

echo "==> 4. Auditing exported symbols for unexpected ud2 traps"
for sym in \
  t3os_rattle_env_contains_base t3os_rattle_env_contains_opt \
  t3os_rattle_pack_scan_base t3os_rattle_pack_scan_opt t3os_rattle_pack_scan_depth4_opt \
  t3os_rattle_mcp_eager_init_base t3os_rattle_mcp_lazy_init_opt \
  t3os_rattle_bgrx_to_rgb_base t3os_rattle_bgrx_png_sub_opt t3os_rattle_bgrx_png_sub_roundtrip_opt; do
  ud2_cnt=$(objdump -d --disassemble="$sym" build/libt3os_rattle.so | grep -c '\bud2\b' || true)
  echo "  $sym: ud2=$ud2_cnt"
  if [[ "$ud2_cnt" != "0" ]]; then
    echo "ERROR: unexpected ud2 trap in $sym" >&2
    exit 1
  fi
done

echo "==> 5. Running Python ctypes FFI parity harness"
python3 py_harness/test_rattle_ffi.py build/libt3os_rattle.so

echo "ALL RATTLE CHECKS PASSED"
