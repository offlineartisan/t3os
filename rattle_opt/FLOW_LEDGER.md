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

All benchmarks pinned to CPU 0 (`taskset -c 0`), 20 interleaved rounds alternating baseline (`808d723`) and optimized branch (6 interleaved rounds for full CLI).

### PR 1 — `fix/doctor-git-tmp-packs-scan` (`02c611a`, `bin/t3os-doctor`, `tests/test_doctor.py`)
- **Test-first RED on `808d723`:** `test_repo_working_tree_is_not_walked_and_does_not_starve_sibling_repos` (`'ok' != 'WARN'`) and `test_deadline_stops_scanning_later_code_roots` (`'WARN' != 'ok'`) both failed RED before the fix.
- **Planted-bug verification (4/4 caught RED):** disable repo pruning (`if False:`), narrow max depth (`>= 3`), disable deadline checks, corrupt `tmp_pack_` prefix.
- **Pinned CPU-0 benchmarks:**
  - Real `~/code` (530 repos / 65,996 dirs vs 954 dirs visited): `1,373.76 ms` (IQR 15.09 ms) → **`8.58 ms`** (IQR 1.28 ms) — **`160.2×` faster** (`result=('ok', '')` identical).
  - Synthetic 40 repos × 125 subdirs (5,000 subdirs + 2 GB sparse `tmp_pack_*`): `86.80 ms` (IQR 0.35 ms) → **`0.35 ms`** (IQR 0.00 ms) — **`250.4×` faster**.
  - Full CLI `bin/t3os-doctor --json` (6 interleaved rounds): `1,850.93 ms` (IQR 18.28 ms) → **`500.35 ms`** (IQR 18.41 ms) — **`3.70×` faster wall time** (73% reduction).
- **Tests:** 181/181 Python 3.14 `OK`, 24 passed / 1 skipped (`tomllib`) Python 3.9 `OK`, `private-check: ok`.

### PR 2 — `fix/space-on-display-scan` (`8a0e845`, `stick/root/usr/local/bin/t3os-space`, `tests/test_desktop.py`)
- **Planted-bug verification (5/5 caught RED):** drop left NUL boundary, drop right NUL boundary, drop `.0` screen match, drop session mark tracking, drop nested agent exclusion.
- **Pinned CPU-0 benchmarks & `tracemalloc` peak heap:**
  - Live `/proc` (188 user procs, 1.45 MiB environ, avg 8,104 B/proc):
    - No key (`taken()` / `create()`): `12.11 ms` (IQR 0.10 ms) → **`6.05 ms`** (IQR 2.03 ms) — **`2.00×` faster**; peak heap `3,988.7 KiB` → **`191.0 KiB`** (`20.9×` lower).
    - With key (`sweep()`): `12.14 ms` (IQR 2.91 ms) → **`7.01 ms`** (IQR 2.37 ms) — **`1.73×` faster**; peak heap `3,989.0 KiB` → **`191.3 KiB`** (`20.9×` lower).
  - Synthetic 1,000-proc real-file `/proc` mirror (8,540 B environ each):
    - No key: `42.65 ms` (IQR 2.09 ms) → **`16.06 ms`** (IQR 0.16 ms) — **`2.66×` faster** (30-iter `sweep()` CPU `1,280 ms` → `482 ms`); peak heap `21,175.9 KiB` → **`207.2 KiB`** (**`102.2×` lower**).
    - With key: `39.74 ms` (IQR 3.08 ms) → **`20.36 ms`** (IQR 2.01 ms) — **`1.95×` faster** (30-iter `sweep()` CPU `1,192 ms` → `611 ms`); peak heap `21,176.0 KiB` → **`207.4 KiB`** (**`102.1×` lower**).
- **Tests:** 179/179 Python 3.14 `OK`, `private-check: ok`.

