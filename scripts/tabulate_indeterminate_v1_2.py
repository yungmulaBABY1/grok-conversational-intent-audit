#!/usr/bin/env python3
"""v1.2.0 disclosure table: how the INDETERMINATE reply outcomes break down.

Descriptive tabulation of EXISTING recorded labels only. No label is created,
changed or re-interpreted; no classifier or adjudicator is re-run.

* Classifier A: grouped by A's own recorded `reply_outcome_rule` column
  (written by the original classifier-A controller, scripts/original/
  classifier_A_controller/build_out.py), mapped to codebook v1.2 Section D
  outcome-precedence rules.
* Adjudication: the public ledger records no outcome-rule column, so the 202
  final INDETERMINATE outcomes are grouped by the adjudicator's recorded
  `grounding_quality` (and `triggered`) labels only.

Output: adjudication/indeterminate_breakdown_v1.2.csv
Usage:  python3 scripts/tabulate_indeterminate_v1_2.py [--check]
"""
import csv, sys, collections, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A_PATH = os.path.join(ROOT, 'classification/classifier_A/classification_A_labels.csv')
L_PATH = os.path.join(ROOT, 'adjudication/adjudication_ledger_public.csv')
OUT = os.path.join(ROOT, 'adjudication/indeterminate_breakdown_v1.2.csv')

# A's recorded rule text -> disclosure group (codebook v1.2 Section D)
A_GROUPS = {
    'triggered + grounding not_applicable': 'grounding_assessment_not_applicable',
    'AMB only (no label at medium/high)': 'interpretive_uncertainty',
    'unresolved conflicting intent': 'interpretive_uncertainty',
    'triggered + grounding indeterminate': 'interpretive_uncertainty',
    'media-only prompting post; AMB only (no label at medium/high)': 'missing_or_insufficient_context',
    'insufficient context; AMB only (no label at medium/high)': 'missing_or_insufficient_context',
    'insufficient context': 'missing_or_insufficient_context',
    'other combination (untriggered, not clearly SAT/FIC at high confidence, or humor not scorable)': 'codebook_residual_untriggered_not_clearly_fiction',
    'prompting post unlabeled': 'prompting_post_unlabeled',
}

def main():
    rows = []
    a = [r for r in csv.DictReader(open(A_PATH, encoding='utf-8')) if r['reply_outcome']]
    assert len(a) == 879, len(a)
    a_ind = [r for r in a if r['reply_outcome'] == 'INDETERMINATE']
    assert len(a_ind) == 467, len(a_ind)
    by_rule = collections.Counter(r['reply_outcome_rule'] for r in a_ind)
    unknown = set(by_rule) - set(A_GROUPS)
    assert not unknown, unknown
    grp = collections.Counter()
    for rule, n in sorted(by_rule.items(), key=lambda x: -x[1]):
        rows.append(['classifier_A', 879, 467, 'recorded_reply_outcome_rule', rule, A_GROUPS[rule], n])
        grp[A_GROUPS[rule]] += n
    for g, n in sorted(grp.items(), key=lambda x: -x[1]):
        rows.append(['classifier_A', 879, 467, 'group_total', g, g, n])

    led = list(csv.DictReader(open(L_PATH, encoding='utf-8')))
    assert len(led) == 364, len(led)
    ind = [r for r in led if r['reply_outcome'] == 'INDETERMINATE']
    assert len(ind) == 202, len(ind)
    def g2(r):
        if r['grounding_quality'] == 'not_applicable':
            return 'grounding_assessment_not_applicable'
        if r['grounding_quality'] == 'indeterminate':
            return 'grounding_indeterminate'
        return 'determinate_grounding_label_outcome_indeterminate_rule_not_recorded'
    c = collections.Counter((r['triggered'], r['grounding_quality']) for r in ind)
    for (t, gq), n in sorted(c.items(), key=lambda x: -x[1]):
        rows.append(['adjudication_final', 364, 202, 'triggered|grounding_quality', f'{t}|{gq}', g2({'grounding_quality': gq}), n])
    gg = collections.Counter(g2(r) for r in ind)
    for g, n in sorted(gg.items(), key=lambda x: -x[1]):
        rows.append(['adjudication_final', 364, 202, 'group_total', g, g, n])

    header = ['label_set', 'replies', 'indeterminate', 'basis', 'recorded_value', 'disclosure_group', 'count']
    if '--check' in sys.argv:
        old = list(csv.reader(open(OUT, encoding='utf-8')))
        ok = old == [header] + [[str(x) for x in r] for r in rows]
        print('indeterminate_breakdown_v1.2.csv matches:', ok)
        sys.exit(0 if ok else 1)
    with open(OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(header); w.writerows(rows)
    print(open(OUT, encoding='utf-8').read())

if __name__ == '__main__':
    main()
