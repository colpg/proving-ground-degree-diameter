"""Strengthen the two-edge necessary condition by iteratively removing impossible neighbours."""
from urllib.request import urlopen
from pathlib import Path
import hashlib,sys,itertools,collections
url='https://raw.githubusercontent.com/rmizuno42/ddp/9723ef18fde953641963c628b796b188b117c349/results/degree11-diameter2/certificate/graph.edges'
d=urlopen(url).read()
assert hashlib.sha256(d).hexdigest()=='31bb595ec83b36f6bc0e5eb4dd8daee36d36c07f0adfa3384f196d7d2af2ed41'
rows=[tuple(map(int,s.split())) for s in d.splitlines()];edges=rows[1:]
N,D=108,11;V=(1<<N)-1
g=[0]*N
for u,v in edges:g[u]|=1<<v;g[v]|=1<<u
def verts(bits):
    while bits:
        q=bits&-bits;yield q.bit_length()-1;bits^=q
def total(bits,graph):
    t=bits
    for x in verts(bits):t|=graph[x]
    return t
def original_losses():
    out=[]
    for u,v in edges:
        h=g.copy();h[u]^=1<<v;h[v]^=1<<u
        pairs=[]
        for x in range(N):
            reach=total(h[x]|(1<<x),h);pairs += [(x,y) for y in verts((V^reach)&((1<<x)-1))]
        out.append(pairs)
    return out
loss=original_losses()
def check(F):
    h=g.copy();extra=[0]*N
    for a,b in F:h[a]|=1<<b;h[b]|=1<<a;extra[a]+=1;extra[b]+=1
    rules=[]
    for (x,y),pairs in zip(edges,loss):
        h[x]^=1<<y;h[y]^=1<<x
        q=0
        for a,b in pairs:
            if not (h[a]&(1<<b) or h[a]&h[b]):q|=1<<a|1<<b
        h[x]^=1<<y;h[y]^=1<<x
        if q.bit_count()<=D:rules.append((x,y,q))
    T=V
    while True:
        eligible=[0]*N;options=[0]*N
        for x,y,q in rules:
            if q&~T:continue
            options[x]+=1;options[y]+=1
            if (q|1<<x).bit_count()<=D:eligible[x]+=1
            if (q|1<<y).bit_count()<=D:eligible[y]+=1
        if any(a<b for a,b in zip(options,extra)):return 'degree',0
        new=T & sum(1<<i for i,k in enumerate(eligible) if k>extra[i])
        if new.bit_count()<10 or total(new,h)!=V:return 'domination',0
        if new==T:break
        T=new
    return 'not-ruled-out',T
if __name__=='__main__':
    lines=Path(sys.argv[1]).read_text().splitlines()
    expected=[
        'k 0 representatives 1 degree 0 domination 1 unresolved 0',
        'k 1 representatives 5184 degree 4941 domination 243 unresolved 0',
        'k 2 representatives 200700 degree 26776818 domination 90546 unresolved 1308']
    if lines[-3:]!=expected:raise ValueError('first-stage replay missing, incomplete or different')
    records=[s.split() for s in lines[:-3]]
    if len(records)!=28 or len({tuple(r[2:6]) for r in records})!=28 or sum(int(r[-1]) for r in records)!=1308:
        raise ValueError('missing or duplicate first-stage survivors')
    tally=collections.Counter()
    for i,row in enumerate(records):
        assert row[1]=='2'
        a,b,c,d=map(int,row[2:6]);reason,S=check([(a,b),(c,d)]);tally[reason]+=int(row[-1])
        if S: print('unresolved-refined',a,b,c,d,list(verts(S)),int(row[-1]),flush=True)
    print('second-stage',len(records),dict(tally))
    if tally!={'degree':1308}:raise ValueError('second stage did not reproduce the exclusion')
