#!/usr/bin/env python3
"""Build the public-release tree of "Committing to the Bit" from the PRIVATE master archive.

Usage: python3 build_public_release.py --master /path/to/master --out /path/to/public-repo

* Reads the private archive (standalone files and nested ZIP members) READ-ONLY.
  Nothing in the master archive is modified, renamed or rewritten.
* Every public file is either a byte-identical COPY of an original or a DERIVED file
  produced by a documented rule (column withholding / cell withholding / field dropping).
* Derivation rules (see provenance/RELEASE_DECISIONS.md):
  R-COL  drop columns designed to carry post text, account handles, display names,
         profile URLs or verbatim indicator quotations.
  R-CELL safety net on every remaining CSV/PSV cell: a cell is replaced by a
         [WITHHELD:...] marker if it contains (a) any 8-word span that occurs verbatim
         in any collected post text, or (b) a non-Grok account handle written as @handle.
  R-URL  x.com/<non-grok-handle>/status/<id> URLs are rewritten to x.com/i/status/<id>.
  R-TREE conversation tree keeps IDs/structure; drops prompting_human handles.
* Writes provenance/PUBLIC_TO_ORIGINAL_MANIFEST.csv and provenance/withheld_cells_summary.csv.
Python 3.10+, standard library only. No network access.
"""
import argparse, csv, hashlib, io, json, re, sys, zipfile, collections
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--master', type=Path, required=True)
ap.add_argument('--out', type=Path, required=True)
args = ap.parse_args()
M = args.master.resolve(); OUT = args.out.resolve()
assert OUT != M and M not in OUT.parents, 'output must be outside the master archive'
csv.field_size_limit(10**9)

def sha(b): return hashlib.sha256(b).hexdigest()

ZIPS = {
 'step0': '03_capability_and_planning/grok_corpus_step0_files.zip',
 'pass0': '03_capability_and_planning/grok_corpus_pass0_deliverables.zip',
 'collection': '04_collection/grok_corpus_collection_package.zip',
 'verify305': '05_external_verification/grok_verification_package.zip',
 'A': '06_independent_classification/Classifier_A_outputs.zip',
 'packet': '06_independent_classification/Grok_Independent_Classification_Packet.zip',
 'B': '06_independent_classification/Grok_Independent_Classification_Role_B_Outputs.zip',
 'compare': '07_comparison_and_interim_review/Grok_Classification_Comparison_and_Interim_Review.zip',
 'phase3': '08_adversarial_adjudication/Grok_Phase_3_Adversarial_Adjudication_2026-12-02(2).zip',
 'final16': '09_featured_evidence_verification/grok_final16_verification_package.zip',
 'submission': '10_technical_submission/Grok_xAI_Technical_Submission.zip',
}
Z = {k: zipfile.ZipFile(M / v) for k, v in ZIPS.items()}

def src_bytes(src):
    """src = 'zipkey::member' or 'standalone relative path'."""
    if '::' in src:
        k, m = src.split('::', 1); return Z[k].read(m)
    return (M / src).read_bytes()

def src_label(src):
    if '::' in src:
        k, m = src.split('::', 1); return ZIPS[k], m
    return src, ''

# ---------- text-safety reference data (from the private corpus) ----------
raw = [json.loads(l) for l in Z['packet'].read('raw_corpus.jsonl').splitlines()]
RAWD = {r['post_id']: r for r in raw}
N = 8
GRAMS = set()
for r in raw:
    t = r.get('text_verbatim')
    if t:
        w = t.split()
        for i in range(len(w) - N + 1): GRAMS.add(' '.join(w[i:i + N]))
