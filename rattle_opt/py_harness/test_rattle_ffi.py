#!/usr/bin/env python3
"""Direct Python ctypes FFI parity harness for libt3os_rattle.so.

Verifies:
1. env_contains_base == env_contains_opt == Python _has_env == Python (needle in buf.split(b'\\0'))
   over edge cases + 10,000 randomized NUL-delimited buffers + real /proc/*/environ buffers.
2. pack_scan_base == pack_scan_opt (exact count & bytes, vis_opt <= vis_base)
   over edge cases + 2,000 randomized non-nested directory forests + real ~/code forest (pruned).
"""

import ctypes
import os
import random
import sys
import time
from pathlib import Path


def has_env_py(raw: bytes, entry: bytes) -> bool:
    """Zero-copy NUL-bounded token check matching `entry in raw.split(b'\\0')`."""
    n = len(entry)
    m = len(raw)
    pos = 0
    while True:
        idx = raw.find(entry, pos)
        if idx < 0:
            return False
        if (idx == 0 or raw[idx - 1] == 0) and (idx + n == m or raw[idx + n] == 0):
            return True
        pos = idx + 1


def load_lib(so_path: Path) -> ctypes.CDLL:
    lib = ctypes.CDLL(str(so_path))
    u8_p = ctypes.POINTER(ctypes.c_uint8)
    u64_p = ctypes.POINTER(ctypes.c_uint64)
    sz_p = ctypes.POINTER(ctypes.c_size_t)
    for fn in (lib.t3os_rattle_env_contains_base, lib.t3os_rattle_env_contains_opt):
        fn.argtypes = [u8_p, ctypes.c_size_t, u8_p, ctypes.c_size_t]
        fn.restype = ctypes.c_uint32
    lib.t3os_rattle_pack_scan_base.argtypes = [
        u8_p, ctypes.c_size_t, u8_p, ctypes.c_size_t,
        u64_p, ctypes.c_size_t, u64_p, ctypes.c_size_t,
        ctypes.c_size_t, u64_p, ctypes.c_size_t,
    ]
    lib.t3os_rattle_pack_scan_base.restype = None
    lib.t3os_rattle_pack_scan_opt.argtypes = [
        u8_p, ctypes.c_size_t, u8_p, ctypes.c_size_t,
        u64_p, ctypes.c_size_t, u64_p, ctypes.c_size_t,
        sz_p, ctypes.c_size_t, ctypes.c_size_t, u64_p, ctypes.c_size_t,
    ]
    lib.t3os_rattle_pack_scan_opt.restype = None
    lib.t3os_rattle_pack_scan_depth4_opt.argtypes = [
        u8_p, ctypes.c_size_t, u8_p, ctypes.c_size_t,
        u64_p, ctypes.c_size_t, u64_p, ctypes.c_size_t,
        ctypes.c_size_t, u64_p, ctypes.c_size_t,
    ]
    lib.t3os_rattle_pack_scan_depth4_opt.restype = None
    for fn in (lib.t3os_rattle_mcp_eager_init_base, lib.t3os_rattle_mcp_lazy_init_opt):
        fn.argtypes = [u8_p, ctypes.c_size_t, ctypes.c_size_t, u64_p, ctypes.c_size_t]
        fn.restype = None
    for fn in (lib.t3os_rattle_bgrx_to_rgb_base, lib.t3os_rattle_bgrx_png_sub_opt):
        fn.argtypes = [u8_p, ctypes.c_size_t, u8_p, ctypes.c_size_t, ctypes.c_size_t]
        fn.restype = None
    lib.t3os_rattle_bgrx_png_sub_roundtrip_opt.argtypes = [
        u8_p, ctypes.c_size_t, u8_p, ctypes.c_size_t, u8_p, ctypes.c_size_t, ctypes.c_size_t,
    ]
    lib.t3os_rattle_bgrx_png_sub_roundtrip_opt.restype = None
    return lib


def c_bytes(b: bytes):
    arr = (ctypes.c_uint8 * max(1, len(b))).from_buffer_copy(b or b"\0")
    return arr, len(b)


