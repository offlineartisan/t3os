# Target Sheet — `pingdotgg/t3os`

## 1. Repository & upstream policy

- **Upstream URL:** `https://github.com/pingdotgg/t3os`
- **Fork URL:** `https://github.com/offlineartisan/t3os`
- **Base commit:** `808d72338a3f6459b57f8f6be5b9ac6f38ce233f` (`v0.0.6`, `main`)
- **License (root and all touched files):** MIT (`LICENSE`, Copyright (c) 2026 T3 Tools Inc.). No copyleft files in target scope (`bin/t3os-doctor`, `stick/root/usr/local/bin/t3os-space`, `stick/install-linux-user.sh`, `tests/*`). `rattle-opt` may be published on the fork.
- **PR base branch:** `main`
- **PR title convention:** Conventional commit in plain language, e.g. `fix(doctor): ...`, `fix(desktop): ...`, `fix(stick): ...`.
- **PR template:** `.github/pull_request_template.md` (`## Problem`, `## Change`, `## Verification`, ending with model and harness).
- **AI & model policy (quoted from `CONTRIBUTING.md` -> `pingdotgg/t3code/CONTRIBUTING.md#models`):**
  > "We close PRs when the author says that a Gemini model or Muse Wonder wrote any of the code. Gemini 4 Neon and Muse Wonder Full are accepted. We use only the model the PR names."
  - Current model is **Gemini 4 Neon** (accepted). Always include full AI disclosure and exact model/harness name.
- **Contribution rules (`CONTRIBUTING.md`):**
  - "A PR must fix a bug. A crash, a regression, a real performance problem, and wrong docs are bugs. A change to how t3os behaves is a feature, even when the PR calls it a fix."
  - "One problem per PR."
  - "3 open PRs per person. You can have 3 open PRs. A fourth is closed when you open it."
  - "A small fix for an obvious bug needs no issue. For a larger fix, link the issue that shows the bug."
  - "The system on the PC: Agents install the newest release as root on people's PCs. So a change to the system there is Theo's call: `stick/root`, the installer, storage, the firewall, SSH, `sudo` and updates. It also needs proof from a real PC, or from a VM with `tests/vm-install.sh`. Say which one, what you ran, and what you saw. If you could not run it, say so."
  - "Do not raise the number in `VERSION`."
- **Required local checks (`AGENTS.md`, `.github/workflows/ci.yml`):**
  - `python3 -m unittest discover tests` (Python 3.14 and Python 3.9 for `bin/t3os-doctor` / `stick/root/usr/local/bin/t3os` / `tests/test_doctor.py` / `tests/test_installer.py`)
  - `git grep -lIE '^(#!.*\b(ba|da)?sh\b|# shellcheck shell=)' -- . ':!research' | xargs shellcheck --severity=warning --exclude=SC2010`
  - `tests/private-check.sh`
- **Coding conventions:**
  - Python standard library only (zero third-party dependencies).
  - `bin/t3os-doctor` and `stick/root/usr/local/bin/t3os` must remain Python 3.9 compatible (Apple macOS `/usr/bin/python3`).
  - `stick/root/usr/local/bin/t3os-space` runs on the installed Ubuntu 26.04 box (Python 3.10+/3.14).
  - Plain, direct English comments and commit/PR prose.
- **Work in flight (open PRs as of 2026-12-26):**
  - `bin/t3os-doctor`: `#116` (`jobs_orphans`), `#122` (`screen_desktop_mcp`), `#123` (`Box.__init__` / Claude settings), `#127` (`limits_git_tmp_packs` `FileNotFoundError` on `pack.stat()`), `#147` (`boot_clock`), `#148` (`lxc`).
    - Our PR 1 optimizes `limits_git_tmp_packs` directory traversal (pruning `.git` working trees + BFS `os.scandir` + cross-root deadline check); does not duplicate `#127` and notes `#127` explicitly.
  - `stick/root/usr/local/bin/t3os-space`: `#113` (`in_space` `ExitType=cgroup`), `#138`/`#139` (`hold` subcommand), `#142` (`Spaces.free` slot ordering).
    - Our PR 2 touches `on_display()` (lines 156–204) only — completely disjoint from `#113`, `#138`, `#139`, `#142`.
  - `stick/install-linux-user.sh`: **0 open PRs**! Open Issue `#79` (`First boot reports ready after the Playwright Chromium download fails`) has no PR.
    - Our PR 3 fixes Issue `#79` in `stick/install-linux-user.sh` + `tests/test_installer.py`.

## 2. Intended execution environments & build matrix