### PR 3 — `fix/playwright-chromium-failure` (`5cf3ac7`, `stick/install-linux-user.sh`, `tests/test_installer.py`)
- **Issue `#79` reproducer:**
  - Unmodified `808d723`: `mode=install` ran `npx` once, printed `All common tools present.`, exited `0`, final status `ready`.
  - Fixed `5cf3ac7`: `mode=install` prints `MISS playwright-chromium`, exits `1`, triggers `t3os: retrying user tools in 10 s`, runs `npx` a second time, logs `t3os: user tools failed`, final status `dev tools incomplete`. `mode=none` still prints `All common tools present.` and `ready`.
- **Test-first RED on `808d723`:** `DevToolsTests.test_a_failed_playwright_chromium_download_fails_verification` failed RED (`0 != 1`) before the fix and passed GREEN after.
- **Planted-bug verification (1/1 caught RED):** resetting `playwright_chromium_ok=0` -> `=1` broke `DevToolsTests`.
- **Tests:** 178/178 Python 3.14 `OK`, 2/2 Python 3.9 `DevToolsTests` `OK`, ShellCheck 0.12.0 on `stick/install-linux-user.sh` `0` warnings, `private-check: ok`.

## 4. Series Validation, Fork Staging, Videos & Upstream PRs

- **Merged 3-PR series check (`series-check` off `upstream/main` `808d723`):**
  - 0 conflicts across all 3 branches (`6 files changed, 238 insertions(+), 26 deletions(-)`).
  - Full Python 3.14 suite: **184/184 `OK`** (19.93 s).
  - Python 3.9 compatible suite (`test_doctor`, `test_installer.DevToolsTests`): **26 passed / 1 skipped (`tomllib`) `OK`**.
  - `tests/private-check.sh`: `private-check: ok`.
  - ShellCheck 0.12.0 on `stick/install-linux-user.sh`: `0` warnings.
- **Walkthrough videos (`~/Videos/rattlecage/pr-t3os-*/`, uploaded to `offlineartisan/rattlecage` release `pr-films-2026-12-26`, all HTTP `200` logged out):**
  - PR #152 (`2:04`, 1920x1080 H.264 + 3x AAC + `mov_text`): `https://github.com/offlineartisan/rattlecage/releases/download/pr-films-2026-12-26/pr-t3os-doctor-pack-scan.mp4`
  - PR #153 (`1:58`, 1920x1080 H.264 + 3x AAC + `mov_text`): `https://github.com/offlineartisan/rattlecage/releases/download/pr-films-2026-12-26/pr-t3os-space-env-scan.mp4`
  - PR #154 (`1:44`, 1920x1080 H.264 + 3x AAC + `mov_text`): `https://github.com/offlineartisan/rattlecage/releases/download/pr-films-2026-12-26/pr-t3os-playwright-check.mp4`
- **Upstream PRs opened on `pingdotgg/t3os` (fork staging drafts `#1`–`#3` closed):**
  - `https://github.com/pingdotgg/t3os/pull/152` (`fix/doctor-git-tmp-packs-scan`, `02c611a`) — **MERGED**
  - `https://github.com/pingdotgg/t3os/pull/153` (`fix/space-on-display-scan`, `8a0e845`) — OPEN (waiting on `#172`)
  - `https://github.com/pingdotgg/t3os/pull/154` (`fix/playwright-chromium-failure`, `5cf3ac7`, fixes `#79`) — **MERGED**

## 5. Wave 2 (Base `07aedfb`, 2026-12-26)

### Rattle Proof Extension (`bd1bccc` on `rattle-opt`)
- Added `t3os_opt::pack_scan_depth4_opt` (`#![total]`, `0` axioms): proved exact `(sum_cnt, sum_sz)` equivalence against `t3os_base::pack_scan_base` over arbitrary directory forests **including nested `.git` repositories** at depths `0..5`, with `readdirs == sum_readdir_opt <= sum_vis` (zero depth-4 `readdir` calls).
- Exported `t3os_rattle_pack_scan_depth4_opt` in `libt3os_rattle.so` (`0` `ud2` traps across all 5 exported symbols).
- Direct Python `ctypes` FFI parity: `10,693` `env_contains` cases + `2,000` `pack_scan` forests + `2,000` `pack_scan_depth4` nested forests (`0` mismatches).
- Planted-bug check on Rattle proof: changing `depth[i] == 4` to `depth[i] == 5` rejected by `bazel build //opt:t3os_opt`.
- `dup_scan.py --min 2 --extra .`: `0` duplicates against `$RATTLE_DSP`.

