Tailoring a resume usually means eyeballing a job description for the keywords you forgot. I built ResumeMatch to make that check explicit, and to keep it honest.

It compares a resume (txt, docx, pdf) with a job description and shows matched keywords, missing keywords, and a weighted keyword-coverage percentage. It is deliberately NOT an "ATS score": real applicant tracking systems are proprietary, so the tool says so on every report. No AI model, no API, no upload. Plain Python text processing with a small editable skill lexicon, aliases (k8s = kubernetes) and light stemming. There is an optional local MCP server too.

Measured on my machine (Windows 11, Python 3.13) with 300 synthetic job descriptions and 900 resumes that have known planted keywords:
- Lexicon skills found: 100% recall
- Ranking: resumes with higher true coverage scored higher in 98.3% of 900 pairs
- About 3 ms per analysis, under 1 MB heap
- The weak spot: the "repeated term" rule adds noise. Precision on this stress test was only about 36% and mean coverage error 16 points, so the benchmark file explains that instead of hiding it.

Try it: `python -m resumematch demo`

Limits: English only, no understanding of context or seniority, scanned PDFs need OCR.

Repo: [GitHub URL placeholder]

#Python #Careers #OpenSource #Automation #NLP
