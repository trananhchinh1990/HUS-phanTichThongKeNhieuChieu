"""Ban 4: moi nuoc 1 chi so noi te, dinh va viec cham dinh tinh theo gia DONG CUA NGAY, moc du bao cuoi thang."""
import pandas as pd, numpy as np, warnings, sys, json
from scipy.stats import norm, f as Fd
warnings.filterwarnings('ignore')
R='du_lieu/'
q=pd.read_csv(R+'chi_so_quoc_te.csv',index_col=0,parse_dates=True); q['VN']=pd.read_csv(R+'vnindex.csv',index_col=0,parse_dates=True)['dnse']
if 'VN' in q: q=q.sort_index()
EM=['KR','TW','CN','IN','ID','MY','BR','MX','ZA','GR','VN','TR']
BO=['AU2','CN2','TR']      # trung nuoc; TR: lam phat rat cao (loai truoc khi xem ket qua, kiem do nhay sau)
HS=(12,24,36,60); o=lambda p:p.year*12+p.month
def load(bo=BO,th=.15):
    P={}
    for c in q:
        if c in bo: continue
        s=q[c].dropna()
        if c=='BR': s=s.loc['1995':]
        if len(s)<700: continue
        k=s.index.to_period('M');P[c]=(s.groupby(k).last(),s.groupby(k).max())
    return P
def marks(P,th=.15,L=24):
    rows=[];ep=[]
    for c,(me,mx) in P.items():
        M=None;k=0;l=np.log(me);r=l.diff()
        for i in range(12,len(me)):
            if M is None:
                w=mx.iloc[max(0,i-L+1):i+1].max()
                if me.iloc[i]<=(1-th)*w: M=w;e=i;k+=1;st=len(rows)
            elif mx.iloc[i]>=M:
                for z in range(st,len(rows)): rows[z]['endi']=o(me.index[i])
                ep.append((c,o(me.index[e]),o(me.index[i])));M=None
                continue
            if M is not None: rows.append(dict(c=c,ep=f'{c}{k}',ti=o(me.index[i]),ei=o(me.index[e]),d=np.log(M/me.iloc[i]),v=r.iloc[max(1,i-11):i+1].std(),endi=10**6))
        if M is not None: ep.append((c,o(me.index[e]),None))
    D=pd.DataFrame(rows);D['el']=D.ti-D.ei;D['em']=D.c.isin(EM);return D,ep
def surv(h,d,nu,s):
    a=norm.cdf((d-nu*h)/(s*np.sqrt(h)));lb=2*nu*d/s**2+norm.logcdf((-d-nu*h)/(s*np.sqrt(h)));return np.clip(a-np.exp(np.minimum(lb,0)),1e-12,1)
Z=norm.ppf((np.arange(100)+.5)/100)
def F(h,d,nu,sd,s): return 1-np.mean([surv(h,d+.5826*s/np.sqrt(21),nu+sd*z,s) for z in Z],axis=0)   # quan sat hang ngay
def drift(P,cut,mode='nhom'):
    """xu huong tung nuoc tu MOI loi suat thang den cut, co lai ve trung binh nhom."""
    RR=pd.DataFrame({c:np.log(m).diff() for c,(m,_) in P.items()});RR=RR[[o(x)<=cut for x in RR.index]];RR=RR.loc[:,RR.notna().sum()>=24]
    x=RR.mean();n=RR.notna().sum();s2=(RR.std()/np.sqrt(n))**2;out={}
    G={'EM':[c for c in x.index if c in EM],'DM':[c for c in x.index if c not in EM]} if mode=='nhom' else {'ALL':list(x.index)}
    Q_=0;df=0;C=0;mu={}
    for g,cs in G.items():
        if not cs: continue
        w=1/s2[cs];mu[g]=(w*x[cs]).sum()/w.sum();Q_+=(w*(x[cs]-mu[g])**2).sum();df+=len(cs)-1;C+=w.sum()-(w**2).sum()/w.sum()
    tau2=max(0,(Q_-df)/C) if C>0 else 0
    for g,cs in G.items():
        if not cs: continue
        w=1/(s2[cs]+tau2);mu[g]=(w*x[cs]).sum()/w.sum()
        a=RR[cs].mean(axis=1).dropna();u=a-a.mean();L=6;vv=(u@u+2*sum((1-j/(L+1))*(u.values[j:]@u.values[:-j]) for j in range(1,L+1)))/len(a)**2   # sai so TB nhom, HAC
        for c in cs:
            k=tau2/(tau2+s2[c]);out[c]=(mu[g]+k*(x[c]-mu[g]),np.sqrt(k*s2[c]+(1-k)**2*vv))
        out['_'+g]=(mu[g],np.sqrt(vv),tau2**.5)
    return out,RR
def volfit(D,P,cut,H=36):
    """ln(do lech chuan H thang toi) ~ ln(12 thang qua) + ln(dai han); chi dung du lieu den cut"""
    X=[];Y=[];lr={}
    for c,(m,_) in P.items():
        r=np.log(m).diff();r=r[[o(x)<=cut for x in r.index]].dropna()
        if len(r)<24: continue
        a=np.log(r.rolling(12).std());b=np.log(r.expanding(24).std());f=np.log(r.rolling(H).std().shift(-H));z=pd.concat([a,b,f],axis=1,keys=['a','b','f']).dropna();X.append(z.iloc[:,:2]);Y.append(z.iloc[:,2]);lr[c]=r.std()
    X=pd.concat(X);A=np.column_stack([np.ones(len(X)),X]);return np.linalg.lstsq(A,pd.concat(Y),rcond=None)[0],lr
