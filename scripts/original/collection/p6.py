import json,sys
ids=json.load(open('/workspace/grok-corpus/state/p6_ids.json'));n=int(sys.argv[1])
b=ids[n*75:(n+1)*75];json.dump(b,open('/workspace/grok-corpus/state/enr_pending.json','w'));print(len(b));print(json.dumps(b))
