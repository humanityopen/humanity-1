#pragma once
#include <arm_neon.h>
#include <arm_sme.h>
#include <arm_sve.h>
#include <cmath>
#include <cstdint>

// ============================================================================
// HumanityAI K4-SME-FP32 — Kernel ARM SME2.1 puro FP32 (zero quantizzazione)
// ============================================================================
// Architettura ibrida SuperCore NEON 4-pipe + SME2.1 (SVL = 512 bit = 16 f32):
// 1. pack_a_ld2: trasposizione hardware 32x32 in ZA con caricamento svld2_f32
//    che separa in hardware indici k pari e dispari (elimina svzip da pack_w).
// 2. pack_w_nozip: dequantizzazione INT4->FP32 in SVE 512-bit (ld1b u32),
//    fusione esatta in FP64 di weightScale * (1/sqrt(K)) e trasposizione ZA.
//    Mantiene pannelli compatti HBN=128 (1 MB = 1/8 di W, mai l'intera W).
// 3. gemm_panel_col: FMOPA FP32 32x32 (svmopa_za32_f32_m) con svld1_vnum_f32
//    a offset immediato mul vl e scarico verticale (svst1_ver_za32) in tile_T
//    (32 KB in L1D), eliminando ogni trasposizione esplicita di P.
// 4. softmax_neon_cheb6: fuori da streaming mode sulle 4 pipe NEON del SuperCore,
//    max e somma paralleli su 16 righe (zero vmaxvq/vaddvq), expneg Chebyshev-6
//    + riduzione Cody-Waite (< 0.7 ULP, exp(0)=1 esatto).
// 5. pv_panel_sme: prodotto P x V in SME FMOPA FP32 (16x64 su 4 tile za0..za3),
//    accumulo out_t in L2 (256 KB) e normalizzazione finale 1/mass fusa
//    sull'ultimo pannello n0.
// ============================================================================
namespace humanity_sme_fp32 {

constexpr int HBN = 128; // Pannello compatto W (128x2048 FP32 = 1 MB = 1/8 di W)
constexpr int HBM = 64;  // Macro-blocco M (tile_T = 64x128 FP32 = 32 KB in L1D)

alignas(128) static float at[M * K];
alignas(128) static float wp[HBN * K];
alignas(128) static float out_t[(M / 16) * D * 16];

// Esponenziale NEON per x <= 0: Chebyshev grado 6 + riduzione Cody-Waite (< 0.7 ULP)
static inline float32x4_t expneg_cheb6_neon(float32x4_t x) {
  x = vmaxq_f32(x, vdupq_n_f32(-86.f));
  float32x4_t k = vrndnq_f32(vmulq_n_f32(x, 1.4426950408889634f));
  float32x4_t t = vfmsq_n_f32(x, k, 0.693145751953125f);
  t = vfmsq_n_f32(t, k, 1.428606765330187045e-6f);
  float32x4_t p = vfmaq_n_f32(vdupq_n_f32(8.375128731e-3f), t, 1.394858118e-3f);
  p = vfmaq_f32(vdupq_n_f32(4.166621715e-2f), p, t);
  p = vfmaq_f32(vdupq_n_f32(1.666641533e-1f), p, t);
  p = vfmaq_f32(vdupq_n_f32(0.5f), p, t);
  p = vfmaq_f32(vdupq_n_f32(1.f), p, t);
  p = vfmaq_f32(vdupq_n_f32(1.f), p, t);
  int32x4_t bits = vshlq_n_s32(vaddq_s32(vcvtq_s32_f32(k), vdupq_n_s32(127)), 23);
  return vmulq_f32(p, vreinterpretq_f32_s32(bits));
}

__arm_new("za") __arm_locally_streaming __attribute__((noinline))
static void pack_a_ld2(const float* __restrict a_src, float* __restrict a_dst) {
  const auto all = svptrue_b32();
  for (int m = 0; m < M; m += 32) {
    float* dst_m = a_dst + m * K;
    for (int k = 0; k < K; k += 32) {
      const float* row0 = a_src + m * K + k;
      const float* row1 = row0 + 16 * K;
      for (int i = 0; i < 16; i += 2) {
        svfloat32x2_t p0 = svld2_f32(all, row0 + i * K);
        svfloat32x2_t p1 = svld2_f32(all, row0 + (i + 1) * K);
        svwrite_hor_za32_f32_m(0, i,     all, svget2(p0, 0));
        svwrite_hor_za32_f32_m(2, i,     all, svget2(p0, 1));
        svwrite_hor_za32_f32_m(0, i + 1, all, svget2(p1, 0));
        svwrite_hor_za32_f32_m(2, i + 1, all, svget2(p1, 1));
      }
      for (int i = 0; i < 16; i += 2) {
        svfloat32x2_t p0 = svld2_f32(all, row1 + i * K);
        svfloat32x2_t p1 = svld2_f32(all, row1 + (i + 1) * K);
        svwrite_hor_za32_f32_m(1, i,     all, svget2(p0, 0));
        svwrite_hor_za32_f32_m(3, i,     all, svget2(p0, 1));
        svwrite_hor_za32_f32_m(1, i + 1, all, svget2(p1, 0));
        svwrite_hor_za32_f32_m(3, i + 1, all, svget2(p1, 1));
      }
      float* d0 = dst_m + k * 32;
      float* d1 = d0 + 16 * 32;
      for (int j = 0; j < 16; j++) {
        svst1_ver_za32(0, j, all, d0 + j * 32);
        svst1_ver_za32(1, j, all, d0 + j * 32 + 16);
      }
      for (int j = 0; j < 16; j++) {
        svst1_ver_za32(2, j, all, d1 + j * 32);
        svst1_ver_za32(3, j, all, d1 + j * 32 + 16);
      }
    }
  }
}

__arm_new("za") __arm_locally_streaming __attribute__((noinline))
static void pack_w_nozip(int n0, const uint8_t* __restrict w_src,
                         const float* __restrict ws_src, float* __restrict w_dst,
                         double inv_sqrt_k) {
  const auto all = svptrue_b32();
  const svuint32_t mask15 = svdup_u32(15u);
  const svint32_t bias8 = svdup_s32(8);
  for (int n = 0; n < HBN; n += 32) {
    float* dst_n = w_dst + n * K;
    for (int g = 0; g < G; g++) {
      for (int i = 0; i < 16; i += 2) {
        int h0 = n0 + n + i, h1 = h0 + 1;
        svuint32_t r0 = svld1ub_u32(all, w_src + h0 * (K / 2) + 16 * g);
        svuint32_t r1 = svld1ub_u32(all, w_src + h1 * (K / 2) + 16 * g);
        svint32_t lo0 = svsub_s32_x(all, svreinterpret_s32_u32(svand_u32_x(all, r0, mask15)), bias8);
        svint32_t hi0 = svsub_s32_x(all, svreinterpret_s32_u32(svlsr_n_u32_x(all, r0, 4)), bias8);
        svint32_t lo1 = svsub_s32_x(all, svreinterpret_s32_u32(svand_u32_x(all, r1, mask15)), bias8);
        svint32_t hi1 = svsub_s32_x(all, svreinterpret_s32_u32(svlsr_n_u32_x(all, r1, 4)), bias8);
        svfloat32_t sc0 = svdup_f32(float(double(ws_src[h0 * G + g]) * inv_sqrt_k));
        svfloat32_t sc1 = svdup_f32(float(double(ws_src[h1 * G + g]) * inv_sqrt_k));
        svwrite_hor_za32_f32_m(0, i,     all, svmul_f32_x(all, svcvt_f32_s32_x(all, lo0), sc0));
        svwrite_hor_za32_f32_m(2, i,     all, svmul_f32_x(all, svcvt_f32_s32_x(all, hi0), sc0));
        svwrite_hor_za32_f32_m(0, i + 1, all, svmul_f32_x(all, svcvt_f32_s32_x(all, lo1), sc1));
        svwrite_hor_za32_f32_m(2, i + 1, all, svmul_f32_x(all, svcvt_f32_s32_x(all, hi1), sc1));
      }
      for (int i = 0; i < 16; i += 2) {
        int h0 = n0 + n + 16 + i, h1 = h0 + 1;
        svuint32_t r0 = svld1ub_u32(all, w_src + h0 * (K / 2) + 16 * g);
        svuint32_t r1 = svld1ub_u32(all, w_src + h1 * (K / 2) + 16 * g);
        svint32_t lo0 = svsub_s32_x(all, svreinterpret_s32_u32(svand_u32_x(all, r0, mask15)), bias8);
        svint32_t hi0 = svsub_s32_x(all, svreinterpret_s32_u32(svlsr_n_u32_x(all, r0, 4)), bias8);
        svint32_t lo1 = svsub_s32_x(all, svreinterpret_s32_u32(svand_u32_x(all, r1, mask15)), bias8);
        svint32_t hi1 = svsub_s32_x(all, svreinterpret_s32_u32(svlsr_n_u32_x(all, r1, 4)), bias8);
        svfloat32_t sc0 = svdup_f32(float(double(ws_src[h0 * G + g]) * inv_sqrt_k));
        svfloat32_t sc1 = svdup_f32(float(double(ws_src[h1 * G + g]) * inv_sqrt_k));
        svwrite_hor_za32_f32_m(1, i,     all, svmul_f32_x(all, svcvt_f32_s32_x(all, lo0), sc0));
        svwrite_hor_za32_f32_m(3, i,     all, svmul_f32_x(all, svcvt_f32_s32_x(all, hi0), sc0));
        svwrite_hor_za32_f32_m(1, i + 1, all, svmul_f32_x(all, svcvt_f32_s32_x(all, lo1), sc1));
        svwrite_hor_za32_f32_m(3, i + 1, all, svmul_f32_x(all, svcvt_f32_s32_x(all, hi1), sc1));
      }
      float* d0 = dst_n + g * 1024;
      float* d1 = d0 + 512;
      for (int j = 0; j < 16; j++) {
        svst1_ver_za32(0, j, all, d0 + j * 32);
        svst1_ver_za32(1, j, all, d0 + j * 32 + 16);
      }
      for (int j = 0; j < 16; j++) {
        svst1_ver_za32(2, j, all, d1 + j * 32);
        svst1_ver_za32(3, j, all, d1 + j * 32 + 16);
      }
    }
  }
}

__arm_new("za") __arm_locally_streaming __attribute__((noinline))
static void gemm_panel_col(const float* __restrict a_blk,
                           const float* __restrict w_pan,
                           float* __restrict tile_t) {
  const auto all = svptrue_b32();
  for (int m = 0; m < HBM; m += 32) {
    const float* ap0 = a_blk + m * K;
    float* dst_lo = tile_t + (m / 16) * (HBN * 16);
    float* dst_hi = tile_t + (m / 16 + 1) * (HBN * 16);
    for (int n = 0; n < HBN; n += 32) {
      const float* ap = ap0;
      const float* bp = w_pan + n * K;
      svzero_za();
      for (int t = 0; t < K; t += 4) {
        svfloat32_t a0 = svld1_vnum_f32(all, ap, 0), a1 = svld1_vnum_f32(all, ap, 1);
        svfloat32_t b0 = svld1_vnum_f32(all, bp, 0), b1 = svld1_vnum_f32(all, bp, 1);
        svmopa_za32_f32_m(0, all, all, a0, b0); svmopa_za32_f32_m(1, all, all, a0, b1);
        svmopa_za32_f32_m(2, all, all, a1, b0); svmopa_za32_f32_m(3, all, all, a1, b1);

        svfloat32_t a2 = svld1_vnum_f32(all, ap, 2), a3 = svld1_vnum_f32(all, ap, 3);
        svfloat32_t b2 = svld1_vnum_f32(all, bp, 2), b3 = svld1_vnum_f32(all, bp, 3);
        svmopa_za32_f32_m(0, all, all, a2, b2); svmopa_za32_f32_m(1, all, all, a2, b3);
        svmopa_za32_f32_m(2, all, all, a3, b2); svmopa_za32_f32_m(3, all, all, a3, b3);

        svfloat32_t a4 = svld1_vnum_f32(all, ap, 4), a5 = svld1_vnum_f32(all, ap, 5);
        svfloat32_t b4 = svld1_vnum_f32(all, bp, 4), b5 = svld1_vnum_f32(all, bp, 5);
        svmopa_za32_f32_m(0, all, all, a4, b4); svmopa_za32_f32_m(1, all, all, a4, b5);
        svmopa_za32_f32_m(2, all, all, a5, b4); svmopa_za32_f32_m(3, all, all, a5, b5);

        svfloat32_t a6 = svld1_vnum_f32(all, ap, 6), a7 = svld1_vnum_f32(all, ap, 7);
        svfloat32_t b6 = svld1_vnum_f32(all, bp, 6), b7 = svld1_vnum_f32(all, bp, 7);
        svmopa_za32_f32_m(0, all, all, a6, b6); svmopa_za32_f32_m(1, all, all, a6, b7);
        svmopa_za32_f32_m(2, all, all, a7, b6); svmopa_za32_f32_m(3, all, all, a7, b7);

        ap += 128; bp += 128;
      }
      for (int j = 0; j < 16; j++) {
        svst1_ver_za32(0, j, all, dst_lo + (n + j) * 16);
        svst1_ver_za32(1, j, all, dst_lo + (n + 16 + j) * 16);
        svst1_ver_za32(2, j, all, dst_hi + (n + j) * 16);
        svst1_ver_za32(3, j, all, dst_hi + (n + 16 + j) * 16);
      }
    }
  }
}

__attribute__((noinline))
static void softmax_neon_cheb6(int m0, int n0, bool is_last,
                               float* __restrict tile_t,
                               float* __restrict peak_arr,
                               float* __restrict mass_arr,
                               float* __restrict factor_out,
                               float* __restrict inv_out) {
  for (int mb = 0; mb < HBM / 16; mb++) {
    int m_base = m0 + mb * 16;
    float* s_col = tile_t + mb * (HBN * 16);

    float32x4_t mx0 = vld1q_f32(s_col + 0), mx1 = vld1q_f32(s_col + 4);
    float32x4_t mx2 = vld1q_f32(s_col + 8), mx3 = vld1q_f32(s_col + 12);
    for (int j = 1; j < HBN; j++) {
      const float* sp = s_col + j * 16;
      mx0 = vmaxq_f32(mx0, vld1q_f32(sp + 0));
      mx1 = vmaxq_f32(mx1, vld1q_f32(sp + 4));
      mx2 = vmaxq_f32(mx2, vld1q_f32(sp + 8));
      mx3 = vmaxq_f32(mx3, vld1q_f32(sp + 12));
    }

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
      f0 = expneg_cheb6_neon(vsubq_f32(op0, np0));
      f1 = expneg_cheb6_neon(vsubq_f32(op1, np1));
      f2 = expneg_cheb6_neon(vsubq_f32(op2, np2));
      f3 = expneg_cheb6_neon(vsubq_f32(op3, np3));
    }
    vst1q_f32(peak_arr + m_base + 0,  np0); vst1q_f32(peak_arr + m_base + 4,  np1);
    vst1q_f32(peak_arr + m_base + 8,  np2); vst1q_f32(peak_arr + m_base + 12, np3);
    vst1q_f32(factor_out + mb * 16 + 0,  f0); vst1q_f32(factor_out + mb * 16 + 4,  f1);
    vst1q_f32(factor_out + mb * 16 + 8,  f2); vst1q_f32(factor_out + mb * 16 + 12, f3);

    float32x4_t sm0 = vdupq_n_f32(0.f), sm1 = vdupq_n_f32(0.f);
    float32x4_t sm2 = vdupq_n_f32(0.f), sm3 = vdupq_n_f32(0.f);
    for (int j = 0; j < HBN; j += 2) {
      float* sp0 = s_col + j * 16;
      float* sp1 = sp0 + 16;
      float32x4_t q0 = expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp0 + 0),  np0));
      float32x4_t q1 = expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp0 + 4),  np1));
      float32x4_t q2 = expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp0 + 8),  np2));
      float32x4_t q3 = expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp0 + 12), np3));
      float32x4_t r0 = expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp1 + 0),  np0));
      float32x4_t r1 = expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp1 + 4),  np1));
      float32x4_t r2 = expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp1 + 8),  np2));
      float32x4_t r3 = expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp1 + 12), np3));
      sm0 = vaddq_f32(sm0, vaddq_f32(q0, r0));
      sm1 = vaddq_f32(sm1, vaddq_f32(q1, r1));
      sm2 = vaddq_f32(sm2, vaddq_f32(q2, r2));
      sm3 = vaddq_f32(sm3, vaddq_f32(q3, r3));
      vst1q_f32(sp0 + 0, q0); vst1q_f32(sp0 + 4, q1);
      vst1q_f32(sp0 + 8, q2); vst1q_f32(sp0 + 12, q3);
      vst1q_f32(sp1 + 0, r0); vst1q_f32(sp1 + 4, r1);
      vst1q_f32(sp1 + 8, r2); vst1q_f32(sp1 + 12, r3);
    }

    float32x4_t nm0, nm1, nm2, nm3;
    if (n0 == 0) {
      nm0 = sm0; nm1 = sm1; nm2 = sm2; nm3 = sm3;
    } else {
      nm0 = vfmaq_f32(sm0, vld1q_f32(mass_arr + m_base + 0),  f0);
      nm1 = vfmaq_f32(sm1, vld1q_f32(mass_arr + m_base + 4),  f1);
      nm2 = vfmaq_f32(sm2, vld1q_f32(mass_arr + m_base + 8),  f2);
      nm3 = vfmaq_f32(sm3, vld1q_f32(mass_arr + m_base + 12), f3);
    }
    vst1q_f32(mass_arr + m_base + 0,  nm0); vst1q_f32(mass_arr + m_base + 4,  nm1);
    vst1q_f32(mass_arr + m_base + 8,  nm2); vst1q_f32(mass_arr + m_base + 12, nm3);

    if (is_last) {
      float32x4_t one = vdupq_n_f32(1.f);
      vst1q_f32(inv_out + mb * 16 + 0,  vdivq_f32(one, nm0));
      vst1q_f32(inv_out + mb * 16 + 4,  vdivq_f32(one, nm1));
      vst1q_f32(inv_out + mb * 16 + 8,  vdivq_f32(one, nm2));
      vst1q_f32(inv_out + mb * 16 + 12, vdivq_f32(one, nm3));
    }
  }
}

