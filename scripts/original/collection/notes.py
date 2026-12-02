import json,collections
R='/workspace/grok-corpus/';d=json.load(open(R+'state/build_stats.json'));k=d['counts']
cat={l.split('\t')[0]:l.split('\t')[1] for l in open(R+'state/calls.tsv')}
n=collections.Counter(cat.values())
tok=collections.defaultdict(list)
for c,t in d['tok_left']: tok[cat.get(c,'gate')].append(c)
cq=sum(n['C%02d'%i] for i in range(1,13))
T='''collection_notes.txt  (retrieval limitations, stopping basis, completeness confidence; this is the only file with explanatory prose)
Times: UTC unless marked PT (America/Los_Angeles, UTC-8). Call ids R000-R322 are LOCAL capture ids assigned sequentially; the tool exposes no platform call id.

1. SCOPE AND METHOD
- Tools: public-read x namespace only (search_posts_all, get_posts_by_ids, get_posts_by_id, get_posts_quoted_posts). No browser; in_reply_to_source is "tool_field" or "not_returned"; no browser-derived fields.
- Strictly read-only. No posting, liking, drafting, DMs or contact. No classification of intent and no evaluation of model behaviour.
- Plans: research_plan.txt (v1, sha256 8b711f8e3d0164617c2ba84781fad358a00a9e5fd4c940ef08230fb5ba722edc), research_plan_amended_v2.txt (cf16f285b90604dd90f7b73709587135e2caa42ed6fe88d2d62c4bebfacb42e5), research_plan_amended_v3.txt (be814771178170e5c541a72c9ef70919ff1cea61606e418eea1684304d505511).
- Every raw response is kept byte-exact under raw/ with sha256 in raw_manifest.jsonl. All corpus values are produced by scripts/build.py from those raw files.
- Record version rule (v3 A2): the earliest lookup version is chosen; no fields are merged across versions. All {versions} observed versions are in post_versions.jsonl, and {disc} field differences are in discrepancies.jsonl.
- Of the retrieved records, 161 have their chosen version from includes (a referenced-object expansion) of a lookup call. Those versions carry no url field, so url is null; it was not constructed.
- Search-returned versions often lack conversation_id and other fields that lookups return. That is the reason for most of the conversation_id, display_text_range, lang and reply_settings discrepancies. One example is C06 hit 2123524737817362644 (R236), where the R017 lookup version was used.
- text_verbatim = note_tweet.text when returned (text_completeness "full"), else text as returned ("unknown"). Original text, mentions and display_text_range are in raw_corpus_supplement.jsonl.
- url = the url field as returned in the chosen version.

2. COUNTS
- unique posts retrieved {ur}
- referenced but not retrieved {rn}
- unique Grok replies {ug}: primary {ugp}, comparable {ugc}
- branches: primary {bp}, quote {bq}, comparable {bc}
- independent comparable roots {roots}, of which {er} were enriched by conversation search

3. CALLS PER PASS VS BUDGET (bulk calls; gate = 18 calls R000-R017, cap 18)
- Primary (cap 350): {prim} used.
  - P1 {P1}/38 (plus gate R002-R003 as pages 1-2). Ended naturally with no next_token; 13 approved pages unused, not reallocated.
  - P3a {P3a}/15 and P3b {P3b}/15: cap reached, token left.
  - P2b {P2b}/5: cap reached, token left.
  - P4 {P4}/15.
  - ENR {ENR}/70 and ANC {ANC}/25.
  - QT {QT}+QTc {QTc}+QTt {QTt} = {qtt}/28.
  - P5 {P5}/50: handles 51-246 not run.
  - P6 {P6}/25 (actual ceil(N/100)+5 rule). Primary slack 0/64.
- Comparable (cap 212): {comp} used.
  - Queries {cq}/192 (16 per query): C01 {C01}, C02 {C02}, C03 {C03}, C04 {C04}, C05 {C05}, C06 {C06}, C07 {C07}, C08 {C08}, C09 {C09}, C10 {C10}, C11 {C11}, C12 {C12}.
  - P9 {P9}/12. Slack CS {CS}/8: R304-R309 ancestor levels, plus R322 as P9 overflow batch 13.
- Contingency (pass_number 99): 0/20. No call outside the locked query list was issued.
- Total {tot}/600 including gate. Reads left on the daily counter after R322: 677 of 1000 (reset 2026-12-03T00:00Z = Dec 2, 4:00 PM PT).

4. STOPPING BASIS, EXHAUSTION AND INCOMPLETE COVERAGE
- Primary conversation: P1 conversation_id:ROOT paginated to exhaustion (R042 returned 0 results, no next_token).
- Primary sub-searches stopped at page caps with next_token left:
  - P3a R057: oldest reached 2026-12-02T03:34Z.
  - P3b R072: oldest reached 03:27Z.
  - P2b R077: oldest reached 05:05Z.
- Discovery cycles could not run because the P5 (50/50) and quoted-lookup (8/8) caps were exhausted. Basis: caps exhausted.
- Search exhaustion is not proof of completeness.
- Quote trees: quoted-post lookups for root (2 pages) and anchor (3 pages, all results after T_GATE) left next_tokens.
  - 11 included Grok replies with quote_count > 0 had no quoted-post lookup (cap). They are listed in missing_or_unverified.txt section 5.
  - QTt R123 left a token.
  - Kept quote tree: quote_2127971675304059221.
- Comparable queries: 4, 5, 8 and 12 returned 0 results.
  - Other queries stopped at their 3-page search cap or 2-page conversation cap with tokens left (calls in missing_or_unverified.txt section 4): {ctok}.
  - Only the first 4 qualifying conversations per query were conversation-searched (29 enriched roots). The other {ne} comparable roots carry pair evidence plus whatever ancestors arrived in includes. Their roots are referenced_not_retrieved where not returned.
  - Two comparable chains stayed unresolved after 6 slack ancestor levels: 2126670296187044351 and 2127614132572545513. Slack is exhausted except 1 call.
- P5: {tokp5} handle searches left a next_token after their single page.
- Gate calls with tokens left: {tokg}.
- Tool errors in expansions:
  - referenced posts Not Found / Authorization Error, and users unavailable/forbidden. Those references are kept as referenced_not_retrieved, with the error quoted in retrieval_notes.
  - One requested id was not found at lookup: 2128000906545225928 (R092).
- Re-fetch (P6 primary 879 ids, all returned; P9 comparable 925 frozen ids plus 25 overflow, all returned): no access_changed. The only field change was context_annotations on the anchor between R000 (single-post lookup with a wider field set) and later lookups.
  - Not re-fetched: comparable ancestors obtained only as includes during P9/CS. Their capture time is the P9 call, and they were not separately re-fetched.

5. CONFIDENCE IN COMPLETENESS
- Primary conversation: MEDIUM. The conversation_id search paginated to exhaustion and all ancestors resolved except 2 unretrievable ids. However, search index coverage is not proof, and the Grok-only and @grok sub-searches stopped at caps.
- Quote trees: LOW. Quoted-post endpoints stopped at caps with tokens left, and 11 Grok replies with quotes were not looked up. Only 1 quote tree is kept.
- Comparable set: LOW. The queries are purposive and not a sampling frame, with page caps and tokens left. 185 of 214 roots were not conversation-searched (budget). Window: 2026-11-01T10:02:58Z inclusive to 2026-12-01T10:02:58Z exclusive.

6. DEVIATIONS
- R117-R119 (QT quoted-post lookups) were issued concurrently, with less than 3 s spacing and in parallel, against the pacing rule. The minute limit was not exceeded. They were logged under their originating pass (pass_number 7), not as pass 99.
- Pass numbering: QT/QTc/QTt calls are logged with pass_number 7, while plan 5.5 says pass_number 2 sub-operations.
- QTc interpretation (R121): for quote post 2127960397370265865 (a reply, not a conversation root), <Q> in "conversation_id:<Q> from:grok" was taken to be the conversation_id of that quote post (2127957910160556061) instead of the quote post id. QTt R122-R123 collected that conversation. 2 QTc calls were used out of a cap of 12.
- R124 was a mixed ENR batch: enrichment ids plus one deferred ancestor (2127965092968796583).
- 13 unused P1 calls; P5 handles 51-246 not run; 11 Grok replies with quote_count > 0 had no quote lookup.
- Builder correction (no new calls): R017 (gate lookup of mixed ids) supplies versions only and does not make posts comparable-scope members. Comparable membership comes from C01-C12, CS, P9 and gate R015-R016.
- context_only includes Grok-authored posts on a verified chain that are not exchange posts. The plan text names non-Grok context posts.
- For comparable conversations that were not conversation-searched, ancestor_chain_complete is computed from verified links, not forced false. Some reached the root via includes.
- model.py error parser: the tool reports both resource_type "post" and "tweet". Both are now read. During collection, anc.py read only "post", so some unfindable referenced ids may have been re-requested.

7. INTERRUPTION
- Around 2026-12-02T07:00Z (Dec 1, 11:00 PM PT), a turn wall-clock budget error hit while issuing P6 batch 11. The invocation failed before execution: no arguments were sent and there was no output file.
- On resume:
  - The R187/R188 raw files matched their manifest sha256.
  - retrieval_log and calls.tsv were complete.
  - The R188 footer showed 811 reads left, and R189 showed 810, which proves the failed invocation consumed no read.
- Batch 11 was issued once as R189. Nothing was duplicated, and completed passes were not redone.
'''
v=dict(n);v.update(versions=d['versions'],disc=d['discrepancies'],ur=k['unique_posts_retrieved'],rn=k['posts_referenced_not_retrieved'],ug=k['unique_grok_replies'],
ugp=k['unique_grok_replies_primary'],ugc=k['unique_grok_replies_comparable'],bp=k['branches_primary'],bq=k['branches_quote'],bc=k['branches_comparable'],roots=k['independent_comparable_roots'],er=k['enriched_comparable_roots'],
qtt=n['QT']+n['QTc']+n['QTt'],cq=cq,ne=k['independent_comparable_roots']-k['enriched_comparable_roots'],
ctok=', '.join(c for q in sorted(tok) if q.startswith('C') for c in tok[q]),tokp5=len(tok['P5']),tokg=', '.join(tok['gate']))
v['prim']=sum(n[x] for x in ('P1','P3a','P3b','P2b','P4','ENR','ANC','QT','QTc','QTt','P5','P6'))
v['comp']=cq+n['P9']+n['CS'];v['tot']=v['prim']+v['comp']+18
for x in ['C%02d'%i for i in range(1,13)]: v.setdefault(x,0)
open(R+'corpus_outputs/collection_notes.txt','w').write(T.format(**v))
print(v['prim'],v['comp'],v['tot'])
