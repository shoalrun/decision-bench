#!/usr/bin/env python3
"""Collect the latest complete round for each release; never pool run scores."""
import argparse
import hashlib
import json
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text())


def correct(metric):
    return round(metric['accuracy'] * metric['n'])


def collect():
    paths = ['results/2026-10-30/summary.json', 'results/2026-10-30/presentations.json',
             'results/2026-11-02/summary.json', 'results/2026-11-13/summary.json',
             'results/2026-11-13/perplexity-list-price-estimates.json']
    october, presentations, november2, november13, estimates = map(load, paths)
    rows = []
    for name, label in [('jev-latest', 'TypeSafe Jev 1.14'), ('elephant-openrouter', 'Baseten Elephant 1'), ('joey-openrouter', 'Baseten Joey 1')]:
        split = october['cohorts']['synonyms-readers']['splits']['test']
        source = split['models'][name]['overall']
        views = presentations['splits']['test']['models'][name]['views']
        retrieval = october['cohorts']['retrieval-config']['splits']['test']['models'][name]['overall']
        rows.append({'model': label, 'release': presentations['models'][name], 'round': '2026-10-30',
                     'retrieval_correct': correct(retrieval), 'source_correct': correct(source),
                     **{v + '_correct': correct(views[v]) for v in ('full', 'focused', 'rules')},
                     'source_median_ms': source['p50_ms'],
                     'observed_source_usd_per_1000': split['reported_usage_cost_usd'][name] * 5,
                     'comparison_source_usd_per_1000': split['reported_usage_cost_usd'][name] * 5,
                     'cost_basis': 'reported-usage', 'accuracy_basis': 'first-attempt'})
    labels2 = {'liquid-ultra': 'Liquid d1-ultra', 'perplexity-decider': 'Perplexity Decider v1.2',
               'perplexity-flash': 'Perplexity Flash v1.2', 'respan-span-02': 'Respan Span-02',
               'mercury-decide': 'Inception Mercury Decide', 'drex-max': 'Nace.AI Drex Max',
               'liquid-d1.1': 'Liquid d1.1', 'mammoth': 'Baseten Mammoth 1'}
    for name, label in labels2.items():
        source = november2['cohorts']['expanded']['test'][name]
        views = november2['cohorts']['presentations']['test'][name]['views']
        cost = source['after_retries']['known_cost_usd'] * 5
        rows.append({'model': label, 'release': november2['models'][name], 'round': '2026-11-02',
                     'retrieval_correct': november2['cohorts']['retrieval']['test'][name]['after_retries']['correct'],
                     'source_correct': source['after_retries']['correct'],
                     **{v + '_correct': views[v]['after_retries']['correct'] for v in ('full', 'focused', 'rules')},
                     'source_median_ms': source['first_pass']['p50_ms'],
                     'observed_source_usd_per_1000': cost, 'comparison_source_usd_per_1000': cost,
                     'cost_basis': 'reported-usage-excludes-unknown-failed-attempt-charges',
                     'accuracy_basis': 'original-valid-response-otherwise-recorded-retry',
                     'first_errors_all_workloads': november2['reliability'][name]['first_errors']})
    labels13 = {'google/gemini-decision-1': 'Google Gemini Decision 1',
                'perplexity/pplx-decider-v1.3:free': 'Perplexity Decider v1.3',
                'heygen/heygen-decision-1': 'HeyGen Decision 1',
                'heygen/heygen-decision-1-turbo': 'HeyGen Decision 1 Turbo',
                'nace-ai/drex-max-finance': 'Nace.AI Drex Max Finance',
                'morph/reflex': 'Morph Reflex',
                'perplexity/pplx-decider-flash-v1.3:free': 'Perplexity Flash v1.3'}
    for name, label in labels13.items():
        source = november13['cohorts']['expanded']['test'][name]
        views = november13['cohorts']['presentations']['test'][name]['views']
        cost = source['costs']['known_cost_usd'] * 5
        comparison_cost = float(estimates['models'][name]['groups']['expanded/test']['estimated_usd_per_1000_requests']) if name in estimates['models'] else cost
        release = november13['bucket_analysis']['splits']['test']['overall'][name]['resolved_models']
        if len(release) != 1:
            raise ValueError('Expected one verified returned version')
        rows.append({'model': label, 'release': release[0], 'round': '2026-11-13',
                     'retrieval_correct': november13['cohorts']['retrieval']['test'][name]['correct'],
                     'source_correct': source['correct'],
                     **{v + '_correct': views[v]['correct'] for v in ('full', 'focused', 'rules')},
                     'source_median_ms': source['p50_ms'], 'observed_source_usd_per_1000': cost,
                     'comparison_source_usd_per_1000': comparison_cost,
                     'cost_basis': 'estimated-direct-perplexity-list-price' if name in estimates['models'] else 'reported-usage',
                     'accuracy_basis': 'first-attempt', 'first_errors_all_workloads': 0})
    if len(rows) != 18 or len({r['release'] for r in rows}) != 18:
        raise ValueError('Expected 18 unique fully evaluated releases')
    return {'scope': 'Latest complete round per release; published regression cases. No pooled accuracy or best-run selection.',
            'denominators': {'retrieval': 48, 'source': 200, 'full': 200, 'focused': 200, 'rules': 200},
            'sources': [{'file': p, 'sha256': hashlib.sha256(Path(p).read_bytes()).hexdigest()} for p in paths],
            'rows': sorted(rows, key=lambda r: (-r['rules_correct'], -r['source_correct'], r['model']))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    result = collect()
    with Path(args.out).open('x') as handle:
        json.dump(result, handle, indent=2)
        handle.write('\n')
    print('Collected 18 distinct releases; scores remain scoped to their recorded rounds.')


if __name__ == '__main__':
    main()
