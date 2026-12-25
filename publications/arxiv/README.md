# Local scholarly review package

This methods/software-alpha manuscript reports no new empirical findings. Authorship, scientific review, publication permissions and submission are pending. Read `author-review-checklist.md` before any external action.

## Rebuild with existing tools

From a clean checkout, initialise the pinned Conductor plugin and install the locked development environment described in `docs/getting-started.md`.

```sh
SOURCE_DATE_EPOCH=1797292800 uv run --locked --extra dev python scripts/build_publication_bundle.py --output artifacts/t19-bundle-a
SOURCE_DATE_EPOCH=1797292800 uv run --locked --extra dev python scripts/build_publication_bundle.py --output artifacts/t19-bundle-b
diff -ru artifacts/t19-bundle-a artifacts/t19-bundle-b
```

The existing builder regenerates BibTeX from the corrected CSL records, checks plain manuscript citation keys, and binds native figure sources to exact input hashes. `references.bib` is a checked derivative; tests reject drift. The five-record inventory is distinct from the cited bibliography. Unknown publication dates remain absent. Only the print projection replaces the bicycle emoji with `[bicycle]` and converts punctuation to portable TeX.

The LaTeX and SVG files in `figures/` are canonical editable methods sources; there is no separate diagram framework. The build emits their provenance and retains the existing repository licence. It deliberately includes no historical third-party image, including the six exact SVGs with bounded permission. Candidate data and rights records are reused unchanged.

Use `scripts/prepare_publication_provider.py` with an isolated checkout of `edithatogo/repository-standards` at `18cb345a12664b9564e7c86f9b6e08ab31f8c234`, then run its existing `publishing/arxiv` quality target, as described in `docs/publication-roadmap.md`. Preparation preserves its readiness manifest and the authored abstract, and carries native figure inputs. Older bundles lacking an authored abstract are rejected before provider mutation; regenerate them with the current builder instead of substituting a generic abstract.

For a direct preview of the exported paper, the installed native tools suffice:

```sh
cd artifacts/t19-bundle-a/arxiv/paper
SOURCE_DATE_EPOCH=1797292800 FORCE_SOURCE_DATE=1 latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
pdffonts main.pdf
pdftotext main.pdf main.txt
```

Compile in a working copy when preserving the original bundle manifest: compilation adds files and its exported checksums describe pre-build bytes. Record final preview/PDF checksums separately. Reproduction is bounded to the recorded TeX/font/toolchain; cross-environment PDF-byte identity is not inferred.

The series Markdown provides text-first local drafts. Native Pandoc can create HTML previews when already installed; inspect navigation after converting extensions. LaTeX PDF tagging and assistive-technology testing remain human accessibility gates. A clean build does not establish PDF/UA conformance.