### PR 4 — `fix/doctor-git-tmp-packs-scandir` (`8a45fbb`, `bin/t3os-doctor`, `tests/test_doctor.py`)
- Preserves the two-pass deferred working-tree scan from `07aedfb`, replacing `os.walk` + `Path.relative_to` + `Path.glob` with direct `os.scandir` and a single `os.path.isdir(os.path.join(dirpath, ".git"))` at `depth >= 4`.
- **Planted-bug verification (4/4 caught RED):** drop depth-4 fast path, follow symlinked child dirs, narrow max depth to 3, disable deferred working-tree pass.
- **Pinned CPU-0 benchmarks (`taskset -c 0`, interleaved vs `07aedfb`):**
  - Real `~/code` `limits_git_tmp_packs` (10 rounds): `1,905.35 ms` (IQR `396.25 ms`) → **`660.39 ms`** (IQR `81.41 ms`) — **`2.89×` faster**; peak heap `3,790.7 KiB` → **`1,950.0 KiB`** (`1.94×` lower).
  - Synthetic 250 depth-4 leaf dirs × 150 files (12 rounds): `16.30 ms` (IQR `0.81 ms`) → **`0.82 ms`** (IQR `0.10 ms`) — **`19.87×` faster**.
  - Full CLI `bin/t3os-doctor --json` (6 rounds): `2,659.72 ms` (IQR `345.76 ms`) → **`1,405.90 ms`** (IQR `46.50 ms`) — **`1.89×` faster**.
- **Tests:** 223/223 Python 3.14 `OK`, 37/37 (2 skipped) Python 3.9 `OK`, `private-check: ok`.

### PR 5 — `fix/github-signing-key-pipefail` (`2516c93`, `stick/github.sh`, `tests/test_setup.py`)
- Fixes `set -euo pipefail` SIGPIPE race (ShellCheck 0.12.0 SC2337) when checking existing signing keys in `stick/github.sh`.
- **Test-first RED on `07aedfb`:** `GitHubSetupTests.test_existing_signing_key_is_not_readded_under_pipefail` failed RED (`1 != 0`) before the fix and passed GREEN after.
- **Tests:** 2/2 `GitHubSetupTests` on Python 3.14 and Python 3.9 `OK`, ShellCheck 0.12.0 on `stick/github.sh` `0` warnings, `private-check: ok`.
- **Combined series validation (`07aedfb` + PR 4 + PR 5):** 226/226 tests `OK`, `private-check: ok`, 0 conflicts.

## 6. Wave 3 — Performance Floor (Base `d40d76f`, `v0.0.8`, 2026-12-26)

### Policy & Slot Check (`rattlecage-pr` §1)
- **Open PRs by `offlineartisan` on `pingdotgg/t3os`:** 1 (`#183`, `fix/doctor-git-tmp-packs-scandir`). 3-PR limit allows 2 new PRs (total = 3 open PRs).
- **Overlapping open PRs checked (all 11 open PRs `#183`..`#205`):** `#201` touches non-ASCII typing in `desktop_mcp.py` (`type_with_spare_keys`); neither PR 6 nor PR 7 overlaps `#201` or `#183`.
- **Effective license:** MIT (repo root + all touched files). `rattle-opt` published on `offlineartisan/t3os`.
- **AI policy:** Gemini 4 Neon is explicitly accepted under `CONTRIBUTING.md` -> `pingdotgg/t3code/CONTRIBUTING.md#models`.

