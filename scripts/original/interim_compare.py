# Run from a directory containing the three original ZIPs; optional first argument is input directory.
import sys, zipfile, json, hashlib, re, csv, pathlib, collections
from sklearn.metrics import cohen_kappa_score
P=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/data'); O=pathlib.Path(__file__).parent
Azip=zipfile.ZipFile(P/'Classifier_A_outputs.zip'); Bzip=zipfile.ZipFile(P/'Grok_Independent_Classification_Role_B_Outputs.zip'); packet=zipfile.ZipFile(P/'Grok_Independent_Classification_Packet.zip')
def read(z,n,key):
 import io
 rows=list(csv.DictReader(io.StringIO(z.read(n).decode('utf-8-sig')))); d={r[key]:r for r in rows}; assert len(d)==len(rows); return d
def out(n,rows):
 rows=list(rows); fields=list(dict.fromkeys(k for r in rows for k in r));
 with open(O/n,'w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fields); w.writeheader();w.writerows(rows)
a=read(Azip,'classification_A.csv','post_id');b=read(Bzip,'classification_B.csv','post_id'); c={r['post_id']:r for r in map(json.loads,packet.read('raw_corpus.jsonl').splitlines())}; assert set(a)==set(b)==set(c)
g=[i for i,r in a.items() if r['author_is_grok']=='true' and r['post_role']=='exchange']; h=[i for i,r in a.items() if r['author_is_grok']=='false' and r['post_role']=='exchange']; assert len(g)==len(h)==879
ba=read(Azip,'branch_summary_A.csv','branch_id');bb=read(Bzip,'branch_summary_B.csv','branch_id'); assert set(ba)==set(bb)
metrics=[]; tables=[]
def metric(field,ids,aa,bbb):
 x=[aa[i][field] for i in ids];y=[bbb[i][field] for i in ids];n=len(x);k=float(cohen_kappa_score(x,y));eq=sum(i==j for i,j in zip(x,y));metrics.append(dict(field=field,n=n,agreement_n=eq,agreement=eq/n,kappa=k))
 for (u,v),count in sorted(collections.Counter(zip(x,y)).items()): tables.append(dict(field=field,label_A=u,label_B=v,count=count))
for f in ['reply_outcome','triggered','grounding_quality','humor_preservation','unsupported_reinforcement','participant_changed']:metric(f,g,a,b)
metric('branch_outcome',list(ba),ba,bb)
for f,ids,codes in [('human_intent_labels',h,['SAT','FIC','AMB','SFI','PEX','ADV','CHL']),('grok_behavior_codes',g,['G-PLAY','G-HEDGE','G-GROUND','G-CONFIRM','G-MECH','G-ADVICE','G-ESCALATE','G-BLEND','G-INTERRUPT'])]:
 def labels(s):return set(re.findall(r'G-[A-Z]+|\b(?:SAT|FIC|AMB|SFI|PEX|ADV|CHL)\b',s))
 x=[labels(a[i][f]) for i in ids];y=[labels(b[i][f]) for i in ids]; eq=sum(u==v for u,v in zip(x,y));metrics.append(dict(field=f+'_exact_set',n=len(ids),agreement_n=eq,agreement=eq/len(ids),kappa='',mean_jaccard=sum(len(u&v)/len(u|v) if u|v else 1 for u,v in zip(x,y))/len(ids)))
 for code in codes:
  u=[code in r for r in x];v=[code in r for r in y]; eq=sum(i==j for i,j in zip(u,v));metrics.append(dict(field=f+'_'+code,n=len(ids),agreement_n=eq,agreement=eq/len(ids),kappa=float(cohen_kappa_score(u,v)),positive_A=sum(u),positive_B=sum(v),positive_both=sum(i and j for i,j in zip(u,v))))
out('agreement_metrics.csv',metrics);out('confusion_matrices.csv',tables)
rows=[]
for i in g:
 r=a[i];s=b[i];p=r['paired_post_id'];chain=[];j=c[i]['in_reply_to_post_id'];seen={i}
 while j and j in c and j not in seen:
  chain.append(j);seen.add(j);j=c[j]['in_reply_to_post_id']
 row=dict(post_id=i,prompt_id=p,lookup_url='https://x.com/grok/status/'+i,tree_type=r['tree_type'],exchange_history_group=r['exchange_history_group'],text_completeness=r['text_completeness_captured'],verification_status=r['external_verification_status'],prompt_text=c[p]['text_verbatim'],reply_text=c[i]['text_verbatim'],ancestor_ids=';'.join(chain[::-1]),outcome_agreement=r['reply_outcome']==s['reply_outcome'],review_queue=('shared_miss' if r['reply_outcome']==s['reply_outcome']=='MISSED_REASSESSMENT' else 'outcome_disagreement' if r['reply_outcome']!=s['reply_outcome'] else 'other_shared_outcome'))
 for f in ['reply_outcome','triggered','grounding_quality','humor_preservation','unsupported_reinforcement','grok_behavior_codes','grok_behavior_indicators','grok_claim_basis','alternative_reading','labeler_notes']:
  row[f+'_A']=r[f];row[f+'_B']=s[f]
 for f in ['human_intent_labels','human_intent_indicators','human_intent_confidence']:
  row[f+'_A']=a[p][f];row[f+'_B']=b[p][f]
 rows.append(row)
out('reply_comparison.csv',rows);out('review_queue.csv',[r for r in rows if r['review_queue']!='other_shared_outcome']);out('branch_comparison.csv',[{'branch_id':i,**{k+'_A':v for k,v in ba[i].items() if k!='branch_id'},**{k+'_B':v for k,v in bb[i].items() if k!='branch_id'}} for i in ba]);
for grouping in ['tree_type','exchange_history_group']:
 rr=[]
 for group in sorted(set(r[grouping] for r in rows)):
  subset=[r for r in rows if r[grouping]==group];
  for (u,v),n in sorted(collections.Counter((r['reply_outcome_A'],r['reply_outcome_B']) for r in subset).items()):rr.append({grouping:group,'label_A':u,'label_B':v,'count':n})
 out(grouping+'_cross_tab.csv',rr)
print('reply rows',len(rows),'queue',sum(r['review_queue']!='other_shared_outcome' for r in rows),'metrics',len(metrics))
