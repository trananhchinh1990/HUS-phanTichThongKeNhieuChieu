import numpy as np
from scipy.stats import norm
from scipy.optimize import brentq,minimize_scalar,linprog
P=norm.cdf;ph=norm.pdf;R=lambda y:np.exp(norm.logsf(y)-norm.logpdf(y))
K=lambda x,a:R((1-a)*x)+(1+2*a*x*x)*R((1+a)*x)-x
chi=lambda a:1/brentq(lambda x:K(x,a),1e-6,1e4)**2
A=np.linspace(-1,.99,400);c=[chi(a) for a in A];print('chi dec',np.all(np.diff(c)<0),'chi(-1)',chi(-1),chi(-.5),chi(0))
xs=np.geomspace(1e-4,50,6000);print('K dec',all(np.all(np.diff(K(xs,a))<0) for a in np.linspace(-1,1,81)),'K(1)min',K(xs,1.).min(),R(0.))
def Fm(v,m,d):return P((m*v-d)/v**.5)+np.exp(2*m*d+norm.logcdf((-m*v-d)/v**.5))
def g(z,m): return z*z if abs(m)<1e-12 else (z-(1-np.exp(-2*m*z))/(2*m))/m
def rob(v,m,d):
    if m>0 and v>=d/m: return 1.
    f=lambda lb:(g(np.exp(lb),m)+v)/g(np.exp(lb)+d,m)
    L=np.linspace(-12,4 if m>=0 else 4,4001);i=np.argmin([f(l) for l in L]);return min(f(l) for l in L) if i in(0,4000) else minimize_scalar(f,bounds=(L[i-1],L[i+1]),method='bounded',options=dict(xatol=1e-10)).fun
print('m0',rob(.03,0,.17),.03/(.03+.0289))
# exit check
for m in(-.5,1.72,3.,-3.):
  for b in(.05,.3):
    d=.17;p=(np.exp(0)-np.exp(2*m*b))/(np.exp(-2*m*d)-np.exp(2*m*b));Et=(d*p-b*(1-p))/m;print(m,b,p,Et,rob(Et,m,d))
def envl(v,m,d):
    vs=brentq(lambda v:Fm(v,m,d)-v*d/np.sqrt(2*np.pi*v**3)*np.exp(-(d-m*v)**2/2/v),1e-3*d*d,d*d);return Fm(v,m,d) if v>=vs else v*Fm(vs,m,d)/vs
for k in(1.05,1.1,1.2):
  for T in(1/12,.25,.5,1,2):
    d=np.log(k);v=.04*T;print(k,round(T,3),'BS %.3f ind %.3f any %.3f'%(Fm(v,-.5,d),envl(v,-.5,d),rob(v,-.5,d)))
for q in(.5,1,2,4,8): print(q,'F0 %.3f env %.3f any %.3f'%(Fm(q,0,1),envl(q,0,1),q/(1+q)))