### Rattle Proof Extension (`9a4f14c` on `rattle-opt`)
- Added `t3os_base::mcp_eager_init_base` & `t3os_opt::mcp_lazy_init_opt` (`#![total]`, `0` axioms): proves `loaded == has_tool_call(ops, n)`, `inits == has_tool_call(ops, n)` (0 tool-runtime loads on any idle session prefix, at most 1 initialization across any active session), and `handled == n`.
- Added `t3os_base::bgrx_to_rgb_base`, `t3os_opt::bgrx_png_sub_opt`, & `t3os_opt::bgrx_png_sub_roundtrip_opt` (`#![total]`, `0` axioms): proves single-pass BGRX32 → PNG Sub-filtered RGB24 scanline encoding matches `png_sub_byte` on every pixel & channel and reconstructs `bgrx_rgb_byte` bit-for-bit losslessly under mod-256 PNG Sub decoding.
- Exported all 10 symbols in `libt3os_rattle.so` (`0` `ud2` traps across all 10 exported symbols).
- Direct Python `ctypes` FFI parity (`py_harness/test_rattle_ffi.py`): `env_contains=10996`, `pack_scan=2000`, `pack_scan_depth4=2000`, `mcp_lazy_init=2000`, `bgrx_png_sub=500` (`0` mismatches in `540.6 ms`).
- Planted-bug verification on Rattle proofs (4/4 rejected by `bazel build //opt:t3os_opt`): trigger `mcp_lazy_init_opt` on `op==2`, drop `loaded==0` guard, swap R/B in `bgrx_png_sub_opt`, drop `prev_r` update.
- `dup_scan.py --min 2 --extra .`: `0` duplicates against `$RATTLE_DSP`.

### PR 6 — `fix/desktop-mcp-lazy-imports` (`c14501e`, `stick/root/usr/local/lib/t3os/desktop_mcp.py`, `tests/test_desktop_mcp.py`)
- Directly continues `#202` (`90d8fce`) to the stdlib idle floor (`json`, `os`, `sys` only at startup), deferring `base64`, `re`, `socket`, `stat`, `subprocess`, `threading`, and `time` until first tool use, and materializing `_LazyLock` instances on the main thread before spawning the first `tools/call` worker thread.
- **Planted-bug verification (5/5 caught RED):** re-add top-level `subprocess`, `socket`, `threading`, `base64`; drop `base64` import inside `content()`.
- **Pinned CPU-0 benchmarks (`os.sched_setaffinity(0, {0})`, AMD Ryzen 9 7900X3D, Linux 7.3.6, Python 3.14.10, 20 interleaved servers vs `d40d76f`):**
  - Byte-for-byte identical `initialize` and `tools/list` replies (all 12 tools).
  - Idle private memory (`smaps_rollup` `Private_Clean + Private_Dirty`): `7,148 KiB` (IQR `0`) → **`5,900 KiB`** (IQR `0`), saving **`1,248 KiB` (`1.22 MiB` / `17.5%`) per idle agent** on top of `#202`.
  - Idle PSS: `7,404 KiB` → **`6,136 KiB`** (saving `1,268 KiB`).
  - Time to `tools/list`: `32.64 ms` (IQR `4.43 ms`) → **`24.74 ms`** (IQR `4.89 ms`), **`1.32×` faster**.
  - Active call (`wait(0)`, 10 rounds): `33.86 ms → 25.55 ms`, private `7,204 → 6,196 KiB`.
- **Tests:** 237/237 Python 3.14 `OK`, `private-check: ok`.

