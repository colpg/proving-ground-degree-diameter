"""Orbit representatives for first edges and wedges; the C++ replay fills the rest."""
from cases import group, norm, n, ne, header
from itertools import combinations
from math import comb

header()
missing=set(ne)
seen=set()
orbits=[]
for edge in ne:
    if edge in seen:continue
    a,b=edge
    orb={norm(g[a],g[b]) for g in group}
    assert not orb&seen
    seen.update(orb);orbits.append((edge,sorted(orb)))
assert len(seen)==len(ne)
print(len(orbits))
for (a,b),orb in orbits:
    print(a,b,len(orb),*(i for x in orb for i in x))
seen=set()
wedges=[]
for v in range(n):
    if v in seen:continue
    orb={g[v] for g in group};seen.update(orb)
    stab=[g for g in group if g[v]==v]
    leaves=[x for x in range(n) if norm(v,x) in missing]
    used=set()
    for a,b in combinations(leaves,2):
        if (a,b) in used:continue
        bo={norm(g[a],g[b]) for g in stab}
        assert not bo&used
        used.update(bo);wedges.append((v,a,b,len(orb)*len(bo)))
    assert len(used)==comb(96,2)
assert sum(w for v,a,b,w in wedges)==n*comb(96,2)
print(len(wedges))
for row in wedges:print(*row)
