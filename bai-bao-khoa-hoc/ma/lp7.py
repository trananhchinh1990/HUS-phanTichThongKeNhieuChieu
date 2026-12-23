"""Kiem doc lap Dinh ly 7: tren di dao ngau nhien, LP tim quy tac bien dong TOT NHAT trong moi quy tac thoa (L), roi so voi bien dong khong doi."""
import numpy as np,scipy.sparse as sp,time
from scipy.optimize import linprog
def build(d,T,lo,p,mono=1):
    ys=np.arange(-lo,d);n=len(ys);pi=np.zeros((T+1,n));pi[0,lo]=1;F=np.zeros(T+1)
    P=sp.lil_matrix((n,n))
    for i in range(n):
        if i+1<n: P[i,i+1]=p
        P[i,max(i-1,0)]+=1-p      # phan xa o day (rat xa)
    P=P.tocsr();up=np.zeros(n);up[-1]=p
    for t in range(T): pi[t+1]=P.T@pi[t];F[t+1]=F[t]+pi[t]@up
    # bien: a(t,y), chi khi pi>0
    idx=-np.ones((T,n),int);k=0
    for t in range(T):
        for i in range(n):
            if pi[t,i]>1e-13: idx[t,i]=k;k+=1
    r,c,v,b=[],[],[],[];row=0
    PT=P.T.tocsr();PP=P.toarray()
    for t in range(T-1):
        for i in range(n):
            j=idx[t+1,i]
            if j<0: continue
            r.append(row);c.append(j);v.append(1.)
            for q in range(max(0,i-1),min(n,i+2)):
                if PP[q,i]>0 and idx[t,q]>=0: r.append(row);c.append(idx[t,q]);v.append(-PP[q,i])
            b.append(0);row+=1
    if mono:
        for t in range(T):
            I=[i for i in range(n) if idx[t,i]>=0]
            for i,j in zip(I[:-1],I[1:]):   # a/pi khong tang theo y   (mono=-1: dao dau)
                lo_,hi=(i,j) if mono==1 else (j,i)
                r+= [row,row];c+=[idx[t,hi],idx[t,lo_]];s=max(pi[t,hi],pi[t,lo_]);v+=[s/pi[t,hi],-s/pi[t,lo_]];b.append(0);row+=1
    A=sp.csr_matrix((v,(r,c)),shape=(row,k));gain=np.zeros(k)
    gain[idx[:,-1][idx[:,-1]>=0]]=p
    ub=np.array([pi[t,i] for t in range(T) for i in range(n) if idx[t,i]>=0])
    C=np.r_[0,np.cumsum(pi.sum(1)[:-1])]   # c(w)
    return A,np.array(b),gain,ub,F,C,k
def run(d,T,lo,m,xs,mono=1):
    h=1.;p=.5+m/2/1. if False else .5*(1+np.tanh(m))   # buoc 1, drift m tren mot don vi phuong sai (xap xi)
    A,b,g,ub,F,C,k=build(d,T,lo,p,mono)
    ratio=F[1:]/C[1:];H=np.array(sorted(set(range(len(F)))))
    # bien lom cua duong (C,F): du doan cua Dinh ly 7 (ban roi rac)
    from scipy.spatial import ConvexHull
    def env(x):
        best=0
        for i in range(len(C)):
            if C[i]<=x:
                j=np.arange(len(C))[C>=x]
                w=np.where(C[j]>C[i],(x-C[i])/np.maximum(C[j]-C[i],1e-300),0);best=max(best,(F[i]+w*(F[j]-F[i])).max())
        return best
    for x in xs:
        t0=time.time();R=linprog(-g,A_ub=sp.vstack([A,sp.csr_matrix(np.ones((1,k)))]).tocsr(),b_ub=np.r_[b,x*d*d],bounds=np.c_[np.zeros(k),ub],method='highs')
        print('md=%.2f x/d2=%.2f LP %.5f | du doan Dinh ly 7 %.5f | chenh %+.1e  %.0fs'%(m*d,x,-R.fun,env(x*d*d),-R.fun-env(x*d*d),time.time()-t0),flush=True)
run(5,125,24,0.,(.4,.8,1.2,2.))
run(5,125,30,-.1,(.8,1.5))
run(5,125,24,.2,(.5,.8))
run(5,125,20,.6,(.1,.2,.3))
print('dao dau (bien dong tang theo gia), khong phai (L):');run(5,125,24,0.,(.8,1.2),-1)
print('bo dieu kien:');run(5,125,24,0.,(.8,1.2),0)