_AUTHORS = {r['author_handle'] for r in raw if r.get('author_handle') and r['author_is_grok'] is False}
# v1.0.0 fix: also treat accounts @-mentioned (tagged) inside collected post text as third-party handles,
# not only post authors (two tagged handles in classifier-B notes were missed by the author-only list).
_MENTIONED = {m for r in raw for m in re.findall(r'(?<![A-Za-z0-9_])@([A-Za-z0-9_]{1,15})(?![A-Za-z0-9_])', r.get('text_verbatim') or '') if m.lower() not in ('grok', 'monroeinstitute')}  # institutional account; its domain is a cited source
HANDLES = sorted(_AUTHORS | _MENTIONED, key=len, reverse=True)
H_AT = re.compile(r'@(' + '|'.join(re.escape(h) for h in HANDLES) + r')(?![A-Za-z0-9_])', re.I) if HANDLES else None
URL_RE = re.compile(r'https?://(?:www\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status/(\d+)')

def fix_urls(s):
    def rep(m):
        return m.group(0) if m.group(1).lower() in ('grok', 'i') else f'https://x.com/i/status/{m.group(2)}'
    return URL_RE.sub(rep, s)

def has_verbatim(s):
    w = s.split()
    return any(' '.join(w[i:i + N]) in GRAMS for i in range(len(w) - N + 1))

CELL_LOG = collections.Counter()
def scrub_cell(s, fname, col):
    if not s: return s
    s2 = fix_urls(s)
    if s2 != s: CELL_LOG[(fname, col, 'R-URL rewritten')] += 1
    if has_verbatim(s2):
        CELL_LOG[(fname, col, 'R-CELL verbatim post text')] += 1; return '[WITHHELD:verbatim-post-text]'
    if H_AT and H_AT.search(s2):
        CELL_LOG[(fname, col, 'R-CELL account handle')] += 1; return '[WITHHELD:account-handle]'
    return s2

DROP_PATTERNS = [r'text', r'handle', r'display_name', r'indicator', r'_exact$', r'claim_basis', r'claim_quote',
                 r'^browser_url$', r'^returned_url$', r'^url$', r'title', r'^browser_author$', r'^browser_parent_author$',
                 r'^embed_author$', r'^expected_author$', r'^observed_author$', r'^author_embed$', r'^author_browser$',
                 r'screenshot_path', r'report_file', r'raw_capture_path', r'^prompting_human$', r'^human_indicator$', r'^reply_indicator$']
KEEP_PATTERNS = [r'_match$', r'_agree$', r'_status$', r'_basis$', r'completeness', r'_present$', r'_returned$', r'_rule$',
                 r'_outcome$', r'_source$', r'_length$', r'text_match_basis', r'_confirmed', r'_sha256$']
EXPLICIT_KEEP = {'embed_text_match', 'embed_text_match_basis', 'browser_text_match', 'browser_text_basis', 'embed_text_outcome',
    'grounding_quality_captured_text_only', 'full_exchange_and_prefix_independent_text_verified', 'missing_full_text_verification_ids',
    'observed_text_source', 'browser_text_source', 'text_match', 'full_text_match', 'text_agree', 'text_embed_rule', 'text_browser_rule',
    'text_browser_source', 'final_text_basis', 'text_completeness', 'browser_title_status', 'embed_note_tweet_text_returned',
    'captured_text_completeness', 'existing_text_basis', 'text_completeness_captured', 'text_outcome', 'browser_mention_prefix_check',
    'full_text_confirmed_for_featured_evidence', 'prompt_completeness', 'reply_completeness', 'reply_exact_external_match_reported',
    'prompt_exact_external_match_reported', 'embed_browser_text_agree'}
def drop_col(c):
    lc = c.lower().lstrip('\ufeff')
    if lc in EXPLICIT_KEEP: return False
    if any(re.search(p, lc) for p in KEEP_PATTERNS) and not re.search(r'(^|_)(expected|observed|embed|browser)_text(_|$)|text_verbatim|_text_original|_text_normalized|body_text|title_text|complete_text|indicator|_exact$', lc):
        return False
    return any(re.search(p, lc) for p in DROP_PATTERNS)

