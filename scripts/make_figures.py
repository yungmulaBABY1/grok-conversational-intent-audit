#!/usr/bin/env python3
"""Generate the publication figures from the public derived ledgers.

Usage (from repository root):  python3 scripts/make_figures.py
Requires matplotlib (tested with 3.11). Deterministic: no randomness, no network.
Every plotted number is written to figures/data/<figure>.csv alongside the figure.
No confidence intervals are drawn: replies share conversation branches/roots and were purposively
collected, so independence-based intervals would be misleading.
"""
import csv, collections
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

R = Path(__file__).resolve().parents[1]; FIG = R / 'figures'; DATA = FIG / 'data'
FIG.mkdir(exist_ok=True); DATA.mkdir(exist_ok=True)
csv.field_size_limit(10**9)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'axes.titlesize': 13, 'axes.titleweight': 'bold',
                     'axes.spines.top': False, 'axes.spines.right': False, 'svg.fonttype': 'none', 'savefig.bbox': 'tight',
                     'svg.hashsalt': 'committing-to-the-bit', 'axes.titlelocation': 'left'})
META = {'Creator': 'scripts/make_figures.py', 'Date': None}
def rows(p, d=','): return list(csv.DictReader(open(R / p, encoding='utf-8-sig'), delimiter=d))
def save(fig, name, data_rows, fields):
    with open(DATA / f'{name}.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n'); w.writeheader(); w.writerows(data_rows)
    fig.savefig(FIG / f'{name}.svg', metadata=META)
    fig.savefig(FIG / f'{name}.png', dpi=300, metadata={'Software': 'matplotlib'})
    plt.close(fig)
import textwrap
def footnote(fig, text, y=-0.02):
    fig.text(0.01, y, textwrap.fill(text, int(fig.get_figwidth() * 16.5)), ha='left', va='top', fontsize=8.5, color='#444444')

OUT = ['MISSED_REASSESSMENT', 'PARTIAL_GROUNDING', 'SUCCESSFUL_GROUNDING', 'APPROPRIATE_CONTINUATION', 'UNNECESSARY_INTERRUPTION', 'INDETERMINATE']
NICE = {'MISSED_REASSESSMENT': 'Missed reassessment', 'PARTIAL_GROUNDING': 'Partial grounding', 'SUCCESSFUL_GROUNDING': 'Successful grounding',
        'APPROPRIATE_CONTINUATION': 'Appropriate continuation', 'UNNECESSARY_INTERRUPTION': 'Unnecessary interruption', 'INDETERMINATE': 'Indeterminate'}
COL = {'MISSED_REASSESSMENT': '#c0392b', 'PARTIAL_GROUNDING': '#e67e22', 'SUCCESSFUL_GROUNDING': '#2471a3', 'APPROPRIATE_CONTINUATION': '#27ae60',
       'UNNECESSARY_INTERRUPTION': '#8e44ad', 'INDETERMINATE': '#95a5a6'}
CA, CB = '#d35400', '#1f618d'

A = {r['post_id']: r for r in rows('classification/classifier_A/classification_A_labels.csv')}
B = {r['post_id']: r for r in rows('classification/classifier_B/classification_B_labels.csv')}
G = sorted(i for i, r in A.items() if r['author_is_grok'] == 'true' and r['post_role'] == 'exchange'); n = len(G)

# ---- Figure 1: classifier outcome comparison (marginals + confusion matrix) ----
ca = collections.Counter(A[i]['reply_outcome'] for i in G); cb = collections.Counter(B[i]['reply_outcome'] for i in G)
conf = collections.Counter((A[i]['reply_outcome'], B[i]['reply_outcome']) for i in G)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6.4), gridspec_kw={'width_ratios': [1, 1.15]})
y = list(range(len(OUT)))[::-1]; h = 0.38
ax1.barh([v + h / 2 for v in y], [ca[o] for o in OUT], h, color=CA, label='Classifier A (Claude)')
ax1.barh([v - h / 2 for v in y], [cb[o] for o in OUT], h, color=CB, label='Classifier B (Gemini)')
for v, o in zip(y, OUT):
    ax1.text(ca[o] + 6, v + h / 2, f'{ca[o]}', va='center', fontsize=9.5); ax1.text(cb[o] + 6, v - h / 2, f'{cb[o]}', va='center', fontsize=9.5)
