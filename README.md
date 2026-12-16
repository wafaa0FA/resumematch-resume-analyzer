# ResumeMatch — Resume vs Job Description Keyword Analyzer

[![CI](https://github.com/wafaa0FA/resumematch-resume-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/wafaa0FA/resumematch-resume-analyzer/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

Paste in a resume and a job description and see **which job keywords your resume covers, which it misses, and a keyword-coverage percentage**. Everything is local text processing: no AI model, no API, no upload.

> **Not an ATS score.** Real applicant tracking systems differ and are proprietary. ResumeMatch reports a transparent text-overlap metric called *keyword coverage*. Only add keywords you can honestly support.

![demo](docs/demo.png)
*Screenshot rendered from the real captured output of `python -m resumematch demo`.*

## Install and run

```bash
git clone https://github.com/wafaa0FA/resumematch-resume-analyzer.git && cd resumematch-resume-analyzer
python -m pip install -e .
python -m resumematch demo
```
```bash
resumematch analyze my_resume.pdf job.txt              # report
resumematch analyze my_resume.docx job.txt --json
resumematch rank ./candidates/ job.txt                 # rank many resumes against one JD
resumematch analyze r.txt jd.txt --min-count 3         # stricter frequent-term rule
```
Inputs: `.txt`, `.md`, `.docx` (parsed with the standard library), `.pdf` (text-based, via `pypdf`).

## How it works

```mermaid
flowchart LR
  JD[job description] --> K[extract keywords: skill lexicon + repeated terms]
  R[resume] --> N[tokenize, alias, stem]
  K --> M[match phrases and words]
  N --> M
  M --> C[weighted coverage %, matched, missing]
```
- Keywords = skills found from a built-in lexicon of about 150 skills (editable in `lexicon.py`) plus any non-generic term or bigram repeated at least `--min-count` times (default 2).
- Weight = number of mentions in the JD, capped at 3. Coverage = matched weight / total weight.
- Matching uses light stemming and aliases (`k8s` = kubernetes, `ML` = machine learning, `Node` = node.js). Multi-word skills must appear as adjacent phrases.

## Optional MCP server (stdio)
```bash
pip install -e ".[mcp]"
resumematch-mcp --allow ~/Documents/applications
```
Tools: `analyze_resume` (files inside allowed directories) and `analyze_text` (raw text, no file access). Read-only; nothing is written.

### MCP client configuration
Install the package with its MCP extra into the Python your client will use (`python -m pip install -e ".[mcp]"`), then register the server. `python -m resumematch.mcp_server` works on Windows, macOS and Linux without relying on PATH.

**Claude Desktop** (`claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "resumematch": {
      "command": "python",
      "args": ["-m", "resumematch.mcp_server", "--allow", "/path/to/folder"]
    }
  }
}
```
**Claude Code:** `claude mcp add resumematch -- python -m resumematch.mcp_server --allow /path/to/folder`

Any other stdio MCP client takes the same command and arguments. Use an absolute path to the right interpreter (for example your virtual environment's `python`) if `python` is not the one with ResumeMatch installed. `--allow` may be repeated; `RESUMEMATCH_ALLOWED_DIRS` (path-separator list) is an alternative. With no allowed directory the server refuses every path.

**What was verified** (real stdio sessions, see `tests/test_mcp.py`): the server starts, tools are discovered, tools return structured results on the bundled sample data, paths outside the allowed directories are refused with a readable reason and no side effect. Both tools are read-only (`analyze_text` takes text directly and reads no files).

## Limitations (please read)
- English only. The lexicon is technical/business oriented; terms outside it are only found if repeated, and repeated filler words can appear as noisy keywords (see the benchmark: precision on a stress test was about 36%).
- It does not understand meaning, seniority, years of experience, or context ("no Kubernetes experience" still matches).
- Scanned/image PDFs have no text and are rejected with an OCR hint. PDF layout (columns, tables) can scramble word order.
- Coverage is a heuristic for tailoring your resume, not a prediction of a hiring outcome.

## Platform support
GitHub Actions installs the package, runs the test suite and runs the demo on **Ubuntu, Windows and macOS** with **Python 3.10, 3.12 and 3.13** (9 jobs) on every push; all 9 jobs passed on the commit that added this section (Ubuntu 17 passed, Windows 17 passed, macOS 17 passed). The CI badge at the top shows the current status. Other Python versions and operating-system releases were not tested.

## Tests and benchmark
```bash
python -m pip install -e ".[dev]"     # test dependencies (pytest, mcp)
python -m pytest -q
python benchmarks/bench.py 300 --write
```
See [BENCHMARK_RESULTS.md](BENCHMARK_RESULTS.md) for recall, precision, ranking accuracy and the stress-test caveat.

License: MIT
