import numpy as np,pandas as pd,json
from scipy.stats import norm
from scipy.optimize import brentq,minimize_scalar
from scipy.integrate import quad
from scipy.interpolate import PchipInterpolator
D=pd.read_csv('du_lieu/sp500_vix.csv',usecols=['date','^GSPC','^VIX']).dropna();D['date']=pd.to_datetime(D.date);D=D.sort_values('date').reset_index(drop=True);S=D['^GSPC'].values;X=D['^VIX'].values/100;t=D.date.values
allS=pd.read_csv('du_lieu/sp500_vix.csv',usecols=['date','^GSPC']).dropna();allS['pk']=allS['^GSPC'].cummax();pk=dict(zip(pd.to_datetime(allS.date),allS.pk));print(D.date.min(),D.date.max(),len(D))
def Fd(v,m,d): return norm.cdf((m*v-d)/np.sqrt(v))+np.exp(2*m*d+norm.logcdf((-m*v-d)/np.sqrt(v)))
src=open('new.py').read();exec(src[src.index('def g(z'):src.index("print('m0'")].replace('Fm(','Fd('))
# bang noi suy can leverage: don vi d, m*d
def lev(v,d,m=-.5):
    q=m*d;s=lambda t:1-Fd(t,q,1.) if t>0 else 1.;f=lambda w:1/np.sqrt(2*np.pi*w**3)*np.exp(-(1-q*w)**2/2/w)
    x=v/d**2;W=np.geomspace(1e-3,1e9,6000);sv=1-Fd(W,q,1.);c=np.r_[W[0],W[0]+np.cumsum(np.diff(W)*(sv[1:]+sv[:-1])/2)];FF=1-sv
    r=FF/c;i=r.argmax();return x*r[i] if x<c[i] else np.interp(x,c,FF)
def lnH(L,K): return K/L-1-np.log(K/L)
H=lambda s,L,K:lnH(L,s)/lnH(L,K)
Hp=lambda s,L,K:(1/L-1/s)/lnH(L,K)
def Lstar(v,K):
    f=lambda L:-2*((1-L)/(K-L)*np.log(K)+(K-1)/(K-L)*np.log(L))-v
    return brentq(f,1e-6,1-1e-9)
# ngay bat dau: phien dau moi thang, ky han 30 ngay lich
idx=[i for i in range(1,len(D)) if D.date[i].month!=D.date[i-1].month];rows=[]
for i in idx:
    e=D.date[i]+pd.Timedelta(30,"D");j=D.date.searchsorted(e,side='right')-1
    if D.date.iloc[-1]<e: continue
    P=S[i:j+1]/S[i];v=X[i]**2*30/365;n=j-i
    for tag,d in [('k%.1f'%k,k*v**.5) for k in(.5,1,1.5,2)]+[('peak',np.log(pk[D.date[i]]/S[i]))]:
        if d<=1e-9 or (tag=='peak' and d>1e9): continue
        K=np.exp(d);h=np.where(P>=K)[0];hit=len(h)>0;L=Lstar(v,K);bs=Fd(v,-.5,d);ub=rob(v,-.5,d);dk=d+.5826*v**.5/n**.5;le=lev(v,d)
        rv=(np.diff(np.log(P))**2).sum()
        hedge=H(P[-1],L,K)-(Hp(P[h[0]],L,K)*(P[-1]-P[h[0]]) if hit else 0)-hit
        # delta hang ngay BS, phi 5 diem co ban moi lan giao dich
        pnl=0;pos=0;cost=0
        for q in range(n):
            if hit and q>=h[0]: break
            r=v*(n-q)/n;y=np.log(K/P[q]);eps=1e-4;dl=-(Fd(r,-.5,y+eps)-Fd(r,-.5,y-eps))/(2*eps)/P[q]
            cost+=abs(dl-pos)*P[q]*5e-4;pos=dl;pnl+=pos*(P[q+1]-P[q])
        cost+=abs(pos)*5e-4
        a1=(1/L-1)/lnH(L,K);Hh=Hp(P[h[0]],L,K) if hit else 0;und=5e-4*(a1+(Hh*P[h[0]] if hit else 0));v2=(X[i]+.01)**2*30/365;logx=(v2-v)/2/lnH(L,K)
        dpl=pnl-hit-cost
        rows.append((tag,D.date[i],v/d**2,hit,bs,Fd(v,-.5,dk),le,ub,hedge,bs+pnl-hit,bs+pnl-hit-cost,rv/v,Fd(v,-.5,dk)+dpl,ub+dpl,hedge-und,hedge-und-logx))
R=pd.DataFrame(rows,columns='tag date x hit bs bsd lev ub surplus delta deltac rvr d_c d_ub r_u r_ux'.split());R.to_csv('vix.csv',index=False)

def st(x): return dict(mean=float(x.mean()),sd=float(x.std()),loss=float((x<-1e-9).mean()),q1=float(x.quantile(.01)),min=float(x.min()))
for tg,q in R.groupby('tag'):
    print(tg,len(q),'np.float');print('hit %.3f bs %.3f bsd %.3f lev %.3f ub %.3f rv %.3f'%tuple(q[k].mean() for k in('hit','bs','bsd','lev','ub','rvr')))
    for k in('surplus','r_u','r_ux','d_c','d_ub'): print('   ',k,{a:round(b,3) for a,b in st(q[k]).items()})
q=R[R.tag=='peak'];b=pd.cut(q.x,[0,.05,.2,.7055,2,8,1e18]);print(q.groupby(b,observed=True).agg(n=('hit','size'),hit=('hit','mean'),bs=('bs','mean'),bsd=('bsd','mean'),lev=('lev','mean'),ub=('ub','mean')).round(3))