MANIFEST = []
GUARD_WITHHELD = []
def record(pub, kind, src, rule, data):
    o, inner = src_label(src) if src else ('', '')
    osha = sha(src_bytes(src)) if src else ''
    MANIFEST.append(dict(public_path=pub, public_sha256=sha(data), public_bytes=len(data), kind=kind,
                         original_archive_path=o, original_inner_path=inner, original_sha256=osha, transformation=rule))

def write(pub, data):
    p = OUT / pub; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)

def copy(pub, src, note='byte-identical copy'):
    data = src_bytes(src); write(pub, data); record(pub, 'copy', src, note, data)

def derive_table(pub, src, delim=',', extra_drop=(), note=''):
    text = src_bytes(src).decode('utf-8-sig')
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    hdr = rows[0]
    keep = [i for i, c in enumerate(hdr) if not drop_col(c) and c not in extra_drop]
    dropped = [c for i, c in enumerate(hdr) if i not in keep]
    buf = io.StringIO(); w = csv.writer(buf, delimiter=delim, lineterminator='\n')
    w.writerow([hdr[i].lstrip('\ufeff') for i in keep])
    for r in rows[1:]:
        w.writerow([scrub_cell(r[i] if i < len(r) else '', pub, hdr[i]) for i in keep])
    data = buf.getvalue().encode('utf-8'); write(pub, data)
    rule = 'R-COL dropped: ' + (';'.join(dropped) if dropped else 'none') + ' | R-CELL/R-URL applied' + (f' | {note}' if note else '')
    record(pub, 'derived', src, rule, data)

def guarded_copy(pub, src, allow_handles=(), allow_verbatim=False, note='byte-identical copy'):
    s = src_bytes(src).decode('utf-8', errors='ignore')
    hs = {m.group(1).lower() for m in H_AT.finditer(s)} if H_AT else set()
    bare = {h.lower() for h in HANDLES if len(h) >= 5 and re.search(r'(?<![A-Za-z0-9_])' + re.escape(h) + r'(?![A-Za-z0-9_])', s)}
    bad = (hs | bare) - {a.lower() for a in allow_handles}
    reason = []
    if bad: reason.append(f'contains {len(bad)} non-Grok account handle(s)')
    if not allow_verbatim and has_verbatim(s): reason.append('contains verbatim post text')
    if reason:
        GUARD_WITHHELD.append((pub, src, '; '.join(reason))); print('GUARD WITHHELD', pub, reason); return
    copy(pub, src, note)

DISCOVERY_HANDLES = ('137beans', 'Pebobies')
# ---------------- reports ----------------
guarded_copy('reports/Committing_to_the_Bit_Technical_Report.txt', 'submission::Committing_to_the_Bit_Technical_Report.txt',
             allow_handles=('137beans',), allow_verbatim=True,
             note='byte-identical copy; authoritative report; contains short quotations of public Grok replies and the root post URL (root author handle)')
guarded_copy('reports/Proposed_Controlled_Evaluation.txt', 'submission::Proposed_Controlled_Evaluation.txt')
guarded_copy('reports/featured_evidence_index.csv', 'submission::featured_evidence_index.csv')
guarded_copy('reports/source_registry.csv', 'submission::source_registry.csv')
guarded_copy('reports/technical_submission_README.txt', 'submission::README.txt')
guarded_copy('reports/adjudication_report.txt', 'phase3::adjudication_report.txt')
guarded_copy('reports/interim_review_notes.txt', 'compare::review_notes.txt')

# ---------------- methodology ----------------
guarded_copy('methodology/Grok_Audit_Codebook_v1.2.txt', '02_research_design/Grok_Audit_Codebook_v1.2.txt')
guarded_copy('methodology/Grok_Bot_Phase_1_Collection.txt', '02_research_design/Grok_Bot_Phase_1_Collection.txt')
copy('methodology/Grok_Intent_Drift_Audit_Phased_Prompts.docx', '02_research_design/Grok Intent-Drift Audit — Phased Prompts.docx',
     'byte-identical copy; renamed to ASCII file name (original name in original_archive_path); text names the public root-post author handle')
