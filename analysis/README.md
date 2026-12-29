# Numerical analysis

[Study](../README.md) · [Methods](../METHODS.md) · [Figure and table index](../figures/README.md)

## Run from the repository root

    python -m pip install -r requirements.txt
    python check.py
    python analysis/verify.py

Use Python 3.12 with assertions enabled. The program writes generated tables to analysis/recomputed/ and compares them with [results](results/) at relative tolerance 1e-10 and absolute tolerance 1e-12. Repeated runs replace the generated copies. The input files and reference results stay unchanged.

[Geometry models](code/geometry.py) reconstruct the point estimates across 18 conditions, two gap scales and four specifications. [Matched comparisons](code/matched_pairs.py) compute directional effects, normalization and sensitivity to matching. [Additional checks](code/additional_checks.py) compute support, ordering bounds and optional connectivity. The simulation checks reaggregate the recorded runs. They do not launch RASPA.

### Optional source inputs

- **Connectivity and cell quantities.** Place the 12 unmodified P1 files listed in [the coordinate manifest](inputs/cif_sources.csv) directly in analysis/local_cifs/ under their original filenames. Run the same commands. The hashes must match. This replaces saved masses and volumes with values calculated from the files and reconstructs the fifteenth table, covering eight structures in panels A, D, E and F at three distance cutoffs.
- **Topology restriction.** The default check reconstructs full-sample medians and checks the recorded restricted summaries. To reconstruct restricted membership, supply the source CSV with Name, filename and Crystalnet columns. Its SHA-256 must equal 45da21661379feb1845da2aef9590538e3f625138c2c75a0d1ea5dd88860dd68.

      python analysis/code/check_topology.py /path/to/all_topology_lists.csv

## Topology sensitivity

The topology/ directory contains five CSV files. The suffix agreement denotes the restricted sample and full denotes the original sample. The 35-row metal_support_35.csv reports coverage and eligibility. The five substitutions retaining at least five families are listed in five_transitions.csv. metal_45.csv gives their nine pressure series each. class_27.csv instead pools within class and family before aggregation. Each row gives the low and high pressures, available family counts, gap medians, their high-minus-low changes and sign checks. summary.csv lists the counts in Figure S4B.

The two same_*_pressure_direction fields compare samples within a scale. The two scales_same_direction_* fields compare scales within a sample. For substitutions these give 45/45 within each scale and 24/45 between scales. Eighteen rows have unchanged membership. The measures are unsigned gaps. The paired directional statistic in results/metal_pressure.csv answers a different question.

## Read the tables

The following 15 tables are under results/. Each CSV has one header row. The [machine-readable index](index.csv) gives the row counts and units of observation.

| File | Content |
| --- | --- |
| [matching_sensitivity.csv](results/matching_sensitivity.csv) | Figure S7 and Table S16. Shared strata, eligible pairs, medians and 95% bounds for each geometry window, class, scale and state |
| [matching_family_equal_point_estimates.csv](results/matching_family_equal_point_estimates.csv) | Within-stratum family weighting sensitivity, point estimates only |
| [metal_coverage.csv](results/metal_coverage.csv) | Full-catalog family support for each of 35 unordered changes |
| [metal_direction.csv](results/metal_direction.csv) | Tables 2 and S18. Numerator, denominator, signed uptake difference, geometric ratio of family medians on the log scale and pointwise limits |
| [metal_pressure.csv](results/metal_pressure.csv) | Within-pair high/low ratio change aggregated by family. Includes nbo and complementary Zn/Cu subgroups. Orientation follows metal_direction.csv |
| [Zn_Cu_tier_direction.csv](results/Zn_Cu_tier_direction.csv) | Table S19. Zn/Cu by window and topology. Empty subgroups are omitted |
| [transition_frequency.csv](results/transition_frequency.csv) | Number of observed pairs and families for each unordered encoded transition |
| [figure5_position.csv](results/figure5_position.csv) | Table S10. IDs and within-class midranks of median absolute log gaps |
| [figure5_transition_frequency.csv](results/figure5_transition_frequency.csv) | Individual Figure 5 transitions, ranks and support |
| [selected_CO2_examples.csv](results/selected_CO2_examples.csv) | Six examples at two pressures, with reported source standard deviations |
| [six_motif_CO2_pairs.csv](results/six_motif_CO2_pairs.csv) | All six motif changes in coded a/b order at both pressures |
| [A4_comparison.csv](results/A4_comparison.csv) | Table S17. Source and three-seed common-protocol Zn/Cu ratios at 298 K |
| [figure5_bases.csv](results/figure5_bases.csv) | Table S20 and full set of 108 rows. Uptake per mass, per crystal volume and per cell, plus the equal-count prediction |
| [normalization_bounds.csv](results/normalization_bounds.csv) | Sufficient conditions for preservation of ordering from absolute density and volume mismatches. Unresolved rows are not counted as reversals |
| [selected_nonmetal_connectivity.csv](results/selected_nonmetal_connectivity.csv) | Section 8. Component multiplicities, local adjacency and cutoff stability. These are geometric assignments without bond orders |

## Data conventions

A state is a target (application and gas), temperature in K and pressure in bar. Uptakes are in mmol per gram unless specified. Density is in g per cubic centimetre, cell volume in cubic ångströms and cell molar mass in grams per mole. Ratios and log gaps are dimensionless. Natural logs are used in the matching and pressure analyses. The separate field signed_log2_A_over_B in the simulation summary uses base 2.

A family joins pairs through shared frameworks. The family and structural stratum (support_cell) serve different purposes. Primary Figure 2A and symmetric Figure 2B use different controls. Only the latter design supplies the narrower-window tests. The windows restrict the same partners in both arms. Intervals are pointwise percentile intervals from 10,000 resamples of strata or families as appropriate. They do not incorporate simulation uncertainty. The ratio of state medians can differ from the paired change.

The transition field is unordered. For each qualifying metal change, the alphabetically later element is the numerator. A ratio above one favors this element. Figure 5 uses i/ii in publication order. The mapping from panels A through F to the simulation cases is A1, A3, A4, A2, C1, C2. Use publication_A_mof and publication_B_mof when joining the common-model summaries. Database standard deviations are not standard errors.

## Inputs and provenance

* pairs.parquet contains 235,296 rows for 13,072 pairs at 18 states. Only 235,288 complete rows enter outcome analyses. The outcome_complete field is authoritative. Most raw endpoint values are intentionally omitted from this reduced file. The stored margin is the absolute unshifted log ratio. Signed gaps and oriented logs are retained for metals. The variable absolute_log_difference includes the state-specific offset defined in the article.
* design.parquet maps eligible symmetric pairs to strata. controls.parquet holds 82,524 control pair–state records with normalized geometry differences. Di, Df and Dif are diameter descriptors. Density and UC_volume are density and cell volume. AVAf and POAVAf are void fractions. The first five differences are symmetric relative distances and the last two are absolute differences.

* [Selected pairs](inputs/cases.csv), selected.parquet, cells.csv and audit.csv supply identifiers, uptake, cell properties and geometric differences. Coordinate hashes and source filenames appear in [cif_sources.csv](inputs/cif_sources.csv).
* [Primary controls](inputs/primary_controls.csv) and [symmetric controls](inputs/symmetric_controls.csv) have different designs. The narrower windows reuse the latter partners and strata.
* [Run results](inputs/all_run_results.csv) retain the native endpoint order. [Pair statistics](inputs/final_pair_statistics_publication.csv) also identify the orientation used for reporting.
* [Context tables](context/) provide supporting measurements, model summaries and article-specific selections. They are distinct from the 15 tables indexed in [index.csv](index.csv).
