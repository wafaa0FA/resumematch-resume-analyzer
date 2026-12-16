# Benchmark results

Run: `python benchmarks/bench.py 300` on Windows 11, Python 3.13.17, Intel64 Family 6 Model 183 Stepping 1, GenuineIntel.
300 synthetic job descriptions, 900 synthetic resumes; 3878 planted keywords (2980 lexicon skills, 898 invented terms mentioned 3 times).

| Metric | min_count=2 (default) | min_count=3 |
|---|---|---|
| Extraction recall, lexicon skills | 100.00% | 100.00% |
| Extraction recall, invented repeated terms | 96.10% | 99.89% |
| Extraction precision (non-planted keywords count as errors) | 35.91% (6858 extra) | 37.76% (6391 extra) |
| Coverage error vs true weighted coverage (mean / max, percentage points) | 16.17 / 48.30 | 17.64 / 50.39 |
| Ranking accuracy (higher true coverage scores higher) | 98.33% (900 pairs) | 98.56% (900 pairs) |
| Speed | 317 analyses/s (3.15 ms) | 359 analyses/s (2.79 ms) |
| Peak Python heap | 0.2 MB | 0.1 MB |

Reading the table: skills from the built-in lexicon are found reliably, and resumes are ranked correctly, but the
"repeated term" rule adds noise. The filler vocabulary here is only ~45 words, which makes that a stress test; on real postings
expect less noise but also lexicon gaps. Raising min_count from 2 to 3 changes little here because the tiny filler
vocabulary repeats far more than 3 times; the noise is a limitation of the repeated-term rule, not a tuning problem.
Extra keywords lower the reported coverage when the resume lacks them, which is the main source of the coverage error.

Methodology: seeded synthetic text. Skills come from the tool's own lexicon, so skill recall verifies matching/stemming
mechanics, **not** coverage of real-world vocabulary. This benchmark does not measure agreement with any applicant tracking system.
