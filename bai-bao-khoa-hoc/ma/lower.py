import numpy as np
from scipy.stats import norm
from scipy.optimize import linprog
from oneq import F,rob
def C(k,v): s=v**.5;return norm.cdf((-np.log(k)+v/2)/s)-k*norm.cdf((-np.log(k)-v/2)/s)
P=lambda k,v:C(k,v)+k-1
gr=np.unique(np.r_[np.exp(np.linspace(-2.2,1.6,900)),np.linspace(.6,1.5,361)])
def lo(K,v,ks,log=True):
    G=np.unique(np.r_[gr,K,ks,K-1e-6]);y=np.unique(np.r_[np.linspace(.2,1.,300),[k for k in ks if k<=1]]);n=len(G)
    dig=(G>=K-1e-9)*1.;c=np.maximum(G-K,0);A=np.c_[dig[None]+(c[None]-np.maximum(y[:,None]-G[None],0))/(K-y)[:,None],-np.ones(len(y))]
    A=np.r_[A,[np.r_[dig,-1]]]
    Ae=[np.r_[np.ones(n),0],np.r_[G,0]];be=[1,1]
    if log: Ae.append(np.r_[-np.log(G),0]);be.append(v/2)
    for k in ks: Ae.append(np.r_[np.maximum(G-k,0),0]);be.append(C(k,v))
    r=linprog(np.r_[np.zeros(n),1],A_ub=A,b_ub=np.zeros(len(A)),A_eq=np.array(Ae),b_eq=be,bounds=[(0,None)]*n+[(0,1)],method='highs');return r.fun if r.status==0 else np.nan
for K in(1.05,1.1,1.2):
  for T in(.25,1.):
    v=.04*T;y=np.linspace(.2,1,8000);dg=norm.cdf((-np.log(K)-v/2)/v**.5);al=dg+max(0,((C(K,v)-P(y,v))/(K-y)).max())
    print(K,T,'BS %.3f log %.3f 1call %.3f 3calls %.3f 4+K %.3f all %.3f dig %.3f'%(F(v,-.5,np.log(K)),lo(K,v,[]),lo(K,v,[1.]),lo(K,v,[.9,1.,1.1]),lo(K,v,sorted({.8,.9,1.,1.1,K,1.3})),al,dg))
# mo men bac hai
f=lambda v,m=0.,d=1.:d/np.sqrt(2*np.pi*v**3)*np.exp(-(d-m*v)**2/2/v)
V=np.r_[1e-9,np.geomspace(1e-3,400,400000)]
for vb in(1,1.5,2,3,4,6):
    h=F(vb,0,1)+f(vb)*(V-vb)-F(V,0,1);r=np.where(abs(V-vb)>1e-3,h/(V-vb)**2,0);i=r.argmax();z=norm.ppf((np.arange(4000)+.5)/4000);o=[]
    for cv in(.3,.6): w=np.log(1+cv*cv)**.5;x=np.exp(w*z);x*=vb/x.mean();o+=[F(x,0,1).mean(),x.std()/vb]
    print(vb,'F %.3f C*vb^2 %.3f tai v=%.3f | logn: E F %.3f CV %.2f | %.3f %.2f'%(F(vb,0,1),r[i]*vb**2,V[i],*o),'can duoi CV.3 %.3f'%(F(vb,0,1)-r[i]*vb**2*.09))
