#pragma once
#include <arm_neon.h>
#include <arm_sme.h>
#include <arm_sve.h>
#include <cmath>
#include <cstdint>

// ============================================================================
// HumanityAI K5-SME2-FP32 — Kernel ARM SME2.1 + NEON puro FP32 (Categoria B)
// Progettato tramite Humanity 1 (Apex + Nova + Core) e profilato iterativamente su M5 Max:
// 1. k5_pack_a_2v (assembly SME2): ld1w 2-vec contiguo + uzp1/uzp2 + mova zaNh
//    4-vec + scarico verticale srotolato mova 4-vec (~2x piu' veloce di pack_a_ld2).
// 2. prescale_ws_f64 (NEON FP64) + k5_pack_w_panel_2v (assembly SME2 8 righe):
//    elimina 65.536 conversioni double scalari, usa ld1rw + mova zaNh 4-vec +
//    scarico verticale srotolato mova 4-vec su pannello compatto HBN=128 (1 MiB = 1/8 di W).
// 3. k5_gemm2v_panel (assembly SME2): intero pannello 64x128 (8 blocchi 32x32)
//    fuso con serpentine su n tra m=0 e m=32 (riusa W[96..127] tra m=0/32 e W[0..31]
//    tra m0/m0+64), prologo warm-up prefetcher + 4-ahead pipeline 170x12 con ld1w 2-vec
//    (128 B = 1 cache line Apple Silicon) e offset centrati #-8..#+14.
// 4. softmax_k5_neon + k5_softmax_exp_panel_64 (assembly NEON puro): tutti e 4 i
//    blocchi mb=0..3 fusi in 1 chiamata, 11 costanti caricate 1 volta sola, ZERO
//    register spill, 100% fmla vec-vec su 4 pipe, magic-shift IEEE-754 (12583039.f).
// 5. k5_pv_panel_64 (assembly SME2): tutti e 4 i blocchi mb=0..3 fusi in 1 chiamata,
//    unroll 8 passi j doppio buffering 4-vec + load/scale/store srotolati.
// Output: BIT-IDENTICO a K4 e Codex cx (0 differenze bit-per-bit su 65.536 float).
// ============================================================================
namespace humanity_k5 {

constexpr int HBN = 128; // Pannello compatto W: 128x2048 FP32 = 1 MiB (1/8 di W)
constexpr int HBM = 64;  // Macro-blocco M: tile_t = 64x128 FP32 = 32 KiB in L1D
static_assert(M == 1024 && K == 2048 && N == 1024 && D == 64 && G == 64);

alignas(16384) static float act[M * K];
alignas(16384) static float wp_store[HBN * K + 512];
static float* const wp = wp_store + 512; // Sfasamento anti-conflict rispetto ad act
alignas(128) static float out_t[(M / 16) * D * 16];

extern "C" void k5_pack_a_2v(const float* a_src, float* a_dst)
    __arm_streaming __arm_out("za");

extern "C" void k5_pack_w_panel_2v(const uint8_t* w_panel_src, const float* ws_scaled,
                                   float* w_dst, int hbn_blocks32)
    __arm_streaming __arm_out("za");

extern "C" void k5_gemm2v_panel(const float* aa, const float* ww, float* z)
    __arm_streaming __arm_out("za");

extern "C" void k5_softmax_exp_panel_64(float* tile_t, const float* np_64, float* sm_64);

extern "C" void k5_pv_panel_64(const float* tile_t, const float* v_pan,
                               const float* factor_arr, const float* inv_arr,
                               float* out_t_m0, float* out_mat_m0,
                               int mode_flags) __arm_streaming __arm_out("za");

// Esponenziale NEON per x <= 0: magic-shift IEEE-754 (12583039.f = 1.5*2^23 + 127)
static inline float32x4_t expneg_k5_neon(float32x4_t x) {
  x = vmaxq_f32(x, vdupq_n_f32(-86.f));
  const float32x4_t magic = vdupq_n_f32(12583039.f);
  float32x4_t z = vfmaq_n_f32(magic, x, 1.4426950408889634f);
  float32x4_t k = vsubq_f32(z, magic);
  float32x4_t t = vfmsq_n_f32(x, k, 0.693145751953125f);
  t = vfmsq_n_f32(t, k, 1.428606765330187045e-6f);
  float32x4_t p = vfmaq_n_f32(vdupq_n_f32(8.375128731e-3f), t, 1.394858118e-3f);
  p = vfmaq_f32(vdupq_n_f32(4.166621715e-2f), p, t);
  p = vfmaq_f32(vdupq_n_f32(1.666641533e-1f), p, t);
  p = vfmaq_f32(vdupq_n_f32(0.5f), p, t);
  p = vfmaq_f32(vdupq_n_f32(1.f), p, t);
  p = vfmaq_f32(vdupq_n_f32(1.f), p, t);
  int32x4_t bits = vshlq_n_s32(vreinterpretq_s32_f32(z), 23);
  return vmulq_f32(p, vreinterpretq_f32_s32(bits));
}

// Pre-scala vettoriale FP64 in NEON (bit-identica a float(double(ws)*inv_sqrt_k))
__attribute__((noinline))
static void prescale_ws_f64(int n0, const float* __restrict ws_src,
                            float* __restrict ws_dst, double inv_sqrt_k) {
  const float64x2_t v_inv = vdupq_n_f64(inv_sqrt_k);
  const float* src = ws_src + n0 * G;
  constexpr int total = HBN * G; // 8192 float = 32 KiB in L1D
  for (int i = 0; i < total; i += 8) {
    float32x4_t a0 = vld1q_f32(src + i);
    float32x4_t a1 = vld1q_f32(src + i + 4);
    float64x2_t d0 = vmulq_f64(vcvt_f64_f32(vget_low_f32(a0)), v_inv);
    float64x2_t d1 = vmulq_f64(vcvt_high_f64_f32(a0), v_inv);
    float64x2_t d2 = vmulq_f64(vcvt_f64_f32(vget_low_f32(a1)), v_inv);
    float64x2_t d3 = vmulq_f64(vcvt_high_f64_f32(a1), v_inv);
    vst1q_f32(ws_dst + i,     vcombine_f32(vcvt_f32_f64(d0), vcvt_f32_f64(d1)));
    vst1q_f32(ws_dst + i + 4, vcombine_f32(vcvt_f32_f64(d2), vcvt_f32_f64(d3)));
  }
}

__arm_new("za") __arm_locally_streaming __attribute__((noinline))
static void pack_a_k5(const float* __restrict a_src, float* __restrict a_dst) {
  k5_pack_a_2v(a_src, a_dst);
}

__arm_new("za") __arm_locally_streaming __attribute__((noinline))
static void pack_w_k5_sme(int n0, const uint8_t* __restrict w_src,
                          const float* __restrict ws_scaled, float* __restrict w_dst) {
  k5_pack_w_panel_2v(w_src + n0 * (K / 2), ws_scaled, w_dst, HBN / 32);
}

__arm_new("za") __arm_locally_streaming __attribute__((noinline))
static void gemm_panel_k5(const float* __restrict aa, const float* __restrict ww,
                          float* __restrict z) {
  k5_gemm2v_panel(aa, ww, z);
}

__attribute__((noinline))
static void softmax_k5_neon(int m0, int n0, bool is_last,
                            float* __restrict tile_t,
                            float* __restrict peak_arr,
                            float* __restrict mass_arr,
                            float* __restrict factor_out,
                            float* __restrict inv_out) {
  alignas(64) float sm_all[HBM];

  // Passo 1: calcola massimi, aggiorna peak e factor per tutti e 4 i blocchi mb=0..3
  for (int mb = 0; mb < HBM / 16; mb++) {
    int m_base = m0 + mb * 16;
    float* s_col = tile_t + mb * (HBN * 16);

    float32x4_t maxima[4][4];
    for (int q = 0; q < 4; q++)
      for (int l = 0; l < 4; l++)
        maxima[q][l] = vld1q_f32(s_col + q * 16 + l * 4);
    #pragma clang loop unroll(disable)
    for (int j = 4; j < HBN; j += 4)
      for (int q = 0; q < 4; q++)
        for (int l = 0; l < 4; l++)
          maxima[q][l] = vmaxq_f32(maxima[q][l], vld1q_f32(s_col + (j + q) * 16 + l * 4));
    float32x4_t mx0 = vmaxq_f32(vmaxq_f32(maxima[0][0], maxima[1][0]), vmaxq_f32(maxima[2][0], maxima[3][0]));
    float32x4_t mx1 = vmaxq_f32(vmaxq_f32(maxima[0][1], maxima[1][1]), vmaxq_f32(maxima[2][1], maxima[3][1]));
    float32x4_t mx2 = vmaxq_f32(vmaxq_f32(maxima[0][2], maxima[1][2]), vmaxq_f32(maxima[2][2], maxima[3][2]));
    float32x4_t mx3 = vmaxq_f32(vmaxq_f32(maxima[0][3], maxima[1][3]), vmaxq_f32(maxima[2][3], maxima[3][3]));

    float32x4_t np0, np1, np2, np3, f0, f1, f2, f3;
    if (n0 == 0) {
      np0 = mx0; np1 = mx1; np2 = mx2; np3 = mx3;
      f0 = f1 = f2 = f3 = vdupq_n_f32(0.f);
    } else {
      float32x4_t op0 = vld1q_f32(peak_arr + m_base + 0);
      float32x4_t op1 = vld1q_f32(peak_arr + m_base + 4);
      float32x4_t op2 = vld1q_f32(peak_arr + m_base + 8);
      float32x4_t op3 = vld1q_f32(peak_arr + m_base + 12);
      np0 = vmaxq_f32(op0, mx0); np1 = vmaxq_f32(op1, mx1);
      np2 = vmaxq_f32(op2, mx2); np3 = vmaxq_f32(op3, mx3);
      f0 = expneg_k5_neon(vsubq_f32(op0, np0));
      f1 = expneg_k5_neon(vsubq_f32(op1, np1));
      f2 = expneg_k5_neon(vsubq_f32(op2, np2));
      f3 = expneg_k5_neon(vsubq_f32(op3, np3));
    }
    vst1q_f32(peak_arr + m_base + 0,  np0); vst1q_f32(peak_arr + m_base + 4,  np1);
    vst1q_f32(peak_arr + m_base + 8,  np2); vst1q_f32(peak_arr + m_base + 12, np3);
    vst1q_f32(factor_out + mb * 16 + 0,  f0); vst1q_f32(factor_out + mb * 16 + 4,  f1);
    vst1q_f32(factor_out + mb * 16 + 8,  f2); vst1q_f32(factor_out + mb * 16 + 12, f3);
  }

  // Passo 2: 1 sola chiamata assembly NEON per tutti e 4 i blocchi (64x128 exp + somme)
  k5_softmax_exp_panel_64(tile_t, peak_arr + m0, sm_all);

  // Passo 3: aggiorna mass (e inv su ultimo blocco) per tutti e 64 gli elementi
  const float32x4_t one = vdupq_n_f32(1.f);
  for (int i = 0; i < HBM; i += 4) {
    float32x4_t sm = vld1q_f32(sm_all + i);
    float32x4_t nm = (n0 == 0)
        ? sm
        : vfmaq_f32(sm, vld1q_f32(mass_arr + m0 + i), vld1q_f32(factor_out + i));
    vst1q_f32(mass_arr + m0 + i, nm);
    if (is_last) vst1q_f32(inv_out + i, vdivq_f32(one, nm));
  }
}

__arm_new("za") __arm_locally_streaming __attribute__((noinline))
static void pv_panel_k5(int m0, int n0, bool is_last,
                        const float* __restrict tile_t,
                        const float* __restrict v_pan,
                        const float* __restrict factor_arr,
                        const float* __restrict inv_arr,
                        float* __restrict out_t_base,
                        float* __restrict out_mat) {
  int flags = (n0 == 0 ? 1 : 0) | (is_last ? 2 : 0);
  k5_pv_panel_64(tile_t, v_pan, factor_arr, inv_arr,
                 out_t_base + (m0 / 16) * (D * 16), out_mat + m0 * D, flags);
}

__attribute__((noinline)) void evaluate() {
  if (svcntsw() != 16) abort();
  const double inv_sqrt_k = 1.0 / sqrt(double(K));
  pack_a_k5(a.data(), act);
  alignas(128) float tile_t[(HBM / 16) * HBN * 16]; // 32 KiB in L1D
  alignas(64)  float ws_scaled[HBN * G];            // 32 KiB in L1D
  alignas(64)  float factor_arr[HBM], inv_arr[HBM];
  for (int n0 = 0; n0 < N; n0 += HBN) {
    bool is_last = (n0 + HBN == N);
    prescale_ws_f64(n0, weightScale.data(), ws_scaled, inv_sqrt_k);
    pack_w_k5_sme(n0, w.data(), ws_scaled, wp);
    bool rev = ((n0 / HBN) & 1) != 0;
    const float* v_pan = v.data() + n0 * D;
    for (int step = 0; step < M / HBM; step++) {
      int m0 = rev ? (M - HBM - step * HBM) : (step * HBM);
      gemm_panel_k5(act + m0 * K, wp, tile_t);
      softmax_k5_neon(m0, n0, is_last, tile_t, peak.data(), mass.data(), factor_arr, inv_arr);
      pv_panel_k5(m0, n0, is_last, tile_t, v_pan, factor_arr, inv_arr, out_t, out.data());
    }
  }
}

} // namespace humanity_k5
