"""Produce labelled 0/1-edge cases, and representatives covering *all* ordered pairs of nonedges.
Only permutations explicitly checked on the primary graph are used."""
from pathlib import Path
from urllib.request import urlopen
import json,itertools,hashlib,sys
base='https://raw.githubusercontent.com/rmizuno42/ddp/9723ef18fde953641963c628b796b188b117c349/results/degree11-diameter2/certificate/'
edgesdata=urlopen(base+'graph.edges').read()
if hashlib.sha256(edgesdata).hexdigest()!='31bb595ec83b36f6bc0e5eb4dd8daee36d36c07f0adfa3384f196d7d2af2ed41':raise ValueError('different primary graph')
rows=[tuple(map(int,s.split())) for s in edgesdata.splitlines()];n,m=rows[0];edges=set(rows[1:])
assert len(edges)==m==594 and n==108
def norm(x,y):return (x,y) if x<y else (y,x)
gens=[tuple(g) for g in json.load(urlopen(base+'automorphisms.json'))['generators']]
for g in gens:
    if sorted(g)!=list(range(n)) or {norm(g[x],g[y]) for x,y in edges} != edges:raise ValueError('invalid automorphism')
start=tuple(range(n));group={start};q=[start]
while q:
    g=q.pop()
    for h in gens:
        v=tuple(g[i] for i in h)
        if v not in group:q.append(v);group.add(v)
ne=sorted(set(itertools.combinations(range(n),2))-edges);idx={e:i for i,e in enumerate(ne)}
assert len(group)==252 and len(ne)==5184
def header():
    print(n,m)
    for a,b in sorted(edges):print(a,b)

if __name__=='__main__':
    maps=[[idx[norm(g[a],g[b])] for a,b in ne] for g in group]
    header()
    # weight = number of full labelled ordered configurations represented by the row
    print(0,1)
    for a,b in ne:print(1,1,a,b)
    if '--no-two' in sys.argv:sys.exit()
    used=set();tot=0;rep=0
    for i,(a,b) in enumerate(ne):
        if i in used:continue
        orb={g[i] for g in maps};used.update(orb)
        stab=[g for g in maps if g[i]==i]
        assert len(stab)*len(orb)==len(group)
        done={i}
        for j,(c,d) in enumerate(ne):
            if j in done:continue
            orbitj={g[j] for g in stab};done.update(orbitj)
            w=len(orb)*len(orbitj);print(2,w,a,b,c,d);tot+=w;rep+=1
        assert len(done)==len(ne)
    assert tot==len(ne)*(len(ne)-1)
    print('ordered two-edge configurations',tot,'representatives',rep,file=sys.stderr)
