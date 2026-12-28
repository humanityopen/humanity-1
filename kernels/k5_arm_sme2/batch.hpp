// Codex variant of HumanityAI K4 FP32. Original K4 routines retained for packing, polynomial and P x V.
#pragma once
namespace codex_s3 {
namespace ref=humanity_sme_fp32;
constexpr int rows=ref::HBM,cols=ref::HBN;
static_assert(M==1024&&K==2048&&N==1024&&D==64&&rows==64&&cols==128);
alignas(16384) static float act[M*K];
alignas(16384) static float store[cols*K+512];
static float* const weights=store+512;
alignas(128) static float partial[M*D];
extern "C" void batch32(const float*,const float*,float*,float*) __arm_streaming __arm_out("za");

__arm_new("za") __arm_locally_streaming __attribute__((noinline))
static void panel(const float* __restrict aa,const float* __restrict ww,float* __restrict z){
  for(int m=0;m<rows;m+=32)for(int n=0;n<cols;n+=32){
    const float* ap=aa+m*K; const float* bp=ww+n*K;
    float *lo=z+m*cols+n*16,*hi=lo+16*cols;
    batch32(ap,bp,lo,hi);
  }
}
__attribute__((noinline))
static void softmax_neon_cheb6(int m0, int n0, bool is_last,
                               float* __restrict tile_t,
                               float* __restrict peak_arr,
                               float* __restrict mass_arr,
                               float* __restrict factor_out,
                               float* __restrict inv_out) {
  for (int mb = 0; mb < rows / 16; mb++) {
    int m_base = m0 + mb * 16;
    float* s_col = tile_t + mb * (cols * 16);

    // 4 independent partial maxima per lane. K4 order retained for all sums.
    float32x4_t maxima[4][4];
    for(int q=0;q<4;q++)for(int l=0;l<4;l++)maxima[q][l]=vld1q_f32(s_col+q*16+l*4);
    #pragma clang loop unroll(disable)
    for(int j=4;j<cols;j+=4){
      for(int q=0;q<4;q++)for(int l=0;l<4;l++)
        maxima[q][l]=vmaxq_f32(maxima[q][l],vld1q_f32(s_col+(j+q)*16+l*4));
    }
    float32x4_t mx[4];
    for(int l=0;l<4;l++)mx[l]=vmaxq_f32(vmaxq_f32(maxima[0][l],maxima[1][l]),vmaxq_f32(maxima[2][l],maxima[3][l]));
    auto mx0=mx[0],mx1=mx[1],mx2=mx[2],mx3=mx[3];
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
      f0 = ref::expneg_cheb6_neon(vsubq_f32(op0, np0));
      f1 = ref::expneg_cheb6_neon(vsubq_f32(op1, np1));
      f2 = ref::expneg_cheb6_neon(vsubq_f32(op2, np2));
      f3 = ref::expneg_cheb6_neon(vsubq_f32(op3, np3));
    }
    vst1q_f32(peak_arr + m_base + 0,  np0); vst1q_f32(peak_arr + m_base + 4,  np1);
    vst1q_f32(peak_arr + m_base + 8,  np2); vst1q_f32(peak_arr + m_base + 12, np3);
    vst1q_f32(factor_out + mb * 16 + 0,  f0); vst1q_f32(factor_out + mb * 16 + 4,  f1);
    vst1q_f32(factor_out + mb * 16 + 8,  f2); vst1q_f32(factor_out + mb * 16 + 12, f3);

    float32x4_t sm0 = vdupq_n_f32(0.f), sm1 = vdupq_n_f32(0.f);
    float32x4_t sm2 = vdupq_n_f32(0.f), sm3 = vdupq_n_f32(0.f);
    for (int j = 0; j < cols; j += 2) {
      float* sp0 = s_col + j * 16;
      float* sp1 = sp0 + 16;
      float32x4_t q0 = ref::expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp0 + 0),  np0));
      float32x4_t q1 = ref::expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp0 + 4),  np1));
      float32x4_t q2 = ref::expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp0 + 8),  np2));
      float32x4_t q3 = ref::expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp0 + 12), np3));
      float32x4_t r0 = ref::expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp1 + 0),  np0));
      float32x4_t r1 = ref::expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp1 + 4),  np1));
      float32x4_t r2 = ref::expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp1 + 8),  np2));
      float32x4_t r3 = ref::expneg_cheb6_neon(vsubq_f32(vld1q_f32(sp1 + 12), np3));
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

__attribute__((noinline)) void evaluate(){
  if(svcntsw()!=16)abort();
  ref::pack_a_ld2(a.data(),act);
  alignas(128) float z[rows*cols],f[rows],inv[rows];
  for(int n=0;n<N;n+=cols){
    ref::pack_w_nozip(n,w.data(),weightScale.data(),weights,1.0/sqrt(double(K)));
    const bool last=n+cols==N;
    for(int b=0;b<M;b+=rows){
      int m=((n/cols)&1)?M-b-rows:b;
      panel(act+m*K,weights,z);
      softmax_neon_cheb6(m,n,last,z,peak.data(),mass.data(),f,inv);
      ref::pv_panel_sme(m,n,last,z,v.data()+n*D,f,inv,partial,out.data());
    }
  }
}
}