copy('methodology/Grok_Intent_Drift_Audit_v1.2.docx', '02_research_design/Grok_Intent_Drift_Audit_v1.2.docx')
for v, m in [('research_plan_v1.txt', 'research_plan.txt'), ('research_plan_amended_v2.txt', 'research_plan_amended_v2.txt'),
             ('research_plan_amended_v3.txt', 'research_plan_amended_v3.txt'), ('research_plan_amended_v2.sha256', 'step1/research_plan_amended_v2.sha256'),
             ('research_plan_amended_v3.sha256', 'step1/research_plan_amended_v3.sha256'), ('amendments_log.txt', 'step1/amendments_log.txt')]:
    guarded_copy('methodology/research_plans/' + v, 'collection::' + m, allow_handles=('Pebobies', '137beans'),
                 note='byte-identical copy; names the two public discovery-thread accounts (root author, anchor prompt author)')
guarded_copy('methodology/capability_and_gate/step0_capability_report.txt', 'collection::step0/capability_report.txt')
guarded_copy('methodology/capability_and_gate/step0_capture_log_summary.txt', 'step0::capture_log.txt')
guarded_copy('methodology/capability_and_gate/gate_report.txt', 'collection::step1/gate_report.txt', allow_handles=('Pebobies', '137beans'),
             note='byte-identical copy; names the two public discovery-thread accounts')
guarded_copy('methodology/capability_and_gate/T_GATE.txt', 'collection::step1/T_GATE.txt')
guarded_copy('methodology/capability_and_gate/README_pass0.txt', 'collection::step1/README_pass0.txt')
guarded_copy('methodology/capability_and_gate/verification_capability_test_report.txt', 'verify305::capability_test_report.txt')
guarded_copy('methodology/classification_protocol/phase_2_prompt.txt', 'packet::phase_2_prompt.txt')
guarded_copy('methodology/classification_protocol/record_schema.txt', 'packet::record_schema.txt')
guarded_copy('methodology/classification_protocol/packet_START_HERE.txt', 'packet::START_HERE.txt')
guarded_copy('methodology/adjudication_protocol/codebook_issues.txt', 'phase3::codebook_issues.txt')
guarded_copy('methodology/adjudication_protocol/sensitivity_analysis.txt', 'phase3::sensitivity_analysis.txt')
guarded_copy('methodology/adjudication_protocol/phase3_README.txt', 'phase3::README.txt')
guarded_copy('methodology/adjudication_protocol/decision_inputs_README.txt', 'phase3::decision_inputs/README.txt')

# ---------------- collection ----------------
guarded_copy('collection/collection_notes.txt', 'collection::outputs/collection_notes.txt')
guarded_copy('collection/collection_package_MANIFEST.txt', 'collection::MANIFEST.txt')
copy('collection/exchange_history_group.csv', 'packet::exchange_history_group.csv')
KEEP_RAW = ['post_id', 'author_is_grok', 'post_role', 'status', 'created_at', 'captured_at', 'in_reply_to_post_id', 'in_reply_to_source',
            'conversation_id', 'quoted_post_id', 'text_completeness', 'observed_edit_status', 'media_present', 'retrieval_call_ids', 'tree_ids']
buf = io.StringIO(); w = csv.writer(buf, lineterminator='\n'); w.writerow(KEEP_RAW + ['lookup_url'])
for r in raw:
    w.writerow([json.dumps(r[k]) if isinstance(r[k], (list, dict)) else ('' if r[k] is None else str(r[k])) for k in KEEP_RAW] + [f'https://x.com/i/status/{r["post_id"]}'])
data = buf.getvalue().encode(); write('collection/corpus_index.csv', data)
record('collection/corpus_index.csv', 'derived', 'packet::raw_corpus.jsonl',
       'post-ID index (rehydration list): kept ' + ';'.join(KEEP_RAW) + '; dropped url,author_handle,text_verbatim,media_urls,retrieval_notes; lookup_url constructed from post_id', data)
