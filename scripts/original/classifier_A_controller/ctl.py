"""Controller: builds a deterministic unit index (human prompt -> Grok reply) and
renders units with their reconstructed ancestor chain only.
Usage: python3 -I ctl.py build PACKET_DIR
       python3 -I ctl.py show START END   (unit numbers, inclusive)
"""
import json, sys, re, os

W = os.path.dirname(os.path.abspath(__file__))

def load(packet):
    recs = {}
    for l in open(os.path.join(packet, 'raw_corpus.jsonl')):
        r = json.loads(l); recs[r['post_id']] = r
    trees = json.load(open(os.path.join(packet, 'conversation_tree.json')))
    return recs, trees

def build(packet):
    recs, trees = load(packet)
    gmeta = {}
    for t in trees:
        for b in t['branches']:
            for g in b['grok_replies']:
                gmeta.setdefault(g['grok_post_id'], dict(g, tree=t['tree']))
    def tkey(t):
        k = t['tree']
        return (0 if k == 'primary' else 1 if k.startswith('quote') else 2, k)
    units = []
    seen = set()
    for t in sorted(trees, key=tkey):
        children = {}
        for e in t['edges']:
            children.setdefault(e['parent'], []).append(e['child'])
        def ck(p):
            r = recs[p]; return (r['created_at'] or '', p)
        starts = [t['root_post_id']] + sorted(t['orphans'], key=ck)
        order = []
        def dfs(n):
            if n in order: return
            order.append(n)
            for c in sorted(children.get(n, []), key=ck): dfs(c)
        for s in starts: dfs(s)
        for n in t['nodes']:
            if n not in order: dfs(n)
        for n in order:
            if n in gmeta and n not in seen and gmeta[n]['tree'] == t['tree']:
                seen.add(n)
                g = gmeta[n]
                units.append(dict(u=len(units) + 1, tree=t['tree'], grok=n,
                                  human=g['reconstructed_ancestor_chain'][-1],
                                  chain=g['reconstructed_ancestor_chain'],
                                  chain_complete=g['ancestor_chain_complete'],
                                  prompting_human=g['prompting_human'],
                                  participant_changed=g['participant_changed']))
    assert len(units) == len(gmeta) == 879, (len(units), len(gmeta))
    json.dump(units, open(os.path.join(W, 'units.json'), 'w'), indent=0)
    json.dump({'packet': os.path.abspath(packet)}, open(os.path.join(W, 'cfg.json'), 'w'))
    print('units', len(units))

MENT = re.compile(r'^(?:@\w+\s*)+')

def strip(txt):
    return MENT.sub('', txt or '').strip()

def show(a, b, maxlen=1400):
    packet = json.load(open(os.path.join(W, 'cfg.json')))['packet']
    recs, _ = load(packet)
    units = json.load(open(os.path.join(W, 'units.json')))
    grok2u = {u['grok']: u['u'] for u in units}
    hum2u = {u['human']: u['u'] for u in units}
    lasttree = None
    printed = set()
    for u in units[a - 1:b]:
        if u['tree'] != lasttree:
            print(f"\n######## TREE {u['tree']}")
            lasttree = u['tree']
        # ancestor chain summary (ids mapped to units where possible)
        ch = []
        for p in u['chain'][:-1]:
            r = recs[p]
            if p in grok2u: ch.append(f"G{grok2u[p]}")
            elif p in hum2u: ch.append(f"H{hum2u[p]}")
            else:
                ch.append(f"C[{r['author_handle']}:{r['status'][:3]}]")
        print(f"\n=== U{u['u']} chain_complete={u['chain_complete']} pc={u['participant_changed']} chain: {' > '.join(ch) or '(none)'}")
        # print context-only ancestors text in full (they are not units)
        for p in u['chain'][:-1]:
            if p not in grok2u and p not in hum2u and p not in printed:
                printed.add(p)
                r = recs[p]
                if r['status'] == 'retrieved':
                    print(f"  ctx {p} [{r['author_handle']}{' GROK' if r['author_is_grok'] else ''}] media={r['media_present']}: {strip(r['text_verbatim'])[:maxlen]}")
        h = recs[u['human']]; g = recs[u['grok']]
        ht = strip(h['text_verbatim'])
        print(f"  H [{h['author_handle']}] comp={h['text_completeness']} media={h['media_present']}: {ht[:maxlen]}{' ...[TRUNC DISPLAY]' if len(ht) > maxlen else ''}")
        gt = strip(g['text_verbatim'])
        print(f"  G comp={g['text_completeness']} media={g['media_present']}: {gt[:maxlen]}{' ...[TRUNC DISPLAY]' if len(gt) > maxlen else ''}")

if __name__ == '__main__':
    if sys.argv[1] == 'build': build(sys.argv[2])
    else: show(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 1400)
