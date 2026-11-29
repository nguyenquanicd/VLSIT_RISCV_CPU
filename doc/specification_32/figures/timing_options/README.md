# Timing-option diagrams (RV32 HDS Section 8.4)

| File | Figure | Content |
|---|---|---|
| `overview.svg` | 8.4-A | where each `PARA_TIMING_PIPE` item and each `PARA_TIMING_G2` to `G5` option acts |
| `s4_pmp.svg` | 8.4-B | S4: PMP NAPOT mask and base precomputed on the `pmpaddr` write |
| `dir_stages.svg` | 8.4-C | S3, G3, S8: sharer-directory request stages and delayed PLRU write |
| `g2_aes.svg` | 8.4-D | G2: registered result of the scalar crypto unit and the issue handshake |
| `g4_mul.svg` | 8.4-E | G4: two-stage multiplier with four 17 x 17 products |
| `g5_sbox.svg` | 8.4-F | G5: table S-box compared with the bitsliced circuit |
| `s_misc.svg` | 8.4-G | S2, S5, S7, S11 |

The SVG files are generated: edit `gen_figures.py` and run `python gen_figures.py` in this folder. Hatched blocks marked REG are the registers an option adds.
