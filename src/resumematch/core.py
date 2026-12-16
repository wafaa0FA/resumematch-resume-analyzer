"""ResumeMatch engine: transparent keyword-coverage analysis. NOT an ATS simulator.

JD keywords = (1) known skill phrases found in the JD + (2) terms repeated >= min_count times.
Coverage = weighted share of those keywords that also appear in the resume (after light stemming and aliasing).
"""
from __future__ import annotations

import re
import zipfile
from collections import Counter
from pathlib import Path

from .lexicon import ALIASES, GENERIC, SKILLS, STOPWORDS

TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+#.\-/]*")
MAX_WEIGHT = 3


class ResumeMatchError(Exception):
    pass


# ---------- reading ----------
def read_document(path: str | Path) -> str:
    p = Path(path)
    if not p.is_file():
        raise ResumeMatchError(f"file not found: {p}")
    ext = p.suffix.lower()
    try:
        if ext in (".txt", ".md", ""):
            raw = p.read_bytes()
            try:
                return raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                return raw.decode("cp1252", errors="replace")
        if ext == ".docx":
            with zipfile.ZipFile(p) as z:
                xml = z.read("word/document.xml").decode("utf-8", errors="replace")
            xml = re.sub(r"</w:p>", "\n", xml)
            text = re.sub(r"<[^>]+>", "", xml)
            return (text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
                    .replace("&quot;", '"').replace("&apos;", "'"))
        if ext == ".pdf":
            from pypdf import PdfReader

            r = PdfReader(str(p))
            text = "\n".join((pg.extract_text() or "") for pg in r.pages)
            if not text.strip():
                raise ResumeMatchError(f"{p.name} has no extractable text (scanned PDF? OCR is needed)")
            return text
    except ResumeMatchError:
        raise
    except Exception as e:
        raise ResumeMatchError(f"cannot read {p.name}: {e}") from e
    raise ResumeMatchError(f"unsupported format {ext!r}; use .txt, .md, .docx or .pdf")


# ---------- text processing ----------
def stem(w: str) -> str:
    w = w.lower()
    if len(w) > 5 and w.endswith("ies"):
        return w[:-3] + "y"
    for suf in ("ing", "ed", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf) and not w.endswith(("ss", "us", "is")):
            return w[: -len(suf)]
    return w


def tokenize(text: str) -> list[str]:
    toks = []
    for t in TOKEN_RE.findall(text.lower()):
        t = t.rstrip(".-/")
        if t:
            toks.append(t)
    return toks


def normalize(tokens: list[str]) -> list[str]:
    out = []
    for t in tokens:
        t = ALIASES.get(t, t)
        out.extend(t.split())
    return [stem(t) for t in out]


def _surface_forms(tokens: list[str]) -> dict[str, str]:
    """stem -> first raw word seen, so reports show 'pipeline' rather than a stem."""
    out: dict[str, str] = {}
    for t in tokens:
        for part in ALIASES.get(t, t).split():
            out.setdefault(stem(part), part)
    return out


def _ngrams(stems: list[str], n: int) -> Counter:
    return Counter(tuple(stems[i:i + n]) for i in range(len(stems) - n + 1))


_SKILL_STEMS = {tuple(normalize(tokenize(s))): s for s in SKILLS}


def extract_keywords(jd_text: str, min_count: int = 2) -> list[dict]:
    """Return [{'keyword','count','weight','source'}] sorted by weight."""
    toks = tokenize(jd_text)
    stems = normalize(toks)
    surface = _surface_forms(toks)
    grams = {n: _ngrams(stems, n) for n in (1, 2, 3)}
    found: dict[str, dict] = {}
    covered: set[str] = set()
    for key, label in sorted(_SKILL_STEMS.items(), key=lambda kv: -len(kv[0])):
        c = grams.get(len(key), Counter()).get(key, 0) if len(key) <= 3 else 0
        if c:
            found[label] = {"keyword": label, "count": c, "weight": min(MAX_WEIGHT, c), "source": "skill",
                            "stems": list(key)}
            covered.update(key)
    for n in (2, 1):
        for gram, c in grams[n].items():
            if c < min_count:
                continue
            if any(g in STOPWORDS or g in GENERIC or len(g) < 3 or g.isdigit() for g in gram):
                continue
            if n == 1 and gram[0] in covered:
                continue
            label = " ".join(surface.get(g, g) for g in gram)
            if any(label == v["keyword"] or set(gram) <= set(v["stems"]) for v in found.values()):
                continue
            found[label] = {"keyword": label, "count": c, "weight": min(MAX_WEIGHT, c), "source": "frequent",
                            "stems": list(gram)}
    return sorted(found.values(), key=lambda d: (-d["weight"], d["keyword"]))


def analyze(resume_text: str, jd_text: str, min_count: int = 2) -> dict:
    if not resume_text.strip():
        raise ResumeMatchError("resume is empty")
    if not jd_text.strip():
        raise ResumeMatchError("job description is empty")
    kws = extract_keywords(jd_text, min_count)
    rs = normalize(tokenize(resume_text))
    rset = set(rs)
    rbi = set(_ngrams(rs, 2)) | set(_ngrams(rs, 3))
    rseq = {1: rset, 2: rbi, 3: rbi}
    matched, missing = [], []
    for k in kws:
        st = tuple(k["stems"])
        hit = (st[0] in rset) if len(st) == 1 else (st in rbi)
        (matched if hit else missing).append({kk: k[kk] for kk in ("keyword", "weight", "source")})
    total_w = sum(k["weight"] for k in kws)
    got_w = sum(m["weight"] for m in matched)
    return {
        "keyword_coverage_pct": round(100 * got_w / total_w, 1) if total_w else 0.0,
        "unweighted_coverage_pct": round(100 * len(matched) / len(kws), 1) if kws else 0.0,
        "keywords_total": len(kws), "matched": matched, "missing": missing,
        "disclaimer": "Keyword coverage is a transparent text-overlap metric, not an official ATS score.",
    }


def analyze_files(resume: str | Path, jd: str | Path, min_count: int = 2) -> dict:
    return analyze(read_document(resume), read_document(jd), min_count)


def format_report(res: dict, name: str = "resume") -> str:
    L = [f"Keyword coverage for {name}: {res['keyword_coverage_pct']}% "
         f"(weighted; unweighted {res['unweighted_coverage_pct']}%, {res['keywords_total']} JD keywords)", "",
         f"Matched ({len(res['matched'])}): " + ", ".join(m["keyword"] for m in res["matched"]), "",
         f"Missing ({len(res['missing'])}), highest weight first:"]
    L += [f"  - {m['keyword']} (weight {m['weight']})" for m in res["missing"]]
    L += ["", "Note: " + res["disclaimer"] + " Only add keywords you can honestly support."]
    return "\n".join(L)