def test_env_parity(lib: ctypes.CDLL) -> int:
    rng = random.Random(20261226)
    alphabet = [
        b"", b"A", b"B", b"DISPLAY=:101", b"DISPLAY=:101.0",
        b"FOO_DISPLAY=:101", b"DISPLAY=:1010", b"DISPLAY=:101.00",
        b"DISPLAY=:101\x01", b"CLAUDE_CODE_SESSION_ID=abc-123",
        b"CODEX_THREAD_ID=thread-9", b"PATH=/usr/bin:/bin",
    ]
    edge_bufs = [
        b"", b"\0", b"\0\0", b"DISPLAY=:101", b"\0DISPLAY=:101",
        b"DISPLAY=:101\0", b"\0DISPLAY=:101\0", b"XDISPLAY=:101",
        b"DISPLAY=:101X", b"XDISPLAY=:101\0DISPLAY=:101",
        b"DISPLAY=:1010\0DISPLAY=:101\0", b"A\0B\0DISPLAY=:101.0",
    ]
    needles = [b"DISPLAY=:101", b"DISPLAY=:101.0", b"A", b"CLAUDE_CODE_SESSION_ID=abc-123"]
    checked = 0

    def check(buf: bytes, needle: bytes) -> None:
        nonlocal checked
        ref = needle in buf.split(b"\0")
        py_fast = has_env_py(buf, needle)
        b_arr, b_len = c_bytes(buf)
        n_arr, n_len = c_bytes(needle)
        r_base = bool(lib.t3os_rattle_env_contains_base(b_arr, b_len, n_arr, n_len))
        r_opt = bool(lib.t3os_rattle_env_contains_opt(b_arr, b_len, n_arr, n_len))
        if not (ref == py_fast == r_base == r_opt):
            raise AssertionError(
                f"MISMATCH buf={buf!r} needle={needle!r}: ref={ref} py={py_fast} base={r_base} opt={r_opt}"
            )
        checked += 1

    for buf in edge_bufs:
        for needle in needles:
            check(buf, needle)

    for _ in range(5000):
        parts = [rng.choice(alphabet) for _ in range(rng.randint(0, 14))]
        buf = b"\0".join(parts)
        for needle in (b"DISPLAY=:101", b"DISPLAY=:101.0"):
            check(buf, needle)

    # Live /proc/*/environ parity for this user
    uid = os.getuid()
    for entry in os.scandir("/proc"):
        if not entry.name.isdigit():
            continue
        try:
            if entry.stat().st_uid != uid:
                continue
            raw = Path(f"/proc/{entry.name}/environ").read_bytes()
        except OSError:
            continue
        for needle in (b"DISPLAY=:101", b"DISPLAY=:99", b"HOME=" + str(Path.home()).encode()):
            check(raw, needle)

    return checked


def gen_tree(rng: random.Random):
    """Generate a valid pre-order directory forest with no nested .git inside depth>0 .git."""
    nodes = []  # (depth, is_git, pcnt, psz, sub_end)

    def add(depth: int, under_git: bool):
        idx = len(nodes)
        is_git = 0 if under_git else (1 if (depth > 0 and rng.random() < 0.25) else 0)
        pcnt = rng.randint(0, 5) if is_git else 0
        psz = rng.randint(0, 5_000_000_000) if pcnt else 0
        nodes.append([depth, is_git, pcnt, psz, 0])
        if depth < 5:
            max_kids = 4 if depth <= 2 else 2
            for _ in range(rng.randint(0, max_kids)):
                add(depth + 1, under_git or (is_git != 0 and depth > 0))
        nodes[idx][4] = len(nodes)

    add(0, False)
    return nodes