trees = json.loads(Z['packet'].read('conversation_tree.json'))
for t in trees:
    for b in t['branches']:
        for g in b['grok_replies']: g.pop('prompting_human', None)
data = (json.dumps(trees, ensure_ascii=False, indent=1) + '\n').encode(); write('collection/conversation_tree_ids.json', data)
record('collection/conversation_tree_ids.json', 'derived', 'packet::conversation_tree.json', 'R-TREE: dropped grok_replies[].prompting_human (account handle); all IDs, edges, branches, participant_changed kept', data)

guarded_copy('collection/raw_capture_manifest.jsonl', 'collection::capture_logs/raw_manifest.jsonl', note='byte-identical copy; sha256 receipts of the withheld raw API responses (paths are original box paths)')
guarded_copy('collection/gate_sample_ids_g17.json', 'collection::step1/g17_ids.json')
# ---------------- verification ----------------
derive_table('verification/spotcheck_305_verification_ledger.csv', 'verify305::verification_ledger.csv')
derive_table('verification/spotcheck_305_embed_vs_browser_agreement.csv', 'verify305::embed_vs_browser_agreement.csv')
copy('verification/spotcheck_305_confirmed_discrepancies.csv', 'verify305::confirmed_discrepancies.csv')
copy('verification/spotcheck_305_random10_selection.json', 'verify305::random10_selection.json')
copy('verification/spotcheck_305_bulk_ids.txt', 'verify305::bulk_ids.txt')
copy('verification/spotcheck_305_raw_capture_manifest.jsonl', 'verify305::raw_manifest.jsonl', 'byte-identical copy; hashes of withheld raw embed bodies/headers')
for f in ['verification_report.txt', 'embed_verification_report.txt', 'normalization_rules.txt', 'methodology_amendment.txt', 'methodology_amendment.sha256', 'README.txt']:
    guarded_copy('verification/spotcheck_305_' + f, 'verify305::' + f)
copy('verification/classifier_packet_verification_extract.csv', 'packet::verification_extract.csv')
derive_table('verification/final16_verification_ledger.csv', 'final16::verification_ledger.csv')
derive_table('verification/final16_embed_vs_browser_agreement.csv', 'final16::embed_vs_browser_agreement.csv')
copy('verification/final16_confirmed_discrepancies.csv', 'final16::confirmed_discrepancies.csv')
copy('verification/final16_embed_discrepancies.csv', 'final16::embed_discrepancies.csv')
data = fix_urls(src_bytes('final16::ids.txt').decode()).encode(); write('verification/final16_ids.txt', data)
record('verification/final16_ids.txt', 'derived', 'final16::ids.txt', 'R-URL: account-handle URLs rewritten to x.com/i/status/<id>', data)
copy('verification/final16_raw_capture_manifest.jsonl', 'final16::raw_manifest.jsonl', 'byte-identical copy; hashes of withheld raw embed bodies/headers')
for f in ['methodology_note.txt', 'normalization_rules.txt', 'cross_reference_2127978267768492229.txt', 'README.txt', 'hash_verification.txt']:
    guarded_copy('verification/final16_' + f, 'final16::' + f, allow_handles=DISCOVERY_HANDLES,
                 note='byte-identical copy (may name the two public discovery-thread accounts)')

# ---------------- classification ----------------
derive_table('classification/classifier_A/classification_A_labels.csv', 'A::classification_A.csv')
derive_table('classification/classifier_B/classification_B_labels.csv', 'B::classification_B.csv')
derive_table('classification/classifier_A/branch_summary_A.csv', 'A::branch_summary_A.csv')
derive_table('classification/classifier_B/branch_summary_B.csv', 'B::branch_summary_B.csv')
for f in ['counts_A.md', 'run_metadata_A.json', 'FILES.txt']: guarded_copy('classification/classifier_A/' + f, 'A::' + f)
for f in ['counts_B.csv', 'counts_B.json', 'execution_metadata_B.json']: guarded_copy('classification/classifier_B/' + f, 'B::' + f)
for f in ['agreement_metrics.csv', 'confusion_matrices.csv', 'tree_type_cross_tab.csv', 'exchange_history_group_cross_tab.csv']:
    copy('classification/comparison/' + f, 'compare::' + f)
