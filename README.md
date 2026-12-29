# Gas Adsorption in Structurally Matched Metal–Organic Frameworks with Different Linkers and Metals

Hosein Alimardani, Angelo Di Bella, Shayan Abaei, Andre Hadji-Thomas, Ashleigh Fletcher and Mehrdad Asgari

[Figures and tables](figures/README.md) · [Data dictionary](analysis/README.md) · [Computational methods](METHODS.md) · [Citation](CITATION.cff)

How much does gas uptake vary when a linker or metal changes in a framework with similar pore geometry? This study uses [ARC–MOF v7](https://doi.org/10.5281/zenodo.16802743) to compare 13,072 pairs across 18 combinations of gas, temperature and pressure. We match topology and dimensionality, constrain seven geometric descriptors and measure background variation in pairs with the same chemistry labels.

![Of 18 conditions, the 95% interval for the excess absolute log uptake gap lies above zero in 17 for linker changes and eight for metal substitutions.](figures/overview.png)

Metal substitutions have the larger median excess absolute log gap across conditions (0.02325 versus 0.01874). Linker changes separate more consistently from the background. Local coordination and site accessibility can still differ within a pair.

## Explore the data

| Question | Figure | Data |
| --- | --- | --- |
| Which frameworks can be compared? | [Matched pairs](figures/Figure_01.pdf) | [Pair and family counts](analysis/context/Table_1.csv) |
| How much separation remains under closer matching? | [Control comparisons](figures/Figure_02.pdf) · [Tighter limits](figures/Figure_S07.pdf) | [Matching sensitivity](analysis/results/matching_sensitivity.csv) |
| Which metal analogue adsorbs more? | [Pressure and gas dependence](figures/Figure_03.pdf) | [Oriented ratios](analysis/results/metal_direction.csv) · [Paired changes](analysis/results/metal_pressure.csv) |
| Does higher uptake imply better separation? | [Working capacity and selectivity](figures/Figure_04.pdf) | [Strict reversals](analysis/context/process_reversals.csv) |
| Which chemical changes occur in the examples? | [Twelve structures](figures/Figure_05.pdf) | [Identifiers and charges](analysis/context/Table_S09.csv) · [Three uptake bases](analysis/results/figure5_bases.csv) |
| Do simulated differences persist under a common model? | [Eight pairs](figures/Figure_06.pdf) | [192 runs](analysis/inputs/all_run_results.csv) · [Signed statistics](analysis/inputs/final_pair_statistics_publication.csv) |

## A pressure comparison at 298 K

For CO₂, a ratio above one means that the first metal has higher uptake. The paired factor compares the two pressures within each pair before summarizing across families.

| Ratio | Pairs | Families | 0.1 bar | 1 bar | Paired factor with 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| Zn/Cu | 131 | 119 | 1.281 | 1.399 | 1.091 [1.048, 1.135] |
| Zn/Fe | 93 | 78 | 1.113 | 1.072 | 0.948 [0.912, 0.995] |
| Cu/Co | 198 | 186 | 1.022 | 1.006 | 0.985 [0.953, 1.008] |

At both pressures, the median Zn/Cu and Zn/Fe uptake ratios exceed one. Zn’s relative advantage increases against Cu and decreases against Fe. The *nbo* topology accounts for 119 of the 131 Zn/Cu pairs. None of those *nbo* pairs meet the narrowest matching limits. See [Table 2](analysis/context/Table_2.csv) and [topology subsets](analysis/results/Zn_Cu_tier_direction.csv).

## Reproduce the comparisons

Use Python 3.12 in a fresh environment at the repository root.

    python -m pip install -r requirements.txt
    python check.py
    python analysis/verify.py

The first check verifies file hashes, image identities, pressure factors, normalization and simulation intervals. The second fits 144 geometry coefficients, regenerates 14 result tables from processed records and checks the archived simulation summaries. The analysis runs offline once dependencies are installed. [Optional checks](analysis/README.md) use separately obtained coordinates or a topology list. [Figure generation](artwork/README.md) requires Arial.

## Attribution and scope

Cite the study and identify the code using the commit returned by `git rev-parse HEAD`. See [third-party sources](THIRD_PARTY_NOTICES.md) and [rights and reuse](RIGHTS.md). The source database, raw coordinates, font files and complete simulation directories are distributed separately by their respective providers where available.
