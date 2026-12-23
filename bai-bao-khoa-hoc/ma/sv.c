#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdint.h>
static uint64_t S[2];static inline uint64_t nx(){uint64_t a=S[0],b=S[1];S[0]=b;a^=a<<23;S[1]=a^b^(a>>17)^(b>>26);return S[1]+b;}
static inline double u01(){return ((nx()>>11)+0.5)/9007199254740992.0;}
static double sp;static int has=0;static inline double gn(){if(has){has=0;return sp;}double r=sqrt(-2*log(u01())),t=6.283185307179586*u01();sp=r*sin(t);has=1;return r*cos(t);}
/* model 0 SABR(alpha=1), 1 expOU(eta .5,kappa 2), 2 Heston(k 2,th .04,xi .5) ; m=-1/2 ; d=ln K */
int main(int c,char**a){int M=atoi(a[1]);double rho=atof(a[2]),d=log(atof(a[3]));int N=atoi(a[4]);S[0]=88172645463325252ULL+M*7919;S[1]=1234567ULL+(uint64_t)((rho+2)*1000);for(int i=0;i<50;i++)nx();
 int py=5040;double dt=1./py,sq=sqrt(dt),rb=sqrt(1-rho*rho);int hs[2]={py/4,py};double P[2]={0},E[2]={0},ER[2]={0};
 double al=1.0,eta=.5,kap=2,A=exp(-kap*dt),B=eta*sqrt(1-A*A),th=.04,xi=.5,kd=.5826*.2*sq;
 for(int i=0;i<N;i++){double x=0,V=0,VR=0,y=eta*gn(),s=.2,v=.04;int hit=0,k=0;for(int t=1;t<=py;t++){double z1=gn(),z2=gn(),sg=M==0?s:M==1?.2*exp(y-eta*eta):sqrt(v>0?v:0);double q=sg*sg*dt;x+=-.5*q+sg*sq*z1;double w=rho*z1+rb*z2;V+=q;if(!hit)VR+=q;
   if(M==0)s*=exp(al*sq*w-.5*al*al*dt);else if(M==1)y=A*y+B*w;else v+=kap*(th-(v>0?v:0))*dt+xi*sqrt(v>0?v:0)*sq*w;
   if(!hit&&x>=d-kd)hit=1;if(t==hs[k]){P[k]+=hit;E[k]+=V;ER[k]+=VR;k++;}}}
 for(int k=0;k<2;k++)printf("%d %.1f %s %.2f %.5f %.6f %.6f\n",M,rho,a[3],k?1.:.25,P[k]/N,E[k]/N,ER[k]/N);}
