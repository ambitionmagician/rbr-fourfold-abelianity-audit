# Audit package: "A conditional abelianity theorem for special fourfold pairs with a half-weight divisor"

Radical Blueprinting Research (RBR), Dr. Brent Allen Jensen. Set name: `fourfold-abelianity-special-pairs-half-weight-divisor`. Audit date: 2026-12-14.

> All source papers are unrefereed preprints. This audit is automated triage, not verification of correctness.

This package is a reading map and a to-do list for a human reader. It does not say whether the preprint's proof is right or wrong. The source set contains a main paper (14 pages) and an alternative note (`inertia.tex`, LaTeX only); both are covered.

## Contents

| File | What it is |
|---|---|
| `audit_report.docx`, `audit_report.pdf` | The audit report (RBR format, 15 pages) |
| `scripts/latex_lemma_graph.py` | Shared LaTeX lemma-graph parser (any LaTeX paper with labels; also reads PDF-extracted text) |
| `scripts/sanity_checks.py` | Small finite checks of arithmetic and combinatorics stated in the paper |
| `scripts/build_report.py` | Rebuilds the DOCX from the parser output |
| `lemma_graph/main/`, `lemma_graph/inertia/` | Parser output per document: `dependency_table.csv/.txt`, `graph.json`, `external_citations.csv`, `lemma_graph.png/.svg` |
| `CITATION.cff`, `zenodo.json` | Citation and Zenodo metadata |
| `medium_post.md` | Short public write-up |

The preprint's own LaTeX and PDF are **not** included (licence not verified, see Limitations). Download them from the source repository and pass their paths to the scripts.

## Install

Python 3.11 or later. The parser needs only the standard library; the diagram needs matplotlib. `sanity_checks.py` part C needs NumPy (it prints SKIP without it). The report builder needs python-docx.

```sh
python3 -m pip install --user numpy matplotlib python-docx
```

(On systems with a managed Python, use a virtual environment.)

## Usage

Lemma graph for any LaTeX paper (`main.tex` may `\input` other files; they are searched next to it and in `sections/`):

```sh
python3 scripts/latex_lemma_graph.py PATH/TO/main.tex --out lemma_graph/main --title "Short title"
```

Options: `--include-sections` also draws edges that only point at section labels; `--no-plot` skips the diagram; `--compare-pdf-text paper.txt` cross-checks the LaTeX parse against `pdftotext -layout` output of the compiled paper. A `.txt` file can also be given in place of the LaTeX file (approximate PDF-text mode).

Sanity checks (a few seconds):

```sh
python3 scripts/sanity_checks.py
```

Rebuild the report:

```sh
python3 scripts/build_report.py PATH/TO/paper/src .
libreoffice --headless --convert-to pdf audit_report.docx
```

## Example output

Parser on the main paper (first lines, real run):

```
Parsed 21 nodes (15 theorem-like), 26 edges, 37 labels.
PDF-text cross-check: 14 statement edges in both, 0 only in LaTeX, 3 only in PDF text; ...

Node               Title                              Depends on
Theorem 1.3                                           Assumption 1.2, Proposition 3.1, Proposition 4.1
Proposition 3.1    Transfer criterion                 Assumption 1.2, Lemma 2.1, Lemma 2.2, Lemma 2.4
Proposition 4.1                                       Proposition 3.1, Lemma 4.4
```

Sanity checks (excerpt):

```
PASS  A.2: nonzero elements with a fixed point are exactly the five e_i  [5 of 31]
PASS  Lemma 4.4: chi of the cover of P^1 by coordinate squaring = 8(2-4) + 4*4 = 0 (genus one)
PASS  degenerate matrix: Jacobian rank drops below 2 at that point (curve singular there)  [rank 1]
20 passed, 0 failed. These checks do not verify the paper's geometric arguments.
```

## Limitations

- **Triage only.** Nothing here verifies the proofs. The theorem is conditional on a manifold abelianity theorem from a companion preprint that was not in the set and was not read.
- **Software prospect.** The paper is pure algebraic geometry; there is no direct software prospect for its mathematics. The parser is generic tooling; `sanity_checks.py` is a small illustration, not a verifier.
- **Parser.** It records textual cross-references (`\ref`, `\eqref`) and `\cite` uses. It cannot see uncited dependencies, does not expand macros, and treats every reference as a dependency. PDF-text mode is approximate.
- **Missing sources.** `references.bib` was not supplied, so citation keys in the alternative note (Wlodarczyk, Nica, Wang, CampanaSurvey) are not matched to entries. No compiled PDF of the alternative note was supplied; its theorem numbers come from LaTeX counters.
- **Licence of the source repository: not verified.** Check github.com/openai/math before redistributing any preprint material. This audit package is licensed CC-BY-4.0 (see LICENSE); that licence covers the audit material only, not the source preprint.

## Citation of the source paper

```bibtex
@misc{OAI:A-conditional-abelianity-theorem-for-special-fourfold-pairs-with-a-half-weight-divisor-October-5-2026,
  author = {{OpenAI}},
  title = {{A conditional abelianity theorem for special fourfold pairs with a half-weight divisor}},
  howpublished = {OpenAI Math Release preprint
                  \href{https://github.com/openai/math/blob/main/preprints/A-conditional-abelianity-theorem-for-special-fourfold-pairs-with-a-half-weight-divisor-October-5-2026/main.pdf}{OAI:A-conditional-abelianity-theorem-for-special-fourfold-pairs-with-a-half-weight-divisor-October-5-2026}},
  year = {2026}
}
```

To cite this audit package, use `CITATION.cff`.

## Audit package DOI and repository

- Zenodo DOI: [10.5281/zenodo.25216122](https://doi.org/10.5281/zenodo.25216122)
- GitHub: https://github.com/ambitionmagician/rbr-fourfold-abelianity-audit
- Licence: CC-BY-4.0 (audit material only; source preprint not redistributed)