def sig(D,vb,lr): return np.exp(vb[0]+vb[1]*np.log(D.v)+vb[2]*np.log(D.c.map(lr)))
def km(el,ev):
    s=np.ones(1500);c=1
    for u in range(1,1500):
        n=(el>=u).sum()
        if n:c*=1-((el==u)&ev).sum()/n
        s[u]=c
    return s
def oos(P,D,y0=2000,last=2026*12+12,extra=None):
    out=[]
    for y in range(y0,2027):
        cut=y*12;te=D[(D.ti>cut)&(D.ti<=cut+12)];T=D[D.ti<=cut]
        dn,_=drift(P,cut);da,_=drift(P,cut,'gop');te=te[te.c.isin(dn)]
        if len(te)==0 or len(T)<60: continue
        vb,lr=volfit(D,P,cut);s=sig(te,vb,lr).values
        e=T.groupby('ep').agg(ei=('ei','first'),endi=('endi','first'));ev=(e.endi<=cut).values;S=km((np.where(ev,e.endi,cut)-e.ei).values,ev)
        for h in HS:
            t=T[T.ti+h<=cut]
            if len(t)<60: continue
            yy=(t.endi<=t.ti+h).values;ed=np.quantile(t.d,[.2,.4,.6,.8]);fr=np.array([yy[np.digitize(t.d,ed)==i].mean() for i in range(5)])
            z=pd.DataFrame({'c':te.c,'ep':te.ep,'em':te.em,'ti':te.ti,'d':te.d,'h':h,'y':(te.endi<=te.ti+h).astype(float)})
            z['nhom']=F(h,te.d.values,te.c.map(lambda c:dn[c][0]).values,te.c.map(lambda c:dn[c][1]).values,s)
            z['gop']=F(h,te.d.values,te.c.map(lambda c:da[c][0]).values,te.c.map(lambda c:da[c][1]).values,s)
            z['nu0']=1-surv(h,te.d.values+.5826*s/21**.5,0.0,s)
            z['KM']=[1-S[a+h]/max(S[a],1e-9) for a in te.el];z['DQ']=fr[np.digitize(te.d,ed)]
            out.append(z[(te.ti+h<=last).values])
    return pd.concat(out)
def skill(Q,a,b,B=2000):
    g=pd.DataFrame({'a':(Q[a]-Q.y)**2,'b':(Q[b]-Q.y)**2,'k':Q.ti//36}).groupby('k').sum().values;i=np.random.default_rng(1).integers(0,len(g),(B,len(g)));v=1-g[i,0].sum(1)/g[i,1].sum(1);return [round(100*x,1) for x in(1-g[:,0].sum()/g[:,1].sum(),*np.percentile(v,[2.5,97.5]))]
def vn_now(P,D,last=2026*12+12):
    d=np.log(1927.94/1618.66);dn,RR=drift(P,last);vb,lr=volfit(D,P,last);v=np.log(P['VN'][0]).diff().iloc[-12:].std();s=np.exp(vb[0]+vb[1]*np.log(v)+vb[2]*np.log(lr['VN']));return d,dn,vb,v,lr['VN'],s,RR
if __name__=='__main__':
    P=load();D,ep=marks(P);last=2026*12+12
    done=np.array([b-a for _,a,b in ep if b]);emd=np.array([b-a for c,a,b in ep if b and c in EM]);dmd=np.array([b-a for c,a,b in ep if b and c not in EM])
    print('nuoc',len(P),'EM',[c for c in P if c in EM],'dot',len(ep),'xong',len(done),'moc',len(D),'| EM dot',sum(c in EM for c,_,_ in ep),'| trung vi da xong all/DM/EM',np.median(done),np.median(dmd),np.median(emd),'max',done.max())
    d,dn,vb,v,lrv,s,RR=vn_now(P,D)
    print({k:np.round(np.array(x)*100,3).tolist() for k,x in dn.items() if k[0]=='_' or k in('VN','CN','US','JP','ID')});print('VN: d',d,'vol12',v,'dai han',lrv,'sigma',s,'vb',vb)
    C=RR.loc['2000':].corr(min_periods=60);w=np.linalg.eigvalsh(C.fillna(C.stack().mean()));print('PC1 %.2f'%(w[-1]/w.sum()),'N hieu dung %.1f / %d'%(w.sum()**2/(w**2).sum(),len(w)))
    for h in(6,12,18,24,36,48,60,84,120): print(h,round(float(F(h,d,dn['VN'][0],dn['VN'][1],s)),3),end=' | ')
    H=np.arange(1,601);Fv=np.array([F(h,d,dn['VN'][0],dn['VN'][1],s) for h in H]);print('\nphan vi',{p:(int(H[np.argmax(Fv>=p)]) if (Fv>=p).any() else None) for p in(.1,.25,.5,.75,.9)})
    Q=oos(P,D);Q.to_csv('Q.csv')
    for nm,g in (('tat ca',Q),('DM',Q[~Q.em]),('EM',Q[Q.em]),('VN',Q[Q.c=='VN'])):
        for h in HS:
            z=g[g.h==h];print(nm,h,'n',len(z),'dot',z.ep.nunique(),'thuc te %.2f'%z.y.mean(),{k:'%.2f/%.3f'%(z[k].mean(),((z[k]-z.y)**2).mean()) for k in('nhom','gop','nu0','DQ','KM')})
    for g,n in((Q,'all'),(Q[Q.em],'EM')): print(n,{f'{a}|{b}':skill(g,a,b) for a,b in(('nhom','KM'),('nhom','DQ'),('nhom','gop'),('nhom','nu0'))})
