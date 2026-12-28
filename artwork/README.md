# Reproducing the graphics

[Figure index](../figures/README.md) · [Study](../README.md)

Use Python 3.12 with the repository requirements and a licensed installation of Arial. Run from the repository root.

    python artwork/render.py

If needed, set the ARIAL_DIR environment variable to a folder containing the regular, bold, italic and bold italic TTF files. The renderer writes PDFs, panel data and plot manifests under artwork/outputs/. Figures 1–4 and S1–S5 have separate subfolders. Figures 6, S6, S7 and the graphical abstract are written at the top of outputs/. The [numerical plot inputs](data/) retain the data used for plotting. The primary and symmetric designs appear in Figure 2A and 2B respectively. Heat data use kcal/mol and working capacity uses mmol/g.

## Structural views

Use XeLaTeX with Arial installed or place locally licensed Arial.TTF and Arialbd.TTF in artwork/structures/fonts/. From the repository root run

    cd artwork/structures
    xelatex -halt-on-error Figure_05.tex

Each endpoint has a whole-framework view and a local view. The [image map](structures/image_map.csv) identifies the 24 images by display position, framework and SHA-256. The source assembles the supplied renderings. It does not infer the structures from an illustration or regenerate coordinates. See [Table S9](../analysis/context/Table_S09.csv) for the chemical identifiers and charges.

## Interpretation

Signed simulation ratios use A divided by B. Energy differences use B minus A. The heat map in Figure S6 rounds to three decimals. The sensitivity windows in Figure S7 use absolute log differences. PDF metadata can vary across plotting and TeX environments.
