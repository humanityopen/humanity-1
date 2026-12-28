// Fast path for S3, compile as C++17 on ARM64 with I8MM.
#ifndef R
#define R 4
#endif
#ifndef C
#define C 8
#endif
static_assert(M%R==0 && BM%R==0 && BN%C==0 && R%2==0 && C%2==0);
constexpr int I=R/2,J=C/2;
using f4=float32x4_t;
using i16=int8x16_t;
alignas(128) static f4 ax[(M/R)*G*I],wy[(BN/C)*G*J];
alignas(128) static i16 ap[(M/R)*G*4*I],bp[(BN/C)*G*4*J];
static void pack_a(){
 for(int m=0;m<M;m+=R) for(int g=0;g<G;g++)for(int i=0;i<I;i++){
   float sc[2];
   int8x8_t pair[2][4];
   for(int r=0;r<2;r++){
     auto p=&a[(m+2*i+r)*K+g*32];
     f4 x[8];for(int t=0;t<8;t++)x[t]=vld1q_f32(p+4*t);
     f4 z[4];for(int t=0;t<4;t++)z[t]=vmaxq_f32(vabsq_f32(x[t]),vabsq_f32(x[t+4]));
     sc[r]=vmaxvq_f32(vmaxq_f32(vmaxq_f32(z[0],z[1]),vmaxq_f32(z[2],z[3])))/127.f;
     float inv=sc[r]?1/sc[r]:0.f;
     for(int t=0;t<4;t++){
       auto lo=vcvtnq_s32_f32(vmulq_n_f32(x[2*t],inv));
       auto hi=vcvtnq_s32_f32(vmulq_n_f32(x[2*t+1],inv));
       pair[r][t]=vmovn_s16(vcombine_s16(vmovn_s32(lo),vmovn_s32(hi)));
     }
   }
   int block=(m/R)*G+g;
   ax[block*I+i]=f4{sc[0],sc[0],sc[1],sc[1]};
   for(int t=0;t<4;t++)ap[(block*4+t)*I+i]=vcombine_s8(pair[0][t],pair[1][t]);
 }
}
static void pack_w(int n0){
 for(int n=0;n<BN;n+=C)for(int g=0;g<G;g++)for(int j=0;j<J;j++){
   int block=(n/C)*G+g, h=n0+n+j*2;
   float x=weightScale[h*G+g],y=weightScale[(h+1)*G+g];
   wy[block*J+j]=f4{x,y,x,y};
   i16 b[2][2];
   for(int r=0;r<2;r++){
     auto p=vld1q_u8(&w[(h+r)*(K/2)+16*g]);
     auto l=vsubq_u8(vandq_u8(p,vdupq_n_u8(15)),vdupq_n_u8(8));
     auto u=vsubq_u8(vshrq_n_u8(p,4),vdupq_n_u8(8));
     b[r][0]=vreinterpretq_s8_u8(vzip1q_u8(l,u));
     b[r][1]=vreinterpretq_s8_u8(vzip2q_u8(l,u));
   }
   for(int t=0;t<2;t++){
     bp[(block*4+2*t)*J+j]=vcombine_s8(vget_low_s8(b[0][t]),vget_low_s8(b[1][t]));
     bp[(block*4+2*t+1)*J+j]=vcombine_s8(vget_high_s8(b[0][t]),vget_high_s8(b[1][t]));
   }
 }
}
static inline __attribute__((always_inline)) void tile_product(int m,int n,float* dst){
 auto aa=ap+(m/R)*G*4*I;auto bb=bp+(n/C)*G*4*J;
 auto sa=ax+(m/R)*G*I;auto sb=wy+(n/C)*G*J;
 f4 acc[I][J]={};
 #pragma clang loop unroll(disable)
 for(int g=0;g<G;g++){
   int32x4_t dots[I][J]={};
   #pragma clang loop unroll(full)
   for(int t=0;t<4;t++){
     #pragma clang loop unroll(full)
     for(int i=0;i<I;i++){
       #pragma clang loop unroll(full)
       for(int j=0;j<J;j++)
         dots[i][j]=vmmlaq_s32(dots[i][j],aa[(g*4+t)*I+i],bb[(g*4+t)*J+j]);
     }
   }
   #pragma clang loop unroll(full)
   for(int i=0;i<I;i++){
     #pragma clang loop unroll(full)
     for(int j=0;j<J;j++) acc[i][j]=vfmaq_f32(acc[i][j],vcvtq_f32_s32(dots[i][j]),vmulq_f32(sa[g*I+i],sb[g*J+j]));
   }
 }
 for(int i=0;i<I;i++)for(int j=0;j<J;j++){
   f4 x=vmulq_n_f32(acc[i][j],1.f/sqrtf(K));
   vst1_f32(dst+2*i*BN+2*j,vget_low_f32(x));vst1_f32(dst+(2*i+1)*BN+2*j,vget_high_f32(x));
 }
}
static inline f4 expneg(f4 x){
 // Nonpositive logits, cut negligible underflow tail. Range reduction to +/- ln(2)/2.
 x=vmaxq_f32(x,vdupq_n_f32(-86.f));
 f4 k=vrndnq_f32(vmulq_n_f32(x,1.44269504089f));
 f4 t=vfmsq_n_f32(x,k,0.693359375f);
 t=vfmaq_n_f32(t,k,0.00021219444005469f);
 f4 p=vfmaq_n_f32(vdupq_n_f32(1.f/120),t,1.f/720);
 p=vfmaq_f32(vdupq_n_f32(1.f/24),p,t);
 p=vfmaq_f32(vdupq_n_f32(1.f/6),p,t);
 p=vfmaq_f32(vdupq_n_f32(.5f),p,t);
 p=vfmaq_f32(vdupq_n_f32(1.f),p,t);
 p=vfmaq_f32(vdupq_n_f32(1.f),p,t);
 auto bits=vshlq_n_s32(vaddq_s32(vcvtq_s32_f32(k),vdupq_n_s32(127)),23);
 return vmulq_f32(p,vreinterpretq_f32_s32(bits));
}
static void reduce_panel(int m0,int n0,float* __restrict s){
 for(int i=0;i<BM;i+=4){
   float factor[4];
   for(int r=0;r<4;r++){
     int m=m0+i+r;float* p=s+(i+r)*BN;f4 mx=vdupq_n_f32(peak[m]);
     for(int j=0;j<BN;j+=4)mx=vmaxq_f32(mx,vld1q_f32(p+j));
     float top=vmaxvq_f32(mx);
     factor[r]=n0?expf(peak[m]-top):0.f;peak[m]=top;
     f4 sum=vdupq_n_f32(0.f);
     for(int j=0;j<BN;j+=4){
       f4 q=expneg(vsubq_f32(vld1q_f32(p+j),vdupq_n_f32(top)));
       vst1q_f32(p+j,q);sum=vaddq_f32(sum,q);
     }
     mass[m]=mass[m]*factor[r]+vaddvq_f32(sum);
   }
   for(int k=0;k<D;k+=16){
     f4 z[4][4];
     for(int r=0;r<4;r++)for(int h=0;h<4;h++)z[r][h]=vmulq_n_f32(vld1q_f32(&out[(m0+i+r)*D+k+4*h]),factor[r]);
     #pragma clang loop unroll(disable)
     for(int j=0;j<BN;j++){
       f4 vv[4];for(int h=0;h<4;h++)vv[h]=vld1q_f32(&v[(n0+j)*D+k+h*4]);
       for(int r=0;r<4;r++)for(int h=0;h<4;h++)z[r][h]=vfmaq_n_f32(z[r][h],vv[h],s[(i+r)*BN+j]);
     }
     for(int r=0;r<4;r++)for(int h=0;h<4;h++)vst1q_f32(&out[(m0+i+r)*D+k+4*h],z[r][h]);
   }
 }
}
__attribute__((noinline)) void fast_run(){
 pack_a();
 fill(peak.begin(),peak.end(),-INFINITY);fill(mass.begin(),mass.end(),0);fill(out.begin(),out.end(),0);
 alignas(128) float tile[BM*BN];
 for(int n0=0;n0<N;n0+=BN){
   pack_w(n0);
   for(int m0=0;m0<M;m0+=BM){
     for(int mi=0;mi<BM;mi+=R)for(int n=0;n<BN;n+=C)tile_product(m0+mi,n,tile+mi*BN+n);
     reduce_panel(m0,n0,tile);
   }
 }
 for(int m=0;m<M;m++){
   float inv=1.f/mass[m];
   for(int k=0;k<D;k++)out[m*D+k]*=inv;
 }
}
