# BUG-006 fix plan - forward reference in the coherence_fix copies of hpdcache_ctrl.sv

Decision: Fix RTL (project owner, chat, 2026-12-23). Author: AI agent. Plan for engineer approval (R-009).

## Root cause and change

`st2_flush_alloc_nline_q` is read before its declaration (IEEE 1800-2023 6.5). Same pattern and same change as BUG-002 row 5: move one line, no logic change.

| # | File | First use | Declaration | Change |
|---|---|---|---|---|
| 1 | `rtl/coherence_fix/hpdcache/hpdcache_ctrl.sv` | 393 | 404 | move the declaration to before line 381 |
| 2 | `rtl/coherence_fix/pre_merge/hpdcache/hpdcache_ctrl.sv` | 389 | 400 | move the declaration to before line 377 |
| 3 | `rtl/coherence_fix/pre_merge/pre_merge_sha256.txt` | | | update line 2 (hpdcache_ctrl.sv), required by row 2 |
| 4 | `rtl/coherence_fix/README.md` | | | state that the snapshot differs from the original by this one moved line, with the original hash 4589e227... |

## Side effects

- Rows 2-4 change a hash-recorded snapshot of the RTL before the deadlock fixes. The deadlock behaviour is kept, but the file is no longer byte-identical to the original; the original stays in Git history and its hash stays in `original_sha256.txt`.
- The two flows still do not elaborate after this change: three PINNOTFOUND errors (BUG-007).

## Verification (one testcase, two configurations)

`elab_strict` cf_fix and cf_pre: USEBEFOREDECL 1 -> 0. The strict exit code stays 1 because of BUG-007, so a full fail-before/pass-after pair needs BUG-007 resolved first. BUG-006 therefore cannot be closed by this change alone (R-014, R-017).
Trial on copies outside the repository: USEBEFOREDECL 1 -> 0 in both flows, no new error.
