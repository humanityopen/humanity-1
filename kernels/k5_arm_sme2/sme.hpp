#include <arm_sve.h>
#include <arm_sme.h>
namespace matrix {
alignas(128) static float at[M*K],wp[BN*K];
static inline void transpose4(float32x4_t a,float32x4_t b,float32x4_t c,float32x4_t d,float* dst){
 auto x=vtrn1q_f32(a,b),y=vtrn2q_f32(a,b),z=vtrn1q_f32(c,d),t=vtrn2q_f32(c,d);
 vst1q_f32(dst,vcombine_f32(vget_low_f32(x),vget_low_f32(z)));
 vst1q_f32(dst+32,vcombine_f32(vget_low_f32(y),vget_low_f32(t)));
 vst1q_f32(dst+64,vcombine_f32(vget_high_f32(x),vget_high_f32(z)));
 vst1q_f32(dst+96,vcombine_f32(vget_high_f32(y),vget_high_f32(t)));
}
static void pack_a(){
 for(int m=0;m<M;m+=32)for(int k=0;k<K;k+=32)for(int i=0;i<32;i+=4)
   for(int t=0;t<32;t+=4){
     auto p=&a[(m+i)*K+k+t];
     transpose4(vld1q_f32(p),vld1q_f32(p+K),vld1q_f32(p+2*K),vld1q_f32(p+3*K),at+m*K+(k+t)*32+i);
   }
}
static void pack_w(int start){
 for(int n=0;n<BN;n+=32)for(int g=0;g<G;g++)for(int j=0;j<32;j+=4){
   float32x4_t vals[4][8];
   for(int i=0;i<4;i++){
     int h=start+n+j+i;
     auto p=vld1q_u8(&w[h*K/2+16*g]);
     auto lo=vreinterpretq_s8_u8(vsubq_u8(vandq_u8(p,vdupq_n_u8(15)),vdupq_n_u8(8)));
     auto hi=vreinterpretq_s8_u8(vsubq_u8(vshrq_n_u8(p,4),vdupq_n_u8(8)));
     int8x16_t z[2]={vzip1q_s8(lo,hi),vzip2q_s8(lo,hi)};
     for(int t=0;t<4;t++){
       int16x8_t q=(t&1)?vmovl_high_s8(z[t/2]):vmovl_s8(vget_low_s8(z[t/2]));
       float scale=weightScale[h*G+g];
       vals[i][2*t]=vmulq_n_f32(vcvtq_f32_s32(vmovl_s16(vget_low_s16(q))),scale);
       vals[i][2*t+1]=vmulq_n_f32(vcvtq_f32_s32(vmovl_high_s16(q)),scale);
     }
   }
   for(int t=0;t<8;t++)transpose4(vals[0][t],vals[1][t],vals[2][t],vals[3][t],wp+n*K+g*1024+j+t*128);
 }
}
__arm_new("za") __arm_locally_streaming __attribute__((noinline))
static void panel(const float* x,const float* y,float* scores){
 const auto all=svptrue_b32();
 for(int m=0;m<BM;m+=32)for(int n=0;n<BN;n+=32){
   svzero_za();
   const float *ap=x+m*K,*bp=y+n*K;
   #pragma clang loop unroll_count(4)
   for(int t=0;t<K;t++){
     auto u=svld1_f32(all,ap+t*32),v0=svld1_f32(all,ap+t*32+16);
     auto p=svld1_f32(all,bp+t*32),q=svld1_f32(all,bp+t*32+16);
     svmopa_za32_f32_m(0,all,all,u,p);svmopa_za32_f32_m(1,all,all,u,q);
     svmopa_za32_f32_m(2,all,all,v0,p);svmopa_za32_f32_m(3,all,all,v0,q);
   }
   for(int i=0;i<16;i++){
     auto dst=scores+(m+i)*BN+n;
     svst1_hor_za32(0,i,all,dst);svst1_hor_za32(1,i,all,dst+16);
     svst1_hor_za32(2,i,all,dst+16*BN);svst1_hor_za32(3,i,all,dst+16*BN+16);
   }
 }
}
__attribute__((noinline)) void evaluate(){
 if(svcntsw()!=16)abort();
 pack_a();
 fill(peak.begin(),peak.end(),-INFINITY);fill(mass.begin(),mass.end(),0);fill(out.begin(),out.end(),0);
 alignas(128) float tile[BM*BN];
 for(int n0=0;n0<N;n0+=BN){
   pack_w(n0);
   for(int m0=0;m0<M;m0+=BM){
     panel(at+m0*K,wp,tile);
     for(float &x:tile)x*=1.f/sqrtf(K);
     k84::reduce_panel(m0,n0,tile);
   }
 }
 for(int m=0;m<M;m++){
   float inv=1.f/mass[m];
   for(int k=0;k<D;k++)out[m*D+k]*=inv;
 }
}
}
