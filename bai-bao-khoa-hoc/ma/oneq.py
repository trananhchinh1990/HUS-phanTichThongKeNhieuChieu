import numpy as np,pandas as pd,re
from scipy.stats import norm
from scipy.optimize import minimize_scalar
def F(v,m,d): return norm.cdf((m*v-d)/v**.5)+np.exp(2*m*d+norm.logcdf((-m*v-d)/v**.5))
def g(z,m): return z*z if abs(m)<1e-12 else (z-(1-np.exp(-2*m*z))/(2*m))/m
def rob(v,m,d):
    if m>0 and v>=d/m: return 1.
    f=lambda lb:(g(np.exp(lb),m)+v)/g(np.exp(lb)+d,m)
    L=np.linspace(-14,5,3000);V=np.array([f(l) for l in L]);i=V.argmin();return float(min(1,V.min()) if i in(0,2999) else min(1,minimize_scalar(f,bounds=(L[i-1],L[i+1]),method='bounded',options=dict(xatol=1e-10)).fun))
if __name__=='__main__':
    d=pd.read_csv('du_lieu/bitcoin_quotes_sample_DeStefano.csv');p=d[d.contract_type.isin(['dip','reach'])].copy()
    def K(q):
        a=re.search(r'\$\s?([\d,.]+)([kKmM]?)',q.replace('$BTC',''));x=float(a.group(1).replace(',',''));return x*(1000 if a.group(2).lower()=='k' else 1e6 if a.group(2).lower()=='m' else 1)
    p['K']=p.question.map(K);p['up']=p.contract_type=='reach';p['d']=np.where(p.up,np.log(p.K/p.spot),np.log(p.spot/p.K));p['v']=p.sigma**2*p.tau;p['m']=np.where(p.up,-.5,.5)
    p['bs']=[F(v,m,x) if x>0 else 1 for v,m,x in zip(p.v,p.m,p.d)];p['rob']=[rob(v,m,x) if x>0 else 1 for v,m,x in zip(p.v,p.m,p.d)];p['days']=p.tau*365
    print(p[['observation_time','question','spot','K','days','dvol','prob_market','prob_deribit','bs','rob']].assign(observation_time=p.observation_time.str[:10],question=p.question.str[:42]).round(3).to_string())
    q=p[p.d>0];print(len(q),'vuot BS',(q.prob_market>q.bs).sum(),'vuot can vung',(q.prob_market>q.rob).sum(),'TB',q[['prob_market','bs','rob']].mean().round(3).to_dict())
    q=q[q.days>=1];rng=np.random.default_rng(1)
    for nm,z in(('tat ca',q),('len',q[q.up]),('xuong',q[~q.up]),('<=60 ngay',q[q.days<=60])):
        e=(z.prob_market-z.bs).values;b=[e[rng.integers(0,len(e),len(e))].mean() for _ in range(4000)]
        print(nm,len(z),'TB gia %.3f BS %.3f tan cuoi %.3f vung %.3f | chenh %.3f [%.3f,%.3f] |MAE %.3f | >BS %d >vung %d | tan cuoi chenh %.3f'%(z.prob_market.mean(),z.bs.mean(),z.prob_deribit.mean(),z.rob.mean(),e.mean(),*np.percentile(b,[2.5,97.5]),abs(e).mean(),(e>0).sum(),(z.prob_market>z.rob).sum(),(z.prob_market-z.prob_deribit).mean()))
    print(q[q.prob_market>q.rob-.03][['question','days','prob_market','bs','rob']].round(3).to_string());q['td']=(q.prob_market-q.bs)/(q.rob-q.bs);print(q.groupby(pd.cut(q.bs,[-1,.02,.2,.5,1]))[['prob_market','bs','rob']].agg(['mean','size']).round(3).to_string());q.to_csv('quotes40.csv',index=False)
