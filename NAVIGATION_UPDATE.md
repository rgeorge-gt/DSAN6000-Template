# Website navigation update

Apply this **additive source update** to the root of your existing `DSAN6000-Template` clone. Do not extract into `docs/` or the analysis repository. The ZIP has no enclosing directory.

1. Back up your current source `index.qmd` and `_quarto.yml` outside the clone (or rely on your existing Git commit).
2. Copy all files in this ZIP to the repository root, replacing `index.qmd` and `_quarto.yml` when prompted. Preserve `.git/`, `style.css`, `assets/`, `images/`, `_includes/`, `tools/`, `Splatoon3_Project.bib`, `chicago-author-date.csl`, and any generated results. Existing source files other than the two replacements are not removed. `navigation.css` is a new stylesheet. Keep the hidden `.nojekyll` file.
3. From the repository root, run:

   ```bash
   quarto render --to html
   quarto preview --to html
   ```

4. Check all seven navigation links, the home author block, the charts, the CSV downloads, and the three included analysis sections. Stop preview with Ctrl+C.
5. Confirm `docs/index.html`, `docs/business-questions.html`, `docs/data.html`, `docs/eda.html`, `docs/meta.html`, `docs/balance-patches.html`, `docs/conclusion.html`, and `docs/.nojekyll` exist. GitHub Pages should remain configured for `main` / `docs`.
6. Publish:

   ```bash
   git add .
   git status
   git commit -m "Organize Splatoon 3 project into navigable website pages"
   git push origin main
   ```

## What changed

The uploaded index.qmd was split into seven pages. The homepage retains the project title, subtitle, author wording, date, abstract, introduction, overview, links and bibliography. The other six pages preserve the original sections, figures, tables, code and generated include directives. Internal homepage section links are now relative Quarto page links. The old research-framework sentence about status labels was removed because those labels are no longer present. The website uses a shared Georgetown-blue navbar and a page-specific table of contents. Section numbering is disabled to avoid duplicated question numbers; the existing Q1–Q10 labels remain. The website build now targets HTML, not a single manuscript PDF. This update does not change analytical outputs or claim AWS execution.

Quarto is not installed in the preparation environment, so full HTML rendering must be checked locally. Static checks used the assets in the earlier manuscript package; newer local assets and generated includes are deliberately not overwritten.
