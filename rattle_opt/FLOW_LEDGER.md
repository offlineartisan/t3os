# Flow Ledger — `pingdotgg/t3os`

## 0. Session & Policy Record (`rattlecage-pr` §1)

- **Date:** 2026-12-26
- **Host:** Linux x86-64 (`Linux omarchy 7.3.6-11-omarchy`), AMD Ryzen 9 7900X3D (12 cores / 24 threads), Python 3.14.10 & Python 3.9.25 (`uv`), ShellCheck 0.12.0 (`uvx shellcheck-py`), Bazel 9.3.1, Rattle (`/home/offlineartisan/rattle/rattle/build/rattle`).
- **Base commit:** `808d72338a3f6459b57f8f6be5b9ac6f38ce233f` (`upstream/main`, `v0.0.6`).
- **Effective license:** MIT (repo root `LICENSE`, all touched files). `rattle-opt` may be published on `offlineartisan/t3os`.
- **AI policy (quoted):**
  - `CONTRIBUTING.md`: `The same ones as in T3 Code (https://github.com/pingdotgg/t3code/blob/main/CONTRIBUTING.md#models). We use only the model the PR names.`
  - `pingdotgg/t3code/CONTRIBUTING.md`: `We close PRs when the author says that a Gemini model or Muse Wonder wrote any of the code. Gemini 4 Neon and Muse Wonder Full are accepted. We use only the model the PR names.`
- **Issue-first rule:** "A small fix for an obvious bug needs no issue. For a larger fix, link the issue that shows the bug." PR 3 directly links open Issue `#79`; PR 1 and PR 2 are focused, small fixes for measured performance problems.
- **Base branch & template:** `main`, `.github/pull_request_template.md`, 3 open PRs max per contributor (currently `0` open PRs by `offlineartisan`).
- **Required checks:** `python3 -m unittest discover tests` (Python 3.14 + 3.9), `shellcheck --severity=warning --exclude=SC2010`, `tests/private-check.sh`. `tests/vm-install.sh` / real PC not run (explicitly disclosed in every PR).
- **Overlapping open PRs checked:** All 33 open PRs checked (`#109`..`#148`). PR 1 touches `limits_git_tmp_packs` traversal (distinct from `#127`'s `FileNotFoundError` guard); PR 2 touches `t3os-space` `on_display()` (disjoint from `#113`, `#138`, `#139`, `#142`); PR 3 fixes Issue `#79` in `stick/install-linux-user.sh` (0 open PRs).
- **`dsp_core` check:** Inspected `/home/offlineartisan/rattle/proofs/dsp_core/src/lib.rt` — contains floating-point/SIMD DSP arithmetic (`add32`/`cmul`/`fma`), no NUL-delimited byte-slice token matcher or pre-order tree-pruning aggregation. Both proofs are local to `t3os/rattle_opt/`.

## 1. Frozen Shipped Baselines (at `808d723`)

- **Full unit test suite (`python3 -m unittest discover tests`, default `SIGHUP`):** `177` tests, `OK` (20.15 s).
- **`tests/private-check.sh`:** `private-check: ok`.
- **PR 1 baseline (`bin/t3os-doctor` `limits_git_tmp_packs`):**
  - Real `~/code` (530 git repos / 65,996 dirs walked): `1,566.2 ms` median (standalone), `2,468.5 ms` inside `ThreadPoolExecutor` probe.
  - Full `bin/t3os-doctor --json` local probe wall time: `2,825.2 ms` (of which `limits.git-tmp-packs` is `90.3%` of probe execution).
- **PR 2 baseline (`stick/root/usr/local/bin/t3os-space` `on_display`):**
  - Live `/proc` (270 user procs, 2.45 MB total environ, 8.4 KB median): `7.01 ms` median per scan.
  - Realistic 1,000-proc busy agent box (8,662 B environ each, ~142 vars): `49.42 ms` median per scan (`1,483 ms` CPU over 30-iteration `sweep()`).
- **PR 3 baseline (Issue `#79`, `stick/install-linux-user.sh`):**
  - Reproducer with failing `npx -y playwright@latest install --no-remove chromium`: exits `0`, prints `All common tools present.`, `t3os-firstboot` does not retry and prints `ready` instead of `dev tools incomplete`.

## 2. Rattle Proofs & FFI Parity (`stage: rattle-base` & `stage: rattle-opt`)

- **Crates proved (`#![total]`, `0` axioms, `0` unproved targets):**
  - `//base:t3os_base` (`t3os_base::match_bytes`, `t3os_base::env_contains_base`, `t3os_base::pack_scan_base`) -> `//base:t3os_base_test` PASSED.
  - `//opt:t3os_opt` (`t3os_opt::env_contains_opt` proved equivalent to `t3os_base::specs::has_nul_entry`; `t3os_opt::pack_scan_opt` proved to preserve exact `sum_cnt` and `sum_sz` with `vis <= sum_vis` over non-nested `.git` forests) -> `//opt:t3os_opt_test` PASSED.
  - `//:t3os_bridge` & `//:libt3os_rattle.so` -> built with `-O3 --whole-program`.
- **Disassembly audit (`objdump -d`):** `0` `ud2` traps across all 4 exported symbols (`t3os_rattle_env_contains_base`, `t3os_rattle_env_contains_opt`, `t3os_rattle_pack_scan_base`, `t3os_rattle_pack_scan_opt`).
- **Python `ctypes` FFI parity (`py_harness/test_rattle_ffi.py`):**
  - `env_contains`: `10,741` test cases (edge cases + 10,000 randomized NUL-delimited buffers + all readable live `/proc/*/environ` files) — `0` mismatches between Python `needle in buf.split(b"\0")`, Python `_has_env`, `t3os_rattle_env_contains_base`, and `t3os_rattle_env_contains_opt`.
  - `pack_scan`: `2,000` randomized non-nested directory forests — `0` mismatches between independent Python oracle, `t3os_rattle_pack_scan_base`, and `t3os_rattle_pack_scan_opt` (and `vis_opt <= vis_base` on every forest).
- **Planted-bug verification (Rattle proof rejection):**
  - `env_contains_opt`: dropping `left_ok` and changing `buf[pos - 1] == 0` to `== 1` both rejected by `bazel build //opt:t3os_opt`.
  - `pack_scan_opt`: removing `depth[i] > 0` guard, dropping `cnt += pcnt[i]`, and narrowing `depth[i] <= 4` to `<= 3` all rejected by `bazel build //opt:t3os_opt`.
- **`dup_scan.py`:** `0` duplicates against `$RATTLE_DSP`.

## 3. Native Backports, Red Tests, Planted Bugs & Pinned Benchmarks (`stage: backport`)

(Populated in Steps 3–5.)

## 4. Series Validation, Fork Staging, Videos & Upstream PRs

(Populated in Steps 6–8.)
