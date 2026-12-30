from pathlib import Path
import itertools,json,sys,tarfile

here=Path(__file__).resolve().parent
if len(sys.argv)!=2: raise SystemExit('Usage: python verify_five.py CNF_DIRECTORY')
src=Path(sys.argv[1])
if not __debug__:raise SystemExit('Run without -O so that verification assertions remain active.')
cert=json.loads((here/'data'/'five.json').read_text('utf-8'))
assert set(cert)=={'179','180','181','183','184'}

def load_inputs():
    names={'mc2024_track1_'+i+'.cnf':i for i in cert}
    if src.is_dir():
        for file,i in names.items():
            yield i,(src/file).read_text().splitlines()
    else:
        with tarfile.open(src,'r:gz') as ar:
            for t in ar:
                name=Path(t.name).name
                if t.isfile() and name in names and t.name=='cnf/'+name:
                    yield names[name],ar.extractfile(t).read().decode().splitlines()

def read_dimacs(lines):
    n,m=map(int,next(s.split()[2:4]for s in lines if s.startswith('p cnf')))
    clauses=[];c=[]
    for s in lines:
        s=s.strip()
        if not s or s[0] in 'pc%':continue
        for l in map(int,s.split()):
            assert abs(l)<=n
            if l:c.append(l)
            else:clauses.append(tuple(c));c=[]
    assert not c and len(clauses)==m
    return n,clauses

def simplify(n,clauses):
    fixed={}
    while True:
        todo={};res=[]
        for c in clauses:
            if any(fixed.get(abs(l))==(l>0) for l in c):continue
            r={l for l in c if abs(l) not in fixed}
            if any(-l in r for l in r):continue
            assert r
            if len(r)==1:
                l=next(iter(r))
                assert todo.setdefault(abs(l),l>0)==(l>0)
            else:res.append(r)
        if not todo:break
        clauses=res;fixed.update(todo)
    F=set(range(1,n+1))-fixed.keys()
    graph={u:set() for u in F};rev={v:set() for v in F}
    for c in res:
        assert len(c)==2 and min(c)<0<max(c)
        u,v=-min(c),max(c)
        graph[u].add(v);rev[v].add(u)
    return F,graph,rev,{i for i,x in fixed.items()if x}

def reachable(graph,start):
    seen={start};stack=[start]
    while stack:
        more=graph[stack.pop()]-seen
        seen.update(more);stack.extend(more)
    return seen

def check(num,n,clauses):
    z=cert[num]
    V,G,R,fixed=simplify(n,clauses);q=len(V)
    sources={v for v in V if not R[v] and G[v]}
    sinks={v for v in V if not G[v] and R[v]}
    assert q==z['q'] and len(sources)==z['sources'] and len(sinks)==z['sinks']
    up={v:reachable(G,v)for v in V}
    # Each pair uses an implication in the ORIGINAL graph.
    pairs=z['pairs']
    assert len({i for p in pairs for i in p})==2*len(pairs)
    assert all(a in V and b in up[a] for a,b in pairs)
    H={v:G[v].copy() for v in V};B={v:R[v].copy()for v in V}
    for a,b in pairs:H[b].add(a);B[a].add(b)
    assert reachable(H,min(V))==reachable(B,min(V))==V
    # Independent sufficient condition via an undirected comparability cycle.
    C=z['cycle']
    assert set(C)==V and len(C)==q
    assert all(a in up[b] or b in up[a] for a,b in zip(C,C[1:]+C[:1]))
    A,T=z['odd_sources'],z['odd_sinks']
    assert len(set(A))==len(A)==len(set(T))==len(T)
    assert set(A)<=sources and set(T)<=sinks and all(not up[a]&set(T) for a in A)
    verified=set()
    def value(rows,k):
        distinct=set(map(frozenset,rows))
        assert len(distinct)==len(rows)==k
        for r in distinct-verified:
            true=fixed|r
            assert all(any((l>0)==(abs(l)in true)for l in c)for c in clauses)
            verified.add(r)
        # Distances recomputed from row pairs. Fixed coordinates always agree.
        return sum(len(a^b)for a,b in itertools.combinations(rows,2))
    results={}
    for h in range(1,2+min(len(sources),len(sinks))):
        k=2*h
        rows=[set(),V]+[V-{u}for u in sorted(sources)[:h-1]]+[{v}for v in sorted(sinks)[:h-1]]
        results[k]=value(rows,k)
        assert results[k]==q*h*h-(k-2)
    for h in range(1,2+len(A)):
        k=2*h+1
        last=set().union(*(up[u]for u in A[:h-1])) if h>1 else {T[0]}
        rows=[set(),V]+[V-{u}for u in A[:h-1]]+[{v}for v in T[:h-1]]+[last]
        results[k]=value(rows,k)
        assert results[k]==q*h*(h+1)
    table[num] = (num, q, sum(map(len,G.values())), len(sources), len(sinks), len(pairs), len(A),
                  2+2*min(len(sources),len(sinks)), 2*len(A)+3, q*25, results[10])
    return len(results)

table = {}
counts={}
for i,lines in load_inputs():
    assert i not in counts
    counts[i]=check(i,*read_dimacs(lines))
assert set(counts)==set(cert)
assert sum(counts.values()) == 267
print('ID q edges sources sinks matching d k_even k_odd D10_rep D10')
for i in sorted(table):
    print(*table[i])
