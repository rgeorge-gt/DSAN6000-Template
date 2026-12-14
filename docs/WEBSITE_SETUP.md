# Splatoon 3 manuscript — replacement and publishing

This is a complete **source replacement** for the cloned `DSAN6000-Template` repository. It retains the original Quarto manuscript layout: one `index.qmd`, Georgetown-blue banner, serif typography, abstract, numbered sections, right-side HTML contents and code links, with optional PDF output. The prior project's business-question-to-results structure is integrated into the article rather than a multi-page navbar. No template research about geography or stale rendered pages remain in the package.

## 1. Replace the template files

1. Back up your existing template clone, or verify that it has no uncommitted work you need (`git status`).
2. In Finder, open the local `DSAN6000-Template` folder. Move its existing template contents (including old `docs`, `images`, `assets` and `site_libs`) to a backup outside the clone. **Keep the hidden `.git` directory in place**. Do not delete the separate `dsan6000-final-project` analysis repository. Hidden `.gitignore` can be replaced with the supplied one.
3. Extract the ZIP into the clone itself. The ZIP has no enclosing folder. `_quarto.yml`, `index.qmd` and `style.css` must sit beside the existing `.git` directory. The archive deliberately contains no `.git` or proprietary font file.
4. Check the provisional author name Robert George and add any coauthors in the YAML at the top of `index.qmd`. The date is the package preparation date. The default Chicago author-date CSL replaces the original template's no-URL variant; source URLs are useful here for reproducibility. If Caslon is not already installed, the manuscript uses Georgia or the system serif fallback.

## 2. Import the complete aggregated results (recommended)

The source renders from the previously verified snapshot even without this step. To add the complete summaries, use your separate analysis repository. Run these commands in the VS Code terminal in `DSAN6000-Template`:

```bash
python3 -m venv .website-venv
source .website-venv/bin/activate
python -m pip install -r requirements-website.txt
python tools/import_results.py --analysis-repo ../dsan6000-final-project
```

Adjust the path if your clones are not siblings. The importer reads the three existing aggregate CSVs (`patch_weapon_metrics.csv`, `meta_dominance.csv`, `patch_impact_analysis.csv`) and optionally the weapon catalog. It updates only `assets/` and `_includes/` in this clone, and records input hashes. It does not reprocess raw data or start AWS. Review the imported figures and the conclusions before submission.

## 3. Render and preview

Install Quarto CLI if necessary (https://quarto.org/docs/get-started/). Run:

```bash
quarto check
quarto render --to html
quarto preview --to html
```

`docs/` is the output directory, initially containing only `.nojekyll` so no unrelated template pages are published. Quarto builds the actual HTML and supporting `site_libs` on your machine. A PDF target is retained as in the original template; if a TeX installation is available, use `quarto render --to pdf` when needed. HTML alone does not require TeX. No Python analysis is executed by Quarto. The prior Mermaid chart is now a static PNG to avoid an extra diagram-rendering dependency.

## 4. Publish

After checking the rendered manuscript, run:

```bash
touch docs/.nojekyll
git status
git add -A
git diff --cached --stat
git commit -m "Replace template with Splatoon 3 final project manuscript"
git push origin main
```

Review the staged changes (including old template deletions) before committing. Enable GitHub Pages in Settings → Pages → Deploy from a branch → `main` → `/docs` if necessary. Do not stage raw data or virtual environments.

## Scope and verification

This version reorganizes the prior delivered website package; it does not add unverified findings. Selected examples and seven existing data visualizations are retained, plus a static processing diagram. The full-table importer is retained. Map-level analysis, statistical inference and completed AWS/Spark execution are not verified; the manuscript describes these limitations. The actual Quarto CLI was unavailable in the preparation environment, so a local render and visual check are required. Markdown parsing, referenced assets, bibliography and archive integrity are checked separately. The previous project's structure is used as a content benchmark, but the original cloned manuscript template controls the layout.
