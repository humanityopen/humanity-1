// S3 independent reconstruction. Arm I8MM 8x8, packed INT4, KV stationary, softmax online.
// No original code. The timed function does not call Accelerate. The oracles do.
#define ACCELERATE_NEW_LAPACK
#include <Accelerate/Accelerate.h>
#include <arm_neon.h>
#include <vector>
#include <cstdio>
#include <cmath>
#include <chrono>
#include <random>
#include <algorithm>
using namespace std;
using Clock=chrono::steady_clock;
constexpr int M=1024,K=2048,N=1024,D=64,G=K/32,BN=64,BM=128;
using F=vector<float>;
using B=vector<int8_t>;
F a(M*K),as(M*G),weightScale(N*G),v(N*D),out(M*D),peak(M),mass(M);
vector<uint8_t> w(N*K/2);
B aq(M*K),wt(BN*K);
void prepare(){
 for(int m=0;m<M;m+=2)for(int g=0;g<G;g++){
   for(int r=0;r<2;r++){
     auto p=&a[(m+r)*K+g*32];
     float32x4_t absmax=vdupq_n_f32(0.f);
     for(int i=0;i<32;i+=4)absmax=vmaxq_f32(absmax,vabsq_f32(vld1q_f32(p+i)));
     float sc=vmaxvq_f32(absmax)/127.f;
     as[(m+r)*G+g]=sc;
     float inv=sc?1/sc:0;
     for(int t=0;t<4;t++){
       auto lo=vcvtnq_s32_f32(vmulq_n_f32(vld1q_f32(p+t*8),inv));
       auto hi=vcvtnq_s32_f32(vmulq_n_f32(vld1q_f32(p+t*8+4),inv));
       vst1_s8(&aq[m*K+g*64+t*16+r*8],vqmovn_s16(vcombine_s16(vqmovn_s32(lo),vqmovn_s32(hi))));
     }
   }
 }
}
void unpack(int n0){
 for(int n=0;n<BN;n+=2)for(int g=0;g<G;g++)for(int r=0;r<2;r++){
    auto p=vld1q_u8(&w[(n0+n+r)*(K/2)+16*g]);
    auto l=vandq_u8(p,vdupq_n_u8(15)),h=vshrq_n_u8(p,4);
    auto store=[&](uint8x16_t u,int j){
      auto z=vreinterpretq_s8_u8(vsubq_u8(u,vdupq_n_u8(8)));
      auto b=&wt[n*K+g*64+r*8+j];
      vst1_s8(b,vget_low_s8(z));vst1_s8(b+16,vget_high_s8(z));
    };
    store(vzip1q_u8(l,h),0);store(vzip2q_u8(l,h),32);
 }
}
void microkernel(int m,int n,int n0,float* s){
 float32x4_t accum[4][4]={};
 for(int g=0;g<G;g++){
   int32x4_t dots[4][4]={};
   for(int t=0;t<4;t++){
     int8x16_t y[4];
     for(int j=0;j<4;j++)y[j]=vld1q_s8(&wt[(n+j*2)*K+g*64+t*16]);
     for(int i=0;i<4;i++){
       auto x=vld1q_s8(&aq[(m+i*2)*K+g*64+t*16]);
       for(int j=0;j<4;j++)dots[i][j]=vmmlaq_s32(dots[i][j],x,y[j]);
     }
   }
   for(int i=0;i<4;i++){
     float x0=as[(m+i*2)*G+g],x1=as[(m+i*2+1)*G+g];
     for(int j=0;j<4;j++){
       float y0=weightScale[(n0+n+j*2)*G+g],y1=weightScale[(n0+n+j*2+1)*G+g];
       float32x4_t scales={x0*y0,x0*y1,x1*y0,x1*y1};
       accum[i][j]=vfmaq_f32(accum[i][j],vcvtq_f32_s32(dots[i][j]),scales);
     }
   }
 }
 for(int i=0;i<4;i++)for(int j=0;j<4;j++){
   auto z=vmulq_n_f32(accum[i][j],1.f/sqrtf(K));
   vst1_f32(s+2*i*BN+2*j,vget_low_f32(z));vst1_f32(s+(2*i+1)*BN+2*j,vget_high_f32(z));
 }
}
void run(){
 prepare();fill(peak.begin(),peak.end(),-INFINITY);fill(mass.begin(),mass.end(),0);fill(out.begin(),out.end(),0);
 alignas(64) float tile[BM*BN];
 for(int n0=0;n0<N;n0+=BN){
   unpack(n0);
   for(int m0=0;m0<M;m0+=BM){
     for(int mi=0;mi<BM;mi+=8)for(int n=0;n<BN;n+=8)microkernel(m0+mi,n,n0,tile+mi*BN+n);
     for(int mi=0;mi<BM;mi++){
       int m=m0+mi;auto s=tile+mi*BN;
       float top=max(peak[m],*max_element(s,s+BN)),f=expf(peak[m]-top);
       peak[m]=top;float denom=mass[m]*f;auto o=&out[m*D];
       for(int k=0;k<D;k++)o[k]*=f;
       for(int n=0;n<BN;n++){
         float u=expf(s[n]-top);denom+=u;
         for(int k=0;k<D;k+=4)vst1q_f32(o+k,vfmaq_n_f32(vld1q_f32(o+k),vld1q_f32(&v[(n0+n)*D+k]),u));
       }
       mass[m]=denom;
     }
   }
 }
 for(int m=0;m<M;m++)for(int k=0;k<D;k++)out[m*D+k]/=mass[m];
}
double check(bool quant){
 vector<double>A(a.begin(),a.end()),W(N*K),V(v.begin(),v.end()),S(M*N),Y(M*D);
 if(quant)for(int m=0;m<M;m++)for(int g=0;g<G;g++){
   auto r=&A[m*K+g*32];double z=0;
   for(int j=0;j<32;j++)z=max(z,abs(r[j]));
   float sc=float(z)/127.f,inv=sc?1.f/sc:0;
   for(int j=0;j<32;j++)r[j]=nearbyintf(float(r[j])*inv)*double(sc);
 }
 for(int i=0;i<N*K;i++)W[i]=(((w[i/2]>>((i%2)*4))&15)-8)*double(weightScale[i/32]);
 cblas_dgemm(CblasRowMajor,CblasNoTrans,CblasTrans,M,N,K,1/sqrt(double(K)),A.data(),K,W.data(),K,0,S.data(),N);
 for(int i=0;i<M;i++){
   auto r=&S[i*N];double top=*max_element(r,r+N),sum=0;
   for(int j=0;j<N;j++)sum+=(r[j]=exp(r[j]-top));
   for(int j=0;j<N;j++)r[j]/=sum;
 }
 cblas_dgemm(CblasRowMajor,CblasNoTrans,CblasNoTrans,M,D,N,1,S.data(),N,V.data(),D,0,Y.data(),D);
 double err=0;
 for(int i=0;i<M*D;i++){if(!isfinite(out[i]))abort();err=max(err,abs(Y[i]-out[i]));}
 return err;
}
