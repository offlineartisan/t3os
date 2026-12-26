#ifndef T3OS_RATTLE_H
#define T3OS_RATTLE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/*
 * NUL-delimited /proc/<pid>/environ token matching.
 * Preconditions:
 * - buf_ptr non-NULL when buf_len > 0; needle_ptr non-NULL.
 * - needle_len >= 1 and needle contains no NUL (0x00) byte.
 * Returns 1 if needle matches a NUL-delimited field of buf, else 0.
 */
uint32_t t3os_rattle_env_contains_base(const uint8_t *buf_ptr, size_t buf_len,
                                       const uint8_t *needle_ptr, size_t needle_len);
uint32_t t3os_rattle_env_contains_opt(const uint8_t *buf_ptr, size_t buf_len,
                                      const uint8_t *needle_ptr, size_t needle_len);

/*
 * Pre-order directory-forest tmp_pack_* aggregation (depth <= 4).
 * Preconditions:
 * - All input slices have length >= n; out_len >= 3 (out = [count, bytes, visited]).
 * - Total pack count and total bytes over depth <= 4 git nodes fit in uint64_t.
 * - For opt: for every i < n, i < sub_end[i] <= n, and if depth[i] in 1..=4 and
 *   is_git[i] != 0 then is_git[j] == 0 for all i < j < sub_end[i].
 */
void t3os_rattle_pack_scan_base(const uint8_t *depth_ptr, size_t depth_len,
                                const uint8_t *is_git_ptr, size_t is_git_len,
                                const uint64_t *pcnt_ptr, size_t pcnt_len,
                                const uint64_t *psz_ptr, size_t psz_len,
                                size_t n,
                                uint64_t *out_ptr, size_t out_len);

void t3os_rattle_pack_scan_opt(const uint8_t *depth_ptr, size_t depth_len,
                               const uint8_t *is_git_ptr, size_t is_git_len,
                               const uint64_t *pcnt_ptr, size_t pcnt_len,
                               const uint64_t *psz_ptr, size_t psz_len,
                               const size_t *sub_end_ptr, size_t sub_end_len,
                               size_t n,
                               uint64_t *out_ptr, size_t out_len);

void t3os_rattle_pack_scan_depth4_opt(const uint8_t *depth_ptr, size_t depth_len,
                                      const uint8_t *is_git_ptr, size_t is_git_len,
                                      const uint64_t *pcnt_ptr, size_t pcnt_len,
                                      const uint64_t *psz_ptr, size_t psz_len,
                                      size_t n,
                                      uint64_t *out_ptr, size_t out_len);

#ifdef __cplusplus
}
#endif

#endif /* T3OS_RATTLE_H */