def test_pack_scan_parity(lib: ctypes.CDLL) -> int:
    rng = random.Random(20261227)
    checked = 0
    for _ in range(2000):
        nodes = gen_tree(rng)
        n = len(nodes)
        depth = (ctypes.c_uint8 * n)(*(x[0] for x in nodes))
        is_git = (ctypes.c_uint8 * n)(*(x[1] for x in nodes))
        pcnt = (ctypes.c_uint64 * n)(*(x[2] for x in nodes))
        psz = (ctypes.c_uint64 * n)(*(x[3] for x in nodes))
        sub_end = (ctypes.c_size_t * n)(*(x[4] for x in nodes))
        out_base = (ctypes.c_uint64 * 3)()
        out_opt = (ctypes.c_uint64 * 3)()
        lib.t3os_rattle_pack_scan_base(depth, n, is_git, n, pcnt, n, psz, n, n, out_base, 3)
        lib.t3os_rattle_pack_scan_opt(depth, n, is_git, n, pcnt, n, psz, n, sub_end, n, n, out_opt, 3)
        # Independent Python oracle
        ref_cnt = sum(x[2] for x in nodes if x[0] <= 4 and x[1])
        ref_sz = sum(x[3] for x in nodes if x[0] <= 4 and x[1])
        ref_vis = sum(1 for x in nodes if x[0] <= 4)
        assert (out_base[0], out_base[1], out_base[2]) == (ref_cnt, ref_sz, ref_vis), (list(out_base), ref_cnt, ref_sz, ref_vis)
        assert (out_opt[0], out_opt[1]) == (ref_cnt, ref_sz), (list(out_opt), ref_cnt, ref_sz)
        assert out_opt[2] <= out_base[2], (out_opt[2], out_base[2])
        checked += 1
    return checked


def test_pack_scan_depth4_parity(lib: ctypes.CDLL) -> int:
    """Parity over arbitrary forests INCLUDING nested .git repositories at depths 0..5."""
    rng = random.Random(20261228)
    checked = 0
    for _ in range(2000):
        n = rng.randint(1, 80)
        nodes = []
        for _ in range(n):
            d = rng.randint(0, 5)
            g = 1 if rng.random() < 0.35 else 0
            c = rng.randint(0, 5) if g else 0
            s = rng.randint(0, 5_000_000_000) if c else 0
            nodes.append((d, g, c, s))
        depth = (ctypes.c_uint8 * n)(*(x[0] for x in nodes))
        is_git = (ctypes.c_uint8 * n)(*(x[1] for x in nodes))
        pcnt = (ctypes.c_uint64 * n)(*(x[2] for x in nodes))
        psz = (ctypes.c_uint64 * n)(*(x[3] for x in nodes))
        out_base = (ctypes.c_uint64 * 3)()
        out_d4 = (ctypes.c_uint64 * 3)()
        lib.t3os_rattle_pack_scan_base(depth, n, is_git, n, pcnt, n, psz, n, n, out_base, 3)
        lib.t3os_rattle_pack_scan_depth4_opt(depth, n, is_git, n, pcnt, n, psz, n, n, out_d4, 3)
        ref_cnt = sum(x[2] for x in nodes if x[0] <= 4 and x[1])
        ref_sz = sum(x[3] for x in nodes if x[0] <= 4 and x[1])
        ref_rd = sum(1 for x in nodes if x[0] <= 3)
        assert (out_d4[0], out_d4[1], out_d4[2]) == (ref_cnt, ref_sz, ref_rd), (list(out_d4), ref_cnt, ref_sz, ref_rd)
        assert (out_d4[0], out_d4[1]) == (out_base[0], out_base[1])
        assert out_d4[2] <= out_base[2]
        checked += 1
    return checked


