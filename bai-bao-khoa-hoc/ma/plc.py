import pandas as pd,numpy as np
Q=pd.read_csv('emp.csv');cs=.705452;rng=np.random.default_rng(7)
Q['e']=Q.const-Q.y;Q['g']=Q.const-Q['mix'];Q['blk']=(Q.ti-Q.ti.min())//84
b=lambda f,q:((f-q.y)**2).mean()
reg={'1':Q[(Q.x>=cs)&(Q.a<1)],'2':Q[(Q.x>=cs)&(Q.a>=1)],'3':Q[Q.x<cs]}
for k,q in reg.items():
    s=q.g.mean();print(k,len(q),'shift %.4f'%s,'mix gain %.2f placebo %.2f const0 %.2f'%tuple(100*(1-b(f,q)/b(q.const,q)) for f in(q['mix'],q.const-s,q.const0)))
    print('  by h',{h:(len(z),round(z.y.mean(),3),round(z.const.mean(),3),round(z['mix'].mean(),3),round(100*(1-b(z['mix'],z)/b(z.const,z)),2),round(100*(1-b(z.const-z.g.mean(),z)/b(z.const,z)),2)) for h,z in q.groupby('h')})
def ols(q):
    X=np.c_[np.ones(len(q)),q.g];return np.linalg.lstsq(X,q.e,rcond=None)[0]
for nm,q in(('1',reg['1']),('all',Q)):
    B=[z for _,z in q.groupby('blk')];bs=[]
    for _ in range(2000): bs.append(ols(pd.concat([B[i] for i in rng.integers(0,len(B),len(B))])))
    print(nm,'intercept,slope',ols(q),np.percentile(bs,[2.5,97.5],0).round(3).tolist(),len(B),'corr',np.corrcoef(q.g,q.e)[0,1])
    d=[];
    for _ in range(2000):
        z=pd.concat([B[i] for i in rng.integers(0,len(B),len(B))]);d.append(100*(b(z.const-z.g.mean(),z)-b(z['mix'],z))/b(z.const,z))
    print('  mix minus placebo gain',np.percentile(d,[2.5,50,97.5]).round(2))
