# Timing-option diagrams (RV32 HDS Section 8.4)

| File | Figure | Content |
|---|---|---|
| `overview.svg` | 8.4-A | where each `PARA_TIMING_PIPE` item and each `PARA_TIMING_G2` to `G7` and `G12` option acts |
| `s4_pmp.svg` | 8.4-B | S4: PMP NAPOT mask and base precomputed on the `pmpaddr` write |
| `dir_stages.svg` | 8.4-C | S3, G3, S8: sharer-directory request stages and delayed PLRU write |
| `g2_aes.svg` | 8.4-D | G2: registered result of the scalar crypto unit and the issue handshake |
| `g4_mul.svg` | 8.4-E | G4: two-stage multiplier with four 17 x 17 products |
| `g5_sbox.svg` | 8.4-F | G5: table S-box compared with the bitsliced circuit |
| `s_misc.svg` | 8.4-G | S2, S5, S7, S11 |
| `g6_vbmatch.svg` | 8.4-H | G6: registered victim-line match matrix in the coherence fabric |
| `g7_llc_r.svg` | 8.4-I | G7: fall-through register on the LLC read-data channel |
| `g12a_forwarding.svg` | 8.4-J | G12a: write-back forwarding before and after (one AND-OR level) |
| `g12b_scoreboard.svg` | 8.4-K | G12b: scoreboard entry write enables before and after |
| `g12c_silencing.svg` | 8.4-L | G12c: operand silencing of the one-cycle units before and after |
| `g10_instret.svg` | 8.4-M | G10: retired-instruction counter with a registered increment, before and after |
| `g11d_path.svg` | 8.4-N | G11d: data access path before and after (PMP decision in clock 1) |
| `g11d_fill.svg` | 8.4-O | G11d: page summary unit, exact check, page cache and flush |
| `g11d_timing.svg` | 8.4-P | G11d: clock-by-clock behaviour of a load (hit, misses, DTLB refill) |
| `g11f_path.svg` | 8.4-Q | G11f: fetch path before and after (X decision from cached summaries) |
| `g11f_levels.svg` | 8.4-R | G11f: fetch lookup levels and the shared summary unit |
| `g11f_timing.svg` | 8.4-S | G11f: clock-by-clock behaviour of a fetch (hit, misses, ITLB refill) |
| `g14a_dir_read.svg` | 8.4-T | G14a: directory array read address and read-stage enable, before and after |
| `g17_sb_result.svg` | 8.4-U | G17: scoreboard write-back result register and result view, before and after |
| `g18_lsu_dtlb.svg` | 8.4-V | G18: LSU address and sum-addressed DTLB lookup, before and after |
| `g19_regfile.svg` | 8.4-W | G19: register-file write register and read view, before and after |
| `c23_b1_amo_column.svg` | main HDS 14-10 | C.23 B1/F1: stage-0 AMO/LR data read during a stage-1 store write |
| `c23_b2_lrsc_hold.svg` | main HDS 14-11 | C.23 B2/F2: LR/SC against a writer, LR hold and backoff |
| `c23_b3_llc_pop.svg` | main HDS 14-12 | C.23 B3/F3: LLC tag-store ring pop and hit hand-off |
| `c23_b6_victim_probe.svg` | main HDS 14-13 | C.23 B6/F8: probe of a victim placeholder way |
| `c23_f7_atomic_hold.svg` | main HDS 14-14 | C.23 B7/F7: atomic probe hold while parked behind other misses |
| `g24_ptw_pmp.svg` | 8.4-X | G24: walker PMP check with the cached NAPOT mask, registered result and replay, before and after |
| `g25_napot.svg` | 8.4-Y | G25: NAPOT cache input from pmpaddr_q and its stale clock, before and after |
| `bug003_exc_priority.svg` | 14-1 | BUG-003 (DEC-110): exception class and priority of data accesses, before and after |
| `g15_hpdcache.svg` | 8.4-Z | G15: HPDcache victim lock match and late flush acknowledge, before and after |
| `g16_fdiv.svg` | 8.4-AA | G16: FP32 divide/square-root unit, C910 radix-16 and E906 radix-4 |
| `g20_counters.svg` | 8.4-AB | G20: split counter with an exact view, event register before the selector, PMU source register at the source |
| `g21_ptw_loop.svg` | 8.4-AC | G21: `ptw_pptr_q` loop through the walker's PMP check, cut by G24 |
| `g23_llc.svg` | 8.4-AD | G23/G23R: LLC tag-store look-ahead blocking, register stages on refill->merge, miss path, AW/AR and LLC R |
| `g8b_probe.svg` | 8.4-AE | G8b: probe admission flag, busy from registered terms, stage 0 blocked in the admission clock |
| `bug001b_fxarb.svg` | REF-001 Figure 14-9 | BUG-001b: HPDcache fixed arbiter grant of a withdrawn request, before and after (DEC-049) |
| `bug002_hpd_flush_refill.svg` | REF-001 Figure 14-8 | BUG-002: HPDcache flush allocation and refill grant in the same clock, before and after (DEC-048) |

The SVG files are generated: edit `gen_figures.py` and run `python gen_figures.py` in this folder. Hatched blocks marked REG are the registers an option adds.