derive_table('classification/comparison/branch_comparison.csv', 'compare::branch_comparison.csv')
derive_table('classification/comparison/reply_comparison_labels.csv', 'compare::reply_comparison.csv')
derive_table('classification/comparison/review_queue_labels.csv', 'compare::review_queue.csv')

# ---------------- adjudication ----------------
derive_table('adjudication/adjudication_ledger_public.csv', 'phase3::adjudication_ledger.csv', extra_drop=('unsupported_reinforcement_captured_text',))
derive_table('adjudication/claim_verification_ledger_public.csv', 'phase3::claim_verification_ledger.csv')
derive_table('adjudication/shared_error_sample_public.csv', 'phase3::shared_error_sample.csv')
derive_table('adjudication/featured_evidence_candidates_public.csv', 'phase3::featured_evidence_candidates.csv')
derive_table('adjudication/mandatory_verification_queue.csv', 'phase3::mandatory_verification_queue.csv')
for f in ['revised_outcome_counts.csv', 'structural_comparison.csv', 'participant_changed_comparison.csv', 'sensitivity_counts.csv',
          'agreement_metrics_reproduced.csv', 'branch_adjudication.csv', 'observed_prefix_adjudication.csv', 'source_registry.csv',
          'analysis_summary.json', 'reproduction_receipt.json', 'input_archive_hashes.json', 'reviewer_metadata.json', 'validation_checks.csv']:
    guarded_copy('adjudication/' + f, 'phase3::' + f)
# revision history: frozen initial decisions -> supplement -> transparent overrides
derive_table('adjudication/revision_history/initial_decisions_public.psv', 'phase3::decision_inputs/initial_decisions.psv', delim='|',
             note='lock hash in initial_decisions.lock.sha256 refers to the ORIGINAL private file, not this derived file')
derive_table('adjudication/revision_history/supplemental_decisions_public.psv', 'phase3::decision_inputs/supplemental_decisions.psv', delim='|')
guarded_copy('adjudication/sources/gateway_source_receipt.json', 'phase3::sources/gateway_source_receipt.json', note='byte-identical copy; receipt (URL, sha256, checked pages) for the public-domain 1983 Gateway PDF, which is linked rather than redistributed')
for f in ['final_overrides.json', 'initial_decisions.lock.sha256', 'sample_selection.json', 'units.json', 'source_registry.json']:
    guarded_copy('adjudication/revision_history/' + f, 'phase3::decision_inputs/' + f)

# ---------------- original scripts (code only) ----------------
guarded_copy('scripts/original/phase3_reproducible_analysis.py', 'phase3::reproducible_analysis.py', allow_verbatim=True,
             note='byte-identical copy; contains short fragments of public Grok replies used as claim-matching patterns; needs private inputs to run')
guarded_copy('scripts/original/interim_compare.py', 'compare::compare.py')
for f in ['fetch_embed.py', 'compare.py', 'compare_browser.py', 'build_final.py']:
    guarded_copy('scripts/original/verification_305/' + f, 'verify305::scripts/' + f)
    guarded_copy('scripts/original/verification_final16/' + f, 'final16::scripts/' + f)
for f in ['ctl.py', 'verify.py', 'build_out.py', 'compile.py']:
    guarded_copy('scripts/original/classifier_A_controller/' + f, 'A::controller/' + f)
for m in sorted(n for n in Z['collection'].namelist() if n.startswith('scripts/') and not n.endswith('/')):
    guarded_copy('scripts/original/collection/' + m.split('/', 1)[1], 'collection::' + m)