| Target / Environment | Runtime | OS / Arch | Compatibility Requirements | Verification Method |
|---|---|---|---|---|
| Setup host (macOS) | Apple `/usr/bin/python3` (Python 3.9), Bash 3.2 | macOS arm64 / x86-64 | `bin/t3os-doctor`, `stick/*.sh` must work on Python 3.9 & Bash 3.2 | **Run** Python 3.9 (`uv run --python 3.9`) on Linux x86-64; macOS host **not tested** |
| Setup host (Linux) | Python 3.10–3.14, Bash 5 | Linux x86-64 | `bin/t3os-doctor`, `stick/*.sh` | **Run** natively on x86-64 Linux (Python 3.14.10 & 3.9.25) |
| Installed t3os PC | Ubuntu 26.04, Python 3.14, Bash 5, systemd | x86-64 Linux | `stick/root/usr/local/bin/t3os-space`, `stick/install-linux-user.sh`, `bin/t3os-doctor` | **Run** natively on x86-64 Linux (`/proc`, real processes, real `~/code`, unit tests, Issue #79 reproducer); full `tests/vm-install.sh` / real PC **not tested** |
| Rattle proof host (`rattle_opt/` only) | Rattle + AnTT + Bazel 9.3.1 | x86-64 Linux (AVX2) | `#![total]`, `proved = True`, `0` axioms | **Run** via `bazel test` + `libt3os_rattle.so` direct Python `ctypes` FFI parity |

## 3. Configuration options

- `bin/t3os-doctor`: `--json`, `--share`, `--probe`, `CODE_ROOTS = ("code", "Code", "src", "projects", "work", "Developer")`, 10-second `deadline`, size thresholds `< 1e9` (`OK`), `>= 1e9` (`WARN`), `> 50e9` (`FAIL`).
- `stick/root/usr/local/bin/t3os-space`: `on_display(n, key="", kept=False)` — handles `DISPLAY=:10N` and `DISPLAY=:10N.0`, `CLAUDE_CODE_SESSION_ID=<key>`, `CODEX_THREAD_ID=<key>`, `AGENTS = {"claude", "codex"}`, `TMUX = "tmux: server"`, `timeout`, slice exclusion `/t3os-space-N.slice/`.
- `stick/install-linux-user.sh`: `set -uo pipefail`, x86_64 Linux check, `NODE_OPTIONS` IPv4 preload for Playwright Chromium, verification summary exit code (`0` all present, `1` any missing).

## 4. Shipped-build impact truth table

| Target File | Executed By | Notes |
|---|---|---|
| `bin/t3os-doctor` | Every `t3os-doctor` / `t3os doctor` run (local & SSH) | `limits.git-tmp-packs` runs unconditionally in `probe()` on Linux and macOS |
| `stick/root/usr/local/bin/t3os-space` | Every `t3os-spaced` `create()` (`taken()`) and `destroy()` (`sweep()`), and daemon startup recovery | `on_display()` runs on every slot probe and every 100 ms during sweep |
| `stick/install-linux-user.sh` | Every first boot (`t3os-firstboot` `tools()`) | Exit code controls `try_tool_install` retry and final `ready` vs `dev tools incomplete` status |

## 5. Numerical & behavioral contract

- **Regime A (Exact discrete equivalence):**
  1. `limits_git_tmp_packs`: Exact `(count, total_bytes)` match against unpruned depth-4 traversal over every non-nested repository forest (where `.git` repositories do not contain nested `.git` directories). Explicitly documents nested `.git` clones inside an outer `.git` working tree as out of scope of pruning.
  2. `on_display` NUL-delimited env matching (`_has_env`): Exact boolean equivalence `0` mismatches against `entry in raw.split(b"\0")` for every non-empty `entry` containing no NUL byte and every raw byte buffer `raw`.
  3. `install-linux-user.sh` (#79): Exit code `1` and `MISS playwright-chromium` whenever `npx -y playwright@latest install --no-remove chromium` exits non-zero, triggering retry in `t3os-firstboot` and `dev tools incomplete` when retries fail; exit code `0` when all tools and Playwright Chromium succeed.

## 6. Stack frame budget

Not applicable to upstream Python/Bash scripts (no C/C++ translation units in `pingdotgg/t3os`). Rattle proof kernels under `rattle_opt/` use fixed scalar locals / zero heap allocation on the hot scan paths.

## 7. Role of Rattle on each target

- **x86-64 Linux (`rattle_opt/` on fork branch `rattle-opt`):** Proved `#![total]` 0-axiom Rattle models (`t3os_base`, `t3os_opt`, `libt3os_rattle.so`) with direct Python `ctypes` FFI parity checking against the Python implementations for PR 1 (`.git`-pruned tree aggregation equivalence) and PR 2 (zero-copy NUL-delimited token matching equivalence).
- **Upstream `pingdotgg/t3os` PR branches:** Clean idiomatic Python stdlib & Bash only; zero Rattle files, headers, or Bazel metadata. PR 3 (Bash exit-code fix for Issue #79) has no Rattle proof and explicitly states `no Rattle proof covers this change`.