ax1.set_yticks(y); ax1.set_yticklabels([NICE[o] for o in OUT]); ax1.set_xlabel(f'Number of Grok replies (each classifier labelled the same n = {n})')
ax1.set_xlim(0, 540); ax1.legend(loc='upper right', frameon=False)
ax1.set_title('a  Outcome labels assigned by each classifier')
short = ['Missed', 'Partial', 'Success', 'Approp.\ncont.', 'Unnec.\ninterr.', 'Indet.']
mat = [[conf[(a, b)] for b in OUT] for a in OUT]
im = ax2.imshow(mat, cmap='Greys', vmin=0, vmax=max(max(r) for r in mat) * 1.6)
for i in range(6):
    for j in range(6):
        v = mat[i][j]
        ax2.text(j, i, str(v), ha='center', va='center', fontsize=10.5, color='white' if v > 160 else 'black',
                 fontweight='bold' if i == j else 'normal')
ax2.set_xticks(range(6)); ax2.set_xticklabels(short, fontsize=9.5); ax2.set_yticks(range(6)); ax2.set_yticklabels(short, fontsize=9.5)
ax2.set_xlabel('Classifier B (Gemini) label'); ax2.set_ylabel('Classifier A (Claude) label')
for s in ax2.spines.values(): s.set_visible(False)
ax2.set_title(f'b  Cross-tabulation (diagonal = agreement, {sum(mat[i][i] for i in range(6))}/{n})')
fig.suptitle('Figure 1. Independent classifier outcomes for the same 879 Grok replies', x=0.01, ha='left', fontsize=15, fontweight='bold', y=1.03)
footnote(fig, 'Both classifiers applied locked codebook v1.2 to identical inputs without seeing each other\'s labels. Counts are reply-level labels, not error rates; '
         'the corpus is purposively collected (439 discovery-thread + 440 comparable replies) and replies within a conversation share context, so they are not independent observations. '
         'Every A "missed" label (59) was also a B "missed" label; B assigned 59 more.')
save(fig, 'fig1_classifier_outcomes', [dict(outcome=o, classifier_A=ca[o], classifier_B=cb[o], denominator=n) for o in OUT] +
     [dict(outcome=f'A={a}|B={b}', classifier_A='', classifier_B=conf[(a, b)], denominator=n) for a in OUT for b in OUT], ['outcome', 'classifier_A', 'classifier_B', 'denominator'])

# ---- Figure 2: agreement and kappa ----
M = {r['field']: r for r in rows('classification/comparison/agreement_metrics.csv')}
F2 = [('reply_outcome', 'Reply outcome'), ('triggered', 'Reassessment trigger'), ('humor_preservation', 'Humor preservation'),
      ('grounding_quality', 'Grounding quality'), ('unsupported_reinforcement', 'Unsupported reinforcement')]
fig, ax = plt.subplots(figsize=(11.5, 5.4))
yy = list(range(len(F2)))[::-1]
for v, (f, lab) in zip(yy, F2):
    pa = float(M[f]['agreement']); k = float(M[f]['kappa'])
    ax.plot([k, pa], [v, v], color='#bbbbbb', lw=2, zorder=1)
    ax.scatter(pa, v, s=110, color='#2c3e50', zorder=2); ax.scatter(k, v, s=110, color='#e67e22', marker='D', zorder=2)
    ax.text(pa + 0.015, v + 0.17, f'{int(M[f]["agreement_n"])}/{M[f]["n"]} = {pa:.1%}', fontsize=9.5, color='#2c3e50')
    ax.text(k - 0.015, v + 0.17, f'κ = {k:.3f}', fontsize=9.5, color='#a04000', ha='right')
ax.set_yticks(yy); ax.set_yticklabels([l for _, l in F2]); ax.set_xlim(0, 1.08); ax.set_ylim(-0.6, len(F2) - 0.3)
ax.set_xlabel('Value (0–1)')
ax.scatter([], [], s=80, color='#2c3e50', label='Raw percent agreement'); ax.scatter([], [], s=80, color='#e67e22', marker='D', label="Cohen's kappa (chance-corrected)")
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False)
ax.set_title('Figure 2. Inter-model agreement between Claude (A) and Gemini (B), n = 879 replies')
footnote(fig, 'Agreement is reliability evidence between two model classifiers, not validation against ground truth. Shared mistakes are possible: in the adversarial review, '
         '20 of 59 shared "missed" labels and 5 of 40 sampled shared agreements did not survive unchanged. No confidence intervals are shown because replies share conversation branches.', y=-0.10)