### PR 7 — `fix/desktop-mcp-direct-screenshot` (`007f1d5`, `stick/root/usr/local/lib/t3os/capture_screen.py`, `stick/root/usr/local/lib/t3os/desktop_mcp.py`, `stick/desktop.sh`, `tests/test_desktop_mcp.py`)
- Directly continues `#182` (`c868558`) to the X11+libpng floor by capturing the root window via `libX11.so.6` (`XGetImage`) and streaming lossless 8-bit RGB PNG with `PNG_FILTER_SUB` + zlib level 1 via `libpng16.so.16` in an isolated subprocess (`python3 -IS capture_screen.py`), with automatic `os.execvp("import", ...)` fallback if `libX11`/`libpng16` or a 32-bit little-endian BGRX visual is unavailable.
- **Planted-bug verification (5/5 caught RED):** drop `png_set_bgr`, corrupt `PNG_FILLER_AFTER` to `0`, drop `red_mask` check, drop `bytes_per_line` check, drop `fallback()` on `OSError`.
- **Default-config benchmarks (AMD Ryzen 9 7900X3D, Linux 7.3.6, Python 3.14.10, `Xvfb -noreset 1440x900x24`, ImageMagick 7.1.2, 20 interleaved single-shot rounds + 6 interleaved 8-concurrent rounds vs `d40d76f`):**
  - Empty desktop (`desktop.png`): wall `62.46` (IQR `3.42`) → **`25.24 ms`** (IQR `2.71`, **2.47×**); CPU `87.59` → **`24.73 ms`** (**3.54× less CPU**); 8 concurrent `179.6` → **`43.9 ms`** (**4.10×**); PNG `42.9 → 44.4 KiB` (+3.4%); pixel diff `AE = 0`.
  - UI + graphics: wall `82.00` (IQR `2.22`) → **`44.52 ms`** (IQR `1.12`, **1.84×**); CPU `106.69` → **`43.93 ms`** (**2.43× less CPU**); 8 concurrent `204.4` → **`67.0 ms`** (**3.05×**); PNG `1,081.6 → 1,153.0 KiB` (+6.6%); pixel diff `AE = 0`.
  - Full-screen photo (`plasma:fractal`): wall `120.07` (IQR `6.67`) → **`70.90 ms`** (IQR `7.35`, **1.69×**); CPU `147.52` → **`68.88 ms`** (**2.14× less CPU**); 8 concurrent `262.2` → **`103.3 ms`** (**2.54×**); PNG `2,521.8 → 2,591.1 KiB` (+2.7%); pixel diff `AE = 0`.
- **Tests:** 239/239 Python 3.14 `OK`, ShellCheck 0.12.0 on `stick/desktop.sh` `0` warnings, `private-check: ok`.
- **Combined 3-PR series validation (`d40d76f` + `#183` + PR 6 + PR 7):** 0 conflicts (octopus merge), 242/242 Python 3.14 `OK`, 62 tests (`22` skipped) Python 3.9 `OK`, `private-check: ok`.

### Upstream PRs & Inline Walkthrough Videos (Wave 3)
- **PR #208 (`fix/desktop-mcp-lazy-imports`, `c14501e`):** `https://github.com/pingdotgg/t3os/pull/208`
  - CI: `CodeRabbit` (Minimal merge risk, 0 actionable comments), `PR Limits`, `PR Size` all ✓.
  - Film (`140.00 s`, 1920x1080 H.264 + 3x AAC + `mov_text`, `-gh.mp4` `8.64 MiB`): `/home/offlineartisan/Videos/rattlecage/pr-t3os-208-idle-memory/pr-t3os-208-idle-memory.mp4`
  - Inline GitHub video comment: `https://github.com/pingdotgg/t3os/pull/208#issuecomment-8109210855` (`https://github.com/user-attachments/assets/6d53a577-9d3c-43ca-b566-cc7190a76c38`)
- **PR #209 (`fix/desktop-mcp-direct-screenshot`, `007f1d5`):** `https://github.com/pingdotgg/t3os/pull/209`
  - CI: `CodeRabbit` (1 minor test suggestion), `PR Limits`, `PR Size` all ✓.
  - Film (`160.00 s`, 1920x1080 H.264 + 3x AAC + `mov_text`, `-gh.mp4` `8.63 MiB`): `/home/offlineartisan/Videos/rattlecage/pr-t3os-209-direct-screenshot/pr-t3os-209-direct-screenshot.mp4`
  - Inline GitHub video comment: `https://github.com/pingdotgg/t3os/pull/209#issuecomment-8109225361` (`https://github.com/user-attachments/assets/fb42b748-d4eb-42b4-983f-d16843077a6b`)
- Fork staging drafts `offlineartisan/t3os#4` and `#5` closed after byte-for-byte upstream diff verification.
