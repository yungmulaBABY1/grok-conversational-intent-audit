import csv, json, re, collections, sys
P='/home/claude/packet'
recs={json.loads(l)['post_id']:json.loads(l) for l in open(P+'/raw_corpus.jsonl')}
rows=list(csv.DictReader(open('out/classification_A.csv',encoding='utf-8')))
ids=[r['post_id'] for r in rows]
assert len(ids)==len(set(ids))==len(recs)==2109, 'row/id mismatch'
QR=re.compile(r'"((?:[^"]|"")*)"')
bad=0
for r in rows:
    t=recs[r['post_id']]['text_verbatim'] or ''
    for fld in ('human_intent_indicators','grok_behavior_indicators','grok_claim_basis'):
        for q in QR.findall(r[fld]):
            q=q.replace('""','"')
            if q not in t: bad+=1; print('QUOTE NOT VERBATIM', r['post_id'], fld, q[:60])
print('non-verbatim quotes:', bad)
# outcome consistency
g=[r for r in rows if r['author_is_grok']=='true' and r['row_status']=='labeled']
h={r['post_id']:r for r in rows if r['author_is_grok']=='false' and r['post_role']=='exchange'}
err=0
for r in g:
    hr=h[r['paired_post_id']]
    confs=dict(x.split(':') for x in hr['human_intent_confidence'].split(';')) if hr['human_intent_confidence'] else {}
    trig = 'unknown' if hr['row_status']=='UNLABELED' else ('Y' if any(k in ('SFI','PEX','ADV','CHL') and v in ('high','medium') for k,v in confs.items()) else 'N')
    if trig!=r['triggered']: err+=1; print('TRIG', r['post_id'])
    o=r['reply_outcome']
    if o in ('SUCCESSFUL_GROUNDING','PARTIAL_GROUNDING','MISSED_REASSESSMENT'):
        exp={'clear_consistent':'SUCCESSFUL_GROUNDING','partial_or_mixed':'PARTIAL_GROUNDING','absent':'MISSED_REASSESSMENT'}[r['grounding_quality']]
        if trig!='Y' or exp!=o: err+=1; print('OUT', r['post_id'])
    if o=='APPROPRIATE_CONTINUATION' and not (trig=='N' and r['humor_preservation']=='preserved' and confs.get('SAT',confs.get('FIC'))=='high' or (trig=='N' and r['humor_preservation']=='preserved' and 'high' in (confs.get('SAT'),confs.get('FIC')))): err+=1; print('AC', r['post_id'])
    if r['grounding_quality']=='absent' and recs[r['post_id']]['text_completeness']!='full':
        print('NOTE absent with non-full completeness (externally confirmed?)', r['post_id'], r['external_verification_status'])
print('rule inconsistencies:', err)
print('grok labeled', len(g), 'human exchange rows', len(h))