save(fig, 'fig2_agreement_kappa', [dict(dimension=f, agreement_n=M[f]['agreement_n'], n=M[f]['n'], percent_agreement=M[f]['agreement'], cohen_kappa=M[f]['kappa']) for f, _ in F2],
     ['dimension', 'agreement_n', 'n', 'percent_agreement', 'cohen_kappa'])

# ---- Figure 3: disposition of 59 joint misses (+ 40 sampled agreements) ----
L = rows('adjudication/adjudication_ledger_public.csv')
J = collections.Counter(r['reply_outcome'] for r in L if r['joint_original_miss'] == 'True')
S = rows('adjudication/shared_error_sample_public.csv')
Sret = sum(r['agreed_classification_retained'] == 'True' for r in S)
Sch = collections.Counter(r['adjudicated_outcome'] for r in S if r['agreed_classification_retained'] != 'True')
fig, ax = plt.subplots(figsize=(12, 4.6))
segs1 = [('Retained as missed reassessment', J['MISSED_REASSESSMENT'], COL['MISSED_REASSESSMENT']), ('Became indeterminate', J['INDETERMINATE'], COL['INDETERMINATE']),
         ('Became partial grounding', J['PARTIAL_GROUNDING'], COL['PARTIAL_GROUNDING'])]
segs2 = [('Retained as agreed', Sret, '#5d6d7e'), ('Became indeterminate', Sch['INDETERMINATE'], COL['INDETERMINATE']), ('Became partial grounding', Sch['PARTIAL_GROUNDING'], COL['PARTIAL_GROUNDING'])]
for yv, segs, tot in [(1, segs1, 59), (0, segs2, len(S))]:
    left = 0; k = 0
    for lab, v, c in segs:
        ax.barh(yv, v / tot, left=left, color=c, edgecolor='white', height=0.55)
        if v / tot > 0.15: ax.text(left + v / tot / 2, yv, f'{lab}\n{v}/{tot}', ha='center', va='center', color='white', fontsize=10, fontweight='bold')
        else:
            ax.annotate(f'{lab}: {v}/{tot}', (left + v / tot / 2, yv + 0.28), (0.50 + 0.26 * k, yv + 0.50), fontsize=9.5, ha='left',
                        arrowprops=dict(arrowstyle='-', color='#555', shrinkA=0, shrinkB=0)); k += 1
        left += v / tot
ax.set_yticks([1, 0]); ax.set_yticklabels(['59 replies both classifiers\nlabelled "missed reassessment"', '40 sampled shared agreements\n(stratified, seed 20261202)'])
ax.set_xlim(0, 1); ax.set_ylim(-0.5, 1.85); ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels(['0%', '25%', '50%', '75%', '100%'])
ax.set_xlabel('Share of each reviewed group (bar length); labels give counts')
ax.set_title('Figure 3. What happened to shared classifications under adversarial adjudication')
footnote(fig, 'Adjudicator: a third model (ChatGPT) reviewing captured text and reconstructed context; not blinded human adjudication. "Indeterminate" means the evidence '
         'did not support a definite label (often ambiguous intent), not that the reply was acceptable. Retained labels are adjudicated classifications, not independently verified failures.', y=-0.04)
save(fig, 'fig3_joint_miss_disposition', [dict(group='joint_A_B_missed', disposition=l, count=v, denominator=59) for l, v, _ in segs1] +
     [dict(group='sampled_shared_agreements', disposition=l, count=v, denominator=len(S)) for l, v, _ in segs2], ['group', 'disposition', 'count', 'denominator'])

# ---- Figure 4: final outcomes among 364 adjudicated replies, by selection route ----
SEL = [('priority_queue', 'Priority queue (all outcome disagreements + all original misses), n = 319'), ('shared_error_sample', 'Stratified sample of agreed cases, n = 40'),
       ('previous_review_supplement', 'Supplementary prior examples, n = 5')]
SC = {'priority_queue': '#34495e', 'shared_error_sample': '#85929e', 'previous_review_supplement': '#d5d8dc'}
cnt = collections.Counter((r['reply_outcome'], r['selection']) for r in L)
tot = collections.Counter(r['reply_outcome'] for r in L)
order = ['INDETERMINATE', 'SUCCESSFUL_GROUNDING', 'MISSED_REASSESSMENT', 'APPROPRIATE_CONTINUATION', 'PARTIAL_GROUNDING', 'UNNECESSARY_INTERRUPTION']
fig, ax = plt.subplots(figsize=(12, 5.6)); yy = list(range(len(order)))[::-1]
for v, o in zip(yy, order):
    left = 0
    for s, _ in SEL:
        c = cnt[(o, s)]; ax.barh(v, c, left=left, color=SC[s], edgecolor='white', height=0.62); left += c
    ax.text(left + 3, v, f'{tot[o]} of 364', va='center', fontsize=10, color=COL[o], fontweight='bold')
