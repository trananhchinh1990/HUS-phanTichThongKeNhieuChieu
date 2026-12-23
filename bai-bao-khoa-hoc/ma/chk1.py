import numpy as np
from scipy.stats import norm
from scipy.optimize import brentq
# (1) ghep nguoc: cau Bessel tu eta ve d, cung nhieu -> hieu giam theo thoi gian nguoc
rng=np.random.default_rng(0);d=1.;t=1.;bad=0;mx=0
for trial in range(400):
    e1,e2=np.sort(rng.uniform(.05,3,2));n=20000;s=np.linspace(0,1,n+1)[:-1];s=t*(1-(1-s)**1.5);a,b=e1,e2;D=[b-a]
    for i in range(n-60):
        dt=s[i+1]-s[i];r=t-s[i];z=rng.normal()*dt**.5
        g=lambda x:d/r/np.tanh(x*d/r)-x/r
        a=abs(a+g(a)*dt+z);b=abs(b+g(b)*dt+z);D.append(b-a)
    D=np.array(D);inc=np.diff(D).max();mx=max(mx,inc)
    if trial==30: break
print('tang lon nhat cua hieu theo chieu nguoc',mx,'(0 = don dieu)')
# (2) drift am manh: do co gian e(u) tang?
def e(u,be):
    b,c=be+1,be-1;lE=-2*be*u*u+norm.logcdf(c*u);lG=norm.logcdf(-b*u);H=np.logaddexp(lE,lG)
    return u*(2*np.exp(norm.logpdf(b*u)-H)+4*be*u*np.exp(lE-H))
u=np.geomspace(1e-4,8,40000);w=[]
for be in np.r_[np.linspace(1,6,200),np.geomspace(6,400,100)]: w.append(np.diff(e(u,be)).min())
print('min de/du',min(w))
for be in(1.,1.5,2.,2.414,3,5,20): 
    us=brentq(lambda x:e(x,be)-2,1e-3,8);print(be,'chi',round(1/us**2,4),'2beta',2*be,'b+2+1/b',be+2+1/be)
