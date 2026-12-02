"""Primary/comparable scoping and inclusion (mechanical)."""
import sys,json;sys.path.insert(0,'/workspace/grok-corpus/scripts')
from model import *
def primary(C):
    qs=json.load(open(ST/'qt_quotes.json'))
    def desc_of(q):
        out={q};stack=[q]
        while stack:
            x=stack.pop()
            for c in C.children.get(x,[]):
                if c not in out: out.add(c);stack.append(c)
        return out
    qtree={}   # pid -> set of quote tree ids
    for q in qs:
        if q not in C.P: continue
        for d in desc_of(q): qtree.setdefault(d,set()).add('quote_'+q)
    def trees_of(pid):
        t=set(qtree.get(pid,set()))
        if C.P[pid].get('conversation_id')==ROOT: t.add('primary')
        return t
    inscope=lambda pid: bool(trees_of(pid))
    ex,diag=C.exchanges(inscope)
    exchange=set(ex)|set(ex.values())
    tree_ids={}
    context=set();unresolved=set()
    def add_chain(pid,trees):
        ch,complete,stop=C.chain(pid)
        for a in ch:
            if a in C.P:
                if a not in exchange: context.add(a)
                tree_ids.setdefault(a,set()).update(trees)
            else: unresolved.add(a); tree_ids.setdefault(a,set()).update(trees)
    for pid in exchange:
        t=trees_of(pid); tree_ids.setdefault(pid,set()).update(t); add_chain(pid,t)
    # root + anchor chain (brief: always included)
    for pid in (ROOT,ANCHOR):
        if pid in C.P and pid not in exchange: context.add(pid)
        tree_ids.setdefault(pid,set()).add('primary'); add_chain(pid,{'primary'})
    # quote posts of kept quote trees: kept only if a Grok reply to Q or descendant retrieved (exchange in tree)
    kept_q=set()
    for q in qs:
        if any('quote_'+q in tree_ids.get(p,set()) for p in exchange): kept_q.add(q)
    # drop tree ids of non-kept quote trees
    for pid in list(tree_ids):
        tree_ids[pid]={t for t in tree_ids[pid] if not t.startswith('quote_') or t[6:] in kept_q}
    # quote post Q of a kept tree: its quoted target link is recorded via quoted_post_id; Q ancestors are context via add_chain already
    return dict(ex=ex,diag=diag,exchange=exchange,context=context-exchange,unresolved=unresolved,tree_ids=tree_ids,kept_q=kept_q,quotes=qs,trees_of=trees_of)

WS,WE='2026-11-01T10:02:58','2026-12-01T10:02:58'
GATE_C=['R015','R016']  # R017 (mixed gate lookup) supplies versions only, not comparable membership
def comparable(C):
    """Comparable scope: posts observed in comparable-category captures (C01..C12, P9, CS slack, gate R015-R017),
    whose conversation_id is not ROOT/primary quote-tree conversations. Grok reply must have created_at in comparable window."""
    prim=set(open(ST/'primary_convs.txt').read().strip().split(','))
    ccalls={c for c,k in C.cat.items() if k.startswith('C') or k in('P9','CS')}|set(GATE_C)
    seen=set()
    for pid,vs in C.versions.items():
        if any(v['cid'] in ccalls for v in vs): seen.add(pid)
    def conv(pid): return (C.P.get(pid) or {}).get('conversation_id')
    def inscope(pid):
        p=C.P.get(pid)
        return pid in seen and p is not None and conv(pid) and conv(pid) not in prim and WS<= (p.get('created_at') or '')[:19] < WE
    ex,diag=C.exchanges(inscope)
    exchange=set(ex)|set(ex.values())
    tree_ids={};context=set();unresolved=set()
    for pid in exchange:
        t={'comparable_'+conv(pid)}; tree_ids.setdefault(pid,set()).update(t)
        ch,complete,stop=C.chain(pid)
        for a in ch:
            if a in C.P:
                if a not in exchange: context.add(a)
            else: unresolved.add(a)
            tree_ids.setdefault(a,set()).update(t)
    roots={conv(p) for p in ex}
    return dict(ex=ex,diag=diag,exchange=exchange,context=context-exchange,unresolved=unresolved,tree_ids=tree_ids,roots=roots,seen=seen,prim=prim)