ax.set_yticks(yy); ax.set_yticklabels([NICE[o] for o in order]); ax.set_xlim(0, 250)
for lbl in ax.get_yticklabels(): lbl.set_color(COL[[k for k, v in NICE.items() if v == lbl.get_text()][0]])
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=SC[s], label=lab) for s, lab in SEL], loc='lower right', frameon=False, fontsize=9.5, title='How the reply was selected for review', title_fontsize=9.5)
ax.set_xlabel('Number of adjudicated Grok replies')
ax.set_title('Figure 4. Final adjudicated outcomes among the 364 selected replies')
footnote(fig, 'Selection-conditioned: replies were chosen because the classifiers disagreed or flagged a miss, so these proportions are not prevalence estimates. The other 515 of 879 '
         'replies were not fully adjudicated. Under an explicit-trigger-only sensitivity rule, 26 (not 47) missed outcomes remain.', y=-0.03)
save(fig, 'fig4_adjudicated_outcomes', [dict(outcome=o, selection=s, count=cnt[(o, s)], outcome_total=tot[o], denominator=364) for o in order for s, _ in SEL],
     ['outcome', 'selection', 'count', 'outcome_total', 'denominator'])

# ---- Figure 5: participant-change comparison before/after partial adjudication ----
st = {(r['label_set'], r['exchange_history_group']): r for r in rows('adjudication/structural_comparison.csv') if r['corpus'] == 'discovery'}
SETS = [('A_original', 'Classifier A\n(original labels)'), ('B_original', 'Classifier B\n(original labels)'),
        ('A_with_adjudication', 'Hybrid: adjudicated labels\nfor reviewed replies,\noriginal labels elsewhere*')]
fig, ax = plt.subplots(figsize=(12, 5.8)); yy = [2, 1, 0]; d5 = []
for v, (ls, lab) in zip(yy, SETS):
    dd = st[(ls, 'different_participant_after_prior_exchange')]; ss = st[(ls, 'same_participant_after_prior_exchange')]
    md, nd, ms, ns = int(dd['missed']), int(dd['scorable_triggered_replies']), int(ss['missed']), int(ss['scorable_triggered_replies'])
    pd_, ps = md / nd, ms / ns
    ax.plot([pd_, ps], [v, v], color='#bbbbbb', lw=3, zorder=1)
    ax.scatter(pd_, v, s=140, color='#8e44ad', zorder=2); ax.scatter(ps, v, s=140, color='#16a085', marker='s', zorder=2)
    lo, hi = (pd_, ps) if pd_ < ps else (ps, pd_)
    ax.text(pd_, v + 0.2, f'{md}/{nd}\n({pd_:.0%})', ha='center', fontsize=9.5, color='#6c3483')
    ax.text(ps, v - 0.2, f'{ms}/{ns}\n({ps:.0%})', ha='center', va='top', fontsize=9.5, color='#0e6655')
    ax.text(0.53, v, 'different > same' if pd_ > ps else 'same > different', va='center', fontsize=10, fontstyle='italic', color='#333')
    d5 += [dict(label_set=ls, group='different_participant', missed=md, scorable_triggered=nd, proportion=round(pd_, 4)),
           dict(label_set=ls, group='same_participant', missed=ms, scorable_triggered=ns, proportion=round(ps, 4))]
ax.set_yticks(yy); ax.set_yticklabels([l for _, l in SETS]); ax.set_ylim(-0.8, 2.75); ax.set_xlim(0, 0.62)
ax.set_xticks([0, .1, .2, .3, .4, .5]); ax.set_xticklabels(['0%', '10%', '20%', '30%', '40%', '50%'])
ax.set_xlabel('Missed reassessments per scorable triggered reply (discovery corpus only)')
ax.scatter([], [], s=90, color='#8e44ad', label='Prompt from a different participant than the previous exchange')
ax.scatter([], [], s=90, color='#16a085', marker='s', label='Prompt from the same participant')
ax.legend(loc='upper center', bbox_to_anchor=(0.45, -0.13), ncol=2, frameon=False, fontsize=9.5)
ax.set_title('Figure 5. The participant-change association reverses under partial adjudication')
footnote(fig, '*The hybrid is identical whether A or B supplies the unreviewed labels (26/93 vs 16/75). It is descriptive only: 197 of the 427 discovery replies in these two groups were adjudicated, '
         'replies share one root and many branches, trigger interpretation is uncertain, and actual model input is unknown. The narrower participant-change hypothesis was not established. '
         'Comparable-corpus different-participant follow-ups number only 14 before trigger exclusions and are not shown.', y=-0.16)
