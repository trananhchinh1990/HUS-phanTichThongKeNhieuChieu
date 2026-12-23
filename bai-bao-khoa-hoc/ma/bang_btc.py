"""Table 4 (Bitcoin): chay oneq.py truoc de tao quotes40.csv. Khoang tin cay: lay mau lai theo thang quan sat."""
import pandas as pd,numpy as np
from oneq import F
from scipy.optimize import brentq
q=pd.read_csv('quotes40.csv');c=.705452
def env(v,m,d):
    f=lambda v:F(v,m,d)-v*d/np.sqrt(2*np.pi*v**3)*np.exp(-(d-m*v)**2/2/v);vs=brentq(f,1e-3*d*d,d*d);return F(v,m,d) if v>=vs else v*F(vs,m,d)/vs
q['ind']=[env(v,m,d) for v,m,d in zip(q.v,q.m,q.d)];q['x']=q.v/q.d**2;q['th']=q.observation_time.str[:7]
def ci(z,B=9000):
    rng=np.random.default_rng(5);g=[(k.prob_market-k.bs).values for _,k in z.groupby('th')];S=np.array([a.sum() for a in g]);n=np.array([len(a) for a in g]);i=rng.integers(0,len(g),(B,len(g)));return np.percentile(S[i].sum(1)/n[i].sum(1),[2.5,97.5]),len(g)
for nm,z in(('tren nguong, rao tren',q[(q.x>=c)&q.up]),('tren nguong, rao duoi',q[(q.x>=c)&~q.up]),('duoi nguong, rao tren',q[(q.x<c)&q.up]),('duoi nguong, rao duoi',q[(q.x<c)&~q.up]),('tat ca',q)):
    e=z.prob_market-z.bs;(lo,hi),k=ci(z)
    print(nm,len(z),z[['prob_market','bs','ind','rob']].mean().round(3).to_dict(),'chenh %.3f [%.3f, %.3f] thang %d'%(e.mean(),lo,hi,k),'| thap hon hang so',(e<0).sum(),'| vuot can doc lap',(z.prob_market>z.ind+1e-4).sum(),'| vuot can log',(z.prob_market>z.rob).sum())
print((q.prob_market-q.prob_deribit).mean(),q.th.nunique())
for u,z in q.groupby('up'): print('rao tren' if u else 'rao duoi','mo hinh/cuoi ky %.2f'%(z.bs.mean()/z.prob_deribit.mean()),'gia/cuoi ky %.2f'%(z.prob_market.mean()/z.prob_deribit.mean()))
z=q[q.prob_market>q.ind+1e-4];print(z[['question','prob_market','ind','x']].round(3).to_string())
