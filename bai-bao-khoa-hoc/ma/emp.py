from mh4 import *
P=load();D,ep=marks(P);last=2026*12+12;U=norm.ppf((np.arange(60)+.5)/60);cs=.705452;out=[]
def G(h,d,nu,s): return 1-surv(h,d+.5826*s/21**.5,nu,s)
def disp(P,cut,b,lr,H=24):
    e=[]
    for c,(m,_) in P.items():
        r=np.log(m).diff();r=r[[o(x)<=cut for x in r.index]].dropna()
        if c not in lr or len(r)<60: continue
        a=np.log(r.rolling(12).std());q=np.log(r.rolling(H).std().shift(-H));z=pd.concat([a,q],axis=1,keys=['a','f']).dropna();e.append((z.f-(b[0]+b[1]*z.a+b[2]*np.log(lr[c]))).values)
    e=np.concatenate(e);return max(e.var()-1/(2*(H-1)),0)**.5
for y in range(2000,2027):
    cut=y*12;te=D[(D.ti>cut)&(D.ti<=cut+12)];dn,_=drift(P,cut,'gop');te=te[te.c.isin([c for c in dn if c[0]!='_'])]
    if not len(te): continue
    vb,lr=volfit(D,P,cut);s=sig(te,vb,lr).values;w=disp(P,cut,vb,lr);sE=s*np.exp(w*w);nu=te.c.map(lambda c:dn[c][0]).values;d=te.d.values
    for h in HS:
        z=te[['c','ep','em','ti','d']].assign(h=h,y=(te.endi<=te.ti+h).astype(float),w=w,x=sE**2*h/d**2,a=nu*h/d,const=G(h,d,nu,sE),mix=np.mean([G(h,d,nu,s*np.exp(w*q)) for q in U],0),const0=G(h,d,0*nu,sE),mix0=np.mean([G(h,d,0*nu,s*np.exp(w*q)) for q in U],0));out.append(z[(te.ti+h<=last).values])
Q=pd.concat(out);Q.to_csv('emp.csv');print('w',Q.w.min(),Q.w.max())
for h in HS:
    q=Q[Q.h==h];print(h,len(q),'y %.3f'%q.y.mean(),{k:(round(q[k].mean(),3),round(((q[k]-q.y)**2).mean(),4)) for k in('const','mix','const0','mix0')})
b=pd.cut(Q.x,[0,cs/4,cs/2,cs,2,5,20,1e9]);print(Q.groupby(b,observed=True).agg(n=('y','size'),y=('y','mean'),const=('const','mean'),mix=('mix','mean'),const0=('const0','mean'),mix0=('mix0','mean')).round(3))
for nm,q in(('x>=c*',Q[Q.x>=cs]),('x<c*',Q[Q.x<cs]),('x>=c*, nuh<d',Q[(Q.x>=cs)&(Q.a<1)]),('nuh>d',Q[Q.a>1])):print(nm,len(q),'bias const %.3f mix %.3f'%((q.const-q.y).mean(),(q['mix']-q.y).mean()),'skill mix|const',skill(q,'mix','const'),'theory const-mix mean %.4f share>0 %.3f'%((q.const-q['mix']).mean(),(q.const>q['mix']).mean()))
print('all',skill(Q,'mix','const'))
