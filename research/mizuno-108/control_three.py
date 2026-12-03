"""Compare projection and propagation with direct graph distances on fixed test cases."""
from itertools import combinations
from pathlib import Path
from random import Random
import subprocess,sys
from cases import n,m,edges,ne,idx,norm
from refine import check,g,total

r=Random(20261203)
old=sorted(edges)
assert n==108 and len(ne)==5184
def distances(F,e):
    h=g.copy();x,y=old[e];h[x]^=1<<y;h[y]^=1<<x
    for x,y in F:h[x]|=1<<y;h[y]|=1<<x
    result=0
    for i in range(n):
        reached=total((1<<i)|h[i],h)
        missed=((1<<n)-1)^reached
        if missed:result|=missed|1<<i
    return result

def rows():
    for i in range(640):
        while True:
            if i%2:
                v=r.randrange(n);leaves=[x for x in range(n) if norm(x,v) in idx]
                x,y=r.sample(leaves,2);third=r.choice(ne)
                if set(third)&{x,y,v}:continue
                F=[norm(x,v),norm(v,y),third];extra=(x,y)
            else:
                F=r.sample(ne,3)
                if len(set(x for e in F for x in e))!=6:continue
                extra=(0,0)
            break
        # Frequently target a deletion touching one of the edited old vertices.
        e=r.choice([j for j,(a,b) in enumerate(old) if a in F[0] or b in F[0]]) if i%3 else r.randrange(m)
        yield F,extra,e
    # Positive controls for repairs that require both arms of the wedge.
    for e in r.sample(range(m),32):
        x,y=old[e]
        v=r.choice([v for v in range(n) if norm(x,v) in idx and norm(y,v) in idx])
        third=r.choice([p for p in ne if set(p).isdisjoint((x,y,v))])
        yield [norm(x,v),norm(v,y),third],(x,y),e

def main(binary):
    inputs=list(rows())
    header=f'{n} {m}\n'+''.join(f'{a} {b}\n' for a,b in old)
    def call(mode,inputs):
        out=subprocess.run([str(Path(binary).resolve()),mode],input=header+inputs,text=True,check=True,capture_output=True)
        return [list(map(int,l.split())) for l in out.stdout.splitlines()]
    body='';plans='';expect=[];vote=[];essential=0
    for i,(F,extra,e) in enumerate(inputs):
        record=' '.join(map(str,[*(idx[f] for f in F),*extra]))
        body+=f'{i} {e} {record}\n';plans+=f'{i} {record}\n'
        q=distances(F,e);expect.append([i,q>>64,q%2**64])
        why,_=check(F);vote.append([i,{'degree':0,'domination':1,'not-ruled-out':2}[why]])
        if i>=640:
            a,b=old[e];v=next(iter(set(F[0])&set(F[1])))
            if not (g[a]&g[b]):  # no original bypass for this particular original edge
                assert a in F[0] and b in F[1] and v not in old[e]
                essential+=1
    assert essential>0 and call('inspect',body)==expect and call('control',plans)==vote
    print(len(inputs),'full distance projections and stage results agree;',essential,'two-new-edge bypass controls')

if __name__=='__main__':main(sys.argv[1])
