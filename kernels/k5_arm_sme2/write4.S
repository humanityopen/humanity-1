.text
.p2align 6
.globl _batch32
_batch32:
    ptrue p0.s
    ptrue pn8.s
    zero {za}
    add x0,x0,#512
    add x1,x1,#512
    ld1w {z24.s,z25.s},pn8/z,[x0,#-8,mul vl]
    ld1w {z26.s,z27.s},pn8/z,[x1,#-8,mul vl]
    fmopa za0.s, p0/m, p0/m, z24.s, z26.s
    fmopa za1.s, p0/m, p0/m, z24.s, z27.s
    fmopa za2.s, p0/m, p0/m, z25.s, z26.s
    fmopa za3.s, p0/m, p0/m, z25.s, z27.s
    ld1w {z24.s,z25.s},pn8/z,[x0,#-6,mul vl]
    ld1w {z26.s,z27.s},pn8/z,[x1,#-6,mul vl]
    fmopa za0.s, p0/m, p0/m, z24.s, z26.s
    fmopa za1.s, p0/m, p0/m, z24.s, z27.s
    fmopa za2.s, p0/m, p0/m, z25.s, z26.s
    fmopa za3.s, p0/m, p0/m, z25.s, z27.s
    ld1w {z24.s,z25.s},pn8/z,[x0,#-4,mul vl]
    ld1w {z26.s,z27.s},pn8/z,[x1,#-4,mul vl]
    fmopa za0.s, p0/m, p0/m, z24.s, z26.s
    fmopa za1.s, p0/m, p0/m, z24.s, z27.s
    fmopa za2.s, p0/m, p0/m, z25.s, z26.s
    fmopa za3.s, p0/m, p0/m, z25.s, z27.s
    ld1w {z24.s,z25.s},pn8/z,[x0,#-2,mul vl]
    ld1w {z26.s,z27.s},pn8/z,[x1,#-2,mul vl]
    fmopa za0.s, p0/m, p0/m, z24.s, z26.s
    fmopa za1.s, p0/m, p0/m, z24.s, z27.s
    fmopa za2.s, p0/m, p0/m, z25.s, z26.s
    fmopa za3.s, p0/m, p0/m, z25.s, z27.s
    ld1w {z0.s,z1.s},pn8/z,[x0,#0,mul vl]
    ld1w {z2.s,z3.s},pn8/z,[x1,#0,mul vl]
    ld1w {z4.s,z5.s},pn8/z,[x0,#2,mul vl]
    ld1w {z6.s,z7.s},pn8/z,[x1,#2,mul vl]
    ld1w {z16.s,z17.s},pn8/z,[x0,#4,mul vl]
    ld1w {z18.s,z19.s},pn8/z,[x1,#4,mul vl]
    ld1w {z20.s,z21.s},pn8/z,[x0,#6,mul vl]
    ld1w {z22.s,z23.s},pn8/z,[x1,#6,mul vl]
    add x0,x0,#1024
    add x1,x1,#1024
    mov w6,#170
.p2align 5
Lbatch32:
    ld1w {z24.s,z25.s},pn8/z,[x0,#-8,mul vl]
    fmopa za0.s, p0/m, p0/m, z0.s, z2.s
    fmopa za1.s, p0/m, p0/m, z0.s, z3.s
    ld1w {z26.s,z27.s},pn8/z,[x1,#-8,mul vl]
    fmopa za2.s, p0/m, p0/m, z1.s, z2.s
    fmopa za3.s, p0/m, p0/m, z1.s, z3.s
    ld1w {z28.s,z29.s},pn8/z,[x0,#-6,mul vl]
    fmopa za0.s, p0/m, p0/m, z4.s, z6.s
    fmopa za1.s, p0/m, p0/m, z4.s, z7.s
    ld1w {z30.s,z31.s},pn8/z,[x1,#-6,mul vl]
    fmopa za2.s, p0/m, p0/m, z5.s, z6.s
    fmopa za3.s, p0/m, p0/m, z5.s, z7.s
    ld1w {z0.s,z1.s},pn8/z,[x0,#-4,mul vl]
    fmopa za0.s, p0/m, p0/m, z16.s, z18.s
    fmopa za1.s, p0/m, p0/m, z16.s, z19.s
    ld1w {z2.s,z3.s},pn8/z,[x1,#-4,mul vl]
    fmopa za2.s, p0/m, p0/m, z17.s, z18.s
    fmopa za3.s, p0/m, p0/m, z17.s, z19.s
    ld1w {z4.s,z5.s},pn8/z,[x0,#-2,mul vl]
    fmopa za0.s, p0/m, p0/m, z20.s, z22.s
    fmopa za1.s, p0/m, p0/m, z20.s, z23.s
    ld1w {z6.s,z7.s},pn8/z,[x1,#-2,mul vl]
    fmopa za2.s, p0/m, p0/m, z21.s, z22.s
    fmopa za3.s, p0/m, p0/m, z21.s, z23.s
    ld1w {z16.s,z17.s},pn8/z,[x0,#0,mul vl]
    fmopa za0.s, p0/m, p0/m, z24.s, z26.s
    fmopa za1.s, p0/m, p0/m, z24.s, z27.s
    ld1w {z18.s,z19.s},pn8/z,[x1,#0,mul vl]
    fmopa za2.s, p0/m, p0/m, z25.s, z26.s
    fmopa za3.s, p0/m, p0/m, z25.s, z27.s
    ld1w {z20.s,z21.s},pn8/z,[x0,#2,mul vl]
    fmopa za0.s, p0/m, p0/m, z28.s, z30.s
    fmopa za1.s, p0/m, p0/m, z28.s, z31.s
    ld1w {z22.s,z23.s},pn8/z,[x1,#2,mul vl]
    fmopa za2.s, p0/m, p0/m, z29.s, z30.s
    fmopa za3.s, p0/m, p0/m, z29.s, z31.s
    ld1w {z24.s,z25.s},pn8/z,[x0,#4,mul vl]
    fmopa za0.s, p0/m, p0/m, z0.s, z2.s
    fmopa za1.s, p0/m, p0/m, z0.s, z3.s
    ld1w {z26.s,z27.s},pn8/z,[x1,#4,mul vl]
    fmopa za2.s, p0/m, p0/m, z1.s, z2.s
    fmopa za3.s, p0/m, p0/m, z1.s, z3.s
    ld1w {z28.s,z29.s},pn8/z,[x0,#6,mul vl]
    fmopa za0.s, p0/m, p0/m, z4.s, z6.s
    fmopa za1.s, p0/m, p0/m, z4.s, z7.s
    ld1w {z30.s,z31.s},pn8/z,[x1,#6,mul vl]
    fmopa za2.s, p0/m, p0/m, z5.s, z6.s
    fmopa za3.s, p0/m, p0/m, z5.s, z7.s
    ld1w {z0.s,z1.s},pn8/z,[x0,#8,mul vl]
    fmopa za0.s, p0/m, p0/m, z16.s, z18.s
    fmopa za1.s, p0/m, p0/m, z16.s, z19.s
    ld1w {z2.s,z3.s},pn8/z,[x1,#8,mul vl]
    fmopa za2.s, p0/m, p0/m, z17.s, z18.s
    fmopa za3.s, p0/m, p0/m, z17.s, z19.s
    ld1w {z4.s,z5.s},pn8/z,[x0,#10,mul vl]
    fmopa za0.s, p0/m, p0/m, z20.s, z22.s
    fmopa za1.s, p0/m, p0/m, z20.s, z23.s
    ld1w {z6.s,z7.s},pn8/z,[x1,#10,mul vl]
    fmopa za2.s, p0/m, p0/m, z21.s, z22.s
    fmopa za3.s, p0/m, p0/m, z21.s, z23.s
    ld1w {z16.s,z17.s},pn8/z,[x0,#12,mul vl]
    fmopa za0.s, p0/m, p0/m, z24.s, z26.s
    fmopa za1.s, p0/m, p0/m, z24.s, z27.s
    ld1w {z18.s,z19.s},pn8/z,[x1,#12,mul vl]
    fmopa za2.s, p0/m, p0/m, z25.s, z26.s
    fmopa za3.s, p0/m, p0/m, z25.s, z27.s
    ld1w {z20.s,z21.s},pn8/z,[x0,#14,mul vl]
    fmopa za0.s, p0/m, p0/m, z28.s, z30.s
    fmopa za1.s, p0/m, p0/m, z28.s, z31.s
    ld1w {z22.s,z23.s},pn8/z,[x1,#14,mul vl]
    fmopa za2.s, p0/m, p0/m, z29.s, z30.s
    fmopa za3.s, p0/m, p0/m, z29.s, z31.s
    add x0,x0,#1536
    add x1,x1,#1536
    subs w6,w6,#1
    b.ne Lbatch32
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
    // x2,x3 = two 16-row destinations, pitch between column blocks is 1024 bytes.
    mov w12,#0
    add x4,x2,#1024
    add x5,x3,#1024
    mova {z0.s-z3.s}, za0v.s[w12, 0:3]
    mova {z4.s-z7.s}, za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s-z3.s}, pn8, [x2, #0, mul vl]
    st1w {z4.s-z7.s}, pn8, [x4, #0, mul vl]
    st1w {z16.s-z19.s}, pn8, [x3, #0, mul vl]
    st1w {z20.s-z23.s}, pn8, [x5, #0, mul vl]
    mov w12,#4
    mova {z0.s-z3.s}, za0v.s[w12, 0:3]
    mova {z4.s-z7.s}, za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s-z3.s}, pn8, [x2, #4, mul vl]
    st1w {z4.s-z7.s}, pn8, [x4, #4, mul vl]
    st1w {z16.s-z19.s}, pn8, [x3, #4, mul vl]
    st1w {z20.s-z23.s}, pn8, [x5, #4, mul vl]
    mov w12,#8
    mova {z0.s-z3.s}, za0v.s[w12, 0:3]
    mova {z4.s-z7.s}, za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s-z3.s}, pn8, [x2, #8, mul vl]
    st1w {z4.s-z7.s}, pn8, [x4, #8, mul vl]
    st1w {z16.s-z19.s}, pn8, [x3, #8, mul vl]
    st1w {z20.s-z23.s}, pn8, [x5, #8, mul vl]
    mov w12,#12
    mova {z0.s-z3.s}, za0v.s[w12, 0:3]
    mova {z4.s-z7.s}, za1v.s[w12, 0:3]
    mova {z16.s-z19.s}, za2v.s[w12, 0:3]
    mova {z20.s-z23.s}, za3v.s[w12, 0:3]
    st1w {z0.s-z3.s}, pn8, [x2, #12, mul vl]
    st1w {z4.s-z7.s}, pn8, [x4, #12, mul vl]
    st1w {z16.s-z19.s}, pn8, [x3, #12, mul vl]
    st1w {z20.s-z23.s}, pn8, [x5, #12, mul vl]
    ret
