/* mo phong theo dong ho phuong sai: kiem P(V<=t | Y_t=y, tau>t) tang theo y */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdint.h>
static uint64_t S[2];static inline uint64_t nx(){uint64_t a=S[0],b=S[1];S[0]=b;a^=a<<23;S[1]=a^b^(a>>17)^(b>>26);return S[1]+b;}
static inline double u01(){return ((nx()>>11)+0.5)/9007199254740992.0;}
static double sp;static int has=0;static inline double gn(){if(has){has=0;return sp;}double r=sqrt(-2*log(u01())),t=6.283185307179586*u01();sp=r*sin(t);has=1;return r*cos(t);}
int main(int c,char**a){int M=atoi(a[1]);double rho=atof(a[2]),kap=atof(a[3]);int N=atoi(a[4]);S[0]=88172645463325252ULL+M*77;S[1]=1234567ULL+(uint64_t)((rho+2)*1000)+(uint64_t)(kap*13);for(int i=0;i<50;i++)nx();
 double d=log(1.1),m=-.5,rb=sqrt(1-rho*rho);double T[3]={.004,.012,.036};
 for(int i=0;i<N;i++){double x=0,V=0,u=0,y=M==1?.5*gn():0,v=.04;int k=0;double du=1./2520,sq=sqrt(du);
  /* buoc theo lich, noi suy qua moc V */
  while(k<3&&x<d&&u<60){double sg=M==1?.2*exp(y-.25):sqrt(v>1e-8?v:1e-8);double q=sg*sg*du,z=gn(),w=rho*z+rb*gn();double xo=x,Vo=V;x+=m*q+sg*sq*z;V+=q;u+=du;
   double bb=xo<d&&x<d?exp(-2*(d-xo)*(d-x)/q):1;if(x>=d||u01()<bb)break;
   while(k<3&&V>=T[k]){double f=(T[k]-Vo)/q;printf("%d %.4f %.4f\n",k,(xo+f*(x-xo))/d,u-du+f*du);k++;}
   if(M==1)y+=-kap*y*du+.5*sqrt(2*kap)*sq*w;else v+=kap*(.04-v)*du+.5*sqrt(v>0?v:0)*sq*w;}}}