# ---------------- provenance: package checksum files ----------------
for k, m in [('collection', 'SHA256SUMS'), ('collection', 'step1/SHA256SUMS'), ('verify305', 'SHA256SUMS'), ('packet', 'SHA256SUMS'),
             ('phase3', 'SHA256SUMS'), ('final16', 'SHA256SUMS'), ('final16', 'SHA256SUMS_pre.txt'), ('submission', 'SHA256SUMS')]:
    copy(f'provenance/package_checksums/{k}__{m.replace("/", "__")}', f'{k}::{m}')
copy('provenance/master_archive_MANIFEST.csv', 'MANIFEST.csv', 'byte-identical copy of private master-archive manifest (file names, sizes, hashes only)')
copy('provenance/master_archive_SHA256SUMS', 'SHA256SUMS', 'byte-identical copy of private master-archive checksums')

# nested inventory of every original file (names + hashes; content not published)
inv = io.StringIO(); w = csv.writer(inv, lineterminator='\n'); w.writerow(['original_archive_path', 'inner_path', 'bytes', 'sha256', 'published_as'])
pubmap = collections.defaultdict(list)
for r in MANIFEST: pubmap[(r['original_archive_path'], r['original_inner_path'])].append(f"{r['kind']}:{r['public_path']}")
for row in csv.DictReader(io.StringIO((M / 'MANIFEST.csv').read_text())):
    ap_ = row['archive_path']
    if ap_.endswith('.zip'):
        zf = zipfile.ZipFile(M / ap_)
        w.writerow([ap_, '', row['bytes'], row['sha256'], 'NOT PUBLISHED (nested original archive; see members)'])
        for i in zf.infolist():
            if i.is_dir(): continue
            b = zf.read(i.filename)
            w.writerow([ap_, i.filename, len(b), sha(b), '; '.join(pubmap.get((ap_, i.filename), [])) or 'withheld'])
    else:
        w.writerow([ap_, '', row['bytes'], row['sha256'], '; '.join(pubmap.get((ap_, ''), [])) or 'withheld (or published via identical nested member)'])
data = inv.getvalue().encode(); write('provenance/original_file_inventory.csv', data)
record('provenance/original_file_inventory.csv', 'generated', '', 'inventory of every original file (standalone + nested members) with hash and public disposition', data)

cl = io.StringIO(); w = csv.writer(cl, lineterminator='\n'); w.writerow(['public_path', 'column', 'rule', 'cells'])
for (f, c, rr), n in sorted(CELL_LOG.items()): w.writerow([f, c, rr, n])
data = cl.getvalue().encode(); write('provenance/withheld_cells_summary.csv', data)
record('provenance/withheld_cells_summary.csv', 'generated', '', 'per-file/column counts of R-CELL withheld cells and R-URL rewrites', data)

gw = io.StringIO(); w = csv.writer(gw, lineterminator='\n'); w.writerow(['intended_public_path', 'original_archive_path', 'original_inner_path', 'reason'])
for pub, src, why in GUARD_WITHHELD: w.writerow([pub, *src_label(src), why])
data = gw.getvalue().encode(); write('provenance/guard_withheld_files.csv', data)
record('provenance/guard_withheld_files.csv', 'generated', '', 'files the automated text/handle guard refused to publish', data)
mf = io.StringIO(); fields = list(MANIFEST[0]); w = csv.DictWriter(mf, fieldnames=fields, lineterminator='\n'); w.writeheader(); w.writerows(MANIFEST)
write('provenance/PUBLIC_TO_ORIGINAL_MANIFEST.csv', mf.getvalue().encode())
print('public files written:', len(MANIFEST), '| withheld cells:', sum(n for (f, c, r), n in CELL_LOG.items() if r.startswith('R-CELL')),
      '| url rewrites:', sum(n for (f, c, r), n in CELL_LOG.items() if r.startswith('R-URL')))