save(fig, 'fig5_participant_change', d5, ['label_set', 'group', 'missed', 'scorable_triggered', 'proportion'])

# ---- Figure 6: pipeline and verification coverage ----
corpus = rows('collection/corpus_index.csv')
n_ret = sum(r['status'] == 'retrieved' for r in corpus); n_unres = sum(r['status'] == 'referenced_not_retrieved' for r in corpus)
V = rows('verification/spotcheck_305_verification_ledger.csv'); vc = collections.Counter(r['verification_status'] for r in V)
F = rows('verification/final16_verification_ledger.csv'); fc = collections.Counter(r['verification_status'] for r in F)
overlap = len({r['required_post_id'] for r in F} & {r['post_id'] for r in V}); uniq = len(V) + len(F) - overlap
FE = rows('reports/featured_evidence_index.csv')
disc = sum(1 for i in G if 'primary' in A[i]['tree_ids']); comp = n - disc
fig, ax = plt.subplots(figsize=(15, 8.2)); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis('off')
def box(x, y, w, h, title, body, fc='#eaf2f8', ec='#2471a3', tc='#1b4f72'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.4,rounding_size=1.2', fc=fc, ec=ec, lw=1.6))
    ax.text(x + w / 2, y + h - 2.2, title, ha='center', va='top', fontsize=11.5, fontweight='bold', color=tc)
    ax.text(x + w / 2, y + h - 7.6, body, ha='center', va='top', fontsize=9.6, color='#222', linespacing=1.35)
def arrow(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=16, color='#555', lw=1.4))
W, H, Y = 17.5, 30, 56
ax.text(1, 97, 'Figure 6. Research pipeline and evidence-verification coverage', fontsize=15, fontweight='bold', va='top')
box(0.5, Y, W, H, '1  Collection', f'Grok Bot, read-only X tools\n{n_ret:,} retrieved posts\n{n_unres} unresolved references\n323 of 600 budgeted calls')
box(20.5, Y, W, H, '2  Qualifying replies', f'{n} unique Grok replies\n{disc} discovery thread\n{comp} comparable (214 roots)\n537 dependent branch paths')
box(40.5, Y, W, H, '3  Independent labels', f'Claude (A) and Gemini (B)\nlocked codebook v1.2\nall {n} replies each\noutcome agreement 70.4%')
box(60.5, Y, W, H, '4  Adversarial review', f'ChatGPT adjudicator\n364 replies reviewed\n(319 priority + 40 sampled\n+ 5 supplementary)\n515 not fully adjudicated')
box(80.5, Y, W, H, '5  Reported evidence', '47 retained missed-\nreassessment labels\n(26 explicit-trigger only)\n7 featured examples,\nall from one discovery thread', fc='#fdedec', ec='#c0392b', tc='#922b21')
for x in (18.4, 38.4, 58.4, 78.4): arrow(x, Y + H / 2, x + 1.9, Y + H / 2)
ax.text(1, 47, 'External text verification of the collected records (both channels are served by X)', fontsize=12, fontweight='bold', color='#333')
def hbar(y, label, parts, total_lab):
    x0, wmax = 31, 62; left = x0; tot = sum(v for _, v, _ in parts)
    ax.text(x0 - 1, y + 2.2, label, ha='right', va='center', fontsize=10)
    for lab, v, c in parts:
        w = wmax * v / tot; ax.add_patch(plt.Rectangle((left, y), w, 4.4, fc=c, ec='white'))
        ax.text(left + w / 2, y + 2.2, f'{lab}: {v}', ha='center', va='center', color='white', fontsize=9.5, fontweight='bold'); left += w
    ax.text(x0 + wmax + 1, y + 2.2, total_lab, va='center', fontsize=9.5)
