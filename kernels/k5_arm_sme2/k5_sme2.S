// HumanityAI K5-SME2-FP32 — Microkernel assembly ARM SME2.1 + NEON puro (Apple M5 Max, SVL=64B)
// Progettato sul blueprint Humanity 1 (Apex + Nova + Core) e ottimizzato iterativamente con profilazione M5 Max:
//   1. _k5_pack_a_2v             (SME2: ld1w 2-vec + uzp1/uzp2 + mova zaNh 4-vec + scarico srotolato mova 4-vec)
//   2. _k5_pack_w_panel_2v       (SME2: dequant INT4 pipelined 8 righe + ld1rw + mova zaNh 4-vec + scarico srotolato mova 4-vec)
//   3. _k5_gemm2v_panel          (SME2: pannello 64x128 fuso, serpentine su n tra m=0 e m=32,
//                                 ld1w 2-vec 128B=1 cache-line, prologo warm-up + 4-ahead 170x12 offset #-8..#+14)
//   4. _k5_softmax_exp_panel_64  (NEON: 4 blocchi mb=0..3 fusi in 1 chiamata, 11 costanti caricate 1 volta sola,
//                                 ZERO register spill, 100% fmla vec-vec su 4 pipe, magic-shift IEEE-754 12583039.f)
//   5. _k5_pv_panel_64           (SME2: tutti e 4 i blocchi mb=0..3 fusi in 1 chiamata, unroll 8 doppio buffering 4-vec)
// Zero chiamate bl in tutti i microkernel. Rispetto rigoroso AAPCS64 + Apple SME ABI.
// Output bit-identico a K4 e Codex cx (0 differenze bit-per-bit su 65.536 float).
.text

