import numpy as np,subprocess,io
for M,nm in((1,'expOU'),(2,'Heston')):
  for rho in(-1.,-.7,-.3):
    for kap in(1,2,8):
      R=np.loadtxt(io.BytesIO(subprocess.run(['./clk',str(M),str(rho),str(kap),'150000'],capture_output=True).stdout));w=[];
      for k in range(3):
        r=R[R[:,0]==k];q=np.quantile(r[:,1],np.linspace(0,1,13));b=np.clip(np.searchsorted(q,r[:,1])-1,0,11)
        for h in np.quantile(r[:,2],[.2,.4,.6,.8]):
          p=np.array([(r[b==j,2]>=h).mean() for j in range(12)]);n=len(r)/12;dz=np.diff(p)/np.sqrt(np.maximum(p[1:]*(1-p[1:])+p[:-1]*(1-p[:-1]),1e-4)/n);w.append((dz.min(),k,p[0],p[-1]))
      z=min(w);neg=sum(x[0]<-3 for x in w);print(nm,rho,kap,'min z %.2f (moc %d)'%z[:2],'so vi pham z<-3:',neg,'P thap/cao: %.2f %.2f'%(w[5][2],w[5][3]),flush=True)
