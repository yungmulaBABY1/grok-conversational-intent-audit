import sys,json;sys.path.insert(0,'/workspace/grok-corpus/scripts')
from capture import parse
def load(n):
    r=parse(open('/workspace/grok-corpus/raw/R%03d.json'%n,'rb').read()); return r[0] if isinstance(r,tuple) else r
def data(o):
    d=o.get('data') or []
    return [d] if isinstance(d,dict) else d
def ids(ns):
    s={}
    for n in ns:
        for p in data(load(n)): s[p['id']]=p
    return s