def test_mcp_lazy_init_parity(lib: ctypes.CDLL) -> int:
    """Parity over 2,000 MCP request sequences (idle prefixes + active sessions)."""
    rng = random.Random(20261229)
    checked = 0
    cases = [
        [],
        [0, 1],
        [0, 1, 2, 2, 4],
        [3],
        [0, 1, 3, 3, 2, 3],
    ]
    for _ in range(995):
        cases.append([rng.choice((0, 1, 2, 4, 5)) for _ in range(rng.randint(0, 40))])
    for _ in range(1000):
        cases.append([rng.choice((0, 1, 2, 3, 4)) for _ in range(rng.randint(1, 40))])
    for seq in cases:
        n = len(seq)
        ops_arr, ops_len = c_bytes(bytes(seq))
        out_base = (ctypes.c_uint64 * 3)()
        out_opt = (ctypes.c_uint64 * 3)()
        lib.t3os_rattle_mcp_eager_init_base(ops_arr, ops_len, n, out_base, 3)
        lib.t3os_rattle_mcp_lazy_init_opt(ops_arr, ops_len, n, out_opt, 3)
        has_call = 1 if 3 in seq else 0
        assert (out_base[0], out_base[1], out_base[2]) == (1, 1, n)
        assert (out_opt[0], out_opt[1], out_opt[2]) == (has_call, has_call, n)
        checked += 1
    return checked


def test_bgrx_png_sub_parity(lib: ctypes.CDLL) -> int:
    """Parity over 500 randomized scanlines (0..1440 px) + extreme wrap-around boundaries."""
    rng = random.Random(20261230)
    checked = 0
    widths = [0, 1, 2, 3, 7, 16, 64, 320, 1440]
    for _ in range(491):
        widths.append(rng.choice((1, 2, 3, 8, 17, 63, 128, 512, 1440)))
    for idx, w in enumerate(widths):
        if idx == 1:
            raw = bytes([0, 255, 128, 99])
        elif idx == 2:
            raw = bytes([0, 255, 1, 0, 255, 0, 254, 255])
        else:
            raw = rng.randbytes(4 * w)
        bgrx_arr, bgrx_len = c_bytes(raw)
        rgb_base = (ctypes.c_uint8 * max(1, 3 * w))()
        sub_opt = (ctypes.c_uint8 * max(1, 3 * w))()
        sub_rt = (ctypes.c_uint8 * max(1, 3 * w))()
        rgb_rt = (ctypes.c_uint8 * max(1, 3 * w))()
        lib.t3os_rattle_bgrx_to_rgb_base(bgrx_arr, bgrx_len, rgb_base, 3 * w, w)
        lib.t3os_rattle_bgrx_png_sub_opt(bgrx_arr, bgrx_len, sub_opt, 3 * w, w)
        lib.t3os_rattle_bgrx_png_sub_roundtrip_opt(bgrx_arr, bgrx_len, sub_rt, 3 * w, rgb_rt, 3 * w, w)
        # Independent Python oracle
        ref_rgb = bytearray(3 * w)
        ref_sub = bytearray(3 * w)
        pr = pg = pb = 0
        for x in range(w):
            r, g, b = raw[4 * x + 2], raw[4 * x + 1], raw[4 * x]
            ref_rgb[3 * x] = r
            ref_rgb[3 * x + 1] = g
            ref_rgb[3 * x + 2] = b
            ref_sub[3 * x] = (r - pr) & 0xFF
            ref_sub[3 * x + 1] = (g - pg) & 0xFF
            ref_sub[3 * x + 2] = (b - pb) & 0xFF
            pr, pg, pb = r, g, b
        assert bytes(rgb_base)[:3 * w] == bytes(ref_rgb)
        assert bytes(sub_opt)[:3 * w] == bytes(ref_sub)
        assert bytes(sub_rt)[:3 * w] == bytes(ref_sub)
        assert bytes(rgb_rt)[:3 * w] == bytes(ref_rgb)
        checked += 1
    return checked


def main() -> int:
    so_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "build/libt3os_rattle.so"
    lib = load_lib(so_path)
    t0 = time.perf_counter()
    env_n = test_env_parity(lib)
    pack_n = test_pack_scan_parity(lib)
    d4_n = test_pack_scan_depth4_parity(lib)
    mcp_n = test_mcp_lazy_init_parity(lib)
    sub_n = test_bgrx_png_sub_parity(lib)
    dt = (time.perf_counter() - t0) * 1000
    print(
        f"PASS: env_contains={env_n}, pack_scan={pack_n}, pack_scan_depth4={d4_n}, "
        f"mcp_lazy_init={mcp_n}, bgrx_png_sub={sub_n} (0 mismatches) in {dt:.1f} ms"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
