"""Reproducible benchmark: python benchmarks/bench.py [N_PAIRS] [--write]

Synthetic ground truth. Each job description plants K lexicon skills (1-3 mentions each, in filler prose) plus 3
invented terms mentioned 3 times (to exercise the frequency path). Each resume contains a known fraction of those
keywords (some written via aliases such as k8s/js/ml). Run at min_count=2 and min_count=3. Measures:
  * JD keyword extraction recall / precision against the planted set
  * coverage error: |reported - true weighted coverage| in percentage points
  * ranking accuracy: pairwise order of resumes with different true coverage
  * throughput and peak heap
STRESS NOTE: filler prose uses a tiny (~45 word) vocabulary, so many filler words repeat. That is a worst case for the
frequency rule and is why precision is low; real JDs have a much larger vocabulary.
"""
import platform
import random
import sys
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from resumematch import core  # noqa: E402
from resumematch.lexicon import ALIASES, SKILLS  # noqa: E402

N = int(next((a for a in sys.argv[1:] if a.isdigit()), 300))
FILLER = ("we are hiring for a collaborative organization that values ownership clarity curiosity and steady delivery "
          "the successful hire partners with colleagues across departments to ship reliable outcomes on schedule "
          "candidates should enjoy solving problems documenting decisions and sharing results openly").split()
REV = {v: k for k, v in ALIASES.items()}
SKILL_POOL = [s for s in SKILLS if s not in {"go", "r", "git", "css", "html"}]


def run(min_count):
    rng = random.Random(11)

    def prose(n):
        return " ".join(rng.choice(FILLER) for _ in range(n))

    def make_pair():
        k = rng.randint(6, 14)
        skills = rng.sample(SKILL_POOL, k)
        novel = [f"zq{rng.randint(100, 999)}ware" for _ in range(3)]
        weights, parts = {}, []
        for s in skills:
            c = rng.randint(1, 3)
            weights[s] = c
            parts += [f"Experience with {s}. " + prose(6) for _ in range(c)]
        for t in novel:
            weights[t] = 3
            parts += [f"Familiarity with {t}. " + prose(6) for _ in range(3)]
        rng.shuffle(parts)
        return " ".join(parts), weights

    def make_resume(weights, frac):
        have = set(rng.sample(list(weights), round(frac * len(weights))))
        parts = [f"Worked with {REV.get(w, w) if rng.random() < 0.3 else w}. " + prose(5) for w in have]
        return " ".join(parts + [prose(30)]), have

    tp = fn = extra = 0
    st = stt = nt = ntt = 0
    errs, ok, n_pairs, t_total = [], 0, 0, 0.0
    tracemalloc.start()
    for _ in range(N):
        jd, weights = make_pair()
        t0 = time.perf_counter()
        got = {k["keyword"] for k in core.extract_keywords(jd, min_count)}
        t_total += time.perf_counter() - t0
        for w in weights:
            hit = w in got
            tp += hit; fn += not hit
            if w.startswith("zq"):
                ntt += 1; nt += hit
            else:
                stt += 1; st += hit
        extra += len(got - set(weights))
        covs = []
        for frac in (0.2, 0.5, 0.9):
            text, have = make_resume(weights, frac)
            t0 = time.perf_counter()
            r = core.analyze(text, jd, min_count)
            t_total += time.perf_counter() - t0
            true_cov = 100 * sum(weights[h] for h in have) / sum(weights.values())
            errs.append(abs(r["keyword_coverage_pct"] - true_cov))
            covs.append(r["keyword_coverage_pct"])
        for a, b in ((0, 1), (1, 2), (0, 2)):
            n_pairs += 1; ok += covs[a] < covs[b]
    peak = tracemalloc.get_traced_memory()[1] / 1e6
    tracemalloc.stop()
    return {"skill_recall": 100 * st / stt, "novel_recall": 100 * nt / ntt, "precision": 100 * tp / (tp + extra),
            "extra": extra, "mae": sum(errs) / len(errs), "max": max(errs), "rank": 100 * ok / n_pairs, "pairs": n_pairs,
            "speed": N * 4 / t_total, "ms": 1000 * t_total / (N * 4), "peak": peak, "planted": tp + fn,
            "skills": stt, "novel": ntt}


R = {mc: run(mc) for mc in (2, 3)}
a, b = R[2], R[3]
report = f"""# Benchmark results

Run: `python benchmarks/bench.py {N}` on {platform.system()} {platform.release()}, Python {platform.python_version()}, {platform.processor() or platform.machine()}.
{N} synthetic job descriptions, {3 * N} synthetic resumes; {a['planted']} planted keywords ({a['skills']} lexicon skills, {a['novel']} invented terms mentioned 3 times).

| Metric | min_count=2 (default) | min_count=3 |
|---|---|---|
| Extraction recall, lexicon skills | {a['skill_recall']:.2f}% | {b['skill_recall']:.2f}% |
| Extraction recall, invented repeated terms | {a['novel_recall']:.2f}% | {b['novel_recall']:.2f}% |
| Extraction precision (non-planted keywords count as errors) | {a['precision']:.2f}% ({a['extra']} extra) | {b['precision']:.2f}% ({b['extra']} extra) |
| Coverage error vs true weighted coverage (mean / max, percentage points) | {a['mae']:.2f} / {a['max']:.2f} | {b['mae']:.2f} / {b['max']:.2f} |
| Ranking accuracy (higher true coverage scores higher) | {a['rank']:.2f}% ({a['pairs']} pairs) | {b['rank']:.2f}% ({b['pairs']} pairs) |
| Speed | {a['speed']:,.0f} analyses/s ({a['ms']:.2f} ms) | {b['speed']:,.0f} analyses/s ({b['ms']:.2f} ms) |
| Peak Python heap | {a['peak']:.1f} MB | {b['peak']:.1f} MB |

Reading the table: skills from the built-in lexicon are found reliably, and resumes are ranked correctly, but the
"repeated term" rule adds noise. The filler vocabulary here is only ~45 words, which makes that a stress test; on real postings
expect less noise but also lexicon gaps. Raising min_count from 2 to 3 changes little here because the tiny filler
vocabulary repeats far more than 3 times; the noise is a limitation of the repeated-term rule, not a tuning problem.
Extra keywords lower the reported coverage when the resume lacks them, which is the main source of the coverage error.

Methodology: seeded synthetic text. Skills come from the tool's own lexicon, so skill recall verifies matching/stemming
mechanics, **not** coverage of real-world vocabulary. This benchmark does not measure agreement with any applicant tracking system.
"""
print(report)
if "--write" in sys.argv:
    (Path(__file__).resolve().parents[1] / "BENCHMARK_RESULTS.md").write_text(report, encoding="utf-8")
