"""Kiem doc lap Dinh ly 2 va 4: bao lom SO cua F_m va P_a (khong dung cong thuc nguong) so voi bao lom trong bai; va cac bat dang thuc trung gian cua Phu luc A."""
import numpy as np,mpmath as mp
from scipy.special import erfcx
from scipy.stats import norm
from scipy.optimize import brentq
R=lambda y:np.sqrt(np.pi/2)*erfcx(y/np.sqrt(2))
def Fm(v,m): s=np.sqrt(v);return norm.cdf((m*v-1)/s)+np.exp(2*m+norm.logcdf((-m*v-1)/s))
def Pa(v,a): s=np.sqrt(v);return norm.cdf((a-1)/s)+np.exp(2*a/v+norm.logcdf(-(a+1)/s))
def hull(v,g):   # bao lom tren luoi
    H=[0]
    for i in range(1,len(v)):
        while len(H)>1 and (g[H[-1]]-g[H[-2]])*(v[i]-v[H[-2]])<=(g[i]-g[H[-2]])*(v[H[-1]]-v[H[-2]]): H.pop()
        H.append(i)
    return np.interp(v,v[H],g[H])
v=np.r_[0,np.geomspace(1e-4,3e4,60001)];w=0
def test(g,lab):
    y=np.r_[0,g(v[1:])];h=hull(v,y)
    f=lambda x:(g(x)-x*(g(x*(1+1e-6))-g(x*(1-1e-6)))/(2e-6*x));xs=np.geomspace(1e-3,3e3,4000);s=np.sign([f(x) for x in xs]);k=np.where((s[1:]>0)&(s[:-1]<0))[0];n=len(k)
    vs=brentq(f,xs[k[0]],xs[k[0]+1]);t=np.where(v<vs,v*g(vs)/vs,y);sel=v<2e4
    return n,vs,abs(h-t)[sel].max()
for m in(-6,-3,-1,-.5,-.1,0,.1,.5,1,3,6): r=test(lambda x:Fm(x,m),m);print('F m=%5.1f so lan doi dau %d nguong %.4f sai lech bao lom %.1e'%(m,*r))
for a in(-10,-4,-2,-1.2,-1,-.5,-.1,0,.3,.6,.9): r=test(lambda x:Pa(x,a),a);print('P a=%5.1f so lan doi dau %d nguong %.4f sai lech bao lom %.1e'%(a,*r))
# Phu luc A, buoc 2,4,5: do chinh xac cao
mp.mp.dps=40;Rm=lambda y:mp.sqrt(mp.pi/2)*mp.exp(y*y/2)*mp.erfc(y/mp.sqrt(2))
def K(al,x): return Rm((1-al)*x)+(1+2*al*x*x)*Rm((1+al)*x)-x
bad=0;cnt=0
for al in np.linspace(-1,1,41):
    for x in np.geomspace(1e-3,60,60):
        al_=mp.mpf(float(al));x_=mp.mpf(float(x));d=mp.diff(lambda t:K(al_,t),x_);bad+=d>=0;cnt+=1
        if al<1: bad+=mp.diff(lambda t:K(t,x_),al_)<=0;cnt+=1
        if al==1: bad+=K(al_,x_)<=0;cnt+=1
        for y in((1-al_)*x_,(1+al_)*x_):
            if y>0: q=1-y*Rm(y);bad+=not(1/(y*y+3)<=q<=1/(y*y+1));cnt+=1
print('Phu luc A: %d phep thu, sai %d'%(cnt,bad))
