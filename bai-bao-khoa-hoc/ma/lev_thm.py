import numpy as np
from scipy.stats import norm
from scipy.optimize import brentq
from scipy.integrate import quad
Ph=norm.cdf
def F(v,m,d=1.): return Ph((m*v-d)/v**.5)+np.exp(2*m*d+norm.logcdf((-m*v-d)/v**.5))
def f(v,m,d=1.): return d/np.sqrt(2*np.pi*v**3)*np.exp(-(d-m*v)**2/2/v)
def c(w,m,d=1.): return quad(lambda t:1-F(t,m,d) if t>0 else 1.,0,w,limit=200)[0]
def surv_(v,m,d=1.):
    a=(d-m*v)/v**.5
    return Ph(a)-np.exp(2*m*d+norm.logcdf((-m*v-d)/v**.5))
def lam(w,m):
    s=surv_(w,m);return f(w,m)/s if s>1e-9 else (m*m/2+1.5/w)
from functools import lru_cache
@lru_cache(None)
def wstar(m):
    g=lambda w:F(w,m)-lam(w,m)*c(w,m)
    W=np.geomspace(.05,40,160);G=[g(w) for w in W];i=[j for j in range(159) if G[j]*G[j+1]<0];return [brentq(g,W[j],W[j+1]) for j in i]
print('w*',{m:np.round(wstar(m),4) for m in(-2,-1,-.5,0,.3,1,1.5,1.9)})
def bound(v,m):
    ws=wstar(m)[0];cs=c(ws,m)
    if v<cs: return v*F(ws,m)/cs
    return F(brentq(lambda w:c(w,m)-v,ws,1e4),m)
# local vol: sai phan ngam cho mat do, hap thu tai d=1
rng=np.random.default_rng(1)
def pde(sig,m,h=1.,L=-9.,n=700,nt=700):
    x=np.linspace(L,1,n+1);dx=x[1]-x[0];s2=sig(x)**2;p=np.zeros(n+1);j=np.argmin(abs(x));p[j]=1.;dt=h/nt;ev=0
    from scipy.sparse import diags,identity;from scipy.sparse.linalg import splu
    a=s2/2/dx**2;b=m*s2/2/dx;up=a+b;dn=a-b;A=diags([-(up+dn),up[:-1],dn[1:]],[0,-1,1]).tolil();A[0,0]=0;A[1,0]=0;A[n,n]=0;A[n-1,n]=0
    A=A.tocsc();I=identity(n+1,format='csc');B=splu(I-dt*A)
    for k in range(nt):
        q=B.solve(p);ev+=dt*(q[:-1]*s2[:-1]).sum();p=q
    return p[-1],ev
mx=-9
for m in(-1.,0.,1.):
  for k in range(40):
    kn=np.sort(rng.uniform(-3,1,3));lv=np.sort(np.exp(rng.normal(0,1,4)))[::-1]*rng.uniform(.5,2)
    sg=lambda x:lv[np.searchsorted(kn,x)]
    P,E=pde(sg,m);b=bound(E,m);mx=max(mx,P-b)
    if k<4: print(m,'P %.4f EV %.3f bound %.4f const(EV) %.4f'%(P,E,b,F(E,m)))
print('max P-bound (giam)',mx)
mi=[]
for k in range(25):
    kn=np.sort(rng.uniform(-3,1,3));lv=np.sort(np.exp(rng.normal(0,1,4)))*rng.uniform(.5,2)
    P,E=pde(lambda x:lv[np.searchsorted(kn,x)],0.);mi.append(P-bound(E,0.))
print('tang: P-bound',np.round(sorted(mi)[-5:],4))
P,E=pde(lambda x:1.4+0*x,0.);print('hang',P,F(1.96,0),E,c(1.96,0))
print('c(w*)',{m:c(wstar(m)[0],m) for m in(-1,-.5,0,1)})
for v in(.5,1,2,4,6): print(v,'const %.3f lev %.3f any %.3f'%(F(v,0),bound(v,0),v/(1+v)))