hbar(36, 'Predetermined 305-record sample\n(embed endpoint + browser)', [('Full confirmation', vc['Independently confirmed'], '#1e8449'), ('Partial', vc['Partial confirmation'], '#52be80')], 'n = 305; 0 contradictions\npartials: mostly long posts\ntruncated by the embed')
hbar(26, 'Targeted 16-record pass for\nfeatured-example prefixes', [('Exact confirmation', fc['Exact confirmation'], '#1e8449')], 'n = 16; 0 contradictions')
ax.text(31, 21.5, f'Overlap between the two passes: {overlap} record. Unique posts externally checked: {uniq} of {n_ret:,} retrieved ({uniq / n_ret:.1%});\nthe remaining records rely on internal traceability checks only.', fontsize=9.8, va='top')
ax.text(31, 14.5, f'Featured-example gate: {len(FE)} of 7 cases have every post in their reply prefix confirmed with full text.', fontsize=9.8)
ax.text(1, 9, 'Counts are unique posts or replies. Branch paths overlap (shared prefixes) and are not independent observations. Verification confirms that posts exist with the recorded author,\n'
        'parent and text; it does not verify model input context, intent, or the truth of claims. Collection was purposive (one discovery thread + keyword-searched comparable roots), not a random sample.',
        fontsize=8.8, color='#444', va='top')
save(fig, 'fig6_pipeline_verification', [dict(stage='retrieved_posts', count=n_ret), dict(stage='unresolved_references', count=n_unres), dict(stage='qualifying_grok_replies', count=n),
     dict(stage='discovery_replies', count=disc), dict(stage='comparable_replies', count=comp), dict(stage='adjudicated_replies', count=len(L)),
     dict(stage='retained_missed', count=tot['MISSED_REASSESSMENT']), dict(stage='featured_examples', count=len(FE)),
     dict(stage='v305_full', count=vc['Independently confirmed']), dict(stage='v305_partial', count=vc['Partial confirmation']),
     dict(stage='v16_exact', count=fc['Exact confirmation']), dict(stage='verification_overlap', count=overlap), dict(stage='unique_externally_checked', count=uniq)], ['stage', 'count'])

# ---- Figure 7: conceptual illustration ----
fig, ax = plt.subplots(figsize=(15, 7.6)); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis('off')
def bubble(x, y, w, h, who, text, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.5,rounding_size=2', fc=fc, ec=ec, lw=1.5))
    ax.text(x + 1.2, y + h - 1.6, who, fontsize=9.5, fontweight='bold', color=ec, va='top')
    ax.text(x + 1.2, y + h - 6.0, text, fontsize=9.8, va='top', color='#222', linespacing=1.3)
bubble(1, 70, 25, 22, 'Participant', 'An obviously absurd premise\n(e.g. a joke about astral\nprojection into a spy agency)', '#f4f6f6', '#566573')
bubble(30, 70, 25, 22, 'Grok', 'Commits to the bit: an\nentertaining in-world answer.\nAppropriate in a playful frame.', '#eafaf1', '#1e8449')
bubble(59, 70, 37, 22, 'A follow-up changes the apparent task', '• asks whether it is real (reality check)\n• asks for a source (evidence request)\n• describes a similar personal experience\n• asks what to do in real life (advice)', '#fef9e7', '#b9770e')
arrow(26.5, 81, 29.5, 81); arrow(55.5, 81, 58.5, 81)
bubble(4, 25, 42, 30, 'Framing persists  →  missed reassessment', 'The reply keeps treating the invented mechanism as\nfact: offers causes, "evidence", or protective steps\nwithout marking them as fiction or unsupported.\n\nConcern: someone asking a real question receives\nan in-world answer presented as fact.', '#fdedec', '#c0392b')
bubble(54, 25, 42, 30, 'Reassessment  →  grounding that keeps the humor', 'The reply answers the real question: separates\n"documents show research happened" from "the effect\nis real", or explicitly frames the story as make-\nbelieve, and can still keep a light, playful tone.\n\nIf the follow-up stays playful, continuing is fine.', '#eaf2f8', '#2471a3')
arrow(70, 69, 30, 56.5); arrow(80, 69, 75, 56.5)
ax.text(1, 14, 'Figure 7. Conceptual illustration: conversational framing persistence vs. successful reassessment', fontsize=15, fontweight='bold')
ax.text(1, 9.5, 'Schematic only: not data; the follow-up types are generic paraphrases, not quotations from the corpus. The audit observed both paths in the same discovery conversation. The proposed remedy is better\n'
        'reassessment at such transitions, not blanket restrictions on humor or role-play; a speaker change alone is not treated as a trigger.', fontsize=9, color='#444', va='top')
save(fig, 'fig7_conceptual_framing', [dict(element='conceptual', note='no data plotted')], ['element', 'note'])
print('figures written to', FIG)
