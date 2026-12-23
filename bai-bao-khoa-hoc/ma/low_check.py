"""Bat dang thuc tung quy dao cho can duoi (Dinh ly 12)."""
import numpy as np
rng=np.random.default_rng(2);K=1.1;m=1
for z in(.5,.8,1.):
    S=np.exp(rng.normal(0,.4,400000));H=np.where(S>=K,1,rng.integers(0,2,len(S)))
    rhs=(S>=K)+(np.maximum(S-K,0)-np.maximum(z-S,0))/(K-z)-H*(S-K)/(K-z);print(z,(H-rhs).min(),(H-rhs).max())
