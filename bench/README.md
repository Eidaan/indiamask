# Benchmark

`generate.py` builds synthetic Indian documents (KYC forms, bank SMS, GST invoices, HR records,
health intake, Hinglish chats, JSON logs, Devanagari text, messy forwards with zero-width
characters) with exact ground-truth spans. Every value is fake but passes its own checksum
(Verhoeff, Luhn, GSTIN mod-36), and each document also carries hard negatives: order ids,
amounts, timestamps, IP addresses, 12-digit numbers that fail Verhoeff, and shipment numbers
that look exactly like mobile numbers.

```bash
python bench/evaluate.py            # table for indimask and a naive regex baseline
python bench/evaluate.py --gate     # CI: fail below bench/thresholds.json
python bench/evaluate.py --dump /tmp/d.jsonl --no-baseline && node bench/parity.mjs /tmp/d.jsonl
```

## What the numbers mean, and what they do not

- **exact**: type and span both match. **masked char recall**: share of ground-truth PII
  characters covered by any detection. A value masked under the wrong label is not leaked,
  so masked recall is the privacy number.
- The corpus is generated from formats this project set out to cover, so it is a regression
  gate and a comparison against naive regex, not an independent accuracy claim on real data.
  Free-text names without a label, honorific or relation (for example "met Mansi yesterday")
  are out of scope by design and do not appear in the corpus.
- PHONE precision is lower on purpose: a 10-digit shipment number starting with 6 to 9 is
  indistinguishable from a mobile number without context, and indimask masks it.
- The parity check runs the TypeScript package over the same documents and requires identical
  results. Current result: 3200 documents, 0 differences.

## Latest results (seed 7, 3200 documents)

See [results/latest.md](results/latest.md). Summary:

| | Micro precision | Micro recall | Micro F1 | Masked char recall |
|---|---|---|---|---|
| indimask | 0.957 | 1.000 | 0.978 | 1.000 |
| Naive regex | 0.383 | 0.449 | 0.414 | 0.616 |
