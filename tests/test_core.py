import zipfile

import pytest

from resumematch import core
from resumematch.cli import main, EX

JD = "We need Python and SQL experience. Python services run on AWS and Kubernetes. Docker is a plus. CI/CD pipelines."


def kw(res, key="matched"):
    return {m["keyword"] for m in res[key]}


def test_skill_extraction_and_aliases():
    ks = {k["keyword"] for k in core.extract_keywords("Experience with k8s, JS, ML and Node.js; C++ and C# preferred.")}
    assert {"kubernetes", "javascript", "machine learning", "node.js", "c++", "c#"} <= ks


def test_stemming_matches_variants():
    r = core.analyze("I deploy containers; built pipelines and monitored systems", "Monitoring pipelines required. Pipeline monitoring.")
    assert "monitoring" in kw(r) and "pipelines" in kw(r)


def test_multiword_skill_must_match_as_phrase():
    jd = "We use machine learning daily."
    assert "machine learning" in kw(core.analyze("I did machine learning", jd))
    assert "machine learning" in kw(core.analyze("I did machine learning", jd), "matched")
    assert "machine learning" in kw(core.analyze("I did ML", jd))        # alias
    assert "machine learning" in kw(core.analyze("learning about machine", jd), "missing")  # words not adjacent


def test_coverage_math():
    r = core.analyze("python sql", JD)
    assert 0 < r["keyword_coverage_pct"] < 100
    assert core.analyze(JD, JD)["keyword_coverage_pct"] == 100.0
    assert core.analyze("gardening and cooking", JD)["keyword_coverage_pct"] == 0.0
    assert "ats" in r["disclaimer"].lower()


def test_frequent_terms_counted_but_generic_ignored():
    jd = "Experience required. Experience preferred. We use zorblat and zorblat tooling."
    ks = {k["keyword"] for k in core.extract_keywords(jd)}
    assert "zorblat" in ks and "experience" not in ks


def test_min_count_controls_noise():
    jd = "zorblat once only"
    assert core.extract_keywords(jd, 2) == []
    assert any(k["keyword"] == "zorblat" for k in core.extract_keywords(jd, 1))


def test_empty_inputs():
    with pytest.raises(core.ResumeMatchError):
        core.analyze("", JD)
    with pytest.raises(core.ResumeMatchError):
        core.analyze("x", "  ")


def test_no_keywords_in_jd_gives_zero_not_crash():
    r = core.analyze("python", "We value teamwork.")
    assert r["keywords_total"] == 0 and r["keyword_coverage_pct"] == 0.0


def test_read_docx_and_txt(tmp_path):
    p = tmp_path / "r.docx"
    xml = '<w:document><w:body><w:p><w:r><w:t>Python &amp; SQL</w:t></w:r></w:p></w:body></w:document>'
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("word/document.xml", xml)
    assert "Python & SQL" in core.read_document(p)
    (tmp_path / "a.txt").write_bytes("caf\xe9 python".encode("cp1252"))
    assert "python" in core.read_document(tmp_path / "a.txt")


def test_read_pdf(tmp_path):
    reportlab = pytest.importorskip("reportlab.pdfgen.canvas")
    p = tmp_path / "r.pdf"
    c = reportlab.Canvas(str(p))
    c.drawString(72, 700, "Python developer with Docker")
    c.save()
    assert "Docker" in core.read_document(p)


def test_unreadable_inputs(tmp_path):
    (tmp_path / "bad.docx").write_text("not a zip")
    for name in ("bad.docx", "missing.txt", "x.xyz"):
        (tmp_path / "x.xyz").write_text("a")
        with pytest.raises(core.ResumeMatchError):
            core.read_document(tmp_path / name)
    from pypdf import PdfWriter
    w = PdfWriter()
    w.add_blank_page(100, 100)
    with open(tmp_path / "scan.pdf", "wb") as f:
        w.write(f)
    with pytest.raises(core.ResumeMatchError, match="OCR"):
        core.read_document(tmp_path / "scan.pdf")


def test_sample_ranking_order():
    jd = core.read_document(EX / "job_description.txt")
    cov = {n: core.analyze(core.read_document(EX / f"resume_{n}.txt"), jd)["keyword_coverage_pct"]
           for n in ("strong", "partial", "unrelated")}
    assert cov["strong"] > cov["partial"] > cov["unrelated"]
    assert cov["strong"] > 80 and cov["unrelated"] < 10


def test_cli(tmp_path, capsys):
    assert main(["analyze", str(EX / "resume_partial.txt"), str(EX / "job_description.txt"), "--json"]) == 0
    assert '"keyword_coverage_pct"' in capsys.readouterr().out
    assert main(["rank", str(EX), str(EX / "job_description.txt")]) == 0
    assert main(["analyze", str(tmp_path / "nope.txt"), str(EX / "job_description.txt")]) == 2
    assert main(["demo"]) == 0