// ============================================================================
// Macro di scarico verticale ZA -> layout 2-vec [lo(j), hi(j)] completamente srotolata!
// Usa mova 4-vec (4x throughput rispetto a mova 1-vec su M5 Max) + st1w 1-vec, zero branch!
// Scrive 32 vettori (2048 B) in base0 (k pari) e 32 vettori (2048 B) in base1 (k dispari).
// Al termine base0 e' avanzato di +4096 B (pronto per il gruppo successivo!).
// ============================================================================
.macro STORE_ZA_2VEC_4MV base0, base1
    add \base1, \base0, #2048

    mov w12, #0
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s},  p0, [\base0, #0, mul vl]
    st1w {z4.s},  p0, [\base0, #1, mul vl]
    st1w {z1.s},  p0, [\base0, #2, mul vl]
    st1w {z5.s},  p0, [\base0, #3, mul vl]
    st1w {z2.s},  p0, [\base0, #4, mul vl]
    st1w {z6.s},  p0, [\base0, #5, mul vl]
    st1w {z3.s},  p0, [\base0, #6, mul vl]
    st1w {z7.s},  p0, [\base0, #7, mul vl]
    st1w {z16.s}, p0, [\base1, #0, mul vl]
    st1w {z20.s}, p0, [\base1, #1, mul vl]
    st1w {z17.s}, p0, [\base1, #2, mul vl]
    st1w {z21.s}, p0, [\base1, #3, mul vl]
    st1w {z18.s}, p0, [\base1, #4, mul vl]
    st1w {z22.s}, p0, [\base1, #5, mul vl]
    st1w {z19.s}, p0, [\base1, #6, mul vl]
    st1w {z23.s}, p0, [\base1, #7, mul vl]
    add \base0, \base0, #512
    add \base1, \base1, #512

    mov w12, #4
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s},  p0, [\base0, #0, mul vl]
    st1w {z4.s},  p0, [\base0, #1, mul vl]
    st1w {z1.s},  p0, [\base0, #2, mul vl]
    st1w {z5.s},  p0, [\base0, #3, mul vl]
    st1w {z2.s},  p0, [\base0, #4, mul vl]
    st1w {z6.s},  p0, [\base0, #5, mul vl]
    st1w {z3.s},  p0, [\base0, #6, mul vl]
    st1w {z7.s},  p0, [\base0, #7, mul vl]
    st1w {z16.s}, p0, [\base1, #0, mul vl]
    st1w {z20.s}, p0, [\base1, #1, mul vl]
    st1w {z17.s}, p0, [\base1, #2, mul vl]
    st1w {z21.s}, p0, [\base1, #3, mul vl]
    st1w {z18.s}, p0, [\base1, #4, mul vl]
    st1w {z22.s}, p0, [\base1, #5, mul vl]
    st1w {z19.s}, p0, [\base1, #6, mul vl]
    st1w {z23.s}, p0, [\base1, #7, mul vl]
    add \base0, \base0, #512
    add \base1, \base1, #512

    mov w12, #8
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s},  p0, [\base0, #0, mul vl]
    st1w {z4.s},  p0, [\base0, #1, mul vl]
    st1w {z1.s},  p0, [\base0, #2, mul vl]
    st1w {z5.s},  p0, [\base0, #3, mul vl]
    st1w {z2.s},  p0, [\base0, #4, mul vl]
    st1w {z6.s},  p0, [\base0, #5, mul vl]
    st1w {z3.s},  p0, [\base0, #6, mul vl]
    st1w {z7.s},  p0, [\base0, #7, mul vl]
    st1w {z16.s}, p0, [\base1, #0, mul vl]
    st1w {z20.s}, p0, [\base1, #1, mul vl]
    st1w {z17.s}, p0, [\base1, #2, mul vl]
    st1w {z21.s}, p0, [\base1, #3, mul vl]
    st1w {z18.s}, p0, [\base1, #4, mul vl]
    st1w {z22.s}, p0, [\base1, #5, mul vl]
    st1w {z19.s}, p0, [\base1, #6, mul vl]
    st1w {z23.s}, p0, [\base1, #7, mul vl]
    add \base0, \base0, #512
    add \base1, \base1, #512

    mov w12, #12
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s},  p0, [\base0, #0, mul vl]
    st1w {z4.s},  p0, [\base0, #1, mul vl]
    st1w {z1.s},  p0, [\base0, #2, mul vl]
    st1w {z5.s},  p0, [\base0, #3, mul vl]
    st1w {z2.s},  p0, [\base0, #4, mul vl]
    st1w {z6.s},  p0, [\base0, #5, mul vl]
    st1w {z3.s},  p0, [\base0, #6, mul vl]
    st1w {z7.s},  p0, [\base0, #7, mul vl]
    st1w {z16.s}, p0, [\base1, #0, mul vl]
    st1w {z20.s}, p0, [\base1, #1, mul vl]
    st1w {z17.s}, p0, [\base1, #2, mul vl]
    st1w {z21.s}, p0, [\base1, #3, mul vl]
    st1w {z18.s}, p0, [\base1, #4, mul vl]
    st1w {z22.s}, p0, [\base1, #5, mul vl]
    st1w {z19.s}, p0, [\base1, #6, mul vl]
    st1w {z23.s}, p0, [\base1, #7, mul vl]
    add \base0, \base0, #2560
.endm

// ============================================================================
// 1. _k5_pack_a_2v(const float* a_src, float* a_dst)
// ============================================================================
.p2align 6
.globl _k5_pack_a_2v
_k5_pack_a_2v:
    ptrue p0.s
    ptrue pn8.s
    mov x8, #8192
    mov w9, #32
Lk5_pa2_m:
    mov x10, x0
    mov x13, x1
    mov w14, #64
.p2align 5
Lk5_pa2_k:
    mov x11, x10
    mov w12, #0
Lk5_pa2_r0:
    ld1w {z0.s, z1.s}, pn8/z, [x11]
    add x11, x11, x8
    ld1w {z2.s, z3.s}, pn8/z, [x11]
    add x11, x11, x8
    ld1w {z4.s, z5.s}, pn8/z, [x11]
    add x11, x11, x8
    ld1w {z6.s, z7.s}, pn8/z, [x11]
    add x11, x11, x8
    uzp1 z16.s, z0.s, z1.s
    uzp2 z20.s, z0.s, z1.s
    uzp1 z17.s, z2.s, z3.s
    uzp2 z21.s, z2.s, z3.s
    uzp1 z18.s, z4.s, z5.s
    uzp2 z22.s, z4.s, z5.s
    uzp1 z19.s, z6.s, z7.s
    uzp2 z23.s, z6.s, z7.s
    mova za0h.s[w12, 0:3], {z16.s-z19.s}
    mova za2h.s[w12, 0:3], {z20.s-z23.s}
    add w12, w12, #4
    cmp w12, #16
    b.lt Lk5_pa2_r0

    mov w12, #0
Lk5_pa2_r1:
    ld1w {z0.s, z1.s}, pn8/z, [x11]
    add x11, x11, x8
    ld1w {z2.s, z3.s}, pn8/z, [x11]
    add x11, x11, x8
    ld1w {z4.s, z5.s}, pn8/z, [x11]
    add x11, x11, x8
    ld1w {z6.s, z7.s}, pn8/z, [x11]
    add x11, x11, x8
    uzp1 z16.s, z0.s, z1.s
    uzp2 z20.s, z0.s, z1.s
    uzp1 z17.s, z2.s, z3.s
    uzp2 z21.s, z2.s, z3.s
    uzp1 z18.s, z4.s, z5.s
    uzp2 z22.s, z4.s, z5.s
    uzp1 z19.s, z6.s, z7.s
    uzp2 z23.s, z6.s, z7.s
    mova za1h.s[w12, 0:3], {z16.s-z19.s}
    mova za3h.s[w12, 0:3], {z20.s-z23.s}
    add w12, w12, #4
    cmp w12, #16
    b.lt Lk5_pa2_r1

    STORE_ZA_2VEC_4MV x13, x15
    add x10, x10, #128
    subs w14, w14, #1
    b.ne Lk5_pa2_k

    add x0, x0, #64, lsl #12
    add x1, x1, #64, lsl #12
    subs w9, w9, #1
    b.ne Lk5_pa2_m
    ret

// ============================================================================
// 2. _k5_pack_w_panel_2v(w_panel_src, ws_scaled, w_dst, hbn_blocks32)
// ============================================================================
.p2align 6
.globl _k5_pack_w_panel_2v
_k5_pack_w_panel_2v:
    ptrue p0.s
    ptrue pn8.s
Lk5_pw2_n:
    mov x4, x0
    mov x5, x1
    mov x6, x2
    mov w7, #64
.p2align 5
Lk5_pw2_g:
    mov x8, x4
    mov x9, x5

    mov w12, #0
Lk5_pw2_r0:
    ld1b  {z0.s},  p0/z, [x8]
    ld1rw {z24.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z1.s},  p0/z, [x8]
    ld1rw {z25.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z2.s},  p0/z, [x8]
    ld1rw {z26.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z3.s},  p0/z, [x8]
    ld1rw {z27.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z16.s}, p0/z, [x8]
    ld1rw {z28.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z17.s}, p0/z, [x8]
    ld1rw {z29.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z18.s}, p0/z, [x8]
    ld1rw {z30.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z19.s}, p0/z, [x8]
    ld1rw {z31.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256

    lsr z4.s,  z0.s,  #4
    lsr z5.s,  z1.s,  #4
    lsr z6.s,  z2.s,  #4
    lsr z7.s,  z3.s,  #4
    and z0.s,  z0.s,  #15
    and z1.s,  z1.s,  #15
    and z2.s,  z2.s,  #15
    and z3.s,  z3.s,  #15
    sub z0.s,  z0.s,  #8
    sub z1.s,  z1.s,  #8
    sub z2.s,  z2.s,  #8
    sub z3.s,  z3.s,  #8
    sub z4.s,  z4.s,  #8
    sub z5.s,  z5.s,  #8
    sub z6.s,  z6.s,  #8
    sub z7.s,  z7.s,  #8
    scvtf z0.s, p0/m, z0.s
    scvtf z1.s, p0/m, z1.s
    scvtf z2.s, p0/m, z2.s
    scvtf z3.s, p0/m, z3.s
    scvtf z4.s, p0/m, z4.s
    scvtf z5.s, p0/m, z5.s
    scvtf z6.s, p0/m, z6.s
    scvtf z7.s, p0/m, z7.s
    fmul z0.s, z0.s, z24.s
    fmul z1.s, z1.s, z25.s
    fmul z2.s, z2.s, z26.s
    fmul z3.s, z3.s, z27.s
    fmul z4.s, z4.s, z24.s
    fmul z5.s, z5.s, z25.s
    fmul z6.s, z6.s, z26.s
    fmul z7.s, z7.s, z27.s
    mova za0h.s[w12, 0:3], {z0.s-z3.s}
    mova za2h.s[w12, 0:3], {z4.s-z7.s}
    add w12, w12, #4

    lsr z20.s, z16.s, #4
    lsr z21.s, z17.s, #4
    lsr z22.s, z18.s, #4
    lsr z23.s, z19.s, #4
    and z16.s, z16.s, #15
    and z17.s, z17.s, #15
    and z18.s, z18.s, #15
    and z19.s, z19.s, #15
    sub z16.s, z16.s, #8
    sub z17.s, z17.s, #8
    sub z18.s, z18.s, #8
    sub z19.s, z19.s, #8
    sub z20.s, z20.s, #8
    sub z21.s, z21.s, #8
    sub z22.s, z22.s, #8
    sub z23.s, z23.s, #8
    scvtf z16.s, p0/m, z16.s
    scvtf z17.s, p0/m, z17.s
    scvtf z18.s, p0/m, z18.s
    scvtf z19.s, p0/m, z19.s
    scvtf z20.s, p0/m, z20.s
    scvtf z21.s, p0/m, z21.s
    scvtf z22.s, p0/m, z22.s
    scvtf z23.s, p0/m, z23.s
    fmul z16.s, z16.s, z28.s
    fmul z17.s, z17.s, z29.s
    fmul z18.s, z18.s, z30.s
    fmul z19.s, z19.s, z31.s
    fmul z20.s, z20.s, z28.s
    fmul z21.s, z21.s, z29.s
    fmul z22.s, z22.s, z30.s
    fmul z23.s, z23.s, z31.s
    mova za0h.s[w12, 0:3], {z16.s-z19.s}
    mova za2h.s[w12, 0:3], {z20.s-z23.s}
    add w12, w12, #4
    cmp w12, #16
    b.lt Lk5_pw2_r0

    mov w12, #0
Lk5_pw2_r1:
    ld1b  {z0.s},  p0/z, [x8]
    ld1rw {z24.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z1.s},  p0/z, [x8]
    ld1rw {z25.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z2.s},  p0/z, [x8]
    ld1rw {z26.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z3.s},  p0/z, [x8]
    ld1rw {z27.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z16.s}, p0/z, [x8]
    ld1rw {z28.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z17.s}, p0/z, [x8]
    ld1rw {z29.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z18.s}, p0/z, [x8]
    ld1rw {z30.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256
    ld1b  {z19.s}, p0/z, [x8]
    ld1rw {z31.s}, p0/z, [x9]
    add x8, x8, #1024
    add x9, x9, #256

    lsr z4.s,  z0.s,  #4
    lsr z5.s,  z1.s,  #4
    lsr z6.s,  z2.s,  #4
    lsr z7.s,  z3.s,  #4
    and z0.s,  z0.s,  #15
    and z1.s,  z1.s,  #15
    and z2.s,  z2.s,  #15
    and z3.s,  z3.s,  #15
    sub z0.s,  z0.s,  #8
    sub z1.s,  z1.s,  #8
    sub z2.s,  z2.s,  #8
    sub z3.s,  z3.s,  #8
    sub z4.s,  z4.s,  #8
    sub z5.s,  z5.s,  #8
    sub z6.s,  z6.s,  #8
    sub z7.s,  z7.s,  #8
    scvtf z0.s, p0/m, z0.s
    scvtf z1.s, p0/m, z1.s
    scvtf z2.s, p0/m, z2.s
    scvtf z3.s, p0/m, z3.s
    scvtf z4.s, p0/m, z4.s
    scvtf z5.s, p0/m, z5.s
    scvtf z6.s, p0/m, z6.s
    scvtf z7.s, p0/m, z7.s
    fmul z0.s, z0.s, z24.s
    fmul z1.s, z1.s, z25.s
    fmul z2.s, z2.s, z26.s
    fmul z3.s, z3.s, z27.s
    fmul z4.s, z4.s, z24.s
    fmul z5.s, z5.s, z25.s
    fmul z6.s, z6.s, z26.s
    fmul z7.s, z7.s, z27.s
    mova za1h.s[w12, 0:3], {z0.s-z3.s}
    mova za3h.s[w12, 0:3], {z4.s-z7.s}
    add w12, w12, #4

    lsr z20.s, z16.s, #4
    lsr z21.s, z17.s, #4
    lsr z22.s, z18.s, #4
    lsr z23.s, z19.s, #4
    and z16.s, z16.s, #15
    and z17.s, z17.s, #15
    and z18.s, z18.s, #15
    and z19.s, z19.s, #15
    sub z16.s, z16.s, #8
    sub z17.s, z17.s, #8
    sub z18.s, z18.s, #8
    sub z19.s, z19.s, #8
    sub z20.s, z20.s, #8
    sub z21.s, z21.s, #8
    sub z22.s, z22.s, #8
    sub z23.s, z23.s, #8
    scvtf z16.s, p0/m, z16.s
    scvtf z17.s, p0/m, z17.s
    scvtf z18.s, p0/m, z18.s
    scvtf z19.s, p0/m, z19.s
    scvtf z20.s, p0/m, z20.s
    scvtf z21.s, p0/m, z21.s
    scvtf z22.s, p0/m, z22.s
    scvtf z23.s, p0/m, z23.s
    fmul z16.s, z16.s, z28.s
    fmul z17.s, z17.s, z29.s
    fmul z18.s, z18.s, z30.s
    fmul z19.s, z19.s, z31.s
    fmul z20.s, z20.s, z28.s
    fmul z21.s, z21.s, z29.s
    fmul z22.s, z22.s, z30.s
    fmul z23.s, z23.s, z31.s
    mova za1h.s[w12, 0:3], {z16.s-z19.s}
    mova za3h.s[w12, 0:3], {z20.s-z23.s}
    add w12, w12, #4
    cmp w12, #16
    b.lt Lk5_pw2_r1

    STORE_ZA_2VEC_4MV x6, x15
    add x4, x4, #16
    add x5, x5, #4
    subs w7, w7, #1
    b.ne Lk5_pw2_g

    add x0, x0, #8, lsl #12
    add x1, x1, #2, lsl #12
    add x2, x2, #64, lsl #12
    subs w3, w3, #1
    b.ne Lk5_pw2_n
    ret

// ============================================================================
// 3. _k5_gemm2v_panel(const float* aa, const float* ww, float* z)
//    Pannello 64x128 fuso con SERPENTINE su n:
//      m=0  -> n = 0, 32, 64, 96  (step bp = +262144, step lo = +2048)
//      m=32 -> n = 96, 64, 32, 0  (riusa W[96..127] tra m=0/32 e W[0..31] tra m0/m0+64!)
//    Prologo warm-up prefetcher (k=0..3) + 4-ahead pipeline 170x12 (k=4..2047) con
//    ld1w 2-vec (128B = 1 cache line Apple Silicon) e offset centrati #-8..#+14.
//    Zero chiamate bl (8 blocchi 32x32 fusi in 1 chiamata SME2).
// ============================================================================
.p2align 6
.globl _k5_gemm2v_panel
_k5_gemm2v_panel:
    ptrue p0.s
    ptrue pn8.s
    mov x8, x0                  // aa_cur (m=0)
    mov x9, #64
    lsl x9, x9, #12             // step_bp = +262144 B
    mov x10, #2048              // step_lo = +2048 B
    mov x13, x1                 // bp_cur = ww + 0
    mov x14, x2                 // lo_cur = z + 0
    mov w11, #2                 // 2 blocchi m (0, 32)
Lk5_gp_m:
    mov w15, #4                 // 4 blocchi n
Lk5_gp_n:
    mov x0, x8
    mov x1, x13
    mov x2, x14
    add x3, x14, #8192
    zero {za}

    // Prologo warm-up prefetcher (k = 0..3)
    add x0, x0, #512
    add x1, x1, #512
    ld1w {z24.s,z25.s}, pn8/z, [x0, #-8, mul vl]
    ld1w {z26.s,z27.s}, pn8/z, [x1, #-8, mul vl]
    fmopa za0.s, p0/m, p0/m, z24.s, z26.s
    fmopa za1.s, p0/m, p0/m, z24.s, z27.s
    fmopa za2.s, p0/m, p0/m, z25.s, z26.s
    fmopa za3.s, p0/m, p0/m, z25.s, z27.s
    ld1w {z24.s,z25.s}, pn8/z, [x0, #-6, mul vl]
    ld1w {z26.s,z27.s}, pn8/z, [x1, #-6, mul vl]
    fmopa za0.s, p0/m, p0/m, z24.s, z26.s
    fmopa za1.s, p0/m, p0/m, z24.s, z27.s
    fmopa za2.s, p0/m, p0/m, z25.s, z26.s
    fmopa za3.s, p0/m, p0/m, z25.s, z27.s
    ld1w {z24.s,z25.s}, pn8/z, [x0, #-4, mul vl]
    ld1w {z26.s,z27.s}, pn8/z, [x1, #-4, mul vl]
    fmopa za0.s, p0/m, p0/m, z24.s, z26.s
    fmopa za1.s, p0/m, p0/m, z24.s, z27.s
    fmopa za2.s, p0/m, p0/m, z25.s, z26.s
    fmopa za3.s, p0/m, p0/m, z25.s, z27.s
    ld1w {z24.s,z25.s}, pn8/z, [x0, #-2, mul vl]
    ld1w {z26.s,z27.s}, pn8/z, [x1, #-2, mul vl]
    fmopa za0.s, p0/m, p0/m, z24.s, z26.s
    fmopa za1.s, p0/m, p0/m, z24.s, z27.s
    fmopa za2.s, p0/m, p0/m, z25.s, z26.s
    fmopa za3.s, p0/m, p0/m, z25.s, z27.s

    // Pre-caricamento 4-ahead (k = 4..7)
    ld1w {z0.s,z1.s},   pn8/z, [x0, #0, mul vl]
    ld1w {z2.s,z3.s},   pn8/z, [x1, #0, mul vl]
    ld1w {z4.s,z5.s},   pn8/z, [x0, #2, mul vl]
    ld1w {z6.s,z7.s},   pn8/z, [x1, #2, mul vl]
    ld1w {z16.s,z17.s}, pn8/z, [x0, #4, mul vl]
    ld1w {z18.s,z19.s}, pn8/z, [x1, #4, mul vl]
    ld1w {z20.s,z21.s}, pn8/z, [x0, #6, mul vl]
    ld1w {z22.s,z23.s}, pn8/z, [x1, #6, mul vl]
    add x0, x0, #1024
    add x1, x1, #1024
    mov w6, #170
.p2align 5
Lk5_gp_k:
    ld1w {z24.s,z25.s}, pn8/z, [x0, #-8, mul vl]
    fmopa za0.s, p0/m, p0/m, z0.s, z2.s
    fmopa za1.s, p0/m, p0/m, z0.s, z3.s
    ld1w {z26.s,z27.s}, pn8/z, [x1, #-8, mul vl]
    fmopa za2.s, p0/m, p0/m, z1.s, z2.s
    fmopa za3.s, p0/m, p0/m, z1.s, z3.s
    ld1w {z28.s,z29.s}, pn8/z, [x0, #-6, mul vl]
    fmopa za0.s, p0/m, p0/m, z4.s, z6.s
    fmopa za1.s, p0/m, p0/m, z4.s, z7.s
    ld1w {z30.s,z31.s}, pn8/z, [x1, #-6, mul vl]
    fmopa za2.s, p0/m, p0/m, z5.s, z6.s
    fmopa za3.s, p0/m, p0/m, z5.s, z7.s
    ld1w {z0.s,z1.s},   pn8/z, [x0, #-4, mul vl]
    fmopa za0.s, p0/m, p0/m, z16.s, z18.s
    fmopa za1.s, p0/m, p0/m, z16.s, z19.s
    ld1w {z2.s,z3.s},   pn8/z, [x1, #-4, mul vl]
    fmopa za2.s, p0/m, p0/m, z17.s, z18.s
    fmopa za3.s, p0/m, p0/m, z17.s, z19.s
    ld1w {z4.s,z5.s},   pn8/z, [x0, #-2, mul vl]
    fmopa za0.s, p0/m, p0/m, z20.s, z22.s
    fmopa za1.s, p0/m, p0/m, z20.s, z23.s
    ld1w {z6.s,z7.s},   pn8/z, [x1, #-2, mul vl]
    fmopa za2.s, p0/m, p0/m, z21.s, z22.s
    fmopa za3.s, p0/m, p0/m, z21.s, z23.s
    ld1w {z16.s,z17.s}, pn8/z, [x0, #0, mul vl]
    fmopa za0.s, p0/m, p0/m, z24.s, z26.s
    fmopa za1.s, p0/m, p0/m, z24.s, z27.s
    ld1w {z18.s,z19.s}, pn8/z, [x1, #0, mul vl]
    fmopa za2.s, p0/m, p0/m, z25.s, z26.s
    fmopa za3.s, p0/m, p0/m, z25.s, z27.s
    ld1w {z20.s,z21.s}, pn8/z, [x0, #2, mul vl]
    fmopa za0.s, p0/m, p0/m, z28.s, z30.s
    fmopa za1.s, p0/m, p0/m, z28.s, z31.s
    ld1w {z22.s,z23.s}, pn8/z, [x1, #2, mul vl]
    fmopa za2.s, p0/m, p0/m, z29.s, z30.s
    fmopa za3.s, p0/m, p0/m, z29.s, z31.s
    ld1w {z24.s,z25.s}, pn8/z, [x0, #4, mul vl]
    fmopa za0.s, p0/m, p0/m, z0.s, z2.s
    fmopa za1.s, p0/m, p0/m, z0.s, z3.s
    ld1w {z26.s,z27.s}, pn8/z, [x1, #4, mul vl]
    fmopa za2.s, p0/m, p0/m, z1.s, z2.s
    fmopa za3.s, p0/m, p0/m, z1.s, z3.s
    ld1w {z28.s,z29.s}, pn8/z, [x0, #6, mul vl]
    fmopa za0.s, p0/m, p0/m, z4.s, z6.s
    fmopa za1.s, p0/m, p0/m, z4.s, z7.s
    ld1w {z30.s,z31.s}, pn8/z, [x1, #6, mul vl]
    fmopa za2.s, p0/m, p0/m, z5.s, z6.s
    fmopa za3.s, p0/m, p0/m, z5.s, z7.s
    ld1w {z0.s,z1.s},   pn8/z, [x0, #8, mul vl]
    fmopa za0.s, p0/m, p0/m, z16.s, z18.s
    fmopa za1.s, p0/m, p0/m, z16.s, z19.s
    ld1w {z2.s,z3.s},   pn8/z, [x1, #8, mul vl]
    fmopa za2.s, p0/m, p0/m, z17.s, z18.s
    fmopa za3.s, p0/m, p0/m, z17.s, z19.s
    ld1w {z4.s,z5.s},   pn8/z, [x0, #10, mul vl]
    fmopa za0.s, p0/m, p0/m, z20.s, z22.s
    fmopa za1.s, p0/m, p0/m, z20.s, z23.s
    ld1w {z6.s,z7.s},   pn8/z, [x1, #10, mul vl]
    fmopa za2.s, p0/m, p0/m, z21.s, z22.s
    fmopa za3.s, p0/m, p0/m, z21.s, z23.s
    ld1w {z16.s,z17.s}, pn8/z, [x0, #12, mul vl]
    fmopa za0.s, p0/m, p0/m, z24.s, z26.s
    fmopa za1.s, p0/m, p0/m, z24.s, z27.s
    ld1w {z18.s,z19.s}, pn8/z, [x1, #12, mul vl]
    fmopa za2.s, p0/m, p0/m, z25.s, z26.s
    fmopa za3.s, p0/m, p0/m, z25.s, z27.s
    ld1w {z20.s,z21.s}, pn8/z, [x0, #14, mul vl]
    fmopa za0.s, p0/m, p0/m, z28.s, z30.s
    fmopa za1.s, p0/m, p0/m, z28.s, z31.s
    ld1w {z22.s,z23.s}, pn8/z, [x1, #14, mul vl]
    fmopa za2.s, p0/m, p0/m, z29.s, z30.s
    fmopa za3.s, p0/m, p0/m, z29.s, z31.s
    add x0, x0, #1536
    add x1, x1, #1536
    subs w6, w6, #1
    b.ne Lk5_gp_k

    // Epilogo compatto (k = 2044..2047)
    fmopa za0.s, p0/m, p0/m, z0.s, z2.s
    fmopa za1.s, p0/m, p0/m, z0.s, z3.s
    fmopa za2.s, p0/m, p0/m, z1.s, z2.s
    fmopa za3.s, p0/m, p0/m, z1.s, z3.s
    fmopa za0.s, p0/m, p0/m, z4.s, z6.s
    fmopa za1.s, p0/m, p0/m, z4.s, z7.s
    fmopa za2.s, p0/m, p0/m, z5.s, z6.s
    fmopa za3.s, p0/m, p0/m, z5.s, z7.s
    fmopa za0.s, p0/m, p0/m, z16.s, z18.s
    fmopa za1.s, p0/m, p0/m, z16.s, z19.s
    fmopa za2.s, p0/m, p0/m, z17.s, z18.s
    fmopa za3.s, p0/m, p0/m, z17.s, z19.s
    fmopa za0.s, p0/m, p0/m, z20.s, z22.s
    fmopa za1.s, p0/m, p0/m, z20.s, z23.s
    fmopa za2.s, p0/m, p0/m, z21.s, z22.s
    fmopa za3.s, p0/m, p0/m, z21.s, z23.s

    mov w12, #0
    add x4, x2, #1024
    add x5, x3, #1024
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s-z3.s},   pn8, [x2, #0, mul vl]
    st1w {z4.s-z7.s},   pn8, [x4, #0, mul vl]
    st1w {z16.s-z19.s}, pn8, [x3, #0, mul vl]
    st1w {z20.s-z23.s}, pn8, [x5, #0, mul vl]
    mov w12, #4
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s-z3.s},   pn8, [x2, #4, mul vl]
    st1w {z4.s-z7.s},   pn8, [x4, #4, mul vl]
    st1w {z16.s-z19.s}, pn8, [x3, #4, mul vl]
    st1w {z20.s-z23.s}, pn8, [x5, #4, mul vl]
    mov w12, #8
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s-z3.s},   pn8, [x2, #8, mul vl]
    st1w {z4.s-z7.s},   pn8, [x4, #8, mul vl]
    st1w {z16.s-z19.s}, pn8, [x3, #8, mul vl]
    st1w {z20.s-z23.s}, pn8, [x5, #8, mul vl]
    mov w12, #12
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s-z3.s},   pn8, [x2, #12, mul vl]
    st1w {z4.s-z7.s},   pn8, [x4, #12, mul vl]
    st1w {z16.s-z19.s}, pn8, [x3, #12, mul vl]
    st1w {z20.s-z23.s}, pn8, [x5, #12, mul vl]

    subs w15, w15, #1
    b.eq Lk5_gp_next_m
    add x13, x13, x9
    add x14, x14, x10
    b Lk5_gp_n

Lk5_gp_next_m:
    subs w11, w11, #1
    b.eq Lk5_gp_done
    add x8, x8, #64, lsl #12
    add x14, x14, #4, lsl #12
    neg x9, x9
    neg x10, x10
    b Lk5_gp_m
Lk5_gp_done:
    ret

// ============================================================================
// 4. _k5_softmax_exp_panel_64(float* tile_t, const float* np_64, float* sm_64)
//    Assembly NEON puro (NON streaming!): fonde tutti e 4 i blocchi mb=0..3
//    in 1 sola chiamata -> carica le 11 costanti 1 volta sola (4x meno overhead!),
//    ZERO register spill, 100% fmla vec-vec su 4 pipe, magic-shift IEEE-754 (12583039.f),
//    ordine di somma bit-identico a K4 (sm += q + r).
//    x0 = tile_t (4 * 128 * 16 float = 32768 B)
//    x1 = np_64  (64 float = 256 B)
//    x2 = sm_64  (64 float = 256 B)
// ============================================================================
.p2align 6
.globl _k5_softmax_exp_panel_64
_k5_softmax_exp_panel_64:
    stp d8,  d9,  [sp, #-64]!
    stp d10, d11, [sp, #16]
    stp d12, d13, [sp, #32]
    stp d14, d15, [sp, #48]

    // 11 registri costanti dedicati (v20..v30) caricati 1 VOLTA per tutto il pannello 64x128!
    mov w9, #-0x3d540000        // -86.0f
    dup v20.4s, w9
    mov w9, #0x007f
    movk w9, #0x4b40, lsl #16   // 12583039.0f = magic
    dup v21.4s, w9
    mov w9, #0xaa3b
    movk w9, #0x3fb8, lsl #16   // inv_ln2 = 1.4426950408889634f
    dup v22.4s, w9
    mov w9, #0x7200
    movk w9, #0x3f31, lsl #16   // ln2_hi = 0.693145751953125f
    dup v23.4s, w9
    mov w9, #0xbe8e
    movk w9, #0x35bf, lsl #16   // ln2_lo = 1.428606765330187045e-6f
    dup v24.4s, w9
    mov w9, #0xd3ac
    movk w9, #0x3ab6, lsl #16   // c6 = 1.394858118e-3f
    dup v25.4s, w9
    mov w9, #0x37d6
    movk w9, #0x3c09, lsl #16   // c5 = 8.375128731e-3f
    dup v26.4s, w9
    mov w9, #0xaa32
    movk w9, #0x3d2a, lsl #16   // c4 = 4.166621715e-2f
    dup v27.4s, w9
    mov w9, #0xaa02
    movk w9, #0x3e2a, lsl #16   // c3 = 1.666641533e-1f
    dup v28.4s, w9
    fmov v29.4s, #0.50000000    // c2 = 0.5f
    fmov v30.4s, #1.00000000    // c1 = c0 = 1.0f

    mov w11, #4                 // 4 blocchi mb = 0..3
Lk5_smv_mb:
    movi v16.4s, #0
    movi v17.4s, #0
    movi v18.4s, #0
    movi v19.4s, #0

    mov w10, #64
.p2align 5
Lk5_smv_loop:
    // --- Colonna sp0 (4 vettori paralleli sulle 4 pipe NEON) ---
    ldp q0, q1, [x0]
    ldp q4, q5, [x1]
    ldp q2, q3, [x0, #32]
    ldp q6, q7, [x1, #32]
    fsub v0.4s, v0.4s, v4.4s
    fsub v1.4s, v1.4s, v5.4s
    fsub v2.4s, v2.4s, v6.4s
    fsub v3.4s, v3.4s, v7.4s
    fmax v0.4s, v0.4s, v20.4s
    fmax v1.4s, v1.4s, v20.4s
    fmax v2.4s, v2.4s, v20.4s
    fmax v3.4s, v3.4s, v20.4s

    mov v4.16b, v21.16b
    mov v5.16b, v21.16b
    mov v6.16b, v21.16b
    mov v7.16b, v21.16b
    fmla v4.4s, v0.4s, v22.4s
    fmla v5.4s, v1.4s, v22.4s
    fmla v6.4s, v2.4s, v22.4s
    fmla v7.4s, v3.4s, v22.4s

    fsub v8.4s,  v4.4s, v21.4s
    fsub v9.4s,  v5.4s, v21.4s
    fsub v10.4s, v6.4s, v21.4s
    fsub v11.4s, v7.4s, v21.4s
    shl  v4.4s,  v4.4s, #23
    shl  v5.4s,  v5.4s, #23
    shl  v6.4s,  v6.4s, #23
    shl  v7.4s,  v7.4s, #23

    fmls v0.4s, v8.4s,  v23.4s
    fmls v1.4s, v9.4s,  v23.4s
    fmls v2.4s, v10.4s, v23.4s
    fmls v3.4s, v11.4s, v23.4s
    fmls v0.4s, v8.4s,  v24.4s
    fmls v1.4s, v9.4s,  v24.4s
    fmls v2.4s, v10.4s, v24.4s
    fmls v3.4s, v11.4s, v24.4s

    mov v8.16b,  v26.16b
    mov v9.16b,  v26.16b
    mov v10.16b, v26.16b
    mov v11.16b, v26.16b
    fmla v8.4s,  v0.4s, v25.4s
    fmla v9.4s,  v1.4s, v25.4s
    fmla v10.4s, v2.4s, v25.4s
    fmla v11.4s, v3.4s, v25.4s

    mov v12.16b, v27.16b
    mov v13.16b, v27.16b
    mov v14.16b, v27.16b
    mov v15.16b, v27.16b
    fmla v12.4s, v8.4s,  v0.4s
    fmla v13.4s, v9.4s,  v1.4s
    fmla v14.4s, v10.4s, v2.4s
    fmla v15.4s, v11.4s, v3.4s

    mov v8.16b,  v28.16b
    mov v9.16b,  v28.16b
    mov v10.16b, v28.16b
    mov v11.16b, v28.16b
    fmla v8.4s,  v12.4s, v0.4s
    fmla v9.4s,  v13.4s, v1.4s
    fmla v10.4s, v14.4s, v2.4s
    fmla v11.4s, v15.4s, v3.4s

    mov v12.16b, v29.16b
    mov v13.16b, v29.16b
    mov v14.16b, v29.16b
    mov v15.16b, v29.16b
    fmla v12.4s, v8.4s,  v0.4s
    fmla v13.4s, v9.4s,  v1.4s
    fmla v14.4s, v10.4s, v2.4s
    fmla v15.4s, v11.4s, v3.4s

    mov v8.16b,  v30.16b
    mov v9.16b,  v30.16b
    mov v10.16b, v30.16b
    mov v11.16b, v30.16b
    fmla v8.4s,  v12.4s, v0.4s
    fmla v9.4s,  v13.4s, v1.4s
    fmla v10.4s, v14.4s, v2.4s
    fmla v11.4s, v15.4s, v3.4s

    mov v12.16b, v30.16b
    mov v13.16b, v30.16b
    mov v14.16b, v30.16b
    mov v15.16b, v30.16b
    fmla v12.4s, v8.4s,  v0.4s
    fmla v13.4s, v9.4s,  v1.4s
    fmla v14.4s, v10.4s, v2.4s
    fmla v15.4s, v11.4s, v3.4s

    fmul v12.4s, v12.4s, v4.4s
    fmul v13.4s, v13.4s, v5.4s
    fmul v14.4s, v14.4s, v6.4s
    fmul v15.4s, v15.4s, v7.4s
    stp  q12, q13, [x0]
    stp  q14, q15, [x0, #32]

    // --- Colonna sp1 (4 vettori paralleli sulle 4 pipe NEON) ---
    ldp q0, q1, [x0, #64]
    ldp q4, q5, [x1]
    ldp q2, q3, [x0, #96]
    ldp q6, q7, [x1, #32]
    fsub v0.4s, v0.4s, v4.4s
    fsub v1.4s, v1.4s, v5.4s
    fsub v2.4s, v2.4s, v6.4s
    fsub v3.4s, v3.4s, v7.4s
    fmax v0.4s, v0.4s, v20.4s
    fmax v1.4s, v1.4s, v20.4s
    fmax v2.4s, v2.4s, v20.4s
    fmax v3.4s, v3.4s, v20.4s

    mov v4.16b, v21.16b
    mov v5.16b, v21.16b
    mov v6.16b, v21.16b
    mov v7.16b, v21.16b
    fmla v4.4s, v0.4s, v22.4s
    fmla v5.4s, v1.4s, v22.4s
    fmla v6.4s, v2.4s, v22.4s
    fmla v7.4s, v3.4s, v22.4s

    fsub v8.4s,  v4.4s, v21.4s
    fsub v9.4s,  v5.4s, v21.4s
    fsub v10.4s, v6.4s, v21.4s
    fsub v11.4s, v7.4s, v21.4s
    shl  v4.4s,  v4.4s, #23
    shl  v5.4s,  v5.4s, #23
    shl  v6.4s,  v6.4s, #23
    shl  v7.4s,  v7.4s, #23

    fmls v0.4s, v8.4s,  v23.4s
    fmls v1.4s, v9.4s,  v23.4s
    fmls v2.4s, v10.4s, v23.4s
    fmls v3.4s, v11.4s, v23.4s
    fmls v0.4s, v8.4s,  v24.4s
    fmls v1.4s, v9.4s,  v24.4s
    fmls v2.4s, v10.4s, v24.4s
    fmls v3.4s, v11.4s, v24.4s

    mov v8.16b,  v26.16b
    mov v9.16b,  v26.16b
    mov v10.16b, v26.16b
    mov v11.16b, v26.16b
    fmla v8.4s,  v0.4s, v25.4s
    fmla v9.4s,  v1.4s, v25.4s
    fmla v10.4s, v2.4s, v25.4s
    fmla v11.4s, v3.4s, v25.4s

    mov v12.16b, v27.16b
    mov v13.16b, v27.16b
    mov v14.16b, v27.16b
    mov v15.16b, v27.16b
    fmla v12.4s, v8.4s,  v0.4s
    fmla v13.4s, v9.4s,  v1.4s
    fmla v14.4s, v10.4s, v2.4s
    fmla v15.4s, v11.4s, v3.4s

    mov v8.16b,  v28.16b
    mov v9.16b,  v28.16b
    mov v10.16b, v28.16b
    mov v11.16b, v28.16b
    fmla v8.4s,  v12.4s, v0.4s
    fmla v9.4s,  v13.4s, v1.4s
    fmla v10.4s, v14.4s, v2.4s
    fmla v11.4s, v15.4s, v3.4s

    mov v12.16b, v29.16b
    mov v13.16b, v29.16b
    mov v14.16b, v29.16b
    mov v15.16b, v29.16b
    fmla v12.4s, v8.4s,  v0.4s
    fmla v13.4s, v9.4s,  v1.4s
    fmla v14.4s, v10.4s, v2.4s
    fmla v15.4s, v11.4s, v3.4s

    mov v8.16b,  v30.16b
    mov v9.16b,  v30.16b
    mov v10.16b, v30.16b
    mov v11.16b, v30.16b
    fmla v8.4s,  v12.4s, v0.4s
    fmla v9.4s,  v13.4s, v1.4s
    fmla v10.4s, v14.4s, v2.4s
    fmla v11.4s, v15.4s, v3.4s

    mov v12.16b, v30.16b
    mov v13.16b, v30.16b
    mov v14.16b, v30.16b
    mov v15.16b, v30.16b
    fmla v12.4s, v8.4s,  v0.4s
    fmla v13.4s, v9.4s,  v1.4s
    fmla v14.4s, v10.4s, v2.4s
    fmla v15.4s, v11.4s, v3.4s

    fmul v12.4s, v12.4s, v4.4s
    fmul v13.4s, v13.4s, v5.4s
    fmul v14.4s, v14.4s, v6.4s
    fmul v15.4s, v15.4s, v7.4s
    stp  q12, q13, [x0, #64]
    stp  q14, q15, [x0, #96]

    // Ricarica q0..q3 da L1D (store-to-load forwarding) e somma sm += (q + r) bit-identica a K4!
    ldp  q8, q9, [x0]
    ldp  q10, q11, [x0, #32]
    fadd v8.4s,  v8.4s,  v12.4s
    fadd v9.4s,  v9.4s,  v13.4s
    fadd v10.4s, v10.4s, v14.4s
    fadd v11.4s, v11.4s, v15.4s
    fadd v16.4s, v16.4s, v8.4s
    fadd v17.4s, v17.4s, v9.4s
    fadd v18.4s, v18.4s, v10.4s
    fadd v19.4s, v19.4s, v11.4s

    add x0, x0, #128
    subs w10, w10, #1
    b.ne Lk5_smv_loop

    stp q16, q17, [x2]
    stp q18, q19, [x2, #32]
    add x1, x1, #64
    add x2, x2, #64
    subs w11, w11, #1
    b.ne Lk5_smv_mb

    ldp d14, d15, [sp, #48]
    ldp d12, d13, [sp, #32]
    ldp d10, d11, [sp, #16]
    ldp d8,  d9,  [sp], #64
    ret

// ============================================================================
// 5. _k5_pv_panel_64(tile_t, v_pan, factor_arr, inv_arr, out_t_m0, out_mat_m0, mode_flags)
//    Fonde tutti e 4 i blocchi mb=0..3 (64 righe x 64 colonne, HBN=128) in 1 sola chiamata SME2!
// ============================================================================
.p2align 6
.globl _k5_pv_panel_64
_k5_pv_panel_64:
    ptrue p0.s
    ptrue pn8.s
    mov x14, x1
    mov w15, #4
Lk5_pvp_mb:
    add x10, x4, #1024
    add x11, x4, #2048
    add x13, x4, #3072

    tst w6, #1
    b.eq Lk5_pvp_load_out
    zero {za}
    b Lk5_pvp_main

Lk5_pvp_load_out:
    ld1w {z28.s}, p0/z, [x2]
    mov w12, #0
    ld1w {z0.s-z3.s},   pn8/z, [x4,  #0, mul vl]
    ld1w {z4.s-z7.s},   pn8/z, [x10, #0, mul vl]
    ld1w {z16.s-z19.s}, pn8/z, [x11, #0, mul vl]
    ld1w {z20.s-z23.s}, pn8/z, [x13, #0, mul vl]
    fmul z0.s,  z0.s,  z28.s
    fmul z1.s,  z1.s,  z28.s
    fmul z2.s,  z2.s,  z28.s
    fmul z3.s,  z3.s,  z28.s
    fmul z4.s,  z4.s,  z28.s
    fmul z5.s,  z5.s,  z28.s
    fmul z6.s,  z6.s,  z28.s
    fmul z7.s,  z7.s,  z28.s
    fmul z16.s, z16.s, z28.s
    fmul z17.s, z17.s, z28.s
    fmul z18.s, z18.s, z28.s
    fmul z19.s, z19.s, z28.s
    fmul z20.s, z20.s, z28.s
    fmul z21.s, z21.s, z28.s
    fmul z22.s, z22.s, z28.s
    fmul z23.s, z23.s, z28.s
    mova za0v.s[w12, 0:3], {z0.s-z3.s}
    mova za1v.s[w12, 0:3], {z4.s-z7.s}
    mova za2v.s[w12, 0:3], {z16.s-z19.s}
    mova za3v.s[w12, 0:3], {z20.s-z23.s}

    mov w12, #4
    ld1w {z0.s-z3.s},   pn8/z, [x4,  #4, mul vl]
    ld1w {z4.s-z7.s},   pn8/z, [x10, #4, mul vl]
    ld1w {z16.s-z19.s}, pn8/z, [x11, #4, mul vl]
    ld1w {z20.s-z23.s}, pn8/z, [x13, #4, mul vl]
    fmul z0.s,  z0.s,  z28.s
    fmul z1.s,  z1.s,  z28.s
    fmul z2.s,  z2.s,  z28.s
    fmul z3.s,  z3.s,  z28.s
    fmul z4.s,  z4.s,  z28.s
    fmul z5.s,  z5.s,  z28.s
    fmul z6.s,  z6.s,  z28.s
    fmul z7.s,  z7.s,  z28.s
    fmul z16.s, z16.s, z28.s
    fmul z17.s, z17.s, z28.s
    fmul z18.s, z18.s, z28.s
    fmul z19.s, z19.s, z28.s
    fmul z20.s, z20.s, z28.s
    fmul z21.s, z21.s, z28.s
    fmul z22.s, z22.s, z28.s
    fmul z23.s, z23.s, z28.s
    mova za0v.s[w12, 0:3], {z0.s-z3.s}
    mova za1v.s[w12, 0:3], {z4.s-z7.s}
    mova za2v.s[w12, 0:3], {z16.s-z19.s}
    mova za3v.s[w12, 0:3], {z20.s-z23.s}

    mov w12, #8
    ld1w {z0.s-z3.s},   pn8/z, [x4,  #8, mul vl]
    ld1w {z4.s-z7.s},   pn8/z, [x10, #8, mul vl]
    ld1w {z16.s-z19.s}, pn8/z, [x11, #8, mul vl]
    ld1w {z20.s-z23.s}, pn8/z, [x13, #8, mul vl]
    fmul z0.s,  z0.s,  z28.s
    fmul z1.s,  z1.s,  z28.s
    fmul z2.s,  z2.s,  z28.s
    fmul z3.s,  z3.s,  z28.s
    fmul z4.s,  z4.s,  z28.s
    fmul z5.s,  z5.s,  z28.s
    fmul z6.s,  z6.s,  z28.s
    fmul z7.s,  z7.s,  z28.s
    fmul z16.s, z16.s, z28.s
    fmul z17.s, z17.s, z28.s
    fmul z18.s, z18.s, z28.s
    fmul z19.s, z19.s, z28.s
    fmul z20.s, z20.s, z28.s
    fmul z21.s, z21.s, z28.s
    fmul z22.s, z22.s, z28.s
    fmul z23.s, z23.s, z28.s
    mova za0v.s[w12, 0:3], {z0.s-z3.s}
    mova za1v.s[w12, 0:3], {z4.s-z7.s}
    mova za2v.s[w12, 0:3], {z16.s-z19.s}
    mova za3v.s[w12, 0:3], {z20.s-z23.s}

    mov w12, #12
    ld1w {z0.s-z3.s},   pn8/z, [x4,  #12, mul vl]
    ld1w {z4.s-z7.s},   pn8/z, [x10, #12, mul vl]
    ld1w {z16.s-z19.s}, pn8/z, [x11, #12, mul vl]
    ld1w {z20.s-z23.s}, pn8/z, [x13, #12, mul vl]
    fmul z0.s,  z0.s,  z28.s
    fmul z1.s,  z1.s,  z28.s
    fmul z2.s,  z2.s,  z28.s
    fmul z3.s,  z3.s,  z28.s
    fmul z4.s,  z4.s,  z28.s
    fmul z5.s,  z5.s,  z28.s
    fmul z6.s,  z6.s,  z28.s
    fmul z7.s,  z7.s,  z28.s
    fmul z16.s, z16.s, z28.s
    fmul z17.s, z17.s, z28.s
    fmul z18.s, z18.s, z28.s
    fmul z19.s, z19.s, z28.s
    fmul z20.s, z20.s, z28.s
    fmul z21.s, z21.s, z28.s
    fmul z22.s, z22.s, z28.s
    fmul z23.s, z23.s, z28.s
    mova za0v.s[w12, 0:3], {z0.s-z3.s}
    mova za1v.s[w12, 0:3], {z4.s-z7.s}
    mova za2v.s[w12, 0:3], {z16.s-z19.s}
    mova za3v.s[w12, 0:3], {z20.s-z23.s}

Lk5_pvp_main:
    mov x1, x14
    mov w9, #16
    ld1w {z16.s-z19.s}, pn8/z, [x0, #0, mul vl]
    ld1w {z20.s-z23.s}, pn8/z, [x0, #4, mul vl]
    ld1w {z0.s-z3.s},   pn8/z, [x1, #0, mul vl]
    add x0, x0, #512
.p2align 5
Lk5_pvp_loop:
    ld1w {z4.s-z7.s},   pn8/z, [x1, #4, mul vl]
    fmopa za0.s, p0/m, p0/m, z16.s, z0.s
    fmopa za1.s, p0/m, p0/m, z16.s, z1.s
    fmopa za2.s, p0/m, p0/m, z16.s, z2.s
    fmopa za3.s, p0/m, p0/m, z16.s, z3.s
    ld1w {z0.s-z3.s},   pn8/z, [x1, #8, mul vl]
    fmopa za0.s, p0/m, p0/m, z17.s, z4.s
    fmopa za1.s, p0/m, p0/m, z17.s, z5.s
    fmopa za2.s, p0/m, p0/m, z17.s, z6.s
    fmopa za3.s, p0/m, p0/m, z17.s, z7.s
    ld1w {z4.s-z7.s},   pn8/z, [x1, #12, mul vl]
    fmopa za0.s, p0/m, p0/m, z18.s, z0.s
    fmopa za1.s, p0/m, p0/m, z18.s, z1.s
    fmopa za2.s, p0/m, p0/m, z18.s, z2.s
    fmopa za3.s, p0/m, p0/m, z18.s, z3.s
    ld1w {z0.s-z3.s},   pn8/z, [x1, #16, mul vl]
    fmopa za0.s, p0/m, p0/m, z19.s, z4.s
    fmopa za1.s, p0/m, p0/m, z19.s, z5.s
    fmopa za2.s, p0/m, p0/m, z19.s, z6.s
    fmopa za3.s, p0/m, p0/m, z19.s, z7.s
    ld1w {z4.s-z7.s},   pn8/z, [x1, #20, mul vl]
    fmopa za0.s, p0/m, p0/m, z20.s, z0.s
    fmopa za1.s, p0/m, p0/m, z20.s, z1.s
    fmopa za2.s, p0/m, p0/m, z20.s, z2.s
    fmopa za3.s, p0/m, p0/m, z20.s, z3.s
    ld1w {z0.s-z3.s},   pn8/z, [x1, #24, mul vl]
    fmopa za0.s, p0/m, p0/m, z21.s, z4.s
    fmopa za1.s, p0/m, p0/m, z21.s, z5.s
    fmopa za2.s, p0/m, p0/m, z21.s, z6.s
    fmopa za3.s, p0/m, p0/m, z21.s, z7.s
    ld1w {z4.s-z7.s},   pn8/z, [x1, #28, mul vl]
    fmopa za0.s, p0/m, p0/m, z22.s, z0.s
    fmopa za1.s, p0/m, p0/m, z22.s, z1.s
    fmopa za2.s, p0/m, p0/m, z22.s, z2.s
    fmopa za3.s, p0/m, p0/m, z22.s, z3.s

    add x1, x1, #2048
    subs w9, w9, #1
    b.eq Lk5_pvp_tail

    ld1w {z0.s-z3.s},   pn8/z, [x1, #0, mul vl]
    ld1w {z16.s-z19.s}, pn8/z, [x0, #0, mul vl]
    fmopa za0.s, p0/m, p0/m, z23.s, z4.s
    fmopa za1.s, p0/m, p0/m, z23.s, z5.s
    fmopa za2.s, p0/m, p0/m, z23.s, z6.s
    fmopa za3.s, p0/m, p0/m, z23.s, z7.s
    ld1w {z20.s-z23.s}, pn8/z, [x0, #4, mul vl]
    add x0, x0, #512
    b Lk5_pvp_loop

Lk5_pvp_tail:
    fmopa za0.s, p0/m, p0/m, z23.s, z4.s
    fmopa za1.s, p0/m, p0/m, z23.s, z5.s
    fmopa za2.s, p0/m, p0/m, z23.s, z6.s
    fmopa za3.s, p0/m, p0/m, z23.s, z7.s

    tst w6, #2
    b.eq Lk5_pvp_store_out

    ld1w {z28.s}, p0/z, [x3]
    mov w12, #0
Lk5_pvp_scale_inv:
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    fmul z0.s,  z0.s,  z28.s
    fmul z1.s,  z1.s,  z28.s
    fmul z2.s,  z2.s,  z28.s
    fmul z3.s,  z3.s,  z28.s
    fmul z4.s,  z4.s,  z28.s
    fmul z5.s,  z5.s,  z28.s
    fmul z6.s,  z6.s,  z28.s
    fmul z7.s,  z7.s,  z28.s
    fmul z16.s, z16.s, z28.s
    fmul z17.s, z17.s, z28.s
    fmul z18.s, z18.s, z28.s
    fmul z19.s, z19.s, z28.s
    fmul z20.s, z20.s, z28.s
    fmul z21.s, z21.s, z28.s
    fmul z22.s, z22.s, z28.s
    fmul z23.s, z23.s, z28.s
    mova za0v.s[w12, 0:3], {z0.s-z3.s}
    mova za1v.s[w12, 0:3], {z4.s-z7.s}
    mova za2v.s[w12, 0:3], {z16.s-z19.s}
    mova za3v.s[w12, 0:3], {z20.s-z23.s}
    add w12, w12, #4
    cmp w12, #16
    b.lt Lk5_pvp_scale_inv

    mov w12, #0
Lk5_pvp_store_rows:
    mova {z0.s-z3.s},   za0h.s[w12, 0:3]
    mova {z4.s-z7.s},   za1h.s[w12, 0:3]
    mova {z16.s-z19.s}, za2h.s[w12, 0:3]
    mova {z20.s-z23.s}, za3h.s[w12, 0:3]
    st1w {z0.s},  p0, [x5, #0, mul vl]
    st1w {z4.s},  p0, [x5, #1, mul vl]
    st1w {z16.s}, p0, [x5, #2, mul vl]
    st1w {z20.s}, p0, [x5, #3, mul vl]
    st1w {z1.s},  p0, [x5, #4, mul vl]
    st1w {z5.s},  p0, [x5, #5, mul vl]
    st1w {z17.s}, p0, [x5, #6, mul vl]
    st1w {z21.s}, p0, [x5, #7, mul vl]
    add x5, x5, #512
    st1w {z2.s},  p0, [x5, #0, mul vl]
    st1w {z6.s},  p0, [x5, #1, mul vl]
    st1w {z18.s}, p0, [x5, #2, mul vl]
    st1w {z22.s}, p0, [x5, #3, mul vl]
    st1w {z3.s},  p0, [x5, #4, mul vl]
    st1w {z7.s},  p0, [x5, #5, mul vl]
    st1w {z19.s}, p0, [x5, #6, mul vl]
    st1w {z23.s}, p0, [x5, #7, mul vl]
    add x5, x5, #512
    add w12, w12, #4
    cmp w12, #16
    b.lt Lk5_pvp_store_rows
    b Lk5_pvp_next

Lk5_pvp_store_out:
    mov w12, #0
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s-z3.s},   pn8, [x4,  #0, mul vl]
    st1w {z4.s-z7.s},   pn8, [x10, #0, mul vl]
    st1w {z16.s-z19.s}, pn8, [x11, #0, mul vl]
    st1w {z20.s-z23.s}, pn8, [x13, #0, mul vl]

    mov w12, #4
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s-z3.s},   pn8, [x4,  #4, mul vl]
    st1w {z4.s-z7.s},   pn8, [x10, #4, mul vl]
    st1w {z16.s-z19.s}, pn8, [x11, #4, mul vl]
    st1w {z20.s-z23.s}, pn8, [x13, #4, mul vl]

    mov w12, #8
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s-z3.s},   pn8, [x4,  #8, mul vl]
    st1w {z4.s-z7.s},   pn8, [x10, #8, mul vl]
    st1w {z16.s-z19.s}, pn8, [x11, #8, mul vl]
    st1w {z20.s-z23.s}, pn8, [x13, #8, mul vl]

    mov w12, #12
    mova {z0.s-z3.s},   za0v.s[w12, 0:3]
    mova {z4.s-z7.s},   za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s-z3.s},   pn8, [x4,  #12, mul vl]
    st1w {z4.s-z7.s},   pn8, [x10, #12, mul vl]
    st1w {z16.s-z19.s}, pn8, [x11, #12, mul vl]
    st1w {z20.s-z23.s}, pn8, [x13, #12, mul vl]

Lk5_pvp_next:
    add x2, x2, #64
    add x3, x3, #64
    add x4, x4, #4096
    subs w15, w15, #1
    b.ne Lk5_pvp_mb
    ret
