"""Check the counts, then replay every first-stage survivor for a connected shape."""
import collections
from pathlib import Path
import sys
from refine import check

# representatives, eliminated at degree, eliminated at domination, remaining weight,
# remaining representatives, expected second-stage counts.
expected={
    'star':(114239,15402536,19128,9376,84,{'degree':9376}),
    'triangle':(1317,144784,1953,296,3,{'degree':294,'domination':2}),
    'path':(340329,46175922,133629,34950,235,{'degree':34950}),
}

def main(shape,filepath):
    reps,deg,dom,rem,count,reason=expected[shape]
    lines=Path(filepath).read_text().splitlines()
    summary=[f'k {k} representatives 0 degree 0 domination 0 unresolved 0' for k in range(3)]
    summary.append(f'k 3 representatives {reps} degree {deg} domination {dom} unresolved {rem}')
    if lines[-4:]!=summary or len(lines)!=count+4:
        raise ValueError('incomplete or different first-stage replay')
    hist=collections.Counter()
    unique=set()
    for l in lines[:-4]:
        row=l.split()
        assert len(row)==10 and row[:2]==['unresolved','3'] and row[-2]=='weight'
        v=list(map(int,row[2:8]));edges=tuple(zip(v[::2],v[1::2]))
        assert len(set(edges))==3 and edges not in unique
        unique.add(edges)
        degrees=sorted(collections.Counter(v).values())
        assert degrees=={'star':[1,1,1,3],'triangle':[2,2,2],'path':[1,1,2,2]}[shape]
        why,S=check(edges)
        if S:raise ValueError(('not excluded',edges,S))
        hist[why]+=int(row[-1])
    if hist!=reason or sum(hist.values())!=rem:
        raise ValueError(('unexpected refinement counts',hist))
    print(shape,deg+dom+rem,'labelled cases,',len(unique),'residual representatives,',dict(hist))

if __name__=='__main__':main(*sys.argv[1:])
