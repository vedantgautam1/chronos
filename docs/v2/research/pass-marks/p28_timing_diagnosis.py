"""Why B's junk share was high at 1,000 ideas: a diagnosis made AFTER the result was seen.

It changes no verdict (timing-rerun-results.md, section 4). It rebuilds the planted streams from the run's
own seeds and measures how much planted edge the ideas labelled junk picked up by accident.
Run as p28_timing_sim.py is run: `inherit` (10 s), or `replay` (7 min), which replays the four
least and four most affected streams of 1,000 (chosen by `inherit`, before their passes were seen).
"""
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import p28_timing_sim as m

REPLAY = (21, 9, 38, 15, 29, 3, 4, 30)     # least affected first


def inherit(a):
    n,k=a; rng=np.random.default_rng([28_000,1,n,k])       # same draws, same order, as stream()
    th=m.schedule(rng,m.T,m.NT); ts=m.schedule(rng,m.S,m.NS); m.noise(rng,m.T); m.noise(rng,m.S)
    has=rng.random(n)<.1; e=np.zeros(m.T); ideas=[]
    for i in range(n):
        sg,o=rng.choice([-1.,1.]),rng.random()<.5
        r=m.base_rule(rng,m.T,m.NT,th,sg,o); m.base_rule(rng,m.S,m.NS,ts,sg,o); ideas.append((r,o))
        if has[i]: e+=m.bump(m.T,r,m.bump_size(rng.choice(m.SHARPES),m.T,r))
    c=np.concatenate([[0],np.cumsum(e)])
    # planted gain over random entries (e sums to 0), in null sds: all trades, shared half, own half
    z=lambda r,q:(r[2][q]*(c[r[0][q]+r[1][q]]-c[r[0][q]])).sum()/math.sqrt(r[1].sum())
    J=[(z(r,r[3]|True),z(r,~r[3]),z(r,r[3]),o) for (r,o),h in zip(ideas,has) if not h]
    return k,np.array(J,float),abs(e.sum())
if __name__=="__main__":
    with ProcessPoolExecutor(8) as ex:
        if sys.argv[1]=="replay":
            for k,(o,e,_) in zip(REPLAY,ex.map(m.stream,[([28_000,1,1000,k],1000,.1) for k in REPLAY])):
                print(k,"edges",e,{r:"junk %d of %d"%(o[r][0],o[r][1]) for r in m.RULES},flush=True)
            sys.exit()
        for n,runs in ((10,40),(100,40),(1000,40)):
            R=list(ex.map(inherit,[(n,k) for k in range(runs)]))
            A=np.concatenate([x[1] for x in R])
            print(n,"junk ideas",len(A),"rms inherited edge (null sds): all %.2f shared half %.2f own half %.2f | one-sided %.2f mixed %.2f | max %.2f"%(*np.sqrt((A[:,:3]**2).mean(0)),*[math.sqrt((A[A[:,3]==o,0]**2).mean()) for o in(1,0)],A[:,0].max()),"share>1sd %.3f"%(A[:,0]>1).mean())
        q=sorted((float(np.sqrt((x[1][:,0]**2).mean())),x[0]) for x in R)
        print("least",q[:4],"most",q[-4:])
