#!/usr/bin/env python3
"""Estimate list-price token costs from completed free-route runs; no API calls."""
import argparse
import collections
from decimal import Decimal
import hashlib
import json
from pathlib import Path

RATES = {
    'perplexity/pplx-decider-v1.3:free': Decimal('0.02'),
    'perplexity/pplx-decider-flash-v1.3:free': Decimal('0.01'),
}


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def measured(rows, rate):
    tokens = [r['raw_response']['usage']['input_tokens'] for r in rows]
    if not rows or not all(isinstance(t, int) and not isinstance(t, bool) and t >= 0 for t in tokens):
        raise ValueError('Missing or invalid input-token coverage')
    cost = Decimal(sum(tokens)) * rate / Decimal(1000000)
    return {'requests': len(rows), 'input_tokens': sum(tokens),
            'observed_usage_usd': '0', 'estimated_list_price_usd': str(cost),
            'estimated_usd_per_1000_requests': str(cost * 1000 / len(rows))}


def estimate(summary_path):
    summary = json.loads(Path(summary_path).read_text())
    all_rows = collections.defaultdict(list)
    groups = collections.defaultdict(dict)
    evidence = []
    for run in summary['provenance']:
        path = Path(run['out']) / 'results.jsonl'
        if file_hash(path) != run['results_sha256']:
            raise ValueError('Run evidence changed')
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        evidence.append({'cohort': run['cohort'], 'split': run['split'], 'results_sha256': file_hash(path)})
        for name, rate in RATES.items():
            selected = [r for r in rows if r['model_name'] == name]
            if len(selected) != run['case_count'] or len({r['case_id'] for r in selected}) != len(selected):
                raise ValueError('Incomplete or duplicate model/case coverage')
            if any(r['status'] != 'ok' or r['raw_response']['usage'].get('cost') != 0 for r in selected):
                raise ValueError('Expected valid zero-cost free-route evidence')
            all_rows[name].extend(selected)
            key = run['cohort'] + '/' + run['split']
            groups[name][key] = measured(selected, rate)
            if run['cohort'] == 'presentations':
                for view in ('full', 'focused', 'rules'):
                    groups[name][key + '/' + view] = measured([r for r in selected if r['presentation'] == view], rate)
    models = {}
    for name, rate in RATES.items():
        if len(all_rows[name]) != summary['models'][name]['n']:
            raise ValueError('Total request coverage differs from verified summary')
        models[name] = {'usd_per_million_input_tokens': str(rate),
                        'total': measured(all_rows[name], rate), 'groups': groups[name]}
    return {'kind': 'hypothetical-list-price-estimate', 'pricing_checked_on': '2026-11-13',
            'price_source': 'https://docs.perplexity.ai/docs/getting-started/pricing#decisions-api-pricing',
            'formula': 'recorded input_tokens * published USD per million input tokens / 1000000',
            'assumptions': 'Same billable input counts as the OpenRouter responses; direct Perplexity list rates, free output, no request fee, no web grounding. Not an observed charge or a prediction of future OpenRouter pricing. Presentation subgroups overlap their parent groups.',
            'source_summary_sha256': file_hash(summary_path), 'sources': evidence, 'models': models}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--summary', required=True, help='Verified local summary with immutable run paths')
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    result = estimate(args.summary)
    with Path(args.out).open('x') as handle:
        json.dump(result, handle, indent=2)
        handle.write('\n')
    for name, model in result['models'].items():
        print(name, model['total'])


if __name__ == '__main__':
    main()