__arm_new("za") __arm_locally_streaming __attribute__((noinline))
static void pv_panel_sme(int m0, int n0, bool is_last,
                         const float* __restrict tile_t,
                         const float* __restrict v_pan,
                         const float* __restrict factor_arr,
                         const float* __restrict inv_arr,
                         float* __restrict out_t_base,
                         float* __restrict out_mat) {
  const auto all = svptrue_b32();
  for (int mb = 0; mb < HBM / 16; mb++) {
    int m_base = m0 + mb * 16;
    const float* sp = tile_t + mb * (HBN * 16);
    float* out_t_block = out_t_base + (m_base / 16) * (D * 16);

    if (n0 == 0) {
      svzero_za();
    } else {
      svfloat32_t v_factor = svld1_f32(all, factor_arr + mb * 16);
      for (int c = 0; c < 16; c++) {
        svwrite_ver_za32_f32_m(0, c, all, svmul_f32_x(all, svld1_f32(all, out_t_block + c * 16), v_factor));
        svwrite_ver_za32_f32_m(1, c, all, svmul_f32_x(all, svld1_f32(all, out_t_block + (16 + c) * 16), v_factor));
        svwrite_ver_za32_f32_m(2, c, all, svmul_f32_x(all, svld1_f32(all, out_t_block + (32 + c) * 16), v_factor));
        svwrite_ver_za32_f32_m(3, c, all, svmul_f32_x(all, svld1_f32(all, out_t_block + (48 + c) * 16), v_factor));
      }
    }

    const float* vp = v_pan;
    for (int j = 0; j < HBN; j += 4) {
      #pragma clang loop unroll(full)
      for (int s = 0; s < 2; s++) {
        svfloat32_t q0 = svld1_vnum_f32(all, sp, 0);
        svfloat32_t q1 = svld1_vnum_f32(all, sp, 1);
        svmopa_za32_f32_m(0, all, all, q0, svld1_vnum_f32(all, vp, 0));
        svmopa_za32_f32_m(1, all, all, q0, svld1_vnum_f32(all, vp, 1));
        svmopa_za32_f32_m(2, all, all, q0, svld1_vnum_f32(all, vp, 2));
        svmopa_za32_f32_m(3, all, all, q0, svld1_vnum_f32(all, vp, 3));
        svmopa_za32_f32_m(0, all, all, q1, svld1_vnum_f32(all, vp, 4));
        svmopa_za32_f32_m(1, all, all, q1, svld1_vnum_f32(all, vp, 5));
        svmopa_za32_f32_m(2, all, all, q1, svld1_vnum_f32(all, vp, 6));
        svmopa_za32_f32_m(3, all, all, q1, svld1_vnum_f32(all, vp, 7));
        sp += 32;
        vp += 128;
      }
    }

    if (!is_last) {
      for (int c = 0; c < 16; c++) {
        svst1_ver_za32(0, c, all, out_t_block + c * 16);
        svst1_ver_za32(1, c, all, out_t_block + (16 + c) * 16);
        svst1_ver_za32(2, c, all, out_t_block + (32 + c) * 16);
        svst1_ver_za32(3, c, all, out_t_block + (48 + c) * 16);
      }
    } else {
      svfloat32_t v_inv = svld1_f32(all, inv_arr + mb * 16);
      for (int c = 0; c < 16; c++) {
        svwrite_ver_za32_f32_m(0, c, all, svmul_f32_x(all, svread_ver_za32_f32_m(svundef_f32(), all, 0, c), v_inv));
        svwrite_ver_za32_f32_m(1, c, all, svmul_f32_x(all, svread_ver_za32_f32_m(svundef_f32(), all, 1, c), v_inv));
        svwrite_ver_za32_f32_m(2, c, all, svmul_f32_x(all, svread_ver_za32_f32_m(svundef_f32(), all, 2, c), v_inv));
        svwrite_ver_za32_f32_m(3, c, all, svmul_f32_x(all, svread_ver_za32_f32_m(svundef_f32(), all, 3, c), v_inv));
      }
      for (int r = 0; r < 16; r++) {
        float* orow = out_mat + (m_base + r) * D;
        svst1_hor_za32(0, r, all, orow);
        svst1_hor_za32(1, r, all, orow + 16);
        svst1_hor_za32(2, r, all, orow + 32);
        svst1_hor_za32(3, r, all, orow + 48);
      }
    }
  }
}

__attribute__((noinline)) void evaluate() {
  if (svcntsw() != 16) abort();
  const double inv_sqrt_k = 1.0 / sqrt(double(K));
  pack_a_ld2(a.data(), at);
  alignas(128) float tile_t[(HBM / 16) * HBN * 16]; // 32 KB L1D
  alignas(64) float factor_arr[HBM], inv_arr[HBM];
  for (int n0 = 0; n0 < N; n0 += HBN) {
    bool is_last = (n0 + HBN == N);
    pack_w_nozip(n0, w.data(), weightScale.data(), wp, inv_sqrt_k);
    bool rev = ((n0 / HBN) & 1) != 0;
    const float* v_pan = v.data() + n0 * D;
    for (int step = 0; step < M / HBM; step++) {
      int m0 = rev ? (M - HBM - step * HBM) : (step * HBM);
      gemm_panel_col(at + m0 * K, wp, tile_t);
      softmax_neon_cheb6(m0, n0, is_last, tile_t, peak.data(), mass.data(), factor_arr, inv_arr);
      pv_panel_sme(m0, n0, is_last, tile_t, v_pan, factor_arr, inv_arr, out_t, out.data());
    }
  }
}

} // namespace humanity_sme_fp32
