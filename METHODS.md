# Computational methods and data provenance

[Study](README.md) · [Results](figures/README.md) · [Data dictionary](analysis/README.md)

## Defining a comparison

The source is the [ab initio REPEAT Charge MOF Database, version 7](https://doi.org/10.5281/zenodo.16802743), described by [Burner and colleagues](https://doi.org/10.1021/acs.chemmater.2c02485). A framework identifier joins structure and uptake records. Matching requires equal topology and dimensionality. For the three pore diameters we limit the absolute difference divided by the average magnitude to 0.03. For density and cell volume the limit is 0.05. The two void fractions use an absolute limit of 0.03.

A connected family groups pairs sharing a framework directly or through other pairs. A structural stratum groups comparable observations for the chemistry and control arms. Several pairs can belong to the same family. Some families span strata. For the narrower matching windows, fixed partners are filtered in both arms.

## From a record to a result

1. **Control comparison.** In [the primary estimates](analysis/inputs/primary_controls.csv), select absolute_log_difference and the intervention of interest. Count positive estimates and intervals with a positive lower limit separately. A positive excess means a larger gap than the control background. It does not indicate the preferred framework.
2. **Residual geometry.** [The model code](analysis/code/geometry.py) forms linker-family medians, centers predictors and responses within mixed strata and weights each stratum equally. It refits unadjusted, linear, quadratic and piecewise-linear point estimates. The stored model intervals come from the underlying resampling analysis. Conditioning on seven measurements cannot isolate local coordination or accessibility.
3. **Pressure.** For [metal comparisons](analysis/results/metal_direction.csv), take the natural log of uptake in the numerator divided by uptake in the denominator. Take medians within families, then across families, then exponentiate. For the paired factor, take the high-pressure minus low-pressure change in log ratio within each pair first. The quotient of two aggregated ratios can differ.
4. **Normalization.** Multiply uptake in mmol/g by crystal density in g/cm³ for mmol/cm³. Multiply by molar mass per cell in g/mol and divide by 1,000 for molecules per cell. A density bound can certify unchanged order. A record outside that bound is unresolved.
5. **Simulations.** Eight pairs yield 16 frameworks, four modes and three seeds per mode. [Run summaries](analysis/inputs/all_run_results.csv) support reaggregation of means. The 32 signed log₂ intervals use first-order error propagation and Welch–Satterthwaite degrees of freedom. They quantify between-seed variation and omit model uncertainty. Charge removal probes model sensitivity.

## Source algorithms

The reproducible entry point is the processed pair and control data. The following fixed source links document computations that require the full external database, intermediate cohorts or additional scientific software. They preserve the exact implementation used to prepare those inputs.

| Operation | Source implementation |
| --- | --- |
| Framework cohort and chemistry | [Identifiers and eligibility](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step1/01_build_cohort.py) · [Coordinate parsing](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step1/02_extract_cif_chemistry.py) |
| Pair construction | [Candidate pairs](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step1/03_build_candidate_pairs.py) · [Coordination](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step1/04_check_metal_coordination.py) · [Families](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step1/05_group_related_pairs.py) |
| Controls | [Primary](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step1/17_compare_same_chemistry_controls.py) · [Symmetric](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step1/18_test_symmetric_control_matching.py) |
| Energetics and specificity | [Heat of adsorption](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step2/02_analyze_heat_adsorption_contrasts.py) · [Guest specificity](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step2/05_analyze_guest_specificity.py) |
| Model uncertainty and process metrics | [Adjustment](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step2/03_analyze_residual_geometry_adjustment.py) · [Nonlinear models and strict reversals](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/revision/step6/06_mof_revision_checks.py) |
| Local chemistry | [Selected structures](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step4/05_phase2b_selected_case_local_chemistry.py) · [Charge mapping](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step3/03_audit_selected_case_charges.py) |

## Reproduction limits and archived records

The current checks start with processed data. They refit geometry point estimates and reaggregate simulation results. They read the original primary bootstrap intervals from the archived estimates. Rebuilding the initial cohort, choosing pairs again and rerunning the production simulations require additional inputs.

The [previous repository tree](https://github.com/alimardani76/isogeometric_mof/tree/091fceab68f376c2c1a70648f21c55517253a1ff) preserves the original programs and supporting records. Use the current figure guide for panel labels and the current data dictionary for endpoint order. Historical renderings can use different labels.

| Task | Archived sources |
| --- | --- |
| Join uptake records and construct controls | [Adsorption join](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step1/06_integrate_adsorption.py.py) · [Primary pairs](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step1/15_define_primary_pairs.py) · [Same-chemistry controls](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step1/16_build_same_chemistry_controls.py) · [All matching scripts](https://github.com/alimardani76/isogeometric_mof/tree/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step1) |
| Trace Figure 5 selection and rendering | [Case selection](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/scripts/step3/01_prepare_final_case_selection.py) · [Selection records](https://github.com/alimardani76/isogeometric_mof/tree/091fceab68f376c2c1a70648f21c55517253a1ff/data/case_selection) · [Panel identifiers](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/structural_panel/data/manifests/01_PANEL_CASE_MAP.csv) · [OVITO programs](https://github.com/alimardani76/isogeometric_mof/tree/091fceab68f376c2c1a70648f21c55517253a1ff/structural_panel/src/ovito) · [Rendering workflow](https://github.com/alimardani76/isogeometric_mof/tree/091fceab68f376c2c1a70648f21c55517253a1ff/structural_panel/scripts/final_production) |
| Trace Figure 6 and Figure S6 | [Production settings and raw archive checksum](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/validation/raspa/README.md) · [Endpoint order](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/validation/raspa/data/canonical/publication_pair_orientation.csv) · [Validation programs](https://github.com/alimardani76/isogeometric_mof/tree/091fceab68f376c2c1a70648f21c55517253a1ff/validation/raspa/code) |
| Check source availability | [Source policy](https://github.com/alimardani76/isogeometric_mof/blob/091fceab68f376c2c1a70648f21c55517253a1ff/provenance/source_data_policy.md) · [Original inventories and manifests](https://github.com/alimardani76/isogeometric_mof/tree/091fceab68f376c2c1a70648f21c55517253a1ff/provenance) |

The [run audit](analysis/inputs/RASPA_CLOSURE_RUN_AUDIT.csv) records RASPA 3.0.29 settings, seeds and input and output hashes for 192 jobs. Join it to [the run results](analysis/inputs/all_run_results.csv) by `job_id`. Use framework identifiers to map the native simulation order to the reported ratios. The 16 simulated frameworks include the 12 shown in Figure 5. The checks compare recorded hashes. Verifying the raw output bytes requires the separate original run archive.

Raw coordinates, simulation trajectories and complete database exports are outside this distribution. See the [source notices](THIRD_PARTY_NOTICES.md) for attribution.
