"""Enumerate every connected three-edge shape, quotiented by verified automorphisms."""
from itertools import combinations,chain
from math import comb
import sys
from cases import n,ne,norm,group,header

def emit(w,es):
    print(3,w,*chain.from_iterable(sorted(es)))

def main(shape):
    header()
    missing=set(ne)
    seen=set()
    total=0
    if shape=='star':
        for v in range(n):
            if v in seen:continue
            orbit={g[v] for g in group};seen.update(orbit)
            stab=[g for g in group if g[v]==v]
            assert len(stab)*len(orbit)==len(group)
            leaves=[x for x in range(n) if norm(v,x) in missing]
            assert len(leaves)==96
            used=set()
            for t in combinations(leaves,3):
                if t in used:continue
                ts={tuple(sorted(g[x] for x in t)) for g in stab}
                assert not ts & used
                used.update(ts)
                w=len(orbit)*len(ts);total+=w
                emit(w,[norm(v,x) for x in t])
            assert len(used)==comb(96,3)
        assert len(seen)==n and total==n*comb(96,3)
    elif shape=='triangle':
        labelled=0
        for t in combinations(range(n),3):
            es=tuple(combinations(t,2))
            if not all(e in missing for e in es):continue
            labelled+=1
            if t in seen:continue
            orb={tuple(sorted(g[x] for x in t)) for g in group}
            assert not seen & orb
            seen.update(orb);total+=len(orb);emit(len(orb),es)
        assert total==labelled==len(seen)
    elif shape=='path':
        # A 3-edge path has precisely one central edge. Canonically orient it
        # a < b, including when an automorphism interchanges its two endpoints.
        missing_at=[{j for j in range(n) if norm(i,j) in missing} for i in range(n)]
        for a,b in ne:
            if (a,b) in seen:continue
            orb={norm(g[a],g[b]) for g in group};seen.update(orb)
            stab=[g for g in group if norm(g[a],g[b])==(a,b)]
            assert len(stab)*len(orb)==len(group)
            used=set()
            for x in sorted(missing_at[a]-{b}):
                for y in sorted(missing_at[b]-{a,x}):
                    if (x,y) in used:continue
                    ends={(g[x],g[y]) if g[a]==a else (g[y],g[x]) for g in stab}
                    assert not used & ends
                    used.update(ends);w=len(orb)*len(ends);total+=w
                    emit(w,[norm(x,a),(a,b),norm(b,y)])
            assert len(used)==95**2-len(missing_at[a]&missing_at[b])
        triangles=sum(all(e in missing for e in combinations(t,2)) for t in combinations(range(n),3))
        assert len(seen)==len(ne) and total==len(ne)*95**2-3*triangles
    else:
        raise ValueError('expected star, triangle or path')
    print(shape,'labelled triples',total,file=sys.stderr)

if __name__=='__main__':main(sys.argv[1])
