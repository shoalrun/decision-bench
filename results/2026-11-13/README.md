# November 13 evaluation evidence

- `summary.json` contains sanitized aggregates from seven models across 11,872
  sequential requests, including structural buckets, paired reference comparisons,
  returned versions, and source evidence hashes. All responses were valid, with
  no retries. Observed provider-reported usage totaled $0.897682086.
- `perplexity-list-price-estimates.json` is a separate hypothetical calculation
  using recorded input tokens and Perplexity's published direct API rates checked
  on November 13. It does not replace observed zero-cost OpenRouter usage or
  predict OpenRouter's future prices.
- `all-model-comparison.json` selects the latest complete round for each of 18
  distinct releases. It retains round dates, accuracy and cost bases, source hashes,
  and the original-versus-presentation distinction. November 2 accuracy includes
  its recorded HTTP retries; latency uses valid first attempts.

Regenerate the cross-round table without inference, choosing a new output file:

```sh
python3 scripts/all_model_comparison.py --out runs/all-model-comparison-check.json
```

The paid-cost calculation requires retained local run evidence and its verified
summary. It makes no inference calls and refuses to overwrite an output:

```sh
python3 scripts/perplexity_price_estimates.py \
  --summary runs/comparison-2026-11-13/analysis/verified-summary.json \
  --out runs/perplexity-list-price-check.json
```

Raw responses, credentials, preliminary smoke runs, reviewer conversations, and
generated site files are excluded. The report is in
`docs/content/reports/2026-11-13.mdx`; model configuration is in
`models/comparison-2026-11-13.json`.
