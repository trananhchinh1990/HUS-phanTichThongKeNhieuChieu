import numpy as np
from scipy.stats import norm
from scipy.optimize import linprog
import re
src=open('new.py').read();exec(src.split("A=np.linspace")[0]);exec(src[src.index('def Fm'):src.index("print('m0'")])
def C(k,v): s=v**.5;return norm.cdf((-np.log(k)+v/2)/s)-k*norm.cdf((-np.log(k)-v/2)/s)
gr=np.unique(np.r_[np.exp(np.linspace(-2.2,1.6,900)),np.linspace(.6,1.5,361)])
def lp(K,v,ks,price,log=True):
    G=np.unique(np.r_[gr,K,ks]);z=np.unique(np.r_[np.linspace(.2,K-1e-3,300),[k for k in ks if k<K]])
    n=len(G);A=np.c_[-(np.maximum(G[None]-z[:,None],0)),(K-z)];b=np.zeros(len(z))
    Ae=[np.r_[np.ones(n),0],np.r_[G,0]];be=[1,1]
    if log: Ae.append(np.r_[-np.log(G),0]);be.append(v/2)
    for k in ks: Ae.append(np.r_[np.maximum(G-k,0),0]);be.append(price(k))
    r=linprog(np.r_[np.zeros(n),-1],A_ub=A,b_ub=b,A_eq=np.array(Ae),b_eq=be,bounds=[(0,None)]*n+[(0,1)],method='highs');return -r.fun if r.status==0 else np.nan
for K in(1.05,1.1,1.2):
  for T in(.25,1.):
    v=.04*T;p=lambda k:C(k,v);d=np.log(K);z=np.linspace(.3,K-1e-4,20000)
    print(K,T,'BS %.3f log %.3f/%.3f 1call %.3f 1only %.3f 3calls %.3f 3+K %.3f all %.3f'%(Fm(v,-.5,d),rob(v,-.5,d),lp(K,v,[],p),lp(K,v,[1.],p),lp(K,v,[1.],p,False),lp(K,v,[.9,1.,1.1],p),lp(K,v,[.9,.95,1.,1.05,1.1],p),(C(z,v)/(K-z)).min()))
