# December 2026 figure rendering

The [published figure checksums](../../../figures/submission_figure_checksums.tsv) identify the
submission exports. The scripts below read frozen tabular inputs or the final SVG. Rendering
requires Python 3, Matplotlib, Pillow, and the Arial regular, bold, italic and bold-italic font
files. Set `FIGURE_FONT_DIR` to the directory that contains those fonts. Write exports to a
separate directory for comparison with the submission files.

From the repository root, with an existing output directory:

```bash
python scripts/figures/revision_20261203/plot_figure1.py --output-dir /path/to/output
python scripts/figures/revision_20261203/plot_figure3.py --output-dir /path/to/output
python scripts/figures/revision_20261203/plot_figure7.py --output-dir /path/to/output
python scripts/figures/revision_20261203/plot_supplementary_figure_s1.py --output-dir /path/to/output
```

Figure 3 reads the current OR5 workbook and the frozen 583-module status table. Figure 7 uses
the checked-in primary and exploratory bin tables. Figure S1 uses the checked-in summaries
derived from OR13. These scripts render the supplied counts and assignments.

For Figure 6, use the final SVG as the vector source. Its compact-layout upstream drawing
script is unavailable. An SVG-to-TIFF export requires librsvg, Cairo, and Arial available to
the system font renderer:

```bash
python scripts/figures/revision_20261203/render_svg_600dpi.py \
  figures/main_figures/Figure6_cgc.svg /path/to/output/Figure6.tif \
  --width 4015 --height 5480
```

Generated files may differ in metadata or pixels across library and font versions. The other
submission figures are available as checked-in TIFF, PNG, PDF, and SVG files with their
frozen source tables where available.
